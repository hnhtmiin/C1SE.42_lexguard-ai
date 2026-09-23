class ContractSummary {
  final String id;
  final String filename;
  final String status;
  final DateTime createdAt;

  ContractSummary({
    required this.id,
    required this.filename,
    required this.status,
    required this.createdAt,
  });

  factory ContractSummary.fromJson(Map<String, dynamic> json) {
    return ContractSummary(
      id: json['id'],
      filename: json['filename'],
      status: json['status'],
      createdAt: DateTime.parse(json['created_at']),
    );
  }
}