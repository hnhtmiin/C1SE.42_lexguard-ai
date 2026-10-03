import 'package:flutter/material.dart';

class TermsScreen extends StatelessWidget {
  const TermsScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.grey.shade50,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0.5,
        iconTheme: const IconThemeData(color: Colors.black),
        title: const Text('Điều khoản dịch vụ', style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold, fontSize: 18)),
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
                  Icon(Icons.gavel_rounded, color: Colors.blue.shade700, size: 28),
                  const SizedBox(width: 10),
                  const Text('LexGuard AI Legal Terms', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                ],
              ),
              const Divider(height: 24),
              _buildSection('1. Giới thiệu chung', 'Chào mừng bạn đến với LexGuard AI. Khi sử dụng ứng dụng của chúng tôi, bạn đồng ý tuân thủ và bị ràng buộc bởi các điều khoản và điều kiện sau đây.'),
              _buildSection('2. Tài khoản và Bảo mật', 'Bạn có trách nhiệm bảo mật thông tin tài khoản, mật khẩu của mình và chịu hoàn toàn trách nhiệm về mọi hoạt động diễn ra dưới tài khoản cá nhân.'),
              _buildSection('3. Quyền sở hữu trí tuệ', 'Tất cả mã nguồn, giao diện, logo, cơ sở dữ liệu thuộc dự án LexGuard AI đều thuộc quyền sở hữu của nhóm phát triển và được bảo vệ pháp luật.'),
              _buildSection('4. Giới hạn trách nhiệm', 'Ứng dụng hỗ trợ tra cứu văn bản pháp luật và AI trợ lý. Chúng tôi không chịu trách nhiệm pháp lý trực tiếp cho các quyết định dựa hoàn toàn trên kết quả tự động.'),
              const SizedBox(height: 16),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Colors.blue.shade50,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text('Cập nhật lần cuối: Tháng 9, 2026', style: TextStyle(color: Colors.blue.shade800, fontSize: 12, fontWeight: FontWeight.w500)),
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