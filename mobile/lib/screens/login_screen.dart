// Đăng nhập (email/mật khẩu và Google).
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';


import 'login_screen.dart';

enum loginStep { email, otp, reset }

class loginScreen extends StatefulWidget {
  const loginScreen({super.key});
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF1F2227),
      body: Center(
        child: Container(
          width: 430,
          height: 760,
          color: const Color(0xFFF4F2EE)
        ),
      ),
    );
  }

  @override
  State<StatefulWidget> createState() {
    // TODO: implement createState
    throw UnimplementedError();
  }
}