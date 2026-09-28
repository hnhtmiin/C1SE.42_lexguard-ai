import 'package:flutter/material.dart';
import 'analyzing_screen.dart';
class ReviewEditScreen extends StatefulWidget {
  const ReviewEditScreen({Key? key}) : super(key: key);

  @override
  State<ReviewEditScreen> createState() => _ReviewEditScreenState();
}

class _ReviewEditScreenState extends State<ReviewEditScreen> {
  final TextEditingController _titleController = TextEditingController(text: 'HỢP ĐỒNG LAO ĐỘNG');
  final TextEditingController _clause1TitleController = TextEditingController(text: 'Điều 1. Công việc và địa điểm làm việc');
  final TextEditingController _clause1ContentController = TextEditingController(text: 'Bên B đảm nhận vị trí Nhân viên kinh doanh, làm việc tại văn phòng Bên A.');

  final TextEditingController _clause2TitleController = TextEditingController(text: 'Điều 3. Thời gian thử việc');
  final TextEditingController _clause2ContentController = TextEditingController(text: 'Thời gian thử việc của Bên B là 90 ngày kể từ ngày ký hợp đồng.');

  final TextEditingController _clause3TitleController = TextEditingController(text: 'Điều 9. Chấm dứt hợp đồng');
  final TextEditingController _clause3ContentController = TextEditingController(text: 'Bên A có quyền đơn phương chấm dứt hợp đồng với thông báo trước 3 ngày.');

  @override
  void dispose() {
    _titleController.dispose();
    _clause1TitleController.dispose();
    _clause1ContentController.dispose();
    _clause2TitleController.dispose();
    _clause2ContentController.dispose();
    _clause3TitleController.dispose();
    _clause3ContentController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF7F5F0),
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios, color: Color(0xFF151E32)),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text(
          'Review & edit',
          style: TextStyle(color: Color(0xFF151E32), fontWeight: FontWeight.bold),
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 20.0),
            child: Row(
              children: [
                _buildStepDot(false),
                _buildStepLine(),
                _buildStepDot(true),
                _buildStepLine(),
                _buildStepDot(false),
                _buildStepLine(),
                _buildStepDot(false),
              ],
            ),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                  decoration: BoxDecoration(
                    color: const Color(0xFFE5E2DC),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Text(
                    'EXTRACTED VIA OCR',
                    style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Color(0xFF555047)),
                  ),
                ),
                const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                  decoration: BoxDecoration(
                    color: const Color(0xFFEFE8DA),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Text(
                    'CONFIDENCE 91%',
                    style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: Color(0xFFC2915F)),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: const Color(0xFFEFECE5),
                borderRadius: BorderRadius.circular(12),
                border: const Border(
                  left: BorderSide(color: Color(0xFFD4A373), width: 3.5),
                ),
              ),
              child: const Text(
                'We used OCR to read this scanned image. Please check for mistakes before continuing.',
                style: TextStyle(fontSize: 12, color: Color(0xFF5B5448), height: 1.4),
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'Tap the text below to edit it directly',
              style: TextStyle(fontSize: 11, color: Colors.grey),
            ),
            const SizedBox(height: 16),
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: const Color(0xFFE5E0D5)),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withOpacity(0.02),
                    blurRadius: 8,
                    offset: const Offset(0, 2),
                  ),
                ],
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _buildEditableField(_titleController, 15, FontWeight.bold, const Color(0xFF151E32)),
                  const SizedBox(height: 16),
                  _buildEditableField(_clause1TitleController, 13, FontWeight.bold, const Color(0xFF151E32)),
                  const SizedBox(height: 4),
                  _buildEditableField(_clause1ContentController, 13, FontWeight.normal, Colors.black87),
                  const SizedBox(height: 16),
                  _buildEditableField(_clause2TitleController, 13, FontWeight.bold, const Color(0xFF151E32)),
                  const SizedBox(height: 4),
                  _buildEditableField(_clause2ContentController, 13, FontWeight.normal, Colors.black87),
                  const SizedBox(height: 16),
                  _buildEditableField(_clause3TitleController, 13, FontWeight.bold, const Color(0xFF151E32)),
                  const SizedBox(height: 4),
                  _buildEditableField(_clause3ContentController, 13, FontWeight.normal, Colors.black87),
                ],
              ),
            ),
            const SizedBox(height: 12),
            const Center(
              child: Text(
                '3 clauses will be detected automatically',
                style: TextStyle(fontSize: 12, color: Colors.grey),
              ),
            ),
            const SizedBox(height: 24),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    style: OutlinedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      side: const BorderSide(color: Color(0xFFD4A373)),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                    ),
                    onPressed: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (context) => const AnalyzingScreen(contractTitle: 'Labor contract, ABC Co.'),
                        ),
                      );
                    },
                    child: const Text(
                      'Export draft',
                      style: TextStyle(color: Color(0xFF151E32), fontWeight: FontWeight.bold),
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: ElevatedButton(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF151E32),
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                      elevation: 0,
                    ),
                    onPressed: () {
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('Đang tiến hành kiểm tra rủi ro...')),
                      );
                    },
                    child: const Text(
                      'Check for risks',
                      style: TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            const Center(
              child: Text(
                'Export gives you the text as-is — Check for risks runs full analysis',
                style: TextStyle(fontSize: 10, color: Colors.grey),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildEditableField(TextEditingController controller, double fontSize, FontWeight fontWeight, Color textColor) {
    return TextField(
      controller: controller,
      maxLines: null,
      style: TextStyle(
        fontSize: fontSize,
        fontWeight: fontWeight,
        color: textColor,
      ),
      decoration: const InputDecoration(
        isDense: true,
        contentPadding: EdgeInsets.zero,
        border: InputBorder.none,
      ),
    );
  }

  Widget _buildStepDot(bool isActive) {
    return Container(
      width: isActive ? 10 : 6,
      height: isActive ? 10 : 6,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: isActive ? const Color(0xFF151E32) : Colors.grey.shade400,
        border: isActive ? Border.all(color: const Color(0xFF151E32), width: 2) : null,
      ),
    );
  }

  Widget _buildStepLine() {
    return Container(
      width: 12,
      height: 1,
      color: Colors.grey.shade400,
    );
  }
}