import 'package:flutter/material.dart';

class PersonalInfoScreen extends StatefulWidget {
  final String email;
  const PersonalInfoScreen({Key? key, required this.email}) : super(key: key);

  @override
  State<PersonalInfoScreen> createState() => _PersonalInfoScreenState();
}

class _PersonalInfoScreenState extends State<PersonalInfoScreen> {
  // Dữ liệu mặc định
  String _name = 'Thái Đức Thành';
  String _gender = 'Nam';
  int _day = 25;
  int _month = 8;
  int _year = 2005;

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
            return Dialog(
              insetPadding: const EdgeInsets.all(16),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
              child: SingleChildScrollView(
                child: Padding(
                  padding: const EdgeInsets.all(20.0),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      // Header của Dialog
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Row(
                            children: [
                              GestureDetector(
                                onTap: () => Navigator.pop(context),
                                child: const Icon(Icons.arrow_back_ios, size: 18),
                              ),
                              const SizedBox(width: 8),
                              const Text('Cập nhật thông tin cá nhân', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                            ],
                          ),
                          GestureDetector(
                            onTap: () => Navigator.pop(context),
                            child: const Icon(Icons.close, size: 20),
                          ),
                        ],
                      ),
                      const SizedBox(height: 24),

                      // Khóa cố định Email
                      const Text('Email (Không thể thay đổi)', style: TextStyle(color: Colors.grey, fontSize: 13)),
                      const SizedBox(height: 8),
                      TextField(
                        controller: TextEditingController(text: widget.email),
                        enabled: false,
                        decoration: InputDecoration(
                          filled: true,
                          fillColor: Colors.grey.shade200,
                          contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: BorderSide.none),
                        ),
                        style: const TextStyle(color: Colors.grey),
                      ),
                      const SizedBox(height: 16),

                      // Đổi tên
                      const Text('Tên hiển thị', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w500)),
                      const SizedBox(height: 8),
                      TextField(
                        controller: nameController,
                        decoration: InputDecoration(
                          contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
                          border: OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: BorderSide(color: Colors.grey.shade300)),
                          enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(8), borderSide: BorderSide(color: Colors.grey.shade300)),
                        ),
                      ),
                      const SizedBox(height: 24),

                      // Chọn giới tính
                      const Text('Thông tin cá nhân', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w500)),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Radio<String>(
                            value: 'Nam',
                            groupValue: tempGender,
                            activeColor: Colors.blue,
                            onChanged: (value) => setDialogState(() => tempGender = value!),
                          ),
                          const Text('Nam'),
                          const SizedBox(width: 24),
                          Radio<String>(
                            value: 'Nữ',
                            groupValue: tempGender,
                            activeColor: Colors.blue,
                            onChanged: (value) => setDialogState(() => tempGender = value!),
                          ),
                        ],
                      ),
                      const SizedBox(height: 16),

                      // Chọn ngày sinh
                      const Text('Ngày sinh', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w500)),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Expanded(child: _buildDropdown(List.generate(31, (i) => i + 1), tempDay, (v) => setDialogState(() => tempDay = v))),
                          const SizedBox(width: 8),
                          Expanded(child: _buildDropdown(List.generate(12, (i) => i + 1), tempMonth, (v) => setDialogState(() => tempMonth = v))),
                          const SizedBox(width: 8),
                          Expanded(child: _buildDropdown(List.generate(100, (i) => DateTime.now().year - i), tempYear, (v) => setDialogState(() => tempYear = v))),
                        ],
                      ),
                      const SizedBox(height: 32),

                      // Nút Hủy và Cập nhật
                      Row(
                        mainAxisAlignment: MainAxisAlignment.end,
                        children: [
                          TextButton(
                            style: TextButton.styleFrom(backgroundColor: Colors.grey.shade200, padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12)),
                            onPressed: () => Navigator.pop(context),
                            child: const Text('Hủy', style: TextStyle(color: Colors.black87)),
                          ),
                          const SizedBox(width: 12),
                          TextButton(
                            style: TextButton.styleFrom(backgroundColor: Colors.blue.shade100, padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12)),
                            onPressed: () {
                              setState(() {
                                _name = nameController.text;
                                _gender = tempGender;
                                _day = tempDay;
                                _month = tempMonth;
                                _year = tempYear;
                              });
                              Navigator.pop(context);
                            },
                            child: const Text('Cập nhật', style: TextStyle(color: Colors.blue, fontWeight: FontWeight.bold)),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }

  Widget _buildDropdown(List<int> items, int currentValue, Function(int) onChanged) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12),
      decoration: BoxDecoration(
        border: Border.all(color: Colors.grey.shade300),
        borderRadius: BorderRadius.circular(8),
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<int>(
          isExpanded: true,
          value: currentValue,
          items: items.map((e) => DropdownMenuItem(value: e, child: Text(e < 10 ? '0$e' : '$e'))).toList(),
          onChanged: (value) {
            if (value != null) onChanged(value);
          },
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back, color: Colors.black),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text('Thông tin cá nhân', style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold)),
      ),
      body: Padding(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildInfoRow('Tên hiển thị', _name),
            const Divider(height: 32, color: Colors.black12),
            _buildInfoRow('Giới tính', _gender),
            const SizedBox(height: 24),
            _buildInfoRow('Ngày sinh', '${_day < 10 ? '0$_day' : _day} tháng ${_month < 10 ? '0$_month' : _month}, $_year'),
            const SizedBox(height: 24),
            _buildInfoRow('Email', widget.email),
            const SizedBox(height: 16),
            const Text(
              'Chỉ bạn bè có lưu số của bạn trong danh bạ máy xem được số này',
              style: TextStyle(color: Colors.grey, fontSize: 13),
            ),
            const SizedBox(height: 40),
            Center(
              child: GestureDetector(
                onTap: _showEditDialog,
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: const [
                    Icon(Icons.edit_outlined, size: 20),
                    SizedBox(width: 8),
                    Text('Cập nhật', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildInfoRow(String title, String value) {
    return Row(
      children: [
        SizedBox(
          width: 100,
          child: Text(title, style: const TextStyle(color: Colors.grey, fontSize: 15)),
        ),
        Expanded(
          child: Text(value, style: const TextStyle(fontSize: 15, color: Colors.black87)),
        ),
      ],
    );
  }
}