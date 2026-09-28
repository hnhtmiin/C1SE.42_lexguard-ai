import 'package:flutter/material.dart';

class AnalyzingScreen extends StatefulWidget {
  final String contractTitle;

  const AnalyzingScreen({Key? key, this.contractTitle = 'Labor contract, ABC Co.'}) : super(key: key);

  @override
  State<AnalyzingScreen> createState() => _AnalyzingScreenState();
}

class _AnalyzingScreenState extends State<AnalyzingScreen> with SingleTickerProviderStateMixin {
  late AnimationController _controller;

  @override
  void initState() {
    super.initState();
    // Hiệu ứng xoay vòng tròn trạng thái loading
    _controller = AnimationController(
      duration: const Duration(seconds: 3),
      vsync: this,
    )..repeat();

    // Giả lập sau 5 giây tự động chuyển sang màn hình tiếp theo (hoặc kết quả phân tích)
    Future.delayed(const Duration(seconds: 5), () {
      if (mounted) {
        // Navigator.pushNamed(context, '/result'); // Thay bằng màn hình kết quả của bạn
      }
    });
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF7F5F0), // Tông màu kem chủ đạo
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios, color: Color(0xFF151E32)),
          onPressed: () => Navigator.pop(context),
        ),
        title: Text(
          widget.contractTitle,
          style: const TextStyle(
            color: Color(0xFF151E32),
            fontSize: 16,
            fontWeight: FontWeight.bold,
          ),
        ),
      ),
      body: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 24.0),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // Vòng tròn tiến trình với biểu tượng chiếc cân ở giữa
            Stack(
              alignment: Alignment.center,
              children: [
                SizedBox(
                  width: 110,
                  height: 110,
                  child: CircularProgressIndicator(
                    valueColor: const AlwaysStoppedAnimation<Color>(Color(0xFFD4A373)),
                    backgroundColor: const Color(0xFFEAE5DC),
                    strokeWidth: 3.5,
                  ),
                ),
                Container(
                  width: 80,
                  height: 80,
                  decoration: const BoxDecoration(
                    color: Color(0xFFEFECE5),
                    shape: BoxShape.circle,
                  ),
                  child: const Center(
                    child: Icon(
                      Icons.balance, // Biểu tượng chiếc cân pháp lý
                      color: Color(0xFFD4A373),
                      size: 32,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 32),

            // Tiêu đề trạng thái phân tích
            const Text(
              'Analyzing your contract...',
              style: TextStyle(
                color: Color(0xFF151E32),
                fontSize: 20,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 12),

            // Mô tả chi tiết tiến trình
            const Text(
              'Splitting into clauses, retrieving the relevant law, and checking each one for risk. This usually takes under a minute.',
              textAlign: TextAlign.center,
              style: TextStyle(
                color: Color(0xFF7A7062),
                fontSize: 13,
                height: 1.4,
              ),
            ),
            const SizedBox(height: 40),

            // Danh sách các bước kiểm tra
            _buildStepItem(
              title: 'Text extracted',
              isCompleted: true,
              isInProgress: false,
            ),
            const SizedBox(height: 16),
            _buildStepItem(
              title: 'Splitting into clauses',
              isCompleted: true,
              isInProgress: false,
            ),
            const SizedBox(height: 16),
            _buildStepItem(
              title: 'Retrieving relevant law (RAG)',
              isCompleted: false,
              isInProgress: true,
            ),
            const SizedBox(height: 16),
            _buildStepItem(
              title: 'Classifying risk per clause',
              isCompleted: false,
              isInProgress: false,
            ),
            const SizedBox(height: 48),

            // Ghi chú phía dưới
            const Text(
              "You can leave this screen — we'll notify you when it's done",
              style: TextStyle(
                color: Color(0xFF9E9484),
                fontSize: 12,
              ),
            ),
          ],
        ),
      ),
    );
  }

  // Widget hiển thị từng bước trong quá trình phân tích
  Widget _buildStepItem({
    required String title,
    required bool isCompleted,
    required bool isInProgress,
  }) {
    Color textColor = const Color(0xFF151E32);
    if (!isCompleted && !isInProgress) {
      textColor = const Color(0xFF9E9484); // Màu mờ cho các bước chưa chạy
    }

    return Row(
      children: [
        Container(
          width: 24,
          height: 24,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            border: Border.all(
              color: isCompleted
                  ? const Color(0xFF4CAF50)
                  : isInProgress
                  ? const Color(0xFFD4A373)
                  : const Color(0xFFD3CFC9),
              width: 1.5,
            ),
            color: isCompleted ? const Color(0xFF4CAF50).withOpacity(0.1) : Colors.transparent,
          ),
          child: Center(
            child: isCompleted
                ? const Icon(Icons.check, size: 14, color: Color(0xFF4CAF50))
                : isInProgress
                ? Container(
              width: 8,
              height: 8,
              decoration: const BoxDecoration(
                shape: BoxShape.circle,
                color: Color(0xFFD4A373),
              ),
            )
                : null,
          ),
        ),
        const SizedBox(width: 12),
        Text(
          title,
          style: TextStyle(
            color: textColor,
            fontSize: 14,
            fontWeight: isCompleted || isInProgress ? FontWeight.bold : FontWeight.normal,
          ),
        ),
      ],
    );
  }
}