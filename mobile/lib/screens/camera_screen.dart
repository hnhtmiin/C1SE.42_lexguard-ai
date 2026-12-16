import 'dart:async';
import 'dart:ui' as ui;
import 'package:permission_handler/permission_handler.dart';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import '../services/document_scan.dart';
// Khung ngắm camera và xin quyền truy cập.
import 'package:flutter/material.dart';
import 'package:camera/camera.dart';

part 'android_frame_camera.dart';

class CameraScreen extends StatelessWidget {
  const CameraScreen({super.key});

  @override
  Widget build(BuildContext context) =>
      defaultTargetPlatform == TargetPlatform.android
          ? const _AndroidFrameCamera()
          : const _SystemCamera();
}

class _SystemCamera extends StatefulWidget {
  const _SystemCamera();

  @override
  State<_SystemCamera> createState() => _SystemCameraState();
}

class _SystemCameraState extends State<_SystemCamera> {
  CameraController? _controller;
  List<CameraDescription>? _cameras;
  bool _isInitialized = false;
  int _selectedCameraIndex = 0; // 0: Camera sau, 1: Camera trước
  bool _isFlashOn = false;

  bool _busy = false;
  Offset? _focusPoint;
  Timer? _focusTimer;
  Future<void>? _pendingFocus;
  DeviceOrientation? _shutterOrientation;
  List<Corner> _sheet = [];
  final _clock = Stopwatch()..start();
  int _next = 0;

  Future<void> _stream(CameraController camera) async {
    if (!mounted || camera != _controller || camera.value.isStreamingImages) {
      return;
    }
    try {
      await camera.startImageStream((frame) {
        if (!mounted ||
            _busy ||
            camera != _controller ||
            _clock.elapsedMilliseconds < _next) {
          return;
        }
        _next = _clock.elapsedMilliseconds + 220;
        final plane = frame.planes.first;
        final bgra = frame.format.group == ImageFormatGroup.bgra8888;
        if (!bgra && frame.format.group != ImageFormatGroup.yuv420) return;
        final front =
            camera.description.lensDirection == CameraLensDirection.front;
        final rotation = switch (camera.value.deviceOrientation) {
          DeviceOrientation.portraitUp => 0,
          DeviceOrientation.landscapeLeft => 1,
          DeviceOrientation.portraitDown => 2,
          DeviceOrientation.landscapeRight => 3,
        };
        final turns = Platform.isIOS
            ? 0
            : camera.description.sensorOrientation ~/ 90 +
                (front ? rotation : -rotation);
        final sheet = detectSheet(
            plane.bytes,
            frame.width,
            frame.height,
            plane.bytesPerRow,
            plane.bytesPerPixel ?? (bgra ? 4 : 1),
            bgra ? 1 : 0,
            turns,
            front);
        if (sheet.isNotEmpty || _sheet.isNotEmpty) {
          setState(() => _sheet = sheet);
        }
      });
    } on CameraException catch (e) {
      debugPrint('Camera preview only: ${e.code}');
    }
  }

  @override
  void initState() {
    super.initState();
    _initializeCamera();
  }

  Future<void> _initializeCamera() async {
    try {
      _cameras = await availableCameras();
      if (_cameras != null && _cameras!.isNotEmpty) {
        _startCamera(_selectedCameraIndex);
      }
    } catch (e) {
      debugPrint("Lỗi khởi tạo camera: $e");
    }
  }

  Future<void> _startCamera(int cameraIndex) async {
    final camera = _cameras![cameraIndex];
    _controller = CameraController(
      camera,
      ResolutionPreset.max,
      imageFormatGroup:
          Platform.isIOS ? ImageFormatGroup.bgra8888 : ImageFormatGroup.yuv420,
      enableAudio: false,
    );

    try {
      await _controller!.initialize();
      if (!mounted) return;
      setState(() {
        _isInitialized = true;
      });
      await _stream(_controller!);
    } catch (e) {
      debugPrint("Lỗi bật camera: $e");
    }
  }

  // Chuyển đổi camera Trước / Sau
  Future<void> _switchCamera() async {
    if (_busy || _cameras == null || _cameras!.length < 2) return;
    _focusTimer?.cancel();
    _pendingFocus = null;

    setState(() {
      _isInitialized = false;
      _sheet = [];
      _focusPoint = null;
      _isFlashOn = false;
      _selectedCameraIndex = (_selectedCameraIndex == 0) ? 1 : 0;
    });

    await _controller?.dispose();
    await _startCamera(_selectedCameraIndex);
  }

  // Bật/Tắt Flash (chỉ áp dụng cho camera sau)
  Future<void> _toggleFlash() async {
    if (_busy || _controller == null || _selectedCameraIndex != 0) return;
    try {
      setState(() {
        _isFlashOn = !_isFlashOn;
      });
      await _controller!
          .setFlashMode(_isFlashOn ? FlashMode.torch : FlashMode.off);
    } catch (e) {
      debugPrint("Lỗi bật Flash: $e");
    }
  }

  void _focusAt(Offset point) {
    final camera = _controller;
    if (_busy || camera == null || !camera.value.isInitialized) return;
    if (!camera.value.focusPointSupported) {
      ScaffoldMessenger.of(context)
        ..hideCurrentSnackBar()
        ..showSnackBar(const SnackBar(
          content: Text('Camera này không hỗ trợ chạm lấy nét.'),
          duration: Duration(seconds: 2),
        ));
      return;
    }
    _focusTimer?.cancel();
    setState(() => _focusPoint = point);
    _pendingFocus = _applyFocus(camera, point);
    _focusTimer = Timer(const Duration(seconds: 3), () {
      if (!mounted || _busy || camera != _controller) return;
      setState(() => _focusPoint = null);
      _pendingFocus = _resetFocus(camera);
    });
  }

  Future<void> _resetFocus(CameraController camera) async {
    try {
      if (camera.value.focusMode == FocusMode.locked) {
        await camera.setFocusMode(FocusMode.auto);
      }
      if (mounted &&
          camera == _controller &&
          camera.value.focusPointSupported) {
        await camera.setFocusPoint(null);
      }
    } on CameraException catch (e) {
      debugPrint('Restore autofocus: ${e.code}');
    }
  }

  Future<void> _applyFocus(CameraController camera, Offset point) async {
    bool current() => mounted && camera == _controller && _focusPoint == point;
    try {
      if (camera.value.focusMode == FocusMode.locked) {
        await camera.setFocusMode(FocusMode.auto);
      }
      if (!current()) return;
      await camera.setFocusPoint(point);
      if (!current()) return;
      // camera_android triggers a single AF scan in locked mode. Switching
      // straight back to continuous mode cancels that scan.
      if (Platform.isAndroid) {
        await camera.setFocusMode(FocusMode.locked);
      }
      // The platform future signals dispatch, not lens convergence.
      await Future<void>.delayed(const Duration(milliseconds: 350));
    } on CameraException {
      if (!current()) return;
      await _resetFocus(camera);
      if (mounted && current()) {
        setState(() => _focusPoint = null);
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Không đặt được điểm lấy nét.')),
        );
      }
    }
  }

  Future<void> _takePicture() async {
    final camera = _controller;
    if (_busy || camera == null || !camera.value.isInitialized) return;
    _focusTimer?.cancel();
    setState(() {
      _busy = true;
      _shutterOrientation = camera.value.lockedCaptureOrientation ??
          camera.value.deviceOrientation;
    });
    final XFile image;
    try {
      await _pendingFocus;
      if (!mounted || camera != _controller) return;
      // Keep Android's capture session and its AF region intact until exposure.
      if (!Platform.isAndroid && camera.value.isStreamingImages) {
        await camera.stopImageStream();
      }
      image = await camera.takePicture();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
            content: Text('Không chụp được ảnh. Vui lòng thử lại.')));
      }
      if (mounted && ModalRoute.of(context)?.isCurrent == true) {
        await _resetFocus(camera);
        if (!mounted) return;
        setState(() {
          _focusPoint = null;
          _busy = false;
          _shutterOrientation = null;
          _sheet = [];
        });
        await _stream(camera);
      }
      return;
    }
    if (mounted && camera.value.isStreamingImages) {
      try {
        await camera.stopImageStream();
      } on CameraException catch (e) {
        debugPrint('Stop preview stream: ${e.code}');
      }
    }
    final file = File(image.path);
    final still = FileImage(file);
    if (mounted && ModalRoute.of(context)?.isCurrent == true && _isFlashOn) {
      try {
        await camera.setFlashMode(FlashMode.off);
        _isFlashOn = false;
      } on CameraException catch (e) {
        debugPrint('Camera flash: ${e.code}');
      }
    }
    bool? accepted;
    if (mounted && ModalRoute.of(context)?.isCurrent == true) {
      accepted = await Navigator.push<bool>(
        context,
        MaterialPageRoute(
          builder: (_) => CaptureReview(
            photo: Image(
                image: still,
                fit: BoxFit.contain,
                filterQuality: FilterQuality.high),
          ),
        ),
      );
    }
    if (accepted == true &&
        mounted &&
        ModalRoute.of(context)?.isCurrent == true) {
      Navigator.pop(context, image.path);
      return;
    }
    // Retake and system back both discard the temporary capture.
    try {
      await file.delete();
    } on FileSystemException catch (e) {
      debugPrint('Temporary capture cleanup: ${e.osError?.errorCode}');
    }
    if (mounted &&
        camera == _controller &&
        ModalRoute.of(context)?.isCurrent == true) {
      await _resetFocus(camera);
      if (!mounted) return;
      setState(() {
        _focusPoint = null;
        _busy = false;
        _shutterOrientation = null;
        _sheet = [];
      });
      await _stream(camera);
    }
  }

  @override
  void dispose() {
    _focusTimer?.cancel();
    _controller?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_isInitialized || _controller == null) {
      return const Scaffold(
        backgroundColor: Colors.black,
        body: Center(child: CircularProgressIndicator(color: Colors.blue)),
      );
    }

    final camera = _controller!;
    return _CameraBody(
      busy: _busy,
      flashAvailable: _selectedCameraIndex == 0,
      canSwitch: (_cameras?.length ?? 0) > 1,
      flashOn: _isFlashOn,
      toggleFlash: _toggleFlash,
      switchCamera: _switchCamera,
      takePicture: _takePicture,
      viewfinder: ValueListenableBuilder<CameraValue>(
        valueListenable: camera,
        builder: (_, value, __) {
          final orientation = _shutterOrientation ??
              value.lockedCaptureOrientation ??
              value.deviceOrientation;
          final landscape = orientation == DeviceOrientation.landscapeLeft ||
              orientation == DeviceOrientation.landscapeRight;
          // Freeze only the displayed texture. Pausing the native camera
          // before takePicture can interrupt autofocus or the exposure.
          final surface = camera.buildPreview();
          final preview = surface is Texture
              ? Texture(textureId: surface.textureId, freeze: _busy)
              : surface;
          return DocumentViewfinder(
            preview: Platform.isAndroid
                ? RotatedBox(
                    quarterTurns: switch (orientation) {
                      DeviceOrientation.portraitUp => 0,
                      DeviceOrientation.landscapeRight => 1,
                      DeviceOrientation.portraitDown => 2,
                      DeviceOrientation.landscapeLeft => 3,
                    },
                    child: preview,
                  )
                : preview,
            aspect: landscape ? value.aspectRatio : 1 / value.aspectRatio,
            sheet: _sheet,
            frozen: _busy,
            focusPoint: _focusPoint,
            onFocus: _focusAt,
          );
        },
      ),
    );
  }
}

class _CameraBody extends StatelessWidget {
  const _CameraBody(
      {required this.busy,
      required this.flashAvailable,
      required this.canSwitch,
      required this.flashOn,
      required this.toggleFlash,
      required this.switchCamera,
      required this.takePicture,
      required this.viewfinder});
  final bool busy, flashAvailable, canSwitch, flashOn;
  final VoidCallback toggleFlash, switchCamera, takePicture;
  final Widget viewfinder;
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      body: CameraStage(
        content: Stack(fit: StackFit.expand, children: [
          viewfinder,
          if (!busy)
            Positioned(
                top: 4,
                left: 6,
                right: 6,
                child: Row(
                  children: [
                    IconButton.filled(
                      style:
                          IconButton.styleFrom(backgroundColor: Colors.black54),
                      icon: const Icon(Icons.close, color: Colors.white),
                      onPressed: () => Navigator.pop(context),
                    ),
                    const Spacer(),
                    if (flashAvailable)
                      IconButton.filled(
                        tooltip: flashOn ? 'Tắt đèn' : 'Bật đèn',
                        style: IconButton.styleFrom(
                            backgroundColor: Colors.black54),
                        icon: Icon(flashOn ? Icons.flash_on : Icons.flash_off,
                            color: flashOn ? Colors.amber : Colors.white),
                        onPressed: toggleFlash,
                      ),
                    if (canSwitch)
                      IconButton.filled(
                        tooltip: 'Đổi camera',
                        style: IconButton.styleFrom(
                            backgroundColor: Colors.black54),
                        icon: const Icon(Icons.cameraswitch_rounded,
                            color: Colors.white),
                        onPressed: switchCamera,
                      ),
                  ],
                )),
        ]),
        controls: Center(
            child: busy
                ? const SizedBox.shrink()
                : Semantics(
                    button: true,
                    label: 'Chụp tài liệu',
                    onTap: takePicture,
                    child: Listener(
                      onPointerDown: (_) => takePicture(),
                      child: Container(
                        width: 68,
                        height: 68,
                        padding: const EdgeInsets.all(5),
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: Colors.black38,
                          border: Border.all(color: Colors.white, width: 3),
                        ),
                        child: const DecoratedBox(
                          decoration: BoxDecoration(
                              shape: BoxShape.circle, color: Colors.white),
                        ),
                      ),
                    ),
                  )),
      ),
    );
  }
}

// Keep the same available rectangle before and after pressing the shutter.
class CameraStage extends StatelessWidget {
  const CameraStage({super.key, required this.content, required this.controls});
  final Widget content;
  final Widget controls;

  @override
  Widget build(BuildContext context) {
    return SafeArea(child: OrientationBuilder(builder: (_, orientation) {
      final landscape = orientation == Orientation.landscape;
      return Flex(
        direction: landscape ? Axis.horizontal : Axis.vertical,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(child: content),
          SizedBox(
              width: landscape ? 116 : null,
              height: landscape ? null : 88,
              child: controls),
        ],
      );
    }));
  }
}

class CaptureReview extends StatelessWidget {
  const CaptureReview({super.key, required this.photo});
  final Widget photo;

  @override
  Widget build(BuildContext context) {
    void finish(bool usePhoto) {
      if (ModalRoute.of(context)?.isCurrent == true) {
        Navigator.pop(context, usePhoto);
      }
    }

    return Scaffold(
      backgroundColor: Colors.black,
      body: CameraStage(
        content: InteractiveViewer(maxScale: 5, child: photo),
        controls: LayoutBuilder(builder: (context, constraints) {
          final vertical = constraints.maxHeight > constraints.maxWidth;
          final buttonWidth = vertical
              ? constraints.maxWidth - 8
              : (constraints.maxWidth - 44) / 2;
          return Flex(
            direction: vertical ? Axis.vertical : Axis.horizontal,
            mainAxisAlignment: MainAxisAlignment.spaceEvenly,
            children: [
              SizedBox(
                  width: buttonWidth,
                  child: OutlinedButton.icon(
                    style: OutlinedButton.styleFrom(
                      foregroundColor: Colors.white,
                      side: const BorderSide(color: Colors.white54),
                      minimumSize: const Size(0, 50),
                      padding: const EdgeInsets.symmetric(horizontal: 4),
                    ),
                    onPressed: () => finish(false),
                    icon: const Icon(Icons.replay),
                    label: const Text('Chụp lại'),
                  )),
              SizedBox(
                  width: buttonWidth,
                  child: FilledButton.icon(
                    style: FilledButton.styleFrom(
                      backgroundColor: Colors.white,
                      foregroundColor: Colors.black,
                      minimumSize: const Size(0, 50),
                      padding: const EdgeInsets.symmetric(horizontal: 4),
                    ),
                    onPressed: () => finish(true),
                    icon: const Icon(Icons.check),
                    label: const Text('Dùng ảnh'),
                  )),
            ],
          );
        }),
      ),
    );
  }
}

class DocumentViewfinder extends StatelessWidget {
  const DocumentViewfinder(
      {super.key,
      required this.preview,
      required this.aspect,
      this.frozen = false,
      this.focusPoint,
      this.onFocus,
      required this.sheet});
  final bool frozen;
  final Offset? focusPoint;
  final ValueChanged<Offset>? onFocus;
  final Widget preview;
  final double aspect;
  final List<Corner> sheet;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(builder: (_, constraints) {
      final size = constraints.biggest;
      final fitted =
          applyBoxFit(BoxFit.contain, Size(aspect, 1), size).destination;
      final frame = Alignment.center.inscribe(fitted, Offset.zero & size);
      final width = frame.width;
      final height = frame.height;
      final points = sheet
          .map(
              (p) => Offset(frame.left + p.x * width, frame.top + p.y * height))
          .toList();
      final viewport = frame.deflate(3);
      final clipped = points.any((point) => !viewport.contains(point));
      final visible = points.length == 4 && !clipped;
      return Stack(
          fit: StackFit.expand,
          clipBehavior: Clip.hardEdge,
          children: [
            Positioned.fromRect(rect: frame, child: preview),
            if (!frozen)
              GestureDetector(
                behavior: HitTestBehavior.opaque,
                onTapUp: (details) {
                  if (!frame.contains(details.localPosition)) return;
                  final local = details.localPosition - frame.topLeft;
                  onFocus?.call(Offset(local.dx / width, local.dy / height));
                },
              ),
            if (!frozen)
              Positioned.fromRect(
                  rect: frame,
                  child: IgnorePointer(
                      child: CustomPaint(
                          painter: _PaperPainter(visible
                              ? points.map((p) => p - frame.topLeft).toList()
                              : const [])))),
            if (!frozen && focusPoint != null)
              Positioned(
                left: frame.left + focusPoint!.dx * width - 30,
                top: frame.top + focusPoint!.dy * height - 30,
                child: const IgnorePointer(
                    child: Icon(Icons.crop_free,
                        size: 60,
                        color: Colors.amber,
                        shadows: [Shadow(blurRadius: 3)])),
              ),
          ]);
    });
  }
}

class _PaperPainter extends CustomPainter {
  final List<Offset> points;
  _PaperPainter(this.points);

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3
      ..strokeCap = StrokeCap.round;
    if (points.isNotEmpty) {
      canvas.drawPath(
          Path()..addPolygon(points, true), paint..color = Colors.greenAccent);
      return;
    }
    paint.color = Colors.amber;
    final bounds = (Offset.zero & size).deflate(9);
    for (final corner in [
      bounds.topLeft,
      bounds.topRight,
      bounds.bottomLeft,
      bounds.bottomRight
    ]) {
      final dx = corner.dx < size.width / 2 ? 28.0 : -28.0;
      final dy = corner.dy < size.height / 2 ? 28.0 : -28.0;
      canvas.drawLine(corner, corner.translate(dx, 0), paint);
      canvas.drawLine(corner, corner.translate(0, dy), paint);
    }
  }

  @override
  bool shouldRepaint(_PaperPainter oldDelegate) =>
      !listEquals(points, oldDelegate.points);
}
