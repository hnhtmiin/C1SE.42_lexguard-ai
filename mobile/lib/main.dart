// Điểm khởi động ứng dụng Flutter: khai báo route và theme.
//
// SPRINT 0 — Đây mới là KHUNG TỐI THIỂU để `flutter run` chạy được.
// Màn hình dưới đây chỉ để xác nhận cài đặt thành công, sẽ bị thay thế ở Sprint 1.
//
// Nhiệm vụ Sprint 1 trở đi:
//   1. Viết code trong lib/screens/ (mỗi file một màn hình)
//   2. Thay `home:` bằng `routes:` trỏ tới các màn hình thật
//   3. Bọc app bằng MultiProvider (lib/providers/) để quản lý trạng thái
// Xem: docs/03-GIAI-THICH-TUNG-FILE.md
import 'screens/forgot_password_screen.dart';
import 'package:flutter/material.dart';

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
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF1E5EFF)),
        useMaterial3: true,
      ),
      // TODO (Sprint 1): thay bằng LoginScreen / HomeScreen thật
      home: const ForgotPasswordScreen(),
    );
  }
}


