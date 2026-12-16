import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../config/api_config.dart';
import '../services/api_client.dart';
import 'camera_screen.dart' as camera_screen;
import 'review_edit_screen.dart' as review_edit_screen;

/// Một tệp đã chọn. Nội dung được đọc sẵn thành byte vì trên Android
/// file_picker trả về Uri "content://", không có đường dẫn filesystem.
class UploadItem {
  final Uint8List bytes;
  final String name;
  final bool isImage;
  final bool fromCamera;
  final String? fileSize;

  UploadItem({
    required this.bytes,
    required this.name,
    required this.isImage,
    this.fromCamera = false,
    this.fileSize,
  });
}

class UploadScreen extends StatefulWidget {
  const UploadScreen({
    super.key,
  });

  @override
  State<UploadScreen> createState() => _UploadScreenState();
}

class _UploadScreenState extends State<UploadScreen> {
  static const _imageExtensions = {'jpg', 'jpeg', 'png', 'heic', 'heif', 'dng'};
  static const _documentExtensions = {'pdf', 'docx'};
  static const _maxUploadBytes = 10 * 1024 * 1024;
  static const _maxPhotos = 12;
  static const _photoPdf = MethodChannel('lexguard/scan_pdf');

  String _contractType = 'labor';

  final List<UploadItem> _selectedItems = [];

  final ApiClient _apiClient = const ApiClient();

  bool _isLoading = false;

  // Cho phép chọn cả file tài liệu lẫn ảnh.
  Future<void> _chooseFile() async {
    try {
      // Không được lọc theo picked.path: trên Android path luôn null vì trình
      // chọn file trả về Uri "content://". Đọc byte trực tiếp từ file.
      // Android providers may not advertise MIME types for HEIF or DNG.
      final files = await FilePicker.pickFiles(type: FileType.any);

      // Người dùng hủy chọn -> danh sách rỗng.
      if (!mounted || files.isEmpty) {
        return;
      }

      final picked = files.first;
      final extension = (picked.extension ?? '').toLowerCase();
      final isImage = _imageExtensions.contains(extension);
      if (!isImage && !_documentExtensions.contains(extension)) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text('Chọn tệp PDF, DOCX, JPG, PNG, HEIC, HEIF hoặc DNG.'),
        ));
        return;
      }
      final bytes = await picked.readAsBytes();

      if (!mounted) {
        return;
      }

      if (bytes.length > _maxUploadBytes) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text(
              'Kích thước file vượt quá 10MB '
              'giới hạn cho phép.',
            ),
          ),
        );
        return;
      }

      setState(() {
        _selectedItems.add(
          UploadItem(
            bytes: bytes,
            name: picked.name,
            isImage: isImage,
            fileSize: '${(bytes.length / (1024 * 1024)).toStringAsFixed(1)} MB',
          ),
        );
      });
    } catch (e) {
      // Trước đây mọi lỗi bị nuốt im lặng, biểu hiện ra ngoài là
      // "bấm chọn file nhưng app không nhận".
      if (!mounted) {
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Không đọc được file: $e')),
      );
    }
  }

  // Mở màn hình CameraScreen để chụp ảnh.
  Future<void> _takePhoto() async {
    final String? imagePath = await Navigator.push<String>(
      context,
      MaterialPageRoute(
        builder: (context) => const camera_screen.CameraScreen(),
      ),
    );

    if (!mounted || imagePath == null) {
      return;
    }

    final photo = File(imagePath);
    final Uint8List bytes;
    try {
      bytes = await photo.readAsBytes();
    } on FileSystemException {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Không đọc được ảnh vừa chụp.')),
        );
      }
      return;
    }

    if (!mounted) {
      return;
    }
    final int pageNumber =
        _selectedItems.where((item) => item.isImage).length + 1;

    final path = photo.uri.pathSegments.last;
    final extension = path.split('.').last.toLowerCase();
    final suffix = _imageExtensions.contains(extension) ? extension : 'jpg';
    setState(() {
      _selectedItems.add(
        UploadItem(
          bytes: bytes,
          name: 'Page $pageNumber.$suffix',
          isImage: true,
          fromCamera: true,
        ),
      );
    });
  }

  Future<void> _uploadAndContinue() async {
    final items = List<UploadItem>.of(_selectedItems);
    if (items.isEmpty) {
      return;
    }

    setState(() {
      _isLoading = true;
    });

    try {
      final token = ApiClient.accessToken;

      if (token == null || token.isEmpty) {
        throw const ApiException(
          statusCode: 401,
          message: 'Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.',
        );
      }

      final item = items.first;
      final isPhotoScan = item.fromCamera || items.length > 1;
      var filename = item.name;
      var bytes = item.bytes;
      if (items.length > 1) {
        if (items.any((file) => !file.isImage)) {
          throw const ApiException(
            message: 'Chọn một tệp PDF/DOCX hoặc một nhóm ảnh cho mỗi hồ sơ.',
          );
        }
        if (items.length > _maxPhotos) {
          throw const ApiException(
            message: 'Mỗi hồ sơ có thể quét tối đa 12 ảnh.',
          );
        }
        final pdf = await _photoPdf.invokeMethod<Uint8List>(
          'create',
          items.map((photo) => photo.bytes).toList(),
        );
        if (pdf == null || pdf.isEmpty) {
          throw const ApiException(
            message: 'Không tạo được tệp quét từ các ảnh đã chọn.',
          );
        }
        if (!mounted) return;
        bytes = pdf;
        filename = 'contract-scan.pdf';
      }

      final data = await _apiClient.postMultipart(
        ApiConfig.contractsUpload,
        fields: {
          'contract_type': _contractType,
          if (isPhotoScan) 'upload_source': 'photo_scan',
        },
        fileField: 'file',
        filename: filename,
        bytes: bytes,
        accessToken: token,
        timeout: Duration(seconds: 60 * items.length),
      );

      if (!mounted) {
        return;
      }

      final sessionId = data['session_id']?.toString();

      if (sessionId == null || sessionId.isEmpty) {
        throw const ApiException(
          message: 'Backend không trả về session_id cho phiên phân tích.',
        );
      }

      final review = data['ocr_review'];
      final quality = review is Map && review['quality'] is List
          ? (review['quality'] as List).whereType<String>().toList()
          : const <String>[];
      final fields = review is Map && review['fields'] is List
          ? (review['fields'] as List).whereType<String>().toList()
          : const <String>[];
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (context) => review_edit_screen.ReviewEditScreen(
            sessionId: sessionId,
            text: data['text']?.toString() ?? '',
            accessToken: token,
            ocrQuality: quality,
            ocrFields: fields,
          ),
        ),
      );
    } on PlatformException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.message ?? 'Không thể ghép ảnh để quét.')),
      );
    } on ApiException catch (e) {
      if (!mounted) {
        return;
      }

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.message)),
      );
    } catch (e) {
      if (!mounted) {
        return;
      }

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Không thể kết nối đến server: $e',
          ),
        ),
      );
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF7F5F0),
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(
            Icons.arrow_back_ios,
            color: Color(0xFF151E32),
          ),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text(
          'New scan',
          style: TextStyle(
            color: Color(0xFF151E32),
            fontWeight: FontWeight.bold,
          ),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24.0),
        child: Column(
          crossAxisAlignment:
              CrossAxisAlignment.start,
          children: [
            const Text(
              'Contract type',
              style: TextStyle(
                fontWeight: FontWeight.bold,
                color: Color(0xFF151E32),
              ),
            ),
            const SizedBox(height: 12),

            Container(
              padding: const EdgeInsets.all(4),
              decoration: BoxDecoration(
                color: const Color(0xFFEFECE6),
                borderRadius:
                    BorderRadius.circular(30),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: GestureDetector(
                      onTap: () {
                        setState(() {
                          _contractType = 'labor';
                        });
                      },
                      child: Container(
                        padding:
                            const EdgeInsets.symmetric(
                          vertical: 12,
                        ),
                        decoration: BoxDecoration(
                          color:
                              _contractType == 'labor'
                                  ? Colors.white
                                  : Colors.transparent,
                          borderRadius:
                              BorderRadius.circular(24),
                          boxShadow:
                              _contractType == 'labor'
                                  ? [
                                      BoxShadow(
                                        color: Colors
                                            .black
                                            .withValues(
                                          alpha: 0.05,
                                        ),
                                        blurRadius: 4,
                                      ),
                                    ]
                                  : [],
                        ),
                        alignment: Alignment.center,
                        child: Text(
                          'Labor contract',
                          style: TextStyle(
                            fontWeight:
                                FontWeight.bold,
                            color:
                                _contractType ==
                                        'labor'
                                    ? const Color(
                                        0xFF151E32,
                                      )
                                    : Colors.grey,
                          ),
                        ),
                      ),
                    ),
                  ),
                  Expanded(
                    child: GestureDetector(
                      onTap: () {
                        setState(() {
                          _contractType = 'lease';
                        });
                      },
                      child: Container(
                        padding:
                            const EdgeInsets.symmetric(
                          vertical: 12,
                        ),
                        decoration: BoxDecoration(
                          color:
                              _contractType == 'lease'
                                  ? Colors.white
                                  : Colors.transparent,
                          borderRadius:
                              BorderRadius.circular(24),
                          boxShadow:
                              _contractType == 'lease'
                                  ? [
                                      BoxShadow(
                                        color: Colors
                                            .black
                                            .withValues(
                                          alpha: 0.05,
                                        ),
                                        blurRadius: 4,
                                      ),
                                    ]
                                  : [],
                        ),
                        alignment: Alignment.center,
                        child: Text(
                          'House lease',
                          style: TextStyle(
                            fontWeight:
                                FontWeight.bold,
                            color:
                                _contractType ==
                                        'lease'
                                    ? const Color(
                                        0xFF151E32,
                                      )
                                    : Colors.grey,
                          ),
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 24),

            const Text(
              'Add your contract',
              style: TextStyle(
                fontWeight: FontWeight.bold,
                color: Color(0xFF151E32),
              ),
            ),

            const SizedBox(height: 12),

            Row(
              children: [
                Expanded(
                  child: GestureDetector(
                    onTap: _takePhoto,
                    child: Container(
                      padding:
                          const EdgeInsets.symmetric(
                        vertical: 24,
                      ),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius:
                            BorderRadius.circular(16),
                        border: Border.all(
                          color: Colors.grey.shade200,
                        ),
                      ),
                      child: const Column(
                        children: [
                          Icon(
                            Icons.camera_alt_outlined,
                            size: 32,
                            color: Color(0xFFD4A373),
                          ),
                          SizedBox(height: 8),
                          Text(
                            'Take photo',
                            style: TextStyle(
                              fontWeight:
                                  FontWeight.bold,
                              color:
                                  Color(0xFF151E32),
                            ),
                          ),
                          Text(
                            'Use camera',
                            style: TextStyle(
                              fontSize: 11,
                              color: Colors.grey,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),

                const SizedBox(width: 16),

                Expanded(
                  child: GestureDetector(
                    onTap: _chooseFile,
                    child: Container(
                      padding:
                          const EdgeInsets.symmetric(
                        vertical: 24,
                      ),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius:
                            BorderRadius.circular(16),
                        border: Border.all(
                          color: Colors.grey.shade200,
                        ),
                      ),
                      child: const Column(
                        children: [
                          Icon(
                            Icons.folder_open_outlined,
                            size: 32,
                            color: Color(0xFFD4A373),
                          ),
                          SizedBox(height: 8),
                          Text(
                            'Choose file',
                            style: TextStyle(
                              fontWeight:
                                  FontWeight.bold,
                              color:
                                  Color(0xFF151E32),
                            ),
                          ),
                          Text(
                            'PDF, DOCX or image',
                            style: TextStyle(
                              fontSize: 11,
                              color: Colors.grey,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ],
            ),

            const SizedBox(height: 24),

            if (_selectedItems.isNotEmpty) ...[
              const Text(
                'Selected file',
                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF151E32),
                ),
              ),

              const SizedBox(height: 12),

              GridView.builder(
                shrinkWrap: true,
                physics:
                    const NeverScrollableScrollPhysics(),
                gridDelegate:
                    const SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: 3,
                  crossAxisSpacing: 10,
                  mainAxisSpacing: 10,
                  childAspectRatio: 0.75,
                ),
                itemCount: _selectedItems.length,
                itemBuilder: (context, index) {
                  final item =
                      _selectedItems[index];

                  return Stack(
                    children: [
                      Container(
                        padding:
                            const EdgeInsets.all(8),
                        decoration: BoxDecoration(
                          color: Colors.white,
                          borderRadius:
                              BorderRadius.circular(16),
                          border: Border.all(
                            color: index ==
                                    _selectedItems
                                            .length -
                                        1
                                ? const Color(
                                    0xFFD4A373,
                                  )
                                : Colors.grey.shade300,
                            width: index ==
                                    _selectedItems
                                            .length -
                                        1
                                ? 1.5
                                : 1,
                          ),
                        ),
                        child: Column(
                          mainAxisAlignment:
                              MainAxisAlignment.center,
                          children: [
                            Expanded(
                              child: item.isImage
                                  ? ClipRRect(
                                      borderRadius:
                                          BorderRadius
                                              .circular(8),
                                      child: Image.memory(
                                        item.bytes,
                                        fit: BoxFit.cover,
                                        width: double.infinity,
                                        errorBuilder: (_, error, stackTrace) =>
                                            const Center(child: Icon(Icons.image_outlined)),
                                      ),
                                    )
                                  : Container(
                                      decoration:
                                          BoxDecoration(
                                        color:
                                            const Color(
                                          0xFFF7F5F0,
                                        ),
                                        borderRadius:
                                            BorderRadius
                                                .circular(
                                          8,
                                        ),
                                      ),
                                      child:
                                          const Center(
                                        child: Icon(
                                          Icons
                                              .description_outlined,
                                          color: Color(
                                            0xFF151E32,
                                          ),
                                          size: 32,
                                        ),
                                      ),
                                    ),
                            ),

                            const SizedBox(height: 8),

                            Text(
                              item.name,
                              maxLines: 1,
                              overflow:
                                  TextOverflow.ellipsis,
                              style: const TextStyle(
                                fontWeight:
                                    FontWeight.bold,
                                fontSize: 11,
                                color:
                                    Color(0xFF151E32),
                              ),
                              textAlign:
                                  TextAlign.center,
                            ),
                          ],
                        ),
                      ),

                      Positioned(
                        top: 2,
                        right: 2,
                        child: GestureDetector(
                          onTap: () {
                            setState(() {
                              _selectedItems
                                  .removeAt(index);
                            });
                          },
                          child: Container(
                            padding:
                                const EdgeInsets.all(2),
                            decoration:
                                const BoxDecoration(
                              color: Colors.black54,
                              shape: BoxShape.circle,
                            ),
                            child: const Icon(
                              Icons.close,
                              size: 14,
                              color: Colors.white,
                            ),
                          ),
                        ),
                      ),
                    ],
                  );
                },
              ),
            ],

            const SizedBox(height: 32),

            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xFFFDF8F3),
                borderRadius:
                    BorderRadius.circular(8),
                border: const Border(
                  left: BorderSide(
                    color: Color(0xFFD4A373),
                    width: 4,
                  ),
                ),
              ),
              child: const Text(
                'Choose file: up to 10 MB per file. Camera: up to 12 photos. '
                'Supported: '
                'PDF, DOCX, JPG, PNG, HEIC, HEIF, DNG.',
                style: TextStyle(
                  fontSize: 12,
                  color: Color(0xFF8A7968),
                ),
              ),
            ),

            const SizedBox(height: 24),

            SizedBox(
              width: double.infinity,
              height: 52,
              child: ElevatedButton(
                style: ElevatedButton.styleFrom(
                  backgroundColor:
                      const Color(0xFF151E32),
                  shape: RoundedRectangleBorder(
                    borderRadius:
                        BorderRadius.circular(16),
                  ),
                  elevation: 0,
                ),
                onPressed:
                    (_selectedItems.isNotEmpty &&
                            !_isLoading)
                        ? _uploadAndContinue
                        : null,
                child: _isLoading
                    ? const CircularProgressIndicator(
                        color: Colors.white,
                      )
                    : const Text(
                        'Upload & continue',
                        style: TextStyle(
                          fontSize: 15,
                          fontWeight:
                              FontWeight.bold,
                          color: Colors.white,
                        ),
                      ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
