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
      home: const SetupCheckScreen(),
    );
  }
}

/// Màn hình tạm — chỉ để xác nhận môi trường đã cài đúng.
/// Xoá màn hình này khi bắt đầu Sprint 1.
class SetupCheckScreen extends StatelessWidget {
  const SetupCheckScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('LexGuard AI')),
      body: const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(Icons.check_circle_outline, size: 72),
              SizedBox(height: 16),
              Text(
                'Cài đặt thành công',
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
              ),
              SizedBox(height: 8),
              Text(
                'Môi trường Flutter đã chạy được.\n'
                'Sprint 1: bắt đầu viết màn hình thật trong lib/screens/',
                textAlign: TextAlign.center,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
