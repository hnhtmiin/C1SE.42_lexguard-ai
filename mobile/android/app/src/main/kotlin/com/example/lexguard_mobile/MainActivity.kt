package com.example.lexguard_mobile

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.ImageDecoder
import android.graphics.Paint
import android.graphics.Rect
import android.graphics.pdf.PdfDocument
import android.os.Build
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import io.flutter.plugin.common.StandardMethodCodec
import java.io.ByteArrayOutputStream
import java.nio.ByteBuffer
import kotlin.math.ceil
import kotlin.math.max
import kotlin.math.roundToInt

class MainActivity : FlutterActivity() {
    private var scanner: FrameCamera? = null

    override fun cleanUpFlutterEngine(flutterEngine: FlutterEngine) {
        scanner?.dispose()
        scanner = null
        super.cleanUpFlutterEngine(flutterEngine)
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        val messenger = flutterEngine.dartExecutor.binaryMessenger
        scanner = FrameCamera(this, messenger)
        MethodChannel(
            messenger, "lexguard/scan_pdf", StandardMethodCodec.INSTANCE,
            messenger.makeBackgroundTaskQueue(),
        ).setMethodCallHandler { call, result ->
            if (call.method != "create") {
                result.notImplemented()
                return@setMethodCallHandler
            }
            val photos = call.arguments<List<ByteArray>>().orEmpty()
            if (photos.size !in 2..12) {
                result.error("scan_limit", "Chỉ ghép từ 2 đến 12 ảnh.", null)
                return@setMethodCallHandler
            }
            try {
                result.success(scanPdf(photos))
            } catch (_: Exception) {
                result.error("scan_pdf", "Có ảnh không ghép được. Hãy thử chụp lại hoặc dùng JPG/PNG.", null)
            }
        }
    }

    private fun decodePhoto(bytes: ByteArray): Bitmap {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            return ImageDecoder.decodeBitmap(ImageDecoder.createSource(ByteBuffer.wrap(bytes))) { decoder, info, _ ->
                decoder.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
                val factor = minOf(1.0, 2400.0 / max(info.size.width, info.size.height))
                decoder.setTargetSize(
                    max(1, (info.size.width * factor).roundToInt()),
                    max(1, (info.size.height * factor).roundToInt()),
                )
            }
        }
        val options = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeByteArray(bytes, 0, bytes.size, options)
        options.inSampleSize = max(1, ceil(max(options.outWidth, options.outHeight) / 2400.0).toInt())
        options.inJustDecodeBounds = false
        return requireNotNull(BitmapFactory.decodeByteArray(bytes, 0, bytes.size, options))
    }

    private fun scanPdf(photos: List<ByteArray>): ByteArray {
        val document = PdfDocument()
        try {
            photos.forEachIndexed { index, bytes ->
                val bitmap = decodePhoto(bytes)
                val width = max(1, bitmap.width / 2)
                val height = max(1, bitmap.height / 2)
                val page = document.startPage(PdfDocument.PageInfo.Builder(width, height, index + 1).create())
                page.canvas.drawBitmap(bitmap, null, Rect(0, 0, width, height), Paint(Paint.FILTER_BITMAP_FLAG))
                document.finishPage(page)
            }
            return ByteArrayOutputStream().use { output ->
                document.writeTo(output)
                output.toByteArray()
            }
        } finally {
            document.close()
        }
    }
}
