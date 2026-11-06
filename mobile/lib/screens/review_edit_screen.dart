// Xem lại và sửa văn bản OCR trước khi phân tích.
import 'package:flutter/material.dart';

import '../services/analysis_service.dart';
import '../services/api_client.dart';
import 'analyzing_screen.dart';

class ReviewEditScreen extends StatefulWidget {
  /// Phiên phân tích thật do màn Upload trả về (backend đã trích xuất xong văn bản).
  final String sessionId;
  final String text;
  final String accessToken;

  const ReviewEditScreen({
    Key? key,
    required this.sessionId,
    required this.text,
    required this.accessToken,
  }) : super(key: key);

  @override
  State<ReviewEditScreen> createState() => _ReviewEditScreenState();
}

class _ReviewEditScreenState extends State<ReviewEditScreen> {
  bool _isSubmitting = false;

  final AnalysisService _analysisService = const AnalysisService();

  late final TextEditingController _contentController =
      TextEditingController(text: widget.text);

  @override
  void dispose() {
    _contentController.dispose();
    super.dispose();
  }

  // Khi ấn "Check for risks": sửa văn bản (nếu người dùng đã sửa) -> khởi động
  // phân tích -> màn Analyzing poll kết quả.
  Future<void> _handleCheckForRisks() async {
    final sessionId = widget.sessionId;
    final accessToken = widget.accessToken;

    setState(() {
      _isSubmitting = true;
    });

    try {
      final text = _contentController.text;

      if (text != widget.text) {
        await _analysisService.updateText(
          accessToken: accessToken,
          sessionId: sessionId,
          text: text,
        );
      }

      await _analysisService.startAnalysis(
        accessToken: accessToken,
        sessionId: sessionId,
      );

      if (!mounted) {
        return;
      }

      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (context) => AnalyzingScreen(
            sessionId: sessionId,
            accessToken: accessToken,
          ),
        ),
      );
    } on ApiException catch (e) {
      if (!mounted) {
        return;
      }

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.message)),
      );
    } finally {
      if (mounted) {
        setState(() {
          _isSubmitting = false;
        });
      }
    }
  }

  void _handleExportDraft() {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Đã xuất bản thảo thành công!'),
        backgroundColor: Colors.green,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF8F6F0),
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios, color: Colors.black, size: 20),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text(
          'Review & edit',
          style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold, fontSize: 18),
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 16.0),
            child: Row(
              children: [
                Container(width: 8, height: 8, decoration: const BoxDecoration(color: Color(0xFF1B2A4A), shape: BoxShape.circle)),
                Container(width: 16, height: 2, color: const Color(0xFF1B2A4A)),
                Container(width: 8, height: 8, decoration: const BoxDecoration(color: Color(0xFF1B2A4A), shape: BoxShape.circle)),
                const SizedBox(width: 4),
                Container(width: 8, height: 8, decoration: BoxDecoration(color: Colors.grey.shade400, shape: BoxShape.circle)),
                const SizedBox(width: 4),
                Container(width: 8, height: 8, decoration: BoxDecoration(color: Colors.grey.shade400, shape: BoxShape.circle)),
              ],
            ),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xFFEFECE6),
                border: Border(left: BorderSide(color: const Color(0xFFC5B358), width: 4)),
                borderRadius: BorderRadius.circular(4),
              ),
              child: Text(
                'Văn bản dưới đây được trích xuất từ tệp bạn vừa tải lên.\n'
                'Hãy kiểm tra và sửa lỗi trước khi phân tích.',
                style: TextStyle(fontSize: 12.5, color: Colors.grey.shade800, height: 1.4),
              ),
            ),
            const SizedBox(height: 16),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
                boxShadow: [BoxShadow(color: Colors.grey.shade200, blurRadius: 8, offset: const Offset(0, 4))],
              ),
              child: TextField(
                controller: _contentController,
                maxLines: null,
                style: const TextStyle(fontSize: 14, color: Colors.black87, height: 1.5),
                decoration: const InputDecoration(border: InputBorder.none),
              ),
            ),
            const SizedBox(height: 32),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    style: OutlinedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      side: BorderSide(color: Colors.grey.shade400),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                    onPressed: _handleExportDraft,
                    child: const Text('Export draft', style: TextStyle(color: Colors.black87, fontWeight: FontWeight.bold, fontSize: 14)),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: ElevatedButton(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF1B2A4A),
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      elevation: 0,
                    ),
                    onPressed: _isSubmitting ? null : _handleCheckForRisks,
                    child: const Text('Check for risks', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold, fontSize: 14)),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
