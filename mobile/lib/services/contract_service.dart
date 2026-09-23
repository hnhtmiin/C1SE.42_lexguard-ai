import '../models/history.dart';

class ContractService {
  Future<List<ContractSummary>> getRecentContracts() async {
    // Giả lập độ trễ mạng nhẹ để thấy hiệu ứng loading
    await Future.delayed(const Duration(milliseconds: 500));

    return [
      ContractSummary(
        id: '1',
        filename: 'Labor contract, ABC Co.pdf',
        status: '2 HIGH RISK',
        createdAt: DateTime.now().subtract(const Duration(days: 2)),
      ),
      ContractSummary(
        id: '2',
        filename: 'House lease, Q7 apartment.pdf',
        status: 'LOW RISK',
        createdAt: DateTime.now().subtract(const Duration(days: 10)),
      ),
    ];
  }
}