// API service cho Create Contract.
//
// GET  /api/contract-templates
// POST /api/contracts/generate

import 'api_client.dart';

class ContractFieldOption {
  final String value;
  final String label;

  const ContractFieldOption({
    required this.value,
    required this.label,
  });

  factory ContractFieldOption.fromJson(
    Map<String, dynamic> json,
  ) {
    return ContractFieldOption(
      value: json['value'] as String,
      label: json['label'] as String,
    );
  }
}

class ContractField {
  final String key;
  final String label;
  final String type;
  final bool required;
  final int? maxLength;
  final double? min;
  final double? max;
  final List<ContractFieldOption> options;

  const ContractField({
    required this.key,
    required this.label,
    required this.type,
    required this.required,
    this.maxLength,
    this.min,
    this.max,
    this.options = const [],
  });

  factory ContractField.fromJson(
    Map<String, dynamic> json,
  ) {
    final rawOptions = json['options'];

    return ContractField(
      key: json['key'] as String,
      label: json['label'] as String,
      type: json['type'] as String,
      required: json['required'] as bool? ?? false,
      maxLength: json['max_length'] as int?,
      min: (json['min'] as num?)?.toDouble(),
      max: (json['max'] as num?)?.toDouble(),
      options: rawOptions is List
          ? rawOptions
              .map(
                (item) => ContractFieldOption.fromJson(
                  item as Map<String, dynamic>,
                ),
              )
              .toList()
          : const [],
    );
  }
}

class ContractTemplate {
  final String id;
  final String name;
  final String contractType;
  final String description;
  final List<ContractField> fields;

  const ContractTemplate({
    required this.id,
    required this.name,
    required this.contractType,
    required this.description,
    required this.fields,
  });

  factory ContractTemplate.fromJson(
    Map<String, dynamic> json,
  ) {
    final rawFields = json['fields'] as List? ?? [];

    return ContractTemplate(
      id: json['id'] as String,
      name: json['name'] as String,
      contractType: json['contract_type'] as String,
      description: json['description'] as String,
      fields: rawFields
          .map(
            (item) => ContractField.fromJson(
              item as Map<String, dynamic>,
            ),
          )
          .toList(),
    );
  }
}

class GenerateContractResult {
  // Các trường session là nullable để tương thích response cũ.
  // API hiện tại chỉ trả contractType và text khi render bản nháp.
  final String? sessionId;
  final String contractType;
  final String? sourceType;
  final String? status;
  final String text;
  final DateTime? expiresAt;

  const GenerateContractResult({
    this.sessionId,
    required this.contractType,
    this.sourceType,
    this.status,
    required this.text,
    this.expiresAt,
  });

  factory GenerateContractResult.fromJson(
    Map<String, dynamic> json,
  ) {
    return GenerateContractResult(
      sessionId: json['session_id'] as String?,
      contractType: json['contract_type'] as String,
      sourceType: json['source_type'] as String?,
      status: json['status'] as String?,
      text: json['text'] as String,
      expiresAt: json['expires_at'] == null
          ? null
          : DateTime.parse(json['expires_at'] as String),
    );
  }
}

class ContractService {
  final ApiClient _apiClient;

  ContractService({
    ApiClient? apiClient,
  }) : _apiClient = apiClient ?? const ApiClient();

  Future<List<ContractTemplate>> getTemplates({
    String? contractType,
  }) async {
    var path = '/api/contract-templates';

    if (contractType != null &&
        contractType.isNotEmpty) {
      path += '?contract_type=$contractType';
    }

    final response = await _apiClient.get(path);

    final items = response['items'] as List? ?? [];

    return items
        .map(
          (item) => ContractTemplate.fromJson(
            item as Map<String, dynamic>,
          ),
        )
        .toList();
  }

  Future<GenerateContractResult> generateContract({
    required String templateId,
    required String contractType,
    required Map<String, dynamic> data,
  }) async {
    final response = await _apiClient.post(
      '/api/contracts/generate',
      body: {
        'template_id': templateId,
        'contract_type': contractType,
        'data': data,
      },
    );

    return GenerateContractResult.fromJson(response);
  }
}