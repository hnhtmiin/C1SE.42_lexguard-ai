import 'dart:io';

import 'package:flutter/material.dart';
import 'package:open_filex/open_filex.dart';
import 'package:path_provider/path_provider.dart';

import '../services/analysis_service.dart';
import '../services/api_client.dart';

class ExportPdfButton extends StatefulWidget {
  const ExportPdfButton({
    super.key,
    required this.accessToken,
    required this.sessionId,
  });

  final String accessToken;
  final String sessionId;

  @override
  State<ExportPdfButton> createState() => _ExportPdfButtonState();
}

class _ExportPdfButtonState extends State<ExportPdfButton> {
  bool _isLoading = false;

  Future<void> _exportPdf() async {
    if (_isLoading) return;

    setState(() {
      _isLoading = true;
    });

    try {
      // 1. Tải PDF từ Backend.
      final bytes = await const AnalysisService().getAnalysisReportPdf(
        accessToken: widget.accessToken,
        sessionId: widget.sessionId,
      );

      // 2. Kiểm tra chữ ký file PDF.
      if (bytes.length < 5 || String.fromCharCodes(bytes.take(5)) != '%PDF-') {
        throw const ApiException(
          statusCode: 502,
          code: 'INVALID_PDF',
          message: 'File nhận được không phải PDF hợp lệ.',
        );
      }

      // 3. Lưu file vào thư mục riêng của ứng dụng.
      final directory = await getApplicationDocumentsDirectory();

      final file = File(
        '${directory.path}${Platform.pathSeparator}'
        'lexguard-analysis-${widget.sessionId}.pdf',
      );

      await file.writeAsBytes(bytes, flush: true);

      if (!mounted) return;

      // 4. Mở PDF bằng ứng dụng đọc PDF trên thiết bị.
      final result = await OpenFilex.open(file.path);

      if (!mounted) return;

      if (result.type == ResultType.done) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('PDF đã được tải và mở thành công.'),
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              'Đã lưu PDF tại: ${file.path}\n'
              'Không thể mở file: ${result.message}',
            ),
            duration: const Duration(seconds: 5),
          ),
        );
      }
    } on ApiException catch (error) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(error.message)),
      );
    } catch (error) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Không thể xuất PDF. Vui lòng thử lại.',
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
    return SizedBox(
      width: double.infinity,
      child: OutlinedButton.icon(
        onPressed: _isLoading ? null : _exportPdf,
        icon: _isLoading
            ? const SizedBox(
                width: 18,
                height: 18,
                child: CircularProgressIndicator(
                  strokeWidth: 2,
                ),
              )
            : const Icon(Icons.picture_as_pdf_outlined),
        label: Text(
          _isLoading ? 'Exporting PDF...' : 'Export PDF',
        ),
        style: OutlinedButton.styleFrom(
          foregroundColor: const Color(0xFF1B2D4E),
          side: const BorderSide(
            color: Color(0xFFCFD3DE),
          ),
          padding: const EdgeInsets.symmetric(vertical: 14),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
        ),
      ),
    );
  }
}
