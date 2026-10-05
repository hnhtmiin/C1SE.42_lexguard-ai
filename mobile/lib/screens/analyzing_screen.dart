import 'dart:async';

import 'package:flutter/material.dart';

import '../services/analysis_service.dart';
import '../services/api_client.dart';
import 'analysis_failed_screen.dart';
import 'result_screen.dart';
import 'session_expired_screen.dart';

class AnalyzingScreen extends StatefulWidget {
  const AnalyzingScreen({
    super.key,
    required this.sessionId,
    required this.accessToken,
    this.pollingSeconds = 3,
  });

  final String sessionId;
  final String accessToken;
  final int pollingSeconds;

  @override
  State<AnalyzingScreen> createState() => _AnalyzingScreenState();
}

class _AnalyzingScreenState extends State<AnalyzingScreen> {
  final _service = const AnalysisService();
  Timer? _timer;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _pollOnce();
    _timer = Timer.periodic(
        Duration(seconds: widget.pollingSeconds), (_) => _pollOnce());
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _pollOnce() async {
    if (!mounted) return;
    try {
      final result = await _service.getAnalysis(
        accessToken: widget.accessToken,
        sessionId: widget.sessionId,
      );

      if (!mounted) return;
      if (result.isCompleted) {
        _timer?.cancel();
        Navigator.of(context).pushReplacement(
          MaterialPageRoute(
            builder: (_) => ResultScreen(
              accessToken: widget.accessToken,
              result: result,
            ),
          ),
        );
        return;
      }

      if (result.isFailed) {
        _timer?.cancel();
        Navigator.of(context).pushReplacement(
          MaterialPageRoute(
            builder: (_) => AnalysisFailedScreen(
              message: result.error?.message ??
                  'Dịch vụ phân tích tạm thời không khả dụng.',
            ),
          ),
        );
      }
    } on ApiException catch (e) {
      if (!mounted) return;
      if (e.statusCode == 410 || e.code == 'SESSION_EXPIRED') {
        _timer?.cancel();
        Navigator.of(context).pushReplacement(
          MaterialPageRoute(builder: (_) => const SessionExpiredScreen()),
        );
        return;
      }
    } finally {
      if (mounted && _loading) {
        setState(() => _loading = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF4F2EE),
      body: SafeArea(
        child: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const SizedBox(
                width: 40,
                height: 40,
                child: CircularProgressIndicator(
                  strokeWidth: 3,
                  color: Color(0xFF1B2D4E),
                ),
              ),
              const SizedBox(height: 20),
              const Text(
                'LexGuard is analyzing your contract...',
                style: TextStyle(
                  color: Color(0xFF1B2D4E),
                  fontSize: 18,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                _loading ? 'Đang kết nối...' : 'Vui lòng chờ trong giây lát',
                style: const TextStyle(color: Color(0xFF6A6A6A)),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
