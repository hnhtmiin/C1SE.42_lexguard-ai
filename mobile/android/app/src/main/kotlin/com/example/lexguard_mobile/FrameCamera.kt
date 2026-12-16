package com.example.lexguard_mobile

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.ImageFormat
import android.graphics.Rect
import android.graphics.YuvImage
import android.hardware.camera2.*
import android.hardware.camera2.params.MeteringRectangle
import android.media.Image
import android.media.ImageReader
import android.os.Handler
import android.os.HandlerThread
import android.view.WindowManager
import io.flutter.plugin.common.BinaryMessenger
import io.flutter.plugin.common.MethodChannel
import java.io.ByteArrayOutputStream
import java.io.File

/** One sensor stream. Pin the full-resolution image until Flutter presents its replacement. */
class FrameCamera(context: Context, messenger: BinaryMessenger) {
    private val manager = context.getSystemService(Context.CAMERA_SERVICE) as CameraManager
    private val window = context.getSystemService(Context.WINDOW_SERVICE) as WindowManager
    private val cache = context.cacheDir
    private val thread = HandlerThread("document-camera").apply { start() }
    private val worker = Handler(thread.looper)
    private val channel = MethodChannel(messenger, "lexguard/document_camera")
    private var device: CameraDevice? = null
    private var session: CameraCaptureSession? = null
    private var reader: ImageReader? = null
    private var request: CaptureRequest.Builder? = null
    private var info: CameraCharacteristics? = null
    private var current: Image? = null
    private var incoming: Image? = null
    private var waiting: MethodChannel.Result? = null
    private var opening: MethodChannel.Result? = null
    private var generation = 0
    private var lastSample = 0L

    init {
        channel.setMethodCallHandler { call, result ->
            worker.post {
                try {
                    when (call.method) {
                        "open" -> open(call.argument<Boolean>("front") == true, result)
                        "next" -> {
                            check(reader != null && waiting == null)
                            if (incoming != null) {
                                current?.close()
                                current = incoming
                                incoming = null
                            }
                            waiting = result
                        }
                        "capture" -> {
                            val stamp = (call.argument<Number>("stamp")!!).toLong()
                            val frame = requireNotNull(listOfNotNull(current, incoming).firstOrNull { it.timestamp == stamp })
                            val bytes = jpeg(frame, 1, call.argument<Int>("turns")!!)
                            val file = File.createTempFile("scan_", ".jpg", cache)
                            file.writeBytes(bytes)
                            result.success(file.path)
                            close()
                        }
                        "torch" -> {
                            val enabled = call.argument<Boolean>("enabled") == true
                            requireNotNull(request).set(CaptureRequest.FLASH_MODE,
                                if (enabled) CaptureRequest.FLASH_MODE_TORCH else CaptureRequest.FLASH_MODE_OFF)
                            repeatPreview()
                            result.success(null)
                        }
                        "focus" -> {
                            focus(call.argument<Double>("x")!!, call.argument<Double>("y")!!)
                            result.success(null)
                        }
                        "close" -> { close(); result.success(null) }
                        else -> result.notImplemented()
                    }
                } catch (e: Exception) {
                    if (opening === result) close()
                    else result.error("camera", e.javaClass.simpleName, null)
                }
            }
        }
    }

    @SuppressLint("MissingPermission")
    private fun open(front: Boolean, result: MethodChannel.Result) {
        close()
        opening = result
        val token = generation
        val facing = if (front) CameraCharacteristics.LENS_FACING_FRONT else CameraCharacteristics.LENS_FACING_BACK
        val id = manager.cameraIdList.first { manager.getCameraCharacteristics(it)[CameraCharacteristics.LENS_FACING] == facing }
        val caps = manager.getCameraCharacteristics(id)
        info = caps
        val sizes = caps[CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP]!!
            .getOutputSizes(ImageFormat.YUV_420_888)
        // Prefer 4:3 for paper. Keep two frames plus acquisition headroom.
        val size = sizes.filter { it.width in 1280..2560 && it.height <= 1920 &&
            it.width % 4 == 0 && it.height % 4 == 0 }.maxByOrNull { it.width * it.height }
            ?: sizes.first { it.width % 4 == 0 && it.height % 4 == 0 }
        val source = ImageReader.newInstance(size.width, size.height, ImageFormat.YUV_420_888, 4)
        reader = source
        source.setOnImageAvailableListener({ r ->
            if (generation != token) return@setOnImageAvailableListener
            val frame = r.acquireLatestImage() ?: return@setOnImageAvailableListener
            val reply = waiting
            if (reply == null) {
                frame.close()
            } else {
                waiting = null
                incoming?.close()
                incoming = frame
                try {
                    val facing = caps[CameraCharacteristics.LENS_FACING]
                    val rotation = window.defaultDisplay.rotation
                    val turns = (caps[CameraCharacteristics.SENSOR_ORIENTATION]!! / 90 +
                        (if (facing == CameraCharacteristics.LENS_FACING_FRONT) rotation else -rotation) + 4) % 4
                    val payload = mutableMapOf<String, Any>("jpeg" to jpeg(frame, if (frame.width >= 1920) 2 else 1),
                        "stamp" to frame.timestamp, "turns" to turns)
                    if (frame.timestamp - lastSample > 220_000_000L || frame.timestamp <= lastSample) {
                        val plane = frame.planes[0]
                        val step = maxOf(1, frame.width / 180)
                        val w = frame.width / step
                        val buffer = plane.buffer
                        val stride = plane.rowStride
                        payload["grid"] = ByteArray(w * (frame.height / step)) { i ->
                            buffer[((i / w) * stride + i % w) * step]
                        }
                        payload["width"] = w
                        lastSample = frame.timestamp
                    }
                    reply.success(payload)
                } catch (e: Exception) {
                    reply.error("frame", e.javaClass.simpleName, null)
                }
            }
        }, worker)
        manager.openCamera(id, object : CameraDevice.StateCallback() {
            override fun onOpened(camera: CameraDevice) {
                if (generation != token) { camera.close(); return }
                device = camera
                try {
                    val builder = camera.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW)
                    request = builder
                    builder.addTarget(source.surface)
                    builder.set(CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE)
                    camera.createCaptureSession(listOf(source.surface), object : CameraCaptureSession.StateCallback() {
                        override fun onConfigured(active: CameraCaptureSession) {
                            if (generation != token) { active.close(); return }
                            session = active
                            try {
                                repeatPreview()
                                opening = null
                                result.success(mapOf("rotation" to caps[CameraCharacteristics.SENSOR_ORIENTATION],
                                    "flash" to caps[CameraCharacteristics.FLASH_INFO_AVAILABLE],
                                    "focus" to ((caps[CameraCharacteristics.CONTROL_MAX_REGIONS_AF] ?: 0) > 0)))
                            } catch (_: Exception) { close() }
                        }
                        override fun onConfigureFailed(active: CameraCaptureSession) {
                            if (generation == token) close()
                        }
                    }, worker)
                } catch (_: Exception) { close() }
            }
            override fun onDisconnected(camera: CameraDevice) {
                camera.close()
                if (generation == token) close()
            }
            override fun onError(camera: CameraDevice, error: Int) = onDisconnected(camera)
        }, worker)
    }

    private fun repeatPreview() {
        requireNotNull(session).setRepeatingRequest(requireNotNull(request).build(), null, worker)
    }

    private val restore = Runnable {
        try {
            request?.set(CaptureRequest.CONTROL_AF_REGIONS, null)
            request?.set(CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE)
            repeatPreview()
        } catch (_: Exception) { /* session closed */ }
    }

    private fun focus(x: Double, y: Double) {
        val bounds = info!![CameraCharacteristics.SENSOR_INFO_ACTIVE_ARRAY_SIZE]!!
        val image = requireNotNull(reader)
        val width = minOf(bounds.width(), bounds.height() * image.width / image.height)
        val height = minOf(bounds.height(), bounds.width() * image.height / image.width)
        val side = minOf(width, height) / 8
        val left = (bounds.centerX() + (x - .5) * width - side / 2).toInt()
        val top = (bounds.centerY() + (y - .5) * height - side / 2).toInt()
        val region = MeteringRectangle(left.coerceIn(bounds.left, bounds.right - side),
            top.coerceIn(bounds.top, bounds.bottom - side), side, side, 1000)
        val builder = requireNotNull(request)
        builder.set(CaptureRequest.CONTROL_AF_REGIONS, arrayOf(region))
        builder.set(CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_AUTO)
        builder.set(CaptureRequest.CONTROL_AF_TRIGGER, CaptureRequest.CONTROL_AF_TRIGGER_START)
        session!!.capture(builder.build(), null, worker)
        builder.set(CaptureRequest.CONTROL_AF_TRIGGER, CaptureRequest.CONTROL_AF_TRIGGER_IDLE)
        repeatPreview()
        worker.removeCallbacks(restore)
        worker.postDelayed(restore, 3000)
    }

    private fun jpeg(frame: Image, step: Int, turns: Int = 0): ByteArray {
        val w = frame.width / step
        val h = frame.height / step
        val data = ByteArray(w * h * 3 / 2)
        frame.planes.forEachIndexed { i, plane ->
            val buffer = plane.buffer.duplicate()
            val rows = if (i == 0) h else h / 2
            val cols = if (i == 0) w else w / 2
            val stride = plane.pixelStride * step
            val row = ByteArray((cols - 1) * stride + 1)
            var dst = if (i == 0) 0 else w * h + (2 - i)
            for (y in 0 until rows) {
                buffer.position(y * step * plane.rowStride)
                buffer.get(row)
                if (turns != 0) {
                    for (x in 0 until cols) {
                        val index = when (turns) {
                            1 -> x * rows + rows - 1 - y
                            2 -> (rows - 1 - y) * cols + cols - 1 - x
                            else -> (cols - 1 - x) * rows + y
                        }
                        data[dst + index * (if (i == 0) 1 else 2)] = row[x * stride]
                    }
                } else if (i == 0 && stride == 1) {
                    row.copyInto(data, dst)
                    dst += w
                } else {
                    for (x in 0 until cols) {
                        data[dst] = row[x * stride]
                        dst += if (i == 0) 1 else 2
                    }
                }
            }
        }
        return ByteArrayOutputStream().use {
            val width = if (turns % 2 == 0) w else h
            val height = if (turns % 2 == 0) h else w
            check(YuvImage(data, ImageFormat.NV21, width, height, null)
                .compressToJpeg(Rect(0, 0, width, height), if (step == 1) 97 else 88, it))
            it.toByteArray()
        }
    }

    private fun close() {
        generation++
        worker.removeCallbacks(restore)
        waiting?.error("closed", null, null)
        waiting = null
        opening?.error("open", null, null)
        opening = null
        session?.close(); session = null
        device?.close(); device = null
        current?.close(); current = null
        incoming?.close(); incoming = null
        reader?.close(); reader = null
        request = null
    }

    fun dispose() {
        channel.setMethodCallHandler(null)
        worker.post { close(); thread.quitSafely() }
    }
}
