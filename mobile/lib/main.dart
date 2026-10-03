// Điểm khởi động ứng dụng Flutter: khai báo route và theme.
//
// Hiện tại:
// - LoginScreen là screen hoàn chỉnh.
// - RegisterScreen đã được triển khai.
// - CreateContractScreen đang được triển khai.
// - CreateContractResultScreen hiển thị hợp đồng sau khi generate.

import 'package:flutter/material.dart';

import 'screens/create_contract_screen.dart';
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
      theme: AppTheme.light(),
      home: const LoginScreen(),
      routes: {
        '/register': (context) => const RegisterScreen(),

        '/forgot-password': (context) =>
            const _ComingSoonScreen(
              title: 'Forgot Password',
            ),

        '/home': (context) => const HomeScreen(),

        '/create-contract': (context) =>
            const CreateContractScreen(),
      },
    );
  }
}

class HomeScreen extends StatelessWidget {
  const HomeScreen({
    super.key,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('LexGuard AI'),
        backgroundColor: AppColors.cream,
        foregroundColor: AppColors.ink,
        elevation: 0,
      ),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment:
                CrossAxisAlignment.stretch,
            children: [
              const SizedBox(height: 24),

              const Text(
                'Welcome to LexGuard AI',
                style: TextStyle(
                  fontSize: 24,
                  fontWeight: FontWeight.w700,
                  color: AppColors.ink,
                ),
              ),

              const SizedBox(height: 8),

              const Text(
                'Review your contract before you sign.',
                style: TextStyle(
                  fontSize: 14,
                  color: AppColors.inkMuted,
                ),
              ),

              const SizedBox(height: 32),

              ElevatedButton.icon(
                onPressed: () {
                  Navigator.of(context).pushNamed(
                    '/create-contract',
                  );
                },
                icon: const Icon(
                  Icons.description_outlined,
                ),
                label: const Text(
                  'Create Contract',
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Screen tạm thời cho các chức năng chưa triển khai.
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