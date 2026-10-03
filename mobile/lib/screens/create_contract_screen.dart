import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../services/contract_service.dart';
import '../theme/app_theme.dart';
import 'create_contract_result_screen.dart';

class CreateContractScreen extends StatefulWidget {
  const CreateContractScreen({
    super.key,
  });

  @override
  State<CreateContractScreen> createState() =>
      _CreateContractScreenState();
}

class _CreateContractScreenState
    extends State<CreateContractScreen> {
  final ContractService _contractService =
      ContractService();

  ContractTemplate? _template;

  final Map<String, TextEditingController> _controllers = {};

  String? _selectedContractTerm;

  bool _isLoadingTemplate = true;
  bool _isGenerating = false;

  String? _errorText;

  @override
  void initState() {
    super.initState();
    _loadTemplate();
  }

  @override
  void dispose() {
    for (final controller in _controllers.values) {
      controller.dispose();
    }

    super.dispose();
  }

  Future<void> _loadTemplate() async {
    setState(() {
      _isLoadingTemplate = true;
      _errorText = null;
    });

    try {
      final templates =
          await _contractService.getTemplates(
        contractType: 'labor',
      );

      if (!mounted) {
        return;
      }

      if (templates.isEmpty) {
        setState(() {
          _errorText =
              'Không tìm thấy mẫu hợp đồng lao động.';
          _isLoadingTemplate = false;
        });
        return;
      }

      final template = templates.first;

      for (final field in template.fields) {
        if (field.type != 'select') {
          _controllers[field.key] =
              TextEditingController();
        }
      }

      setState(() {
        _template = template;
        _isLoadingTemplate = false;
      });
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }

      setState(() {
        _errorText = error.message;
        _isLoadingTemplate = false;
      });
    } catch (_) {
      if (!mounted) {
        return;
      }

      setState(() {
        _errorText =
            'Không thể tải mẫu hợp đồng.';
        _isLoadingTemplate = false;
      });
    }
  }

  Future<void> _pickDate(
    ContractField field,
  ) async {
    final controller = _controllers[field.key];

    if (controller == null) {
      return;
    }

    final initialDate = DateTime.now();

    final picked = await showDatePicker(
      context: context,
      initialDate: initialDate,
      firstDate: DateTime(2000),
      lastDate: DateTime(2100),
    );

    if (picked == null) {
      return;
    }

    controller.text =
        '${picked.year.toString().padLeft(4, '0')}-'
        '${picked.month.toString().padLeft(2, '0')}-'
        '${picked.day.toString().padLeft(2, '0')}';
  }

  String? _validateField(
    ContractField field,
  ) {
    if (field.type == 'select') {
      if (field.required &&
          (_selectedContractTerm == null ||
              _selectedContractTerm!.isEmpty)) {
        return 'Vui lòng chọn ${field.label}.';
      }

      return null;
    }

    final controller = _controllers[field.key];

    if (controller == null) {
      return null;
    }

    final value = controller.text.trim();

    if (field.required && value.isEmpty) {
      return 'Vui lòng nhập ${field.label}.';
    }

    if (value.isEmpty) {
      return null;
    }

    if (field.type == 'number') {
      final number = double.tryParse(value);

      if (number == null) {
        return '${field.label} phải là số.';
      }

      if (field.min != null && number < field.min!) {
        return '${field.label} phải lớn hơn hoặc bằng ${field.min}.';
      }

      if (field.max != null && number > field.max!) {
        return '${field.label} phải nhỏ hơn hoặc bằng ${field.max}.';
      }
    }

    if (field.maxLength != null &&
        value.length > field.maxLength!) {
      return '${field.label} tối đa ${field.maxLength} ký tự.';
    }

    return null;
  }

  Future<void> _generateContract() async {
    final template = _template;

    if (template == null || _isGenerating) {
      return;
    }

    for (final field in template.fields) {
      final error = _validateField(field);

      if (error != null) {
        setState(() {
          _errorText = error;
        });
        return;
      }
    }

    setState(() {
      _errorText = null;
      _isGenerating = true;
    });

    try {
      final data = <String, dynamic>{};

      for (final field in template.fields) {
        if (field.type == 'select') {
          if (_selectedContractTerm != null) {
            data[field.key] = _selectedContractTerm;
          }

          continue;
        }

        final controller = _controllers[field.key];

        if (controller == null) {
          continue;
        }

        final value = controller.text.trim();

        if (value.isEmpty) {
          continue;
        }

        if (field.type == 'number') {
          final number = num.tryParse(value);

          if (number != null) {
            data[field.key] = number;
          }
        } else {
          data[field.key] = value;
        }
      }

      final result =
          await _contractService.generateContract(
        templateId: template.id,
        contractType: template.contractType,
        data: data,
      );

      if (!mounted) {
        return;
      }

      Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) =>
              CreateContractResultScreen(
            result: result,
          ),
        ),
      );
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }

      setState(() {
        _errorText = error.message;
      });
    } catch (_) {
      if (!mounted) {
        return;
      }

      setState(() {
        _errorText =
            'Không thể tạo hợp đồng. Vui lòng thử lại.';
      });
    } finally {
      if (mounted) {
        setState(() {
          _isGenerating = false;
        });
      }
    }
  }

  Widget _buildField(
    ContractField field,
  ) {
    if (field.type == 'select') {
      return _buildSelectField(field);
    }

    final controller = _controllers[field.key];

    if (controller == null) {
      return const SizedBox.shrink();
    }

    if (field.type == 'date') {
      return TextFormField(
        controller: controller,
        readOnly: true,
        onTap: () => _pickDate(field),
        decoration: InputDecoration(
          labelText: field.label,
          hintText: 'YYYY-MM-DD',
          suffixIcon: const Icon(
            Icons.calendar_today_outlined,
          ),
        ),
      );
    }

    return TextFormField(
      controller: controller,
      keyboardType: field.type == 'number'
          ? const TextInputType.numberWithOptions(
              decimal: true,
            )
          : TextInputType.text,
      decoration: InputDecoration(
        labelText: field.label,
      ),
    );
  }

  Widget _buildSelectField(
    ContractField field,
  ) {
    return DropdownButtonFormField<String>(
      initialValue: _selectedContractTerm,
      decoration: InputDecoration(
        labelText: field.label,
      ),
      items: field.options
          .map(
            (option) => DropdownMenuItem<String>(
              value: option.value,
              child: Text(option.label),
            ),
          )
          .toList(),
      onChanged: (value) {
        setState(() {
          _selectedContractTerm = value;
        });
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Create Contract'),
        backgroundColor: AppColors.cream,
        foregroundColor: AppColors.ink,
        elevation: 0,
      ),
      body: _buildBody(),
    );
  }

  Widget _buildBody() {
    if (_isLoadingTemplate) {
      return const Center(
        child: CircularProgressIndicator(),
      );
    }

    final template = _template;

    if (template == null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(
                Icons.error_outline,
                size: 48,
                color: AppColors.riskHigh,
              ),
              const SizedBox(height: 16),
              Text(
                _errorText ??
                    'Không thể tải mẫu hợp đồng.',
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 16),
              OutlinedButton(
                onPressed: _loadTemplate,
                child: const Text('Try again'),
              ),
            ],
          ),
        ),
      );
    }

    return SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment:
              CrossAxisAlignment.stretch,
          children: [
            Text(
              template.name,
              style: const TextStyle(
                fontSize: 22,
                fontWeight: FontWeight.w700,
                color: AppColors.ink,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              template.description,
              style: const TextStyle(
                fontSize: 13,
                color: AppColors.inkMuted,
              ),
            ),
            const SizedBox(height: 24),

            if (_errorText != null) ...[
              _buildErrorBanner(_errorText!),
              const SizedBox(height: 16),
            ],

            ...template.fields.map(
              (field) => Padding(
                padding:
                    const EdgeInsets.only(bottom: 16),
                child: _buildField(field),
              ),
            ),

            const SizedBox(height: 8),

            ElevatedButton(
              onPressed:
                  _isGenerating ? null : _generateContract,
              child: _isGenerating
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        valueColor:
                            AlwaysStoppedAnimation<Color>(
                          Colors.white,
                        ),
                      ),
                    )
                  : const Text('Generate Contract'),
            ),

            const SizedBox(height: 16),

            const Text(
              'Bản nháp được tạo để người dùng rà soát trước khi sử dụng.',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 11,
                color: AppColors.inkMuted,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildErrorBanner(String message) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppColors.riskHigh.withValues(
          alpha: 0.08,
        ),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(
          color: AppColors.riskHigh.withValues(
            alpha: 0.3,
          ),
        ),
      ),
      child: Row(
        children: [
          const Icon(
            Icons.error_outline,
            size: 18,
            color: AppColors.riskHigh,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              message,
              style: const TextStyle(
                fontSize: 12,
                color: AppColors.riskHigh,
              ),
            ),
          ),
        ],
      ),
    );
  }
}