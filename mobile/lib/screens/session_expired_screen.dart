import 'package:flutter/material.dart';

/// Báo phiên phân tích đã hết hạn (TTL) và dữ liệu tạm đã bị xoá (NFR03).
///
/// Được điều hướng tới khi backend trả `410 SESSION_EXPIRED`, từ:
/// - chat_screen.dart
/// - legal_article_screen.dart
/// - analyzing_screen.dart
class SessionExpiredScreen extends StatelessWidget {
  const SessionExpiredScreen({
    super.key,
    this.onNewAnalysis,
  });

  /// Hành động khi bấm "Bắt đầu phiên mới".
  /// Mặc định: quay về trang chủ (route đầu tiên trên stack).
  final VoidCallback? onNewAnalysis;

  static const _bg = Color(0xFFF4F2EE);
  static const _ink = Color(0xFF1B2D4E);
  static const _accent = Color(0xFF7A6B46);
  static const _border = Color(0xFFE4DECF);

  void _startNewAnalysis(BuildContext context) {
    if (onNewAnalysis != null) {
      onNewAnalysis!();
      return;
    }

    final navigator = Navigator.of(context);

    if (navigator.canPop()) {
      // Quay về màn đầu tiên (trang chủ), bỏ qua các màn trung gian
      // có thể còn giữ dữ liệu của phiên đã hết hạn.
      navigator.popUntil((route) => route.isFirst);
    } else {
      navigator.pushNamedAndRemoveUntil('/home', (route) => false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: _bg,
      appBar: AppBar(
        backgroundColor: _bg,
        foregroundColor: _ink,
        elevation: 0,
        title: const Text('Phiên đã hết hạn'),
      ),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  width: 84,
                  height: 84,
                  decoration: BoxDecoration(
                    color: const Color(0xFFEEEAE2),
                    shape: BoxShape.circle,
                    border: Border.all(color: _border),
                  ),
                  child: const Icon(
                    Icons.lock_clock_outlined,
                    size: 40,
                    color: _accent,
                  ),
                ),
                const SizedBox(height: 20),
                const Text(
                  'Phiên phân tích đã hết hạn',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.w700,
                    color: _ink,
                  ),
                ),
                const SizedBox(height: 12),
                const Text(
                  'Vì lý do bảo mật, nội dung hợp đồng và trao đổi chỉ được lưu tạm trong phiên.',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    color: Color(0xFF5B5B5B),
                    height: 1.45,
                    fontSize: 14,
                  ),
                ),
                const SizedBox(height: 20),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: _border),
                  ),
                  child: const Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Icon(Icons.info_outline, size: 18, color: _accent),
                      SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          'Dữ liệu tạm thời đã được xoá theo chính sách lưu trữ (tối đa 24 giờ). '
                          'Phiên phân tích và hội thoại trước đó không còn truy cập được.',
                          style: TextStyle(
                            color: Color(0xFF6B6B6B),
                            fontSize: 13,
                            height: 1.45,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 24),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: () => _startNewAnalysis(context),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: _ink,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 15),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                      textStyle: const TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    child: const Text('Bắt đầu phiên mới'),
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