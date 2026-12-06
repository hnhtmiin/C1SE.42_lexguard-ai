import 'package:flutter/material.dart';

import '../models/history.dart';
import '../services/api_client.dart';
import '../services/history_service.dart';
import 'history_detail_screen.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key, this.isActive = true});

  final bool isActive;

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  static const _history = HistoryService();
  List<HistoryEntry> _historyList = [];
  Map<String, dynamic> _stats = {};
  bool _isLoading = false;
  bool _loadFailed = false;
  int _page = 0;
  int _request = 0;
  bool _hasMore = false;
  String _selectedFilter = 'All';

  @override
  void initState() {
    super.initState();
    if (widget.isActive) _fetchHistoryData();
  }

  @override
  void didUpdateWidget(covariant HistoryScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.isActive && !oldWidget.isActive) _fetchHistoryData();
  }

  Future<void> _fetchHistoryData({bool nextPage = false}) async {
    if (nextPage && _isLoading) return;
    final request = ++_request;
    final page = nextPage ? _page + 1 : 1;
    final contractType =
        _selectedFilter == 'All' ? null : _selectedFilter.toLowerCase();
    setState(() {
      _isLoading = true;
      _loadFailed = false;
    });
    try {
      final data = await _history.list(page: page, contractType: contractType);
      final stats = nextPage ? _stats : await _history.summary();
      if (!mounted || request != _request) return;
      final entriesById = {
        if (nextPage)
          for (final item in _historyList) item.id: item,
        for (final item in data.items) item.id: item,
      };
      setState(() {
        _historyList = entriesById.values.toList();
        _stats = stats;
        _page = data.page;
        _hasMore = data.hasMore;
      });
    } catch (_) {
      if (mounted && request == _request) setState(() => _loadFailed = true);
    } finally {
      if (mounted && request == _request) setState(() => _isLoading = false);
    }
  }

  Future<void> _openEntry(HistoryEntry item) async {
    await Navigator.of(context).push<void>(
      MaterialPageRoute(builder: (_) => HistoryDetailScreen(entry: item)),
    );
    if (mounted) await _fetchHistoryData();
  }

  Future<void> _editEntry(HistoryEntry item) async {
    final action = await showModalBottomSheet<_HistoryAction>(
      context: context,
      builder: (context) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.edit_outlined),
              title: const Text('Rename'),
              onTap: () => Navigator.pop(context, _HistoryAction.rename),
            ),
            ListTile(
              leading: const Icon(Icons.delete_outline),
              title: const Text('Delete'),
              onTap: () => Navigator.pop(context, _HistoryAction.delete),
            ),
          ],
        ),
      ),
    );
    if (!mounted || action == null) return;

    try {
      if (action == _HistoryAction.rename) {
        var label = item.label ?? '';
        final name = await showDialog<String>(
          context: context,
          builder: (context) => AlertDialog(
            title: const Text('Rename contract'),
            content: TextFormField(
              autofocus: true,
              maxLength: 255,
              initialValue: label,
              onChanged: (value) => label = value,
            ),
            actions: [
              TextButton(
                  onPressed: () => Navigator.pop(context),
                  child: const Text('Cancel')),
              TextButton(
                  onPressed: () => Navigator.pop(context, label),
                  child: const Text('Save')),
            ],
          ),
        );
        if (!mounted || name == null) return;
        await _history.rename(item.id, name);
      } else {
        final confirmed = await showDialog<bool>(
          context: context,
          builder: (context) => AlertDialog(
            title: const Text('Delete this history entry?'),
            actions: [
              TextButton(
                  onPressed: () => Navigator.pop(context),
                  child: const Text('Cancel')),
              TextButton(
                  onPressed: () => Navigator.pop(context, true),
                  child: const Text('Delete')),
            ],
          ),
        );
        if (!mounted || confirmed != true) return;
        await _history.delete(item.id);
      }
      if (mounted) await _fetchHistoryData();
    } on ApiException catch (error) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(error.message)));
      }
    }
  }

  Widget _buildHistoryList() {
    if (_isLoading && _historyList.isEmpty) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_loadFailed) {
      return Center(
        child: TextButton(
          onPressed: _fetchHistoryData,
          child: const Text('Không tải được lịch sử. Thử lại'),
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _fetchHistoryData,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.symmetric(horizontal: 20),
        children: [
          if (_historyList.isEmpty)
            const Padding(
              padding: EdgeInsets.all(24),
              child: Center(child: Text('Chưa có hợp đồng trong lịch sử.')),
            ),
          for (final item in _historyList)
            Dismissible(
              key: ValueKey(item.id),
              direction: DismissDirection.endToStart,
              background: const Align(
                alignment: Alignment.centerRight,
                child: Padding(
                    padding: EdgeInsets.all(16),
                    child: Icon(Icons.edit_outlined)),
              ),
              confirmDismiss: (_) async {
                await _editEntry(item);
                return false;
              },
              child: GestureDetector(
                onTap: () => _openEntry(item),
                child: _buildContractItemCard(item),
              ),
            ),
          if (_hasMore)
            TextButton(
              onPressed:
                  _isLoading ? null : () => _fetchHistoryData(nextPage: true),
              child: const Text('Xem thêm'),
            ),
        ],
      ),
    );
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
                  _buildStatCard('Total', _stats['total_analyses'],
                      const Color(0xFF151E32)),
                  _buildStatCard(
                      'High', _stats['total_high'], Colors.redAccent),
                  _buildStatCard(
                      'Medium', _stats['total_medium'], Colors.orange),
                  _buildStatCard('Low', _stats['total_low'], Colors.green),
                ],
              ),
            ),

            const SizedBox(height: 16),

            // Thanh lọc (Filter: All, Labor, Lease)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 20.0),
              child: Row(
                children: [
                  const Text('Filter: ',
                      style: TextStyle(color: Colors.grey, fontSize: 13)),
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

            Expanded(child: _buildHistoryList()),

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

  Widget _buildStatCard(String label, int? value, Color textColor) {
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
            '${value ?? 0}',
            style: TextStyle(
                fontSize: 18, fontWeight: FontWeight.bold, color: textColor),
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
    final isSelected = _selectedFilter == label;
    return GestureDetector(
      onTap: () {
        if (_isLoading || isSelected) return;
        setState(() {
          _selectedFilter = label;
          _historyList = [];
        });
        _fetchHistoryData();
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

  Widget _buildContractItemCard(HistoryEntry item) {
    final date = MaterialLocalizations.of(context)
        .formatCompactDate(item.createdAt.toLocal());
    final details = '$date — ${item.typeLabel}';
    final label = item.label?.trim() ?? '';
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFE5E0D5)),
      ),
      child: Row(
        children: [
          const Icon(Icons.description_outlined,
              color: Color(0xFF151E32), size: 28),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  label.isEmpty ? details : label,
                  style: const TextStyle(
                      fontWeight: FontWeight.bold,
                      fontSize: 14,
                      color: Color(0xFF151E32)),
                ),
                if (label.isNotEmpty)
                  Text(details,
                      style: const TextStyle(color: Colors.grey, fontSize: 11)),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 6,
                  runSpacing: 4,
                  children: [
                    _buildRiskBadge('H ${item.high}', Colors.redAccent),
                    _buildRiskBadge('M ${item.medium}', Colors.orange),
                    _buildRiskBadge('L ${item.low}', Colors.green),
                    _buildRiskBadge('? ${item.insufficient}', Colors.grey),
                  ],
                ),
              ],
            ),
          ),
          IconButton(
            tooltip: 'History actions',
            onPressed: _isLoading ? null : () => _editEntry(item),
            icon: const Icon(Icons.edit_outlined, size: 18, color: Colors.grey),
          ),
        ],
      ),
    );
  }

  Widget _buildRiskBadge(String text, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        text,
        style:
            TextStyle(color: color, fontSize: 10, fontWeight: FontWeight.bold),
      ),
    );
  }
}

enum _HistoryAction { rename, delete }
