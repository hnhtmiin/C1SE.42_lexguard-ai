// Điểm khởi động ứng dụng Flutter: khai báo route và theme.
//
// Nhiệm vụ Sprint 1 trở đi:
//   1. Viết code trong lib/screens/ (mỗi file một màn hình)
//   2. Thay `home:` bằng `routes:` trỏ tới các màn hình thật
//   3. Bọc app bằng MultiProvider (lib/providers/) để quản lý trạng thái
// Xem: docs/03-GIAI-THICH-TUNG-FILE.md
import 'package:flutter/material.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';

import 'screens/forgot_password_screen.dart';
import 'screens/home_screen.dart';
import 'screens/login_screen.dart';
import 'screens/register_screen.dart';
import 'theme/app_theme.dart';

Future<void> main() async {
  // Load cấu hình (API_BASE_URL) trước khi dựng UI.
  await dotenv.load(fileName: '.env');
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

        // Quên mật khẩu (gửi OTP + đặt lại mật khẩu).
        '/forgot-password': (context) => const ForgotPasswordScreen(),

        // Trang chủ (tạm) — có nút mở màn Chat để kiểm thử luồng.
        '/home': (context) => const HomeScreen(),
      },
    );
  }
}