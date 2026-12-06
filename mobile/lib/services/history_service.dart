import '../models/history.dart';
import 'api_client.dart';

class HistoryPage {
  const HistoryPage(
      {required this.items, required this.page, required this.hasMore});

  final List<HistoryEntry> items;
  final int page;
  final bool hasMore;
}

class HistoryService {
  const HistoryService();

  static const _path = '/api/history';
  static const _api = ApiClient();

  Future<HistoryPage> list(
      {int page = 1, int pageSize = 20, String? contractType}) async {
    final query = Uri(queryParameters: {
      'page': '$page',
      'page_size': '$pageSize',
      if (contractType != null) 'contract_type': contractType,
    }).query;
    final data = await _api.get('$_path?$query');
    final currentPage = data['page'] as int;
    return HistoryPage(
      items: (data['items'] as List<dynamic>)
          .cast<Map<String, dynamic>>()
          .map(HistoryEntry.fromJson)
          .toList(),
      page: currentPage,
      hasMore:
          currentPage * (data['page_size'] as int) < (data['total'] as int),
    );
  }

  Future<Map<String, dynamic>> summary() => _api.get('$_path/summary');

  Future<void> rename(String id, String label) async {
    await _api.patch('$_path/$id', body: {'label': label});
  }

  Future<void> delete(String id) async {
    await _api.delete('$_path/$id');
  }
}
