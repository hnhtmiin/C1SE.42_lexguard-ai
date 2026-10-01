import 'package:flutter/material.dart';

class PrivacyScreen extends StatelessWidget {
  const PrivacyScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.grey.shade50,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0.5,
        iconTheme: const IconThemeData(color: Colors.black),
        title: const Text('Chính sách bảo mật', style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold, fontSize: 18)),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(16),
            boxShadow: [
              BoxShadow(color: Colors.grey.shade200, blurRadius: 10, offset: const Offset(0, 4)),
            ],
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(Icons.security_rounded, color: Colors.green.shade700, size: 28),
                  const SizedBox(width: 10),
                  const Text('Cam kết bảo mật dữ liệu', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                ],
              ),
              const Divider(height: 24),
              _buildSection('1. Thu thập thông tin', 'Chúng tôi thu thập các thông tin bạn cung cấp trực tiếp khi đăng ký hoặc cập nhật hồ sơ (như tên, email, giới tính, ngày sinh).'),
              _buildSection('2. Mục đích sử dụng', 'Thông tin thu thập dùng để xác thực tài khoản, cá nhân hóa trải nghiệm tra cứu văn bản pháp luật và tối ưu hóa hiệu năng ứng dụng.'),
              _buildSection('3. Bảo mật dữ liệu', 'Chúng tôi áp dụng các tiêu chuẩn kỹ thuật số hóa hiện đại để bảo vệ tuyệt đối thông tin cá nhân của bạn khỏi rò rỉ.'),
              _buildSection('4. Chia sẻ với bên thứ ba', 'Cam kết không chia sẻ dữ liệu cá nhân cho bất kỳ bên thứ ba nào ngoại trừ các trường hợp phục vụ trực tiếp vận hành hệ thống theo pháp luật.'),
              const SizedBox(height: 16),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.green.shade50,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text('Dữ liệu của bạn được mã hóa an toàn', style: TextStyle(color: Colors.green.shade800, fontSize: 12, fontWeight: FontWeight.w500)),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildSection(String title, String content) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: Colors.black87)),
          const SizedBox(height: 6),
          Text(content, style: TextStyle(fontSize: 13.5, color: Colors.grey.shade700, height: 1.5)),
        ],
      ),
    );
  }
}