// Lịch sử các lần phân tích.
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({Key? key}) : super(key: key);

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  List<dynamic> _historyList = [];
  Map<String, dynamic> _stats = {
    "total": 0,
    "high": 0,
    "medium": 0,
    "low": 0
  };
  bool _isLoading = true;
  String _selectedFilter = 'All';

  @override
  void initState() {
    super.initState();
    _fetchHistoryData();
  }

  // Gọi API lấy danh sách lịch sử từ Backend FastAPI kết nối Database
  Future<void> _fetchHistoryData() async {
    try {
      final response = await http.get(Uri.parse('http://10.0.2.2:8000/api/history'));
      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        setState(() {
          _historyList = data['contracts'] ?? [];
          _stats = data['stats'] ?? {"total": 0, "high": 0, "medium": 0, "low": 0};
          _isLoading = false;
        });
      } else {
        setState(() => _isLoading = false);
      }
    } catch (e) {
      // Nếu chưa có dữ liệu hoặc lỗi kết nối, hiển thị danh sách trống thực tế
      setState(() {
        _historyList = [];
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF7F5F0),
      body: SafeArea(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Tiêu đề History
            const Padding(
              padding: EdgeInsets.fromLTRB(20, 20, 20, 10),
              child: Text(
                'History',
                style: TextStyle(
                  fontSize: 24,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF151E32),
                ),
              ),
            ),

            // Các ô thống kê tổng quan (Total, High, Medium, Low)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 20.0),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  _buildStatCard('Total', '${_stats['total']}', const Color(0xFF151E32)),
                  _buildStatCard('High', '${_stats['high']}', Colors.redAccent),
                  _buildStatCard('Medium', '${_stats['medium']}', Colors.orange),
                  _buildStatCard('Low', '${_stats['low']}', Colors.green),
                ],
              ),
            ),

            const SizedBox(height: 16),

            // Thanh lọc (Filter: All, Labor, Lease)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 20.0),
              child: Row(
                children: [
                  const Text('Filter: ', style: TextStyle(color: Colors.grey, fontSize: 13)),
                  const SizedBox(width: 8),
                  _buildFilterChip('All'),
                  const SizedBox(width: 8),
                  _buildFilterChip('Labor'),
                  const SizedBox(width: 8),
                  _buildFilterChip('Lease'),
                ],
              ),
            ),

            const SizedBox(height: 12),

            // Danh sách lịch sử hợp đồng hoặc trạng thái trống
            Expanded(
              child: _isLoading
                  ? const Center(child: CircularProgressIndicator())
                  : _historyList.isEmpty
                  ? const Center(
                child: Text(
                  'Chưa có hợp đồng nào được quét hoặc tải lên.',
                  style: TextStyle(color: Colors.grey, fontSize: 14),
                ),
              )
                  : ListView.builder(
                padding: const EdgeInsets.symmetric(horizontal: 20),
                itemCount: _historyList.length,
                itemBuilder: (context, index) {
                  final item = _historyList[index];
                  return _buildContractItemCard(
                    title: item['title'] ?? 'Hợp đồng',
                    date: item['date'] ?? '',
                    type: item['type'] ?? '',
                    hCount: item['h_count'] ?? 0,
                    mCount: item['m_count'] ?? 0,
                    lCount: item['l_count'] ?? 0,
                    qCount: item['q_count'] ?? 0,
                  );
                },
              ),
            ),

            // Dòng chú thích phía dưới cùng
            const Padding(
              padding: EdgeInsets.all(16.0),
              child: Center(
                child: Text(
                  'Swipe left on an entry to rename or delete\nContracts are never stored — only labels and risk counts',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: Colors.grey, fontSize: 11),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStatCard(String label, String value, Color textColor) {
    return Container(
      width: 75,
      padding: const EdgeInsets.symmetric(vertical: 12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFE5E0D5)),
      ),
      child: Column(
        children: [
          Text(
            value,
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: textColor),
          ),
          const SizedBox(height: 2),
          Text(
            label,
            style: const TextStyle(fontSize: 11, color: Colors.grey),
          ),
        ],
      ),
    );
  }

  Widget _buildFilterChip(String label) {
    bool isSelected = _selectedFilter == label;
    return GestureDetector(
      onTap: () {
        setState(() {
          _selectedFilter = label;
        });
      },
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
        decoration: BoxDecoration(
          color: isSelected ? const Color(0xFF151E32) : Colors.white,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: const Color(0xFFE5E0D5)),
        ),
        child: Text(
          label,
          style: TextStyle(
            color: isSelected ? Colors.white : Colors.black87,
            fontSize: 12,
            fontWeight: FontWeight.w500,
          ),
        ),
      ),
    );
  }

  Widget _buildContractItemCard({
    required String title,
    required String date,
    required String type,
    required int hCount,
    required int mCount,
    required int lCount,
    required int qCount,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFE5E0D5)),
      ),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Row(
            children: [
              const Icon(Icons.description_outlined, color: Color(0xFF151E32), size: 28),
              const SizedBox(width: 12),
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: Color(0xFF151E32)),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '$date - $type',
                    style: const TextStyle(color: Colors.grey, fontSize: 11),
                  ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      _buildRiskBadge('H $hCount', Colors.redAccent),
                      const SizedBox(width: 6),
                      _buildRiskBadge('M $mCount', Colors.orange),
                      const SizedBox(width: 6),
                      _buildRiskBadge('L $lCount', Colors.green),
                      const SizedBox(width: 6),
                      _buildRiskBadge('? $qCount', Colors.grey),
                    ],
                  ),
                ],
              ),
            ],
          ),
          const Icon(Icons.edit_outlined, size: 18, color: Colors.grey),
        ],
      ),
    );
  }

  Widget _buildRiskBadge(String text, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        text,
        style: TextStyle(color: color, fontSize: 10, fontWeight: FontWeight.bold),
      ),
    );
  }
}