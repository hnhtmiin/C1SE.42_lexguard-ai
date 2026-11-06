// Xem lại và sửa văn bản OCR trước khi phân tích.
import 'dart:io';
import 'package:flutter/material.dart';
import 'risk_analysis_screen.dart';
import 'analyzing_screen.dart'; // Thêm dòng này ở đầu file

class ReviewEditScreen extends StatefulWidget {
  final String imagePath;

  const ReviewEditScreen({Key? key, required this.imagePath}) : super(key: key);

  @override
  State<ReviewEditScreen> createState() => _ReviewEditScreenState();
}

class _ReviewEditScreenState extends State<ReviewEditScreen> {
  bool _isAnalyzing = true;

  final TextEditingController _contentController = TextEditingController(
    text: "HỢP ĐỒNG LAO ĐỘNG\n\n"
        "Điều 1. Công việc và địa điểm làm việc\n"
        "Bên B đảm nhận vị trí Nhân viên kinh doanh, làm việc tại văn phòng Bên A.\n\n"
        "Điều 3. Thời gian thử việc\n"
        "Thời gian thử việc của Bên B là 90 ngày kể từ ngày ký hợp đồng.\n\n"
        "Điều 9. Chấm dứt hợp đồng\n"
        "Bên A có quyền đơn phương chấm dứt hợp đồng với thông báo trước 3 ngày.",
  );

  @override
  void initState() {
    super.initState();
    _simulateAIExtraction();
  }

  Future<void> _simulateAIExtraction() async {
    await Future.delayed(const Duration(milliseconds: 1500));
    if (mounted) {
      setState(() {
        _isAnalyzing = false;
      });
    }
  }

  @override
  void dispose() {
    _contentController.dispose();
    super.dispose();
  }

  // Khi ấn "Check for risks" sẽ chuyển hướng sang màn hình phân tích rủi ro chuẩn thiết kế
  void _handleCheckForRisks() {
    Navigator.push(
      context,
      MaterialPageRoute(builder: (context) => const AnalyzingScreen()),
    );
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
      body: _isAnalyzing
          ? Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: const [
            CircularProgressIndicator(color: Color(0xFF1B2A4A)),
            SizedBox(height: 16),
            Text('AI đang quét văn bản từ ảnh (OCR)...', style: TextStyle(color: Colors.grey, fontSize: 14)),
          ],
        ),
      )
          : SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                  decoration: BoxDecoration(color: Colors.grey.shade300, borderRadius: BorderRadius.circular(12)),
                  child: const Text('EXTRACTED VIA OCR', style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Colors.black87)),
                ),
                const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                  decoration: BoxDecoration(color: const Color(0xFFF3EAC2), borderRadius: BorderRadius.circular(12)),
                  child: const Text('CONFIDENCE 91%', style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Color(0xFF8A6D0B))),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xFFEFECE6),
                border: Border(left: BorderSide(color: const Color(0xFFC5B358), width: 4)),
                borderRadius: BorderRadius.circular(4),
              ),
              child: Text(
                'We used OCR to read this scanned image. Please check for mistakes before continuing.\nTap the text below to edit it directly',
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
            const SizedBox(height: 8),
            Text('3 clauses will be detected automatically', style: TextStyle(fontSize: 12, color: Colors.grey.shade600)),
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
                    onPressed: _handleCheckForRisks,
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

// =====================================================================
// MÀN HÌNH ĐÍCH KHI BẤM "CHECK FOR RISKS" (Mô phỏng giao diện Figma)
// =====================================================================
class RiskAnalysisScreen extends StatelessWidget {
  final String contractName;
  const RiskAnalysisScreen({Key? key, required this.contractName}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF8F6F0),
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0.5,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios, color: Colors.black, size: 20),
          onPressed: () => Navigator.pop(context),
        ),
        title: Text(contractName, style: const TextStyle(color: Colors.black, fontWeight: FontWeight.bold, fontSize: 16)),
        actions: [
          Center(
            child: Padding(
              padding: const EdgeInsets.only(right: 16.0),
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(color: Colors.green.shade100, borderRadius: BorderRadius.circular(12)),
                child: const Text('ANALYZED', style: TextStyle(color: Colors.green, fontSize: 11, fontWeight: FontWeight.bold)),
              ),
            ),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Processed 01/10/2026', style: TextStyle(color: Colors.grey, fontSize: 12)),
            const SizedBox(height: 12),
            // Thẻ Source Metadata
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), boxShadow: [BoxShadow(color: Colors.grey.shade200, blurRadius: 6)]),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('SOURCE METADATA', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.grey)),
                  const SizedBox(height: 8),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      _buildMetaItem('OCR CONFIDENCE', '98.6%'),
                      _buildMetaItem('PAGE COUNT', '3 Pages'),
                      _buildMetaItem('FILE SIZE', '2.4 MB'),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            // Thẻ Detected Parameters
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), boxShadow: [BoxShadow(color: Colors.grey.shade200, blurRadius: 6)]),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('DETECTED PARAMETERS', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Colors.grey)),
                  const SizedBox(height: 8),
                  const Text('Type: Fixed-term Labor Contract', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w500)),
                  const SizedBox(height: 4),
                  const Text('Party A: ABC Trading Co., Ltd.', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w500)),
                  const SizedBox(height: 4),
                  const Text('Party B: Nguyen Van Minh', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w500)),
                ],
              ),
            ),
            const SizedBox(height: 24),
            // Nút xem chi tiết rủi ro hoặc báo cáo
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF1B2A4A),
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                ),
                onPressed: () {
                  ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Đang mở chi tiết phân tích rủi ro...')));
                },
                icon: const Icon(Icons.security_outlined, color: Colors.white),
                label: const Text('View Risk Analysis', style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildMetaItem(String label, String value) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: const TextStyle(fontSize: 10, color: Colors.grey)),
        const SizedBox(height: 2),
        Text(value, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: Color(0xFF1B2A4A))),
      ],
    );
  }
}