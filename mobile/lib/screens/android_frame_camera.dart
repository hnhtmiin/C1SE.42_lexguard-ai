part of 'camera_screen.dart';

class _AndroidFrameCamera extends StatefulWidget {
  const _AndroidFrameCamera();

  @override
  State<_AndroidFrameCamera> createState() => _AndroidFrameCameraState();
}

class _AndroidFrameCameraState extends State<_AndroidFrameCamera>
    with WidgetsBindingObserver {
  static const _channel = MethodChannel('lexguard/document_camera');
  ui.Image? _preview;
  int _generation = 0, _stamp = 0, _turns = 0;
  bool _front = false, _busy = false, _fallback = false;
  bool _flash = false, _hasFlash = false, _hasFocus = false;
  bool _granted = false;
  Offset? _focus;
  Timer? _timer;
  List<Corner> _sheet = [];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _init();
  }

  Future<void> _init() async {
    final permission = await Permission.camera.request();
    if (!mounted) return;
    if (!permission.isGranted) {
      setState(() => _fallback = true);
      return;
    }
    _granted = true;
    await _open();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (!_granted || _busy || _fallback) return;
    if (state == AppLifecycleState.paused) {
      _generation++;
      _channel.invokeMethod<void>('close');
    } else if (state == AppLifecycleState.resumed) {
      _open();
    }
  }

  Future<void> _open() async {
    final token = ++_generation;
    _timer?.cancel();
    setState(() {
      _preview?.dispose();
      _preview = null;
      _busy = false;
      _flash = false;
      _sheet = [];
      _focus = null;
    });
    try {
      final info = await _channel.invokeMapMethod<String, dynamic>(
        'open',
        {'front': _front},
      ).timeout(const Duration(seconds: 5));
      if (token != _generation) return;
      _hasFlash = info?['flash'] == true;
      _hasFocus = info?['focus'] == true;
      while (mounted && token == _generation && !_busy) {
        final frame = await _channel
            .invokeMapMethod<String, dynamic>('next')
            .timeout(const Duration(seconds: 3));
        if (token != _generation || _busy) return;
        final codec =
            await ui.instantiateImageCodec(frame!['jpeg'] as Uint8List);
        final ui.Image image;
        try {
          image = (await codec.getNextFrame()).image;
        } finally {
          codec.dispose();
        }
        if (token != _generation || _busy) {
          image.dispose();
          return;
        }
        // Commit pixels and timestamp together at frame start. A shutter
        // pointer event before this callback must still select the old image.
        WidgetsBinding.instance.scheduleFrameCallback((_) {
          if (!mounted || token != _generation || _busy) {
            image.dispose();
            return;
          }
          final old = _preview;
          setState(() {
          _preview = image;
          _stamp = frame['stamp'] as int;
          _turns = frame['turns'] as int;
          final grid = frame['grid'] as Uint8List?;
          if (grid != null) {
            final w = frame['width'] as int;
            _sheet =
                detectSheet(grid, w, grid.length ~/ w, w, 1, 0, _turns, false);
          }
          });
          WidgetsBinding.instance.addPostFrameCallback((_) => old?.dispose());
        });
        // Requesting the next frame releases the older native buffer.
        await WidgetsBinding.instance.endOfFrame;
      }
    } catch (error) {
      if (token != _generation || _busy || !mounted) return;
      debugPrint('Frame camera unavailable: ${error.runtimeType}');
      await _channel.invokeMethod<void>('close').catchError((_) {});
      if (mounted && token == _generation) setState(() => _fallback = true);
    }
  }

  Future<void> _focusAt(Offset point) async {
    if (_busy || !_hasFocus) return;
    _timer?.cancel();
    setState(() => _focus = point);
    _timer = Timer(const Duration(seconds: 3), () {
      if (mounted) setState(() => _focus = null);
    });
    var sensor = point;
    for (var i = 0; i < _turns; i++) {
      sensor = Offset(sensor.dy, 1 - sensor.dx);
    }
    try {
      await _channel
          .invokeMethod<void>('focus', {'x': sensor.dx, 'y': sensor.dy});
    } on PlatformException {
      if (mounted) setState(() => _focus = null);
    }
  }

  Future<void> _toggleFlash() async {
    final enabled = !_flash;
    try {
      await _channel.invokeMethod<void>('torch', {'enabled': enabled});
      if (mounted) setState(() => _flash = enabled);
    } on PlatformException {
      if (mounted) setState(() => _flash = false);
    }
  }

  Future<void> _capture() async {
    if (_busy || _preview == null) return;
    _generation++;
    _timer?.cancel();
    setState(() => _busy = true);
    String? path;
    var accepted = false;
    try {
      path = await _channel.invokeMethod<String>('capture', {
        'stamp': _stamp,
        'turns': _turns,
      });
      if (!mounted || ModalRoute.of(context)?.isCurrent != true) return;
      final file = FileImage(File(path!));
      await precacheImage(file, context);
      if (!mounted || ModalRoute.of(context)?.isCurrent != true) return;
      final use = await Navigator.push<bool>(
          context,
          PageRouteBuilder<bool>(
            transitionDuration: Duration.zero,
            reverseTransitionDuration: Duration.zero,
            pageBuilder: (_, __, ___) => CaptureReview(
              photo: Image(
                  image: file,
                  fit: BoxFit.contain,
                  filterQuality: FilterQuality.high),
            ),
          ));
      if (mounted && use == true && ModalRoute.of(context)?.isCurrent == true) {
        accepted = true;
        Navigator.pop(context, path);
      }
    } on PlatformException {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
            content: Text('Không lưu được khung hình. Vui lòng thử lại.')));
      }
    } finally {
      if (!accepted) {
        if (path != null) {
          try {
            await File(path).delete();
          } on FileSystemException catch (e) {
            debugPrint('Temporary capture cleanup: ${e.osError?.errorCode}');
          }
        }
        if (mounted && ModalRoute.of(context)?.isCurrent == true) _open();
      }
    }
  }

  @override
  void dispose() {
    _generation++;
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    _preview?.dispose();
    if (!_fallback) _channel.invokeMethod<void>('close').catchError((_) {});
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_fallback) return const _SystemCamera();
    final image = _preview;
    if (image == null) {
      return const Scaffold(
          backgroundColor: Colors.black,
          body: Center(child: CircularProgressIndicator()));
    }
    return _CameraBody(
      busy: _busy,
      flashAvailable: _hasFlash,
      flashOn: _flash,
      canSwitch: true,
      toggleFlash: _toggleFlash,
      switchCamera: () {
        _front = !_front;
        _open();
      },
      takePicture: _capture,
      viewfinder: DocumentViewfinder(
        preview: RotatedBox(
            quarterTurns: _turns,
            child: RawImage(
                image: image,
                fit: BoxFit.contain,
                filterQuality: FilterQuality.medium)),
        aspect: _turns.isOdd
            ? image.height / image.width
            : image.width / image.height,
        sheet: _sheet,
        focusPoint: _focus,
        onFocus: _focusAt,
        frozen: _busy,
      ),
    );
  }
}
