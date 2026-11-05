// Điểm khởi động ứng dụng Flutter: khai báo route và theme.
//
// Các màn hình chính:
// - LoginScreen
// - RegisterScreen
// - ForgotPasswordScreen
// - HomeScreen
// - CreateContractScreen

import 'package:flutter/material.dart';

import 'screens/create_contract_screen.dart';
import 'screens/home_screen.dart';
import 'screens/login_screen.dart';
import 'screens/register_screen.dart';
import 'screens/forgot_password_screen.dart';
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
      theme: AppTheme.light(),
      home: const LoginScreen(),
      routes: {
        '/register': (context) => const RegisterScreen(),
        '/forgot-password': (context) => const ForgotPasswordScreen(),

        // Dùng HomeScreen thật trong screens/home_screen.dart.
        '/home': (context) => const HomeScreen(),

        '/create-contract': (context) => const CreateContractScreen(),
      },
    );
  }
}