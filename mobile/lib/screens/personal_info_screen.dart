import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

class PersonalInfoScreen extends StatefulWidget {
  final String email;
  const PersonalInfoScreen({Key? key, required this.email}) : super(key: key);

  @override
  State<PersonalInfoScreen> createState() => _PersonalInfoScreenState();
}

class _PersonalInfoScreenState extends State<PersonalInfoScreen> {
  String _name = '';
  String _gender = '';
  int _day = 25;
  int _month = 8;
  int _year = 2005;
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _fetchUserData();
  }

  Future<void> _fetchUserData() async {
    setState(() => _isLoading = true);
    try {
      final response = await http.get(
        Uri.parse('http://10.0.2.2:8000/api/user/profile/${widget.email}'),
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        if (data['status'] == 'success' && data['data'] != null) {
          final userInfo = data['data'];
          int parsedDay = _day;
          int parsedMonth = _month;
          int parsedYear = _year;

          try {
            String birthStr = userInfo['birth'] ?? '';
            var parts = birthStr.split(RegExp(r'[\s,]+'));
            if (parts.length >= 4) {
              parsedDay = int.parse(parts[0]);
              parsedMonth = int.parse(parts[2]);
              parsedYear = int.parse(parts[3]);
            }
          } catch (e) {
            debugPrint("Lỗi phân tích ngày sinh: $e");
          }

          setState(() {
            _name = userInfo['name'] ?? 'Thái Đức Thành';
            _gender = userInfo['gender'] ?? 'Nam';
            _day = parsedDay;
            _month = parsedMonth;
            _year = parsedYear;
            _isLoading = false;
          });
          return;
        }
      }
    } catch (e) {
      debugPrint("Không thể tải thông tin: $e");
    }

    setState(() {
      _name = 'Thái Đức Thành';
      _gender = 'Nam';
      _isLoading = false;
    });
  }

  void _showEditDialog() {
    TextEditingController nameController = TextEditingController(text: _name);
    String tempGender = _gender;
    int tempDay = _day;
    int tempMonth = _month;
    int tempYear = _year;

    showDialog(
      context: context,
      builder: (BuildContext context) {
        return StatefulBuilder(
          builder: (context, setDialogState) {
            return AlertDialog(
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
              title: const Text('Cập nhật thông tin', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 18)),
              content: SingleChildScrollView(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Text('Email (Không thể thay đổi)', style: TextStyle(color: Colors.grey, fontSize: 12)),
                    const SizedBox(height: 6),
                    TextField(
                      controller: TextEditingController(text: widget.email),
                      enabled: false,
                      decoration: InputDecoration(
                        filled: true,
                        fillColor: Colors.grey.shade100,
                        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: BorderSide.none),
                      ),
                      style: const TextStyle(color: Colors.grey, fontSize: 14),
                    ),
                    const SizedBox(height: 16),
                    const Text('Tên hiển thị', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
                    const SizedBox(height: 6),
                    TextField(
                      controller: nameController,
                      decoration: InputDecoration(
                        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
                        focusedBorder: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(8),
                          borderSide: const BorderSide(color: Colors.blue, width: 2),
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),
                    const Text('Giới tính', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
                    Row(
                      children: [
                        Expanded(
                          child: RadioListTile<String>(
                            title: const Text('Nam'),
                            value: 'Nam',
                            groupValue: tempGender,
                            contentPadding: EdgeInsets.zero,
                            onChanged: (v) => setDialogState(() => tempGender = v!),
                          ),
                        ),
                        Expanded(
                          child: RadioListTile<String>(
                            title: const Text('Nữ'),
                            value: 'Nữ',
                            groupValue: tempGender,
                            contentPadding: EdgeInsets.zero,
                            onChanged: (v) => setDialogState(() => tempGender = v!),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    const Text('Ngày sinh', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        Expanded(child: _buildDropdown(List.generate(31, (i) => i + 1), tempDay, (v) => setDialogState(() => tempDay = v))),
                        const SizedBox(width: 6),
                        Expanded(child: _buildDropdown(List.generate(12, (i) => i + 1), tempMonth, (v) => setDialogState(() => tempMonth = v))),
                        const SizedBox(width: 6),
                        Expanded(child: _buildDropdown(List.generate(100, (i) => DateTime.now().year - i), tempYear, (v) => setDialogState(() => tempYear = v))),
                      ],
                    ),
                  ],
                ),
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(context),
                  child: const Text('Hủy', style: TextStyle(color: Colors.grey)),
                ),
                ElevatedButton(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.blue.shade700,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  onPressed: () async {
                    final String newName = nameController.text;
                    final String newBirth = '$tempDay tháng $tempMonth, $tempYear';

                    try {
                      final response = await http.put(
                        Uri.parse('http://10.0.2.2:8000/api/user/profile/${widget.email}'),
                        headers: {"Content-Type": "application/json"},
                        body: jsonEncode({"name": newName, "gender": tempGender, "birth": newBirth}),
                      );

                      if (response.statusCode == 200) {
                        setState(() {
                          _name = newName;
                          _gender = tempGender;
                          _day = tempDay;
                          _month = tempMonth;
                          _year = tempYear;
                        });
                        if (context.mounted) Navigator.pop(context);
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(content: Text('Cập nhật thành công!'), backgroundColor: Colors.green),
                          );
                        }
                      }
                    } catch (e) {
                      if (context.mounted) Navigator.pop(context);
                    }
                  },
                  child: const Text('Lưu', style: TextStyle(color: Colors.white)),
                ),
              ],
            );
          },
        );
      },
    );
  }

  Widget _buildDropdown(List<int> items, int currentValue, Function(int) onChanged) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8),
      decoration: BoxDecoration(
        border: Border.all(color: Colors.grey.shade300),
        borderRadius: BorderRadius.circular(8),
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<int>(
          isExpanded: true,
          value: currentValue,
          items: items.map((e) => DropdownMenuItem(value: e, child: Text(e < 10 ? '0$e' : '$e', style: const TextStyle(fontSize: 13)))).toList(),
          onChanged: (v) { if (v != null) onChanged(v); },
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.grey.shade50,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0.5,
        iconTheme: const IconThemeData(color: Colors.black),
        title: const Text('Thông tin cá nhân', style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold, fontSize: 18)),
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator(color: Colors.blue))
          : SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          children: [
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
                boxShadow: [
                  BoxShadow(color: Colors.grey.shade200, blurRadius: 10, offset: const Offset(0, 4)),
                ],
              ),
              child: Column(
                children: [
                  const CircleAvatar(
                    radius: 36,
                    backgroundColor: Colors.blueAccent,
                    child: Icon(Icons.person, size: 40, color: Colors.white),
                  ),
                  const SizedBox(height: 12),
                  Text(_name, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 4),
                  Text(widget.email, style: TextStyle(fontSize: 13, color: Colors.grey.shade600)),
                  const Divider(height: 32, thickness: 1),
                  _buildInfoRow(Icons.badge_outlined, 'Tên hiển thị', _name),
                  const SizedBox(height: 16),
                  _buildInfoRow(Icons.wc_outlined, 'Giới tính', _gender),
                  const SizedBox(height: 16),
                  _buildInfoRow(Icons.cake_outlined, 'Ngày sinh', '${_day < 10 ? '0$_day' : _day} tháng ${_month < 10 ? '0$_month' : _month}, $_year'),
                ],
              ),
            ),
            const SizedBox(height: 24),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.blue.shade700,
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                  elevation: 0,
                ),
                onPressed: _showEditDialog,
                icon: const Icon(Icons.edit_outlined, color: Colors.white),
                label: const Text('Chỉnh sửa thông tin', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: Colors.white)),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildInfoRow(IconData icon, String title, String value) {
    return Row(
      children: [
        Icon(icon, size: 20, color: Colors.blue.shade700),
        const SizedBox(width: 12),
        SizedBox(width: 90, child: Text(title, style: TextStyle(color: Colors.grey.shade600, fontSize: 14))),
        Expanded(child: Text(value, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: Colors.black87))),
      ],
    );
  }
}