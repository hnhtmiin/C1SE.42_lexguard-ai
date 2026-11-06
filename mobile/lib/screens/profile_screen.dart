import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../services/auth_service.dart';
import 'login_screen.dart';
import 'personal_info_screen.dart';
import 'terms_screen.dart';
import 'privacy_screen.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({Key? key}) : super(key: key);

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final AuthService _authService = AuthService();

  UserInfo? _user;

  @override
  void initState() {
    super.initState();
    _fetchUserProfile();
  }

  // Lấy đúng tài khoản đang dùng trong phiên này: GET /api/auth/me,
  // token đã được ApiClient giữ sẵn sau khi đăng nhập.
  Future<void> _fetchUserProfile() async {
    try {
      final user = await _authService.getCurrentUser();
      if (!mounted) {
        return;
      }
      setState(() => _user = user);
    } on ApiException catch (e) {
      if (!mounted) {
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Không lấy được thông tin tài khoản: ${e.message}'),
        ),
      );
    }
  }

  // Hàm hiển thị thông báo khi bấm vào các mục tương tác
  void _showActionDialog(String title, String message) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(title),
        content: Text(message),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Đóng'),
          ),
        ],
      ),
    );
  }

  // Đăng xuất thật: gọi backend rồi xoá token, cuối cùng quay về màn hình
  // đăng nhập và xoá hết các trang cũ khỏi stack (không còn quay lại Home được).
  Future<void> _handleLogout() async {
    try {
      await _authService.logout();
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Không đăng xuất được: ${e.message}')),
        );
      }
    }

    // AuthService.logout đã xoá token trong finally, kể cả khi backend lỗi,
    // nên bắt buộc phải về LoginScreen — ở lại Home chỉ còn gây lỗi 401.
    if (!mounted) {
      return;
    }

    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute(builder: (context) => const LoginScreen()),
      (route) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    final email = _user?.email ?? '';
    final initial = email.isNotEmpty ? email[0].toUpperCase() : '';

    return Scaffold(
      backgroundColor: const Color(0xFF151E32), // Nền xanh navy ở phần header
      body: SafeArea(
        child: Column(
          children: [
            // Phần Header chứa Avatar và Email
            Padding(
              padding: const EdgeInsets.all(20.0),
              child: Row(
                children: [
                  Container(
                    width: 60,
                    height: 60,
                    decoration: const BoxDecoration(
                      color: Color(0xFFD4A373),
                      shape: BoxShape.circle,
                    ),
                    child: Center(
                      child: Text(
                        initial,
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 24,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 16),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        email, // Email của tài khoản đang đăng nhập
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 4),
                      const Text(
                        'Thành viên từ Thế 2026',
                        style: TextStyle(
                          color: Colors.grey,
                          fontSize: 12,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            // Phần danh sách tính năng bên dưới với nền kem
            Expanded(
              child: Container(
                padding: const EdgeInsets.all(16.0),
                decoration: const BoxDecoration(
                  color: Color(0xFFF7F5F0),
                  borderRadius: BorderRadius.only(
                    topLeft: Radius.circular(30),
                    topRight: Radius.circular(30),
                  ),
                ),
                child: ListView(
                  children: [
                    const Text('THÔNG TIN CÁ NHÂN', style: TextStyle(color: Colors.grey, fontSize: 11, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 8),
                    _buildMenuCard(
                      icon: Icons.person_outline,
                      title: 'Thông tin cá nhân',
                      subtitle: 'Họ tên, ngày sinh',
                      onTap: () {
                        Navigator.push(
                          context,
                          MaterialPageRoute(
                            builder: (context) => PersonalInfoScreen(email: email),
                          ),
                        );
                      },
                    ),
                    const SizedBox(height: 16),
                    const Text('TÀI KHOẢN', style: TextStyle(color: Colors.grey, fontSize: 11, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 8),
                    _buildMenuCard(
                      icon: Icons.lock_outline,
                      title: 'Đổi mật khẩu',
                      onTap: () {
                        _showActionDialog('Đổi mật khẩu', 'Chức năng đổi mật khẩu đang được phát triển.');
                      },
                    ),
                    const SizedBox(height: 16),
                    const Text('PHÁP LÝ', style: TextStyle(color: Colors.grey, fontSize: 11, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 8),
                    _buildMenuCard(
                      icon: Icons.description_outlined,
                      title: 'Điều khoản dịch vụ',
                      onTap: () {
                        Navigator.push(
                          context,
                          MaterialPageRoute(
                            builder: (context) => const TermsScreen(),
                          ),
                        );
                      },
                    ),
                    const SizedBox(height: 8),

                    _buildMenuCard(
                      icon: Icons.security_outlined,
                      title: 'Chính sách bảo mật',
                      onTap: () {
                        Navigator.push(
                          context,
                          MaterialPageRoute(
                            builder: (context) => const PrivacyScreen(),
                          ),
                        );
                      },
                    ),
                    const SizedBox(height: 16),
                    const Text('PHIÊN ĐĂNG NHẬP', style: TextStyle(color: Colors.grey, fontSize: 11, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 8),
                    _buildMenuCard(
                      icon: Icons.logout,
                      title: 'Đăng xuất',
                      onTap: _handleLogout,
                    ),
                    const SizedBox(height: 16),
                    const Text('VÙNG NGUY HIỂM', style: TextStyle(color: Colors.redAccent, fontSize: 11, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 8),
                    Container(
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: Colors.red.shade100),
                      ),
                      child: ListTile(
                        leading: const Icon(Icons.delete_outline, color: Colors.redAccent),
                        title: const Text('Xoá tài khoản', style: TextStyle(color: Colors.redAccent, fontWeight: FontWeight.bold, fontSize: 14)),
                        onTap: () {
                          _showActionDialog('Xoá tài khoản', 'Hành động này sẽ vĩnh viễn xoá dữ liệu tài khoản của bạn.');
                        },
                      ),
                    ),
                    const SizedBox(height: 20),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildMenuCard({required IconData icon, required String title, String? subtitle, required VoidCallback onTap}) {
    return Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFE5E0D5)),
      ),
      child: ListTile(
        leading: Icon(icon, color: const Color(0xFF151E32)),
        title: Text(title, style: const TextStyle(fontWeight: FontWeight.w500, fontSize: 14, color: Color(0xFF151E32))),
        subtitle: subtitle != null ? Text(subtitle, style: const TextStyle(fontSize: 11, color: Colors.grey)) : null,
        trailing: const Icon(Icons.arrow_forward_ios, size: 14, color: Colors.grey),
        onTap: onTap,
      ),
    );
  }
}