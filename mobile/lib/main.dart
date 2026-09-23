import 'package:flutter/material.dart';
import 'screens/home_screen.dart'; // Đảm bảo đã import

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'LexGuard AI',
      home: const HomeScreen(), // Gọi giao diện bạn vừa code tại đây
      debugShowCheckedModeBanner: false,
    );
  }
}