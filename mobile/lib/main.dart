// Điểm khởi động ứng dụng Flutter: khai báo route và theme.
//
// Các màn hình chính:
// - LoginScreen
// - RegisterScreen
// - ForgotPasswordScreen
// - HomeScreen
// - CreateContractScreen

import 'package:flutter/material.dart';
import 'package:flutter_dotenv/flutter_dotenv.dart';

import 'screens/create_contract_screen.dart';
import 'screens/forgot_password_screen.dart';
import 'screens/home_screen.dart';
import 'screens/login_screen.dart';
import 'screens/register_screen.dart';
import 'theme/app_theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // Nap mobile/.env (asset, khai bao trong pubspec.yaml) de ApiConfig tu dong
  // biet URL backend. Chua co .env thi loi o day -> ApiConfig fallback.
  try {
    await dotenv.load(fileName: '.env');
  } catch (_) {
    // Chua cp .env.example -> .env: dung --dart-define hoac mac dinh emulator.
  }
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
        '/home': (context) => const HomeScreen(),
        '/create-contract': (context) => const CreateContractScreen(),
      },
    );
  }
}