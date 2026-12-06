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

class HistoryEntry {
  HistoryEntry.fromJson(Map<String, dynamic> json)
      : id = json['id'] as String,
        label = json['label'] as String?,
        contractType = json['contract_type'] as String?,
        createdAt = DateTime.parse(json['created_at'] as String),
        high = json['risk_high_count'] as int,
        medium = json['risk_medium_count'] as int,
        low = json['risk_low_count'] as int,
        insufficient = json['insufficient_count'] as int;

  final String id;
  final String? label;
  final String? contractType;
  final DateTime createdAt;
  final int high;
  final int medium;
  final int low;
  final int insufficient;

  String get displayName {
    final name = label?.trim();
    return name == null || name.isEmpty ? typeLabel : name;
  }

  String get typeLabel => switch (contractType) {
        'labor' => 'Hợp đồng lao động',
        'lease' => 'Hợp đồng thuê',
        _ => 'Hợp đồng',
      };
}
