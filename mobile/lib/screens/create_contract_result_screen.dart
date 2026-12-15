import 'package:flutter/material.dart';
import 'package:file_saver/file_saver.dart';

import '../config/api_config.dart';
import '../services/analysis_service.dart';
import '../services/api_client.dart';
import '../services/contract_service.dart';
import '../theme/app_theme.dart';
import 'analyzing_screen.dart';
import 'home_screen.dart';

class CreateContractResultScreen extends StatefulWidget {
  final GenerateContractResult result;
  final String accessToken;

  const CreateContractResultScreen({
    super.key,
    required this.result,
    required this.accessToken,
  });

  @override
  State<CreateContractResultScreen> createState() =>
      _CreateContractResultScreenState();
}

class _CreateContractResultScreenState
    extends State<CreateContractResultScreen> {
  final ApiClient _apiClient = const ApiClient();
  final AnalysisService _analysisService = const AnalysisService();

  bool _isExporting = false;
  bool _isCheckingRisks = false;

  // Giữ session đã tạo để không tạo session mới khi thử lại.
  String? _pendingSessionId;

  Future<void> _exportPdf() async {
    if (_isExporting || _isCheckingRisks) return;

    setState(() {
      _isExporting = true;
    });

    try {
      // Gọi backend để tạo PDF.
      final pdfBytes = await _apiClient.postBytes(
        ApiConfig.exportContractPdf,
        accessToken: widget.accessToken,
        body: {
          'contract_type': widget.result.contractType,
          'text': widget.result.text,
        },
      );

      if (pdfBytes.isEmpty) {
        throw const ApiException(
          message: 'Server trả về file PDF trống.',
        );
      }

      // Tạo tên file duy nhất.
      final timestamp = DateTime.now().microsecondsSinceEpoch;
      final contractType = widget.result.contractType;

      final fileName = 'lexguard_${contractType}_$timestamp';

      // Lưu trực tiếp vào Download/LexGuard trên thiết bị Android.
      final savedUri = await FileSaver.instance.saveToDownloads(
        name: fileName,
        bytes: pdfBytes,
        fileExtension: 'pdf',
        mimeType: MimeType.pdf,
        subfolder: 'LexGuard',
      );

      if (savedUri == null || savedUri.isEmpty) {
        throw Exception('Không thể lưu file PDF vào thiết bị.');
      }

      if (!mounted) return;

      // Thông báo lưu thành công.
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Xuất PDF thành công! File đã được lưu trong Download/LexGuard.',
          ),
          duration: Duration(seconds: 3),
        ),
      );

      // Quay về Home.
      _goHome();
    } on ApiException catch (error) {
      _showError(error.message);
    } catch (error) {
      _showError('Không thể xuất PDF: $error');
    } finally {
      if (mounted) {
        setState(() {
          _isExporting = false;
        });
      }
    }
  }

  Future<void> _checkForRisks() async {
    if (_isCheckingRisks || _isExporting) return;

    if (widget.result.text.trim().isEmpty) {
      _showError('Nội dung hợp đồng không được để trống.');
      return;
    }

    setState(() {
      _isCheckingRisks = true;
    });

    try {
      // Chỉ tạo session nếu chưa có session từ lần nhấn trước.
      _pendingSessionId ??= await _analysisService.createGeneratedDraft(
        accessToken: widget.accessToken,
        contractType: widget.result.contractType,
        text: widget.result.text,
      );

      final sessionId = _pendingSessionId!;

      // Nếu lần trước khởi động phân tích thất bại,
      // lần này tiếp tục dùng session đã tạo.
      await _analysisService.startAnalysis(
        accessToken: widget.accessToken,
        sessionId: sessionId,
      );

      if (!mounted) return;

      final contractTitle = widget.result.contractType == 'labor'
          ? 'Labor Contract'
          : 'Lease Agreement';

      Navigator.of(context).pushReplacement(
        MaterialPageRoute<void>(
          builder: (_) => AnalyzingScreen(
            sessionId: sessionId,
            accessToken: widget.accessToken,
            contractTitle: contractTitle,
          ),
        ),
      );
    } on ApiException catch (error) {
      _showError(error.message);
    } catch (error) {
      _showError('Không thể bắt đầu phân tích: $error');
    } finally {
      if (mounted) {
        setState(() {
          _isCheckingRisks = false;
        });
      }
    }
  }

  void _goHome() {
    Navigator.of(context).pushAndRemoveUntil<void>(
      MaterialPageRoute<void>(
        builder: (_) => const HomeScreen(),
      ),
      (route) => false,
    );
  }

  void _showError(String message) {
    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: AppColors.riskHigh,
      ),
    );
  }

  String get _contractTitle {
    switch (widget.result.contractType) {
      case 'labor':
        return 'Labor Contract';
      case 'lease':
        return 'Lease Agreement';
      default:
        return 'Contract Preview';
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Contract Preview'),
        backgroundColor: AppColors.cream,
        foregroundColor: AppColors.ink,
        elevation: 0,
      ),
      body: SafeArea(
        child: Column(
          children: [
            _buildHeader(),
            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(
                  24,
                  8,
                  24,
                  24,
                ),
                child: Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(20),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(
                      color: AppColors.border,
                    ),
                  ),
                  child: SelectableText(
                    widget.result.text,
                    style: const TextStyle(
                      fontSize: 14,
                      height: 1.6,
                      color: AppColors.ink,
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
      bottomNavigationBar: SafeArea(
        minimum: const EdgeInsets.fromLTRB(
          24,
          8,
          24,
          16,
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                onPressed: _isExporting || _isCheckingRisks ? null : _exportPdf,
                icon: _isExporting
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          valueColor: AlwaysStoppedAnimation<Color>(
                            Colors.white,
                          ),
                        ),
                      )
                    : const Icon(Icons.picture_as_pdf),
                label: Text(
                  _isExporting
                      ? 'Exporting PDF...'
                      : 'Export PDF & Back to Home',
                ),
              ),
            ),
            const SizedBox(height: 10),
            SizedBox(
              width: double.infinity,
              child: OutlinedButton.icon(
                onPressed:
                    _isCheckingRisks || _isExporting ? null : _checkForRisks,
                icon: _isCheckingRisks
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                        ),
                      )
                    : const Icon(Icons.shield_outlined),
                label: Text(
                  _isCheckingRisks
                      ? 'Starting Risk Analysis...'
                      : 'Check for Risks',
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildHeader() {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.fromLTRB(
        24,
        8,
        24,
        16,
      ),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.riskLow.withValues(
          alpha: 0.08,
        ),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: AppColors.riskLow.withValues(
            alpha: 0.25,
          ),
        ),
      ),
      child: Row(
        children: [
          const Icon(
            Icons.check_circle_outline,
            color: AppColors.riskLow,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Contract generated successfully',
                  style: TextStyle(
                    fontWeight: FontWeight.w700,
                    color: AppColors.ink,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  _contractTitle,
                  style: const TextStyle(
                    fontSize: 12,
                    color: AppColors.inkMuted,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
