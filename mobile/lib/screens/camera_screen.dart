// Khung ngắm camera và xin quyền truy cập.
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:camera/camera.dart';

class CameraScreen extends StatefulWidget {
  const CameraScreen({Key? key}) : super(key: key);

  @override
  State<CameraScreen> createState() => _CameraScreenState();
}

class _CameraScreenState extends State<CameraScreen> {
  CameraController? _controller;
  List<CameraDescription>? _cameras;
  bool _isInitialized = false;
  int _selectedCameraIndex = 0; // 0: Camera sau, 1: Camera trước
  bool _isFlashOn = false;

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
      ResolutionPreset.high,
      enableAudio: false,
    );

    try {
      await _controller!.initialize();
      if (!mounted) return;
      setState(() {
        _isInitialized = true;
      });
    } catch (e) {
      debugPrint("Lỗi bật camera: $e");
    }
  }

  // Chuyển đổi camera Trước / Sau
  Future<void> _switchCamera() async {
    if (_cameras == null || _cameras!.length < 2) return;

    setState(() {
      _isInitialized = false;
      _selectedCameraIndex = (_selectedCameraIndex == 0) ? 1 : 0;
    });

    await _controller?.dispose();
    await _startCamera(_selectedCameraIndex);
  }

  // Bật/Tắt Flash (chỉ áp dụng cho camera sau)
  Future<void> _toggleFlash() async {
    if (_controller == null || _selectedCameraIndex != 0) return;
    try {
      setState(() {
        _isFlashOn = !_isFlashOn;
      });
      await _controller!.setFlashMode(_isFlashOn ? FlashMode.torch : FlashMode.off);
    } catch (e) {
      debugPrint("Lỗi bật Flash: $e");
    }
  }

  // Chụp ảnh và chuyển sang màn hình kiểm tra lại
  Future<void> _takePicture() async {
    if (_controller == null || !_controller!.value.isInitialized) return;

    try {
      // Dừng flash tạm thời khi chụp
      if (_isFlashOn) {
        await _controller!.setFlashMode(FlashMode.off);
      }

      final XFile image = await _controller!.takePicture();

      if (!mounted) return;
      final bool? isAccepted = await Navigator.push(
        context,
        MaterialPageRoute(
          builder: (context) => PreviewScreen(imagePath: image.path),
        ),
      );

      // Nếu người dùng đồng ý sử dụng ảnh
      if (isAccepted == true) {
        if (!mounted) return;
        Navigator.pop(context, image.path);
      }
    } catch (e) {
      debugPrint("Lỗi khi chụp ảnh: $e");
    }
  }

  @override
  void dispose() {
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

    return Scaffold(
      backgroundColor: Colors.black,
      body: Stack(
        children: [
          // 1. LUỒNG CAMERA PHỦ KÍN TOÀN MÀN HÌNH (Sử dụng OverflowBox & AspectRatio chuẩn xác)
          Positioned.fill(
            child: LayoutBuilder(
              builder: (context, constraints) {
                var camera = _controller!.value;
                // Nếu camera chưa khởi tạo xong kích thước thì hiển thị màn hình đen tạm
                if (!camera.isInitialized) {
                  return Container(color: Colors.black);
                }
                var aspect = camera.aspectRatio;
                return OverflowBox(
                  maxWidth: constraints.maxWidth,
                  maxHeight: constraints.maxHeight,
                  child: AspectRatio(
                    aspectRatio: aspect,
                    child: CameraPreview(_controller!),
                  ),
                );
              },
            ),
          ),

          // 2. LỚP PHỦ TỐI VÀ KHUNG QUÉT TÀI LIỆU Ở GIỮA
          SafeArea(
            child: Column(
              children: [
                // Thanh công cụ phía trên
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      // Nút đóng
                      IconButton(
                        icon: const Icon(Icons.close, color: Colors.white, size: 28),
                        onPressed: () => Navigator.pop(context),
                      ),
                      Row(
                        children: [
                          // Nút bật/tắt Flash
                          if (_selectedCameraIndex == 0)
                            TextButton.icon(
                              style: TextButton.styleFrom(
                                backgroundColor: Colors.black45,
                                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
                              ),
                              onPressed: _toggleFlash,
                              icon: Icon(_isFlashOn ? Icons.flash_on : Icons.flash_off, color: Colors.amber, size: 18),
                              label: Text(_isFlashOn ? 'FLASH ON' : 'FLASH OFF', style: const TextStyle(color: Colors.white, fontSize: 12)),
                            ),
                          const SizedBox(width: 8),
                          // Nút đổi camera Trước/Sau
                          IconButton(
                            icon: const Icon(Icons.cameraswitch_rounded, color: Colors.white, size: 28),
                            onPressed: _switchCamera,
                          ),
                        ],
                      ),
                    ],
                  ),
                ),

                const Spacer(),

                // Khung quét tài liệu nét đứt ở giữa
                Center(
                  child: Container(
                    width: MediaQuery.of(context).size.width * 0.8,
                    height: MediaQuery.of(context).size.height * 0.5,
                    decoration: BoxDecoration(
                      border: Border.all(
                        color: Colors.amber.shade400,
                        width: 2.5,
                        style: BorderStyle.solid,
                      ),
                      borderRadius: BorderRadius.circular(16),
                    ),
                    child: const Center(
                      child: Text(
                        'Căn chỉnh tài liệu vào trong khung',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 14,
                          fontWeight: FontWeight.w500,
                          shadows: [Shadow(color: Colors.black, blurRadius: 4)],
                        ),
                      ),
                    ),
                  ),
                ),

                const Spacer(),

                // Phần giao diện điều khiển ở dưới đáy (Nút chụp và hướng dẫn)
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.symmetric(vertical: 24, horizontal: 24),
                  decoration: BoxDecoration(
                    color: Colors.black.withOpacity(0.75),
                    borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
                  ),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Text(
                        'Đang ở chế độ quét tự động',
                        style: TextStyle(color: Colors.white70, fontSize: 13),
                      ),
                      const SizedBox(height: 16),
                      // Nút chụp ảnh to rõ
                      GestureDetector(
                        onTap: _takePicture,
                        child: Container(
                          height: 76,
                          width: 76,
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            border: Border.all(color: Colors.white, width: 4),
                          ),
                          child: Container(
                            margin: const EdgeInsets.all(4),
                            decoration: const BoxDecoration(
                              color: Colors.white,
                              shape: BoxShape.circle,
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

// ==========================================
// MÀN HÌNH XEM TRƯỚC VÀ KIỂM TRA ẢNH (REVIEW)
// ==========================================
class PreviewScreen extends StatelessWidget {
  final String imagePath;
  const PreviewScreen({Key? key, required this.imagePath}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      body: SafeArea(
        child: Column(
          children: [
            const Padding(
              padding: EdgeInsets.all(16.0),
              child: Text(
                'Kiểm tra lại ảnh chụp',
                style: TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.bold),
              ),
            ),
            // Hiển thị ảnh vừa chụp để người dùng review
            Expanded(
              child: Container(
                margin: const EdgeInsets.symmetric(horizontal: 16),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(16),
                  image: DecorationImage(
                    image: FileImage(File(imagePath)),
                    fit: BoxFit.cover,
                  ),
                ),
              ),
            ),
            // Hai nút: Chụp lại hoặc Sử dụng ảnh
            Padding(
              padding: const EdgeInsets.all(24.0),
              child: Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      style: OutlinedButton.styleFrom(
                        side: const BorderSide(color: Colors.white),
                        padding: const EdgeInsets.symmetric(vertical: 14),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      onPressed: () => Navigator.pop(context, false), // Không ưng ý -> Chụp lại
                      icon: const Icon(Icons.replay, color: Colors.white),
                      label: const Text('Chụp lại', style: TextStyle(color: Colors.white, fontSize: 16)),
                    ),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: ElevatedButton.icon(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: Colors.blue.shade700,
                        padding: const EdgeInsets.symmetric(vertical: 14),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      onPressed: () => Navigator.pop(context, true), // Đồng ý -> Lấy ảnh
                      icon: const Icon(Icons.check, color: Colors.white),
                      label: const Text('Sử dụng ảnh', style: TextStyle(color: Colors.white, fontSize: 16)),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}