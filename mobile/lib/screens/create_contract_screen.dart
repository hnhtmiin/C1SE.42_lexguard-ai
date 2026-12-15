import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../services/contract_service.dart';
import '../theme/app_theme.dart';
import 'create_contract_result_screen.dart';

class CreateContractScreen extends StatefulWidget {
  const CreateContractScreen({super.key});

  @override
  State<CreateContractScreen> createState() => _CreateContractScreenState();
}

class _CreateContractScreenState extends State<CreateContractScreen> {
  final ContractService _contractService = ContractService();

  final Map<String, TextEditingController> _controllers = {};
  final Map<String, String?> _selectedValues = {};

  ContractTemplate? _template;

  String _contractType = 'labor';

  bool _isLoadingTemplate = true;
  bool _isGenerating = false;
  bool _useProbation = false;

  String? _errorText;

  static const Map<String, String> _fieldLabels = {
    // Labor - Employer
    'employer_name': 'Employer Name',
    'employer_address': 'Employer Address',
    'employer_phone': 'Employer Phone Number',
    'employer_representative': 'Employer Representative',
    'employer_representative_title': 'Representative Position',

    // Labor - Employee
    'employee_name': 'Employee Full Name',
    'employee_dob': 'Date of Birth',
    'employee_gender': 'Gender',
    'employee_address': 'Employee Address',
    'employee_phone': 'Employee Phone Number',
    'employee_id_number': 'Personal ID Number',

    // Labor - Job
    'job_title': 'Job Title',
    'job_description': 'Job Description',
    'work_location': 'Work Location',

    // Labor - Contract terms
    'contract_term': 'Contract Term',
    'start_date': 'Start Date',
    'end_date': 'End Date',
    'probation_days': 'Probation Period (Days)',

    // Labor - Salary
    'salary': 'Monthly Salary (VND)',
    'salary_payment_method': 'Salary Payment Method',
    'salary_payment_period': 'Salary Payment Schedule',
    'salary_allowances': 'Salary Allowances',
    'salary_review_policy': 'Salary Review Policy',

    // Labor - Working conditions
    'working_hours': 'Working Hours',
    'rest_period': 'Rest Period',
    'protective_equipment': 'Work Equipment and Safety',

    // Lease - Lessor
    'lessor_name': 'Landlord Name',
    'lessor_address': 'Landlord Address',
    'lessor_phone': 'Landlord Phone Number',
    'lessor_id_number': 'Landlord ID Number',
    'lessor_representative': 'Landlord Representative',

    // Lease - Lessee
    'lessee_name': 'Tenant Name',
    'lessee_address': 'Tenant Address',
    'lessee_phone': 'Tenant Phone Number',
    'lessee_id_number': 'Tenant ID Number',
    'lessee_representative': 'Tenant Representative',

    // Lease - Property
    'property_address': 'Rental Property Address',
    'property_description': 'Property Description',

    // Lease - Term and handover
    'lease_term_type': 'Lease Term',
    'lease_start_date': 'Lease Start Date',
    'lease_end_date': 'Lease End Date',
    'handover_date': 'Handover Date',

    // Lease - Payment
    'rent_amount': 'Rent Amount (VND)',
    'rent_payment_cycle': 'Payment Cycle',
    'rent_payment_due': 'Payment Due Date / Schedule',
    'rent_payment_method': 'Rent Payment Method',

    // Lease - Deposit
    'deposit_amount': 'Security Deposit (VND)',
    'deposit_refund_terms': 'Deposit Refund Terms',

    // Lease - Other terms
    'utilities_and_service_fees': 'Utilities and Service Fees',
    'handover_condition': 'Property Handover Condition',
    'special_agreements': 'Special Agreements',
    'signing_date': 'Signing Date',
    'effective_date': 'Effective Date',
  };

  static const Map<String, String> _optionLabels = {
    'male': 'Male',
    'female': 'Female',
    'other': 'Other',

    'fixed': 'Fixed Term',
    'indefinite': 'Indefinite Term',
    'infinite': 'Indefinite Term',

    'cash': 'Cash',
    'bank_transfer': 'Bank Transfer',

    // Labor payment periods
    'month': 'Monthly',
    'week': 'Weekly',
    'day': 'Daily',
    'hour': 'Hourly',

    // Lease payment cycles
    'monthly': 'Monthly',
    'quarterly': 'Quarterly',
    'six_months': 'Every Six Months',
    'yearly': 'Yearly',

    'custom': 'Other Agreement',

    // Other payment methods
    'nam': 'Male',
    'nữ': 'Female',
    'khác': 'Other',

    'có thời hạn': 'Fixed Term',
    'không xác định thời hạn': 'Indefinite Term',

    'tiền mặt': 'Cash',
    'chuyển khoản': 'Bank Transfer',

    'hằng tháng': 'Monthly',
    'hàng tháng': 'Monthly',
    'hằng quý': 'Quarterly',
    'hàng quý': 'Quarterly',
    '06 tháng': 'Every Six Months',
    '6 tháng': 'Every Six Months',
    'hằng năm': 'Yearly',
    'hàng năm': 'Yearly',
    'tùy chỉnh': 'Other Agreement',
  };

  @override
  void initState() {
    super.initState();
    _loadTemplate();
  }

  @override
  void dispose() {
    _disposeControllers();
    super.dispose();
  }

  void _disposeControllers() {
    for (final controller in _controllers.values) {
      controller.dispose();
    }
    _controllers.clear();
  }

  String _fieldLabel(ContractField field) {
    return _fieldLabels[field.key] ?? field.label;
  }

  String _optionLabel(ContractFieldOption option) {
    final value = option.value.trim().toLowerCase();
    final label = option.label.trim().toLowerCase();

    return _optionLabels[value] ?? _optionLabels[label] ?? option.label;
  }

  Future<void> _changeContractType(String? value) async {
    if (value == null ||
        value == _contractType ||
        _isLoadingTemplate ||
        _isGenerating) {
      return;
    }

    _disposeControllers();

    setState(() {
      _contractType = value;
      _template = null;
      _selectedValues.clear();
      _useProbation = false;
      _errorText = null;
    });

    await _loadTemplate();
  }

  Future<void> _loadTemplate() async {
    setState(() {
      _isLoadingTemplate = true;
      _errorText = null;
    });

    try {
      final templates = await _contractService.getTemplates(
        contractType: _contractType,
      );

      if (!mounted) return;

      if (templates.isEmpty) {
        setState(() {
          _errorText = _contractType == 'labor'
              ? 'No employment contract template was found.'
              : 'No residential lease template was found.';
          _isLoadingTemplate = false;
        });
        return;
      }

      final template = templates.first;

      if (template.contractType != _contractType) {
        setState(() {
          _errorText =
              'The template contract type does not match your selection.';
          _isLoadingTemplate = false;
        });
        return;
      }

      for (final field in template.fields) {
        if (field.type != 'select') {
          _controllers.putIfAbsent(
            field.key,
            () => TextEditingController(),
          );
        }
      }

      setState(() {
        _template = template;
        _isLoadingTemplate = false;
      });
    } on ApiException catch (error) {
      if (!mounted) return;

      setState(() {
        _errorText = error.message;
        _isLoadingTemplate = false;
      });
    } catch (_) {
      if (!mounted) return;

      setState(() {
        _errorText = 'Unable to load the contract template.';
        _isLoadingTemplate = false;
      });
    }
  }

  bool _hasPositiveDeposit() {
    final value = _controllers['deposit_amount']?.text.trim() ?? '';
    final amount = num.tryParse(value);
    return amount != null && amount > 0;
  }

  bool _isFieldVisible(ContractField field) {
    if (field.key == 'end_date') {
      return _selectedValues['contract_term'] == 'fixed';
    }

    if (field.key == 'probation_days') {
      return _useProbation;
    }

    if (field.key == 'lease_end_date') {
      return _selectedValues['lease_term_type'] == 'fixed';
    }

    if (field.key == 'deposit_refund_terms') {
      return _hasPositiveDeposit();
    }

    return true;
  }

  Future<void> _pickDate(ContractField field) async {
    final controller = _controllers[field.key];

    if (controller == null) return;

    final existing = DateTime.tryParse(controller.text);
    final now = DateTime.now();

    final initialDate = existing ??
        DateTime(
          now.year - 20,
          now.month,
          now.day,
        );

    final picked = await showDatePicker(
      context: context,
      initialDate: initialDate,
      firstDate: DateTime(1900),
      lastDate: DateTime(2100),
    );

    if (picked == null) return;

    controller.text = '${picked.year.toString().padLeft(4, '0')}-'
        '${picked.month.toString().padLeft(2, '0')}-'
        '${picked.day.toString().padLeft(2, '0')}';

    if (mounted) setState(() {});
  }

  String? _validateField(ContractField field) {
    if (!_isFieldVisible(field)) return null;

    final label = _fieldLabel(field);

    if (field.type == 'select') {
      final value = _selectedValues[field.key];

      if (field.required && (value == null || value.isEmpty)) {
        return 'Please select $label.';
      }

      return null;
    }

    if (field.type == 'select_or_text') {
      final selected = _selectedValues[field.key];

      if (selected == null || selected.isEmpty) {
        return 'Please select $label.';
      }

      if (selected == 'custom' &&
          (_controllers[field.key]?.text.trim().isEmpty ?? true)) {
        return 'Please enter ${label.toLowerCase()}.';
      }

      return null;
    }

    final controller = _controllers[field.key];

    if (controller == null) return null;

    final value = controller.text.trim();

    final isConditionallyRequired = (field.key == 'end_date' &&
            _selectedValues['contract_term'] == 'fixed') ||
        (field.key == 'probation_days' && _useProbation) ||
        (field.key == 'lease_end_date' &&
            _selectedValues['lease_term_type'] == 'fixed') ||
        (field.key == 'deposit_refund_terms' && _hasPositiveDeposit());

    final isRequired = field.key == 'deposit_refund_terms'
        ? isConditionallyRequired
        : field.required || isConditionallyRequired;

    if (isRequired && value.isEmpty) {
      return 'Please enter $label.';
    }

    if (value.isEmpty) return null;

    if (field.type == 'number') {
      final number = num.tryParse(value);

      if (number == null) {
        return '$label must be a valid number.';
      }

      if (field.key == 'probation_days' && number % 1 != 0) {
        return '$label must be a whole number.';
      }

      if (field.min != null && number < field.min!) {
        return '$label must be greater than or equal to ${field.min}.';
      }

      if (field.max != null && number > field.max!) {
        return '$label must be less than or equal to ${field.max}.';
      }
    }

    if (field.maxLength != null && value.length > field.maxLength!) {
      return '$label must not exceed ${field.maxLength} characters.';
    }

    if (field.type == 'date' && DateTime.tryParse(value) == null) {
      return 'Please enter a valid $label.';
    }

    return null;
  }

  DateTime _addMonths(DateTime date, int months) {
    final monthIndex = date.month - 1 + months;
    final year = date.year + monthIndex ~/ 12;
    final month = monthIndex % 12 + 1;

    final lastDay = DateTime(
      year,
      month + 1,
      0,
    ).day;

    return DateTime(
      year,
      month,
      date.day > lastDay ? lastDay : date.day,
    );
  }

  String? _validateDateRelationship() {
    if (_contractType == 'labor') {
      final term = _selectedValues['contract_term'];

      final startText = _controllers['start_date']?.text.trim() ?? '';

      final startDate = DateTime.tryParse(startText);

      if (startDate == null) return null;

      if (term == 'fixed') {
        final endText = _controllers['end_date']?.text.trim() ?? '';

        final endDate = DateTime.tryParse(endText);

        if (endDate == null) return null;

        if (!endDate.isAfter(startDate)) {
          return 'The contract end date must be after the start date.';
        }

        if (endDate.isAfter(_addMonths(startDate, 36))) {
          return 'The default contract term must not exceed 36 months. '
              'Exceptions require separate legal review.';
        }
      }

      return null;
    }

    if (_contractType == 'lease') {
      final term = _selectedValues['lease_term_type'];

      final startText = _controllers['lease_start_date']?.text.trim() ?? '';

      final startDate = DateTime.tryParse(startText);

      if (startDate == null || term != 'fixed') {
        return null;
      }

      final endText = _controllers['lease_end_date']?.text.trim() ?? '';

      final endDate = DateTime.tryParse(endText);

      if (endDate == null) return null;

      if (!endDate.isAfter(startDate)) {
        return 'The lease end date must be after the lease start date.';
      }
    }

    return null;
  }

  Future<void> _generateContract() async {
    final template = _template;

    if (template == null || _isGenerating) return;

    for (final field in template.fields) {
      final error = _validateField(field);

      if (error != null) {
        setState(() {
          _errorText = error;
        });
        return;
      }
    }

    final dateError = _validateDateRelationship();

    if (dateError != null) {
      setState(() {
        _errorText = dateError;
      });
      return;
    }

    setState(() {
      _errorText = null;
      _isGenerating = true;
    });

    try {
      final data = <String, dynamic>{};

      for (final field in template.fields) {
        if (!_isFieldVisible(field)) continue;

        if (field.type == 'select') {
          final selected = _selectedValues[field.key];

          if (selected != null && selected.isNotEmpty) {
            data[field.key] = selected;
          }

          continue;
        }

        if (field.type == 'select_or_text') {
          final selected = _selectedValues[field.key];

          if (selected == 'custom') {
            final customValue = _controllers[field.key]?.text.trim() ?? '';

            if (customValue.isNotEmpty) {
              data[field.key] = customValue;
            }
          } else if (selected != null) {
            data[field.key] = selected;
          }

          continue;
        }

        final value = _controllers[field.key]?.text.trim() ?? '';

        if (value.isEmpty) continue;

        if (field.type == 'number') {
          data[field.key] = num.parse(value);
        } else {
          data[field.key] = value;
        }
      }

      if (_contractType == 'labor' &&
          _selectedValues['contract_term'] == 'indefinite') {
        data.remove('end_date');
      }

      if (_contractType == 'labor' && !_useProbation) {
        data.remove('probation_days');
      }

      if (_contractType == 'lease' &&
          _selectedValues['lease_term_type'] == 'indefinite') {
        data.remove('lease_end_date');
      }

      if (_contractType == 'lease' && !_hasPositiveDeposit()) {
        data.remove('deposit_refund_terms');
      }

      final result = await _contractService.generateContract(
        templateId: template.id,
        contractType: template.contractType,
        data: data,
      );

      if (!mounted) return;

      final accessToken = ApiClient.accessToken;

      if (accessToken == null || accessToken.isEmpty) {
        throw const ApiException(
          statusCode: 401,
          message: 'Your session has expired. Please sign in again.',
        );
      }

      // Generate chỉ tạo nội dung hợp đồng.
      // Chuyển thẳng sang màn kết quả, chưa tạo AnalysisSession.
      await Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) => CreateContractResultScreen(
            result: result,
            accessToken: accessToken,
          ),
        ),
      );
    } on ApiException catch (error) {
      if (!mounted) return;

      setState(() {
        _errorText = error.message;
      });
    } catch (_) {
      if (!mounted) return;

      setState(() {
        _errorText = 'Unable to generate the contract. Please try again.';
      });
    } finally {
      if (mounted) {
        setState(() {
          _isGenerating = false;
        });
      }
    }
  }

  Widget _buildField(ContractField field) {
    if (field.type == 'select') {
      return _buildSelectField(field);
    }

    if (field.type == 'select_or_text') {
      return _buildSelectOrTextField(field);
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
          labelText: _fieldLabel(field),
          hintText: 'YYYY-MM-DD',
          suffixIcon: const Icon(
            Icons.calendar_today_outlined,
          ),
        ),
      );
    }

    final isMultiline = field.type == 'textarea';

    return TextFormField(
      controller: controller,
      maxLength: field.maxLength,
      minLines: isMultiline ? 3 : 1,
      maxLines: isMultiline ? 6 : 1,
      keyboardType: field.type == 'number'
          ? const TextInputType.numberWithOptions(
              decimal: true,
            )
          : isMultiline
              ? TextInputType.multiline
              : TextInputType.text,
      onChanged: field.key == 'deposit_amount'
          ? (_) {
              if (mounted) setState(() {});
            }
          : null,
      decoration: InputDecoration(
        labelText: _fieldLabel(field),
      ),
    );
  }

  Widget _buildSelectField(ContractField field) {
    return DropdownButtonFormField<String>(
      key: ValueKey('${_contractType}_${field.key}'),
      initialValue: _selectedValues[field.key],
      decoration: InputDecoration(
        labelText: _fieldLabel(field),
      ),
      items: field.options
          .map(
            (option) => DropdownMenuItem<String>(
              value: option.value,
              child: Text(_optionLabel(option)),
            ),
          )
          .toList(),
      onChanged: (value) {
        setState(() {
          _selectedValues[field.key] = value;

          if (field.key == 'contract_term' && value != 'fixed') {
            _controllers['end_date']?.clear();
          }

          if (field.key == 'lease_term_type' && value != 'fixed') {
            _controllers['lease_end_date']?.clear();
          }
        });
      },
    );
  }

  Widget _buildSelectOrTextField(ContractField field) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        DropdownButtonFormField<String>(
          key: ValueKey('${_contractType}_${field.key}'),
          initialValue: _selectedValues[field.key],
          decoration: InputDecoration(
            labelText: _fieldLabel(field),
          ),
          items: field.options
              .map(
                (option) => DropdownMenuItem<String>(
                  value: option.value,
                  child: Text(_optionLabel(option)),
                ),
              )
              .toList(),
          onChanged: (value) {
            setState(() {
              _selectedValues[field.key] = value;

              if (value != 'custom') {
                _controllers[field.key]?.clear();
              }
            });
          },
        ),
        if (_selectedValues[field.key] == 'custom') ...[
          const SizedBox(height: 12),
          TextFormField(
            controller: _controllers[field.key],
            maxLength: field.maxLength,
            decoration: const InputDecoration(
              labelText: 'Enter a custom value',
            ),
          ),
        ],
      ],
    );
  }

  String? _sectionTitle(String key) {
    if (_contractType == 'labor') {
      if (key == 'employer_name') {
        return 'A. Employer Information';
      }

      if (key == 'employee_name') {
        return 'B. Employee Information';
      }

      if (key == 'job_title') {
        return 'C. Job Information';
      }

      if (key == 'contract_term') {
        return 'D. Contract Term and Probation';
      }

      if (key == 'salary') {
        return 'E. Salary and Benefits';
      }

      if (key == 'working_hours') {
        return 'F. Working Conditions';
      }

      return null;
    }

    if (_contractType == 'lease') {
      if (key == 'lessor_name') {
        return 'A. Landlord Information';
      }

      if (key == 'lessee_name') {
        return 'B. Tenant Information';
      }

      if (key == 'property_address') {
        return 'C. Rental Property Information';
      }

      if (key == 'lease_term_type') {
        return 'D. Lease Term and Handover';
      }

      if (key == 'rent_amount') {
        return 'E. Rent and Payment';
      }

      if (key == 'deposit_amount') {
        return 'F. Security Deposit';
      }

      if (key == 'utilities_and_service_fees') {
        return 'G. Utilities and Handover Condition';
      }

      if (key == 'signing_date') {
        return 'H. Signing and Effective Dates';
      }
    }

    return null;
  }

  Widget _buildContractTypeSelector() {
    return Padding(
      padding: const EdgeInsets.fromLTRB(24, 16, 24, 8),
      child: DropdownButtonFormField<String>(
        initialValue: _contractType,
        decoration: const InputDecoration(
          labelText: 'Contract Type',
          border: OutlineInputBorder(),
        ),
        items: const [
          DropdownMenuItem(
            value: 'labor',
            child: Text('Employment Contract'),
          ),
          DropdownMenuItem(
            value: 'lease',
            child: Text('Residential Lease Agreement'),
          ),
        ],
        onChanged:
            _isLoadingTemplate || _isGenerating ? null : _changeContractType,
      ),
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
      body: Column(
        children: [
          _buildContractTypeSelector(),
          Expanded(
            child: _buildBody(),
          ),
        ],
      ),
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
                _errorText ?? 'Unable to load the contract template.',
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 16),
              OutlinedButton(
                onPressed: _loadTemplate,
                child: const Text('Try Again'),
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
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              _contractType == 'labor'
                  ? 'Employment Contract'
                  : 'Residential Lease Agreement',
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
            ...template.fields.expand((field) {
              final widgets = <Widget>[];

              final section = _sectionTitle(field.key);

              if (section != null) {
                widgets.add(
                  Padding(
                    padding: const EdgeInsets.only(
                      top: 12,
                      bottom: 12,
                    ),
                    child: Text(
                      section,
                      style: const TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: AppColors.ink,
                      ),
                    ),
                  ),
                );
              }

              if (field.key == 'probation_days') {
                widgets.add(
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text(
                      'Include a probation period',
                    ),
                    value: _useProbation,
                    onChanged: (value) {
                      setState(() {
                        _useProbation = value;

                        if (!value) {
                          _controllers['probation_days']?.clear();
                        }
                      });
                    },
                  ),
                );
              }

              if (_isFieldVisible(field)) {
                widgets.add(
                  Padding(
                    padding: const EdgeInsets.only(
                      bottom: 16,
                    ),
                    child: _buildField(field),
                  ),
                );
              }

              return widgets;
            }),
            const SizedBox(height: 8),
            ElevatedButton(
              onPressed: _isGenerating ? null : _generateContract,
              child: _isGenerating
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        valueColor: AlwaysStoppedAnimation<Color>(
                          Colors.white,
                        ),
                      ),
                    )
                  : const Text('Generate Contract'),
            ),
            const SizedBox(height: 16),
            const Text(
              'This draft can be reviewed and edited before use.',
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
