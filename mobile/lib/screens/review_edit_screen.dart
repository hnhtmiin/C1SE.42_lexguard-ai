import 'package:flutter/material.dart';

import '../services/analysis_service.dart';
import '../services/api_client.dart';
import 'analyzing_screen.dart';

class ReviewEditScreen extends StatefulWidget {
  /// Null when this is a newly generated draft.
  /// Non-null for existing Upload/History sessions.
  final String? sessionId;
  final String contractType;
  final String text;
  final String accessToken;
  final List<String> ocrQuality;
  final List<String> ocrFields;

  const ReviewEditScreen({
    super.key,
    this.sessionId,
    this.contractType = 'labor',
    required this.text,
    required this.accessToken,
    this.ocrQuality = const [],
    this.ocrFields = const [],
  });

  @override
  State<ReviewEditScreen> createState() => _ReviewEditScreenState();
}

class _ReviewEditScreenState extends State<ReviewEditScreen> {
  bool _isSubmitting = false;
  String? _generatedSessionId;
  String? _generatedSessionText;
  bool _ocrConfirmed = false;

  bool get _canSubmit =>
      !_isSubmitting && (widget.ocrFields.isEmpty || _ocrConfirmed);

  final AnalysisService _analysisService = const AnalysisService();

  late final TextEditingController _contentController =
      TextEditingController(text: widget.text);

  @override
  void dispose() {
    _contentController.dispose();
    super.dispose();
  }

  /// Update the draft if necessary, start risk analysis,
  /// and navigate to the analyzing screen.
  Future<void> _handleCheckForRisks() async {
    final accessToken = widget.accessToken;

    if (!_canSubmit) return;

    setState(() {
      _isSubmitting = true;
    });

    try {
      final text = _contentController.text;

      if (text.trim().isEmpty) {
        throw const ApiException(
          message: 'Please enter the contract content before analysis.',
        );
      }

      // Generated drafts do not have a session until the user
      // explicitly starts risk analysis.
      final isFirstGeneratedSubmission =
          widget.sessionId == null && _generatedSessionId == null;

      final sessionId = widget.sessionId ??
          _generatedSessionId ??
          await _analysisService.createGeneratedDraft(
            accessToken: accessToken,
            contractType: widget.contractType,
            text: text,
          );

      if (widget.sessionId == null && isFirstGeneratedSubmission) {
        _generatedSessionId = sessionId;
        _generatedSessionText = text;
      }

      // Existing Upload/History session: update only if edited.
      if (widget.sessionId != null && text != widget.text) {
        await _analysisService.updateText(
          accessToken: accessToken,
          sessionId: sessionId,
          text: text,
        );
      } else if (widget.sessionId == null &&
          !isFirstGeneratedSubmission &&
          text != _generatedSessionText) {
        // Retry after a failed analysis start with edited content.
        await _analysisService.updateText(
          accessToken: accessToken,
          sessionId: sessionId,
          text: text,
        );

        _generatedSessionText = text;
      }

      await _analysisService.startAnalysis(
        accessToken: accessToken,
        sessionId: sessionId,
      );

      if (!mounted) return;

      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (context) => AnalyzingScreen(
            sessionId: sessionId,
            accessToken: accessToken,
          ),
        ),
      );
    } on ApiException catch (error) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(error.message)),
      );
    } finally {
      if (mounted) {
        setState(() {
          _isSubmitting = false;
        });
      }
    }
  }

  Widget _buildProgressIndicator() {
    return Padding(
      padding: const EdgeInsets.only(right: 16),
      child: Row(
        children: [
          _buildProgressDot(active: true),
          _buildProgressLine(),
          _buildProgressDot(active: true),
          const SizedBox(width: 4),
          _buildProgressDot(active: false),
          const SizedBox(width: 4),
          _buildProgressDot(active: false),
        ],
      ),
    );
  }

  Widget _buildProgressDot({required bool active}) {
    return Container(
      width: 8,
      height: 8,
      decoration: BoxDecoration(
        color: active ? const Color(0xFF1B2A4A) : Colors.grey.shade400,
        shape: BoxShape.circle,
      ),
    );
  }

  Widget _buildProgressLine() {
    return Container(
      width: 16,
      height: 2,
      color: const Color(0xFF1B2A4A),
    );
  }

  Widget _buildInstructionBanner() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: const Color(0xFFEFECE6),
        border: const Border(
          left: BorderSide(
            color: Color(0xFFC5B358),
            width: 4,
          ),
        ),
        borderRadius: BorderRadius.circular(4),
      ),
      child: Text(
        'Review and edit your contract before proceeding '
        'to risk analysis.',
        style: TextStyle(
          fontSize: 12.5,
          color: Colors.grey.shade800,
          height: 1.4,
        ),
      ),
    );
  }

  Widget _buildContractEditor() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: Colors.grey.shade200,
            blurRadius: 8,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: TextField(
        controller: _contentController,
        onChanged: (_) {
          if (_ocrConfirmed) {
            setState(() => _ocrConfirmed = false);
          }
        },
        maxLines: null,
        style: const TextStyle(
          fontSize: 14,
          color: Colors.black87,
          height: 1.5,
        ),
        decoration: const InputDecoration(
          border: InputBorder.none,
          hintText: 'Your contract content...',
        ),
      ),
    );
  }

  Widget _buildCheckForRisksButton() {
    return SizedBox(
      width: double.infinity,
      child: ElevatedButton(
        style: ElevatedButton.styleFrom(
          backgroundColor: const Color(0xFF1B2A4A),
          padding: const EdgeInsets.symmetric(vertical: 14),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          elevation: 0,
        ),
        onPressed: _canSubmit ? _handleCheckForRisks : null,
        child: _isSubmitting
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
            : const Text(
                'Check for Risks',
                style: TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.bold,
                  fontSize: 14,
                ),
              ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF8F6F0),
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(
            Icons.arrow_back_ios,
            color: Colors.black,
            size: 20,
          ),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text(
          'Review & Edit',
          style: TextStyle(
            color: Colors.black,
            fontWeight: FontWeight.bold,
            fontSize: 18,
          ),
        ),
        actions: [
          _buildProgressIndicator(),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildInstructionBanner(),
            if (widget.ocrQuality.isNotEmpty || widget.ocrFields.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 12),
                child: Text(
                  [
                    if (widget.ocrQuality.isNotEmpty)
                      'Nên chụp lại nếu có thể. ${widget.ocrQuality.join(' ')}',
                    ...widget.ocrFields,
                  ].join('\n'),
                  style: const TextStyle(color: Color(0xFF814913)),
                ),
              ),
            const SizedBox(height: 16),
            _buildContractEditor(),
            if (widget.ocrFields.isNotEmpty)
              CheckboxListTile(
                contentPadding: EdgeInsets.zero,
                title: const Text(
                  'Tôi đã đối chiếu các trường được đánh dấu với bản gốc.',
                ),
                value: _ocrConfirmed,
                onChanged: _isSubmitting
                    ? null
                    : (value) => setState(() => _ocrConfirmed = value ?? false),
              ),
            const SizedBox(height: 32),
            _buildCheckForRisksButton(),
          ],
        ),
      ),
    );
  }
}
