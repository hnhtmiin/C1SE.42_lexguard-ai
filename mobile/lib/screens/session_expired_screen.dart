import 'package:flutter/material.dart';

class SessionExpiredScreen extends StatelessWidget {
  const SessionExpiredScreen({
    super.key,
    this.onNewAnalysis,
  });

  final VoidCallback? onNewAnalysis;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF4F2EE),
      appBar: AppBar(
        backgroundColor: const Color(0xFFF4F2EE),
        foregroundColor: const Color(0xFF1B2D4E),
        elevation: 0,
        title: const Text('Session expired'),
      ),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Container(
            padding: const EdgeInsets.all(24),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(18),
              border: Border.all(color: const Color(0xFFE4DECF)),
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(
                  Icons.access_time_rounded,
                  size: 42,
                  color: Color(0xFF7A6B46),
                ),
                const SizedBox(height: 14),
                const Text(
                  'Phiên phân tích đã hết hạn',
                  style: TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.w700,
                    color: Color(0xFF1B2D4E),
                  ),
                ),
                const SizedBox(height: 10),
                const Text(
                  'Dữ liệu tạm thời đã được xoá theo chính sách bảo mật. Hãy bắt đầu phiên mới để tiếp tục.',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: Color(0xFF5B5B5B), height: 1.4),
                ),
                const SizedBox(height: 20),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed:
                        onNewAnalysis ?? () => Navigator.of(context).pop(),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF1B2D4E),
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12)),
                    ),
                    child: const Text('New analysis'),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
