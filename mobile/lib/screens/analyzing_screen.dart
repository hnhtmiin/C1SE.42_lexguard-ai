import 'dart:async';

import 'package:flutter/material.dart';

import '../services/analysis_service.dart';
import 'risk_analysis_screen.dart';

class AnalyzingScreen extends StatefulWidget {
  final String contractTitle;

  /// Phiên phân tích thật (do màn Review khởi động) — màn này poll
  /// GET /api/analysis/{session_id} cho tới khi có kết quả rồi mở
  /// RiskAnalysisScreen.
  final String sessionId;
  final String accessToken;

  const AnalyzingScreen({
    super.key,
    required this.sessionId,
    required this.accessToken,
    this.contractTitle = 'Labor contract, ABC Co.',
  });

  @override
  State<AnalyzingScreen> createState() => _AnalyzingScreenState();
}

class _AnalyzingScreenState extends State<AnalyzingScreen>
    with SingleTickerProviderStateMixin {
  int _currentStep = 1; // 1: Text extracted, 2: Splitting, 3: RAG, 4: Risk
  Timer? _stepTimer;

  final AnalysisService _analysisService = const AnalysisService();

  @override
  void initState() {
    super.initState();
    _startPolling();
  }

  // Backend chạy GraphRAG bằng BackgroundTask (~30s) nên phải hỏi lại
  // GET /api/analysis/{session_id} cho tới khi status không còn "analyzing".
  void _startPolling() {
    _stepTimer = Timer.periodic(const Duration(seconds: 3), (timer) async {
      try {
        final result = await _analysisService.getAnalysis(
          accessToken: widget.accessToken,
          sessionId: widget.sessionId,
        );

        if (result.isAnalyzing) {
          if (mounted) {
            setState(() => _currentStep = 3);
          }
          return;
        }

        timer.cancel();

        if (!mounted) {
          return;
        }

        if (result.isFailed) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(
                result.error?.message ?? 'Phân tích thất bại. Hãy thử lại.',
              ),
            ),
          );
          Navigator.pop(context);
          return;
        }

        Navigator.pushReplacement(
          context,
          MaterialPageRoute(
            builder: (context) => RiskAnalysisScreen(
              result: result,
              accessToken: widget.accessToken,
            ),
          ),
        );
      } catch (e) {
        timer.cancel();

        if (!mounted) {
          return;
        }

        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Không lấy được kết quả phân tích: $e')),
        );
        Navigator.pop(context);
      }
    });
  }

  @override
  void dispose() {
    _stepTimer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF7F5F0),
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(
            Icons.arrow_back_ios,
            color: Color(0xFF151E32),
          ),
          onPressed: () => Navigator.pop(context),
        ),
        title: Text(
          widget.contractTitle,
          style: const TextStyle(
            color: Color(0xFF151E32),
            fontSize: 16,
            fontWeight: FontWeight.bold,
          ),
        ),
      ),
      body: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 24.0),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Stack(
              alignment: Alignment.center,
              children: [
                const SizedBox(
                  width: 110,
                  height: 110,
                  child: CircularProgressIndicator(
                    valueColor: AlwaysStoppedAnimation<Color>(
                      Color(0xFFD4A373),
                    ),
                    backgroundColor: Color(0xFFEAE5DC),
                    strokeWidth: 3.5,
                  ),
                ),
                Container(
                  width: 80,
                  height: 80,
                  decoration: const BoxDecoration(
                    color: Color(0xFFEFECE5),
                    shape: BoxShape.circle,
                  ),
                  child: const Center(
                    child: Icon(
                      Icons.balance,
                      color: Color(0xFFD4A373),
                      size: 32,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 32),
            const Text(
              'Analyzing your contract...',
              style: TextStyle(
                color: Color(0xFF151E32),
                fontSize: 20,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 12),
            const Text(
              'Splitting into clauses, retrieving the relevant law, and checking each one for risk. This usually takes under a minute.',
              textAlign: TextAlign.center,
              style: TextStyle(
                color: Color(0xFF7A7062),
                fontSize: 13,
                height: 1.4,
              ),
            ),
            const SizedBox(height: 40),
            _buildStepItem(
              title: 'Text extracted',
              status: _getStepStatus(1),
            ),
            const SizedBox(height: 16),
            _buildStepItem(
              title: 'Splitting into clauses',
              status: _getStepStatus(2),
            ),
            const SizedBox(height: 16),
            _buildStepItem(
              title: 'Retrieving relevant law (RAG)',
              status: _getStepStatus(3),
            ),
            const SizedBox(height: 16),
            _buildStepItem(
              title: 'Classifying risk per clause',
              status: _getStepStatus(4),
            ),
            const SizedBox(height: 48),
            const Text(
              "You can leave this screen — we'll notify you when it's done",
              style: TextStyle(
                color: Color(0xFF9E9484),
                fontSize: 12,
              ),
            ),
          ],
        ),
      ),
    );
  }

  // 2 = Đã xong
  // 1 = Đang xử lý
  // 0 = Chờ đến lượt
  int _getStepStatus(int stepIndex) {
    if (_currentStep > stepIndex) return 2;
    if (_currentStep == stepIndex) return 1;
    return 0;
  }

  Widget _buildStepItem({
    required String title,
    required int status,
  }) {
    final bool isCompleted = status == 2;
    final bool isInProgress = status == 1;

    final Color textColor =
        isCompleted || isInProgress
            ? const Color(0xFF151E32)
            : const Color(0xFF9E9484);

    return Row(
      children: [
        Container(
          width: 24,
          height: 24,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            border: Border.all(
              color:
                  isCompleted
                      ? const Color(0xFF4CAF50)
                      : isInProgress
                          ? const Color(0xFFD4A373)
                          : const Color(0xFFD3CFC9),
              width: 1.5,
            ),
            color:
                isCompleted
                    ? const Color(0xFF4CAF50).withValues(alpha: 0.1)
                    : Colors.transparent,
          ),
          child: Center(
            child:
                isCompleted
                    ? const Icon(
                      Icons.check,
                      size: 14,
                      color: Color(0xFF4CAF50),
                    )
                    : isInProgress
                        ? Container(
                          width: 8,
                          height: 8,
                          decoration: const BoxDecoration(
                            shape: BoxShape.circle,
                            color: Color(0xFFD4A373),
                          ),
                        )
                        : null,
          ),
        ),
        const SizedBox(width: 12),
        Text(
          title,
          style: TextStyle(
            color: textColor,
            fontSize: 14,
            fontWeight:
                isCompleted || isInProgress
                    ? FontWeight.bold
                    : FontWeight.normal,
          ),
        ),
      ],
    );
  }
}