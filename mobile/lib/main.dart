// Điểm khởi động ứng dụng Flutter: khai báo route và theme.
//
// Hiện tại:
// - LoginScreen là screen hoàn chỉnh.
// - RegisterScreen đã được triển khai.
// - Các screen khác vẫn dùng màn hình tạm thời.
import 'screens/forgot_password_screen.dart';
import 'package:flutter/material.dart';

import 'screens/login_screen.dart';
import 'screens/register_screen.dart';
import 'theme/app_theme.dart';

void main() {
  runApp(const LexGuardApp());
}

class LexGuardApp extends StatelessWidget {
  const LexGuardApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'LexGuard AI',
      debugShowCheckedModeBanner: false,

      // Dùng theme chung của LexGuard AI.
      theme: AppTheme.light(),

      // Màn hình đầu tiên khi mở app.
      home: const LoginScreen(),

      // Các route của ứng dụng.
      routes: {
        // Register screen đã được triển khai.
        '/register': (context) => const RegisterScreen(),

        // Các screen này vẫn đang chờ teammate triển khai.
        '/forgot-password': (context) => const _ComingSoonScreen(
              title: 'Forgot Password',
            ),
        '/home': (context) => const _ComingSoonScreen(
              title: 'Home',
            ),
      },
    );
  }
}

/// Screen tạm thời.
///
/// Dùng trong thời gian các teammate chưa hoàn thành
/// các màn hình tương ứng.
class _ComingSoonScreen extends StatelessWidget {
  final String title;

  const _ComingSoonScreen({
    required this.title,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(title),
      ),
      body: Center(
        child: Text(
          '$title screen đang được phát triển.',
          textAlign: TextAlign.center,
        ),
      ),
    );
  }
}