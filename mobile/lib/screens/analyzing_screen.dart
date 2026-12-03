import 'dart:async';

import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../services/analysis_service.dart';
import 'analysis_failed_screen.dart';
import 'result_screen.dart';
import 'session_expired_screen.dart';

/// Màn chờ trong lúc backend phân tích hợp đồng.
class AnalyzingScreen extends StatefulWidget {
  final String contractTitle;
  final String sessionId;
  final String accessToken;

  /// Thời gian giữa hai lần kiểm tra trạng thái.
  final int pollingSeconds;

  const AnalyzingScreen({
    super.key,
    required this.sessionId,
    required this.accessToken,
    this.contractTitle = 'Labor contract, ABC Co.',
    this.pollingSeconds = 3,
  });

  @override
  State<AnalyzingScreen> createState() => _AnalyzingScreenState();
}

class _AnalyzingScreenState extends State<AnalyzingScreen> {
  static const _bg = Color(0xFFF4F2EE);
  static const _ink = Color(0xFF1B2D4E);
  static const _gold = Color(0xFFC79A3C);
  static const _muted = Color(0xFF6A6A6A);
  static const _border = Color(0xFFE4DECF);

  static const _maxConsecutiveErrors = 5;

  final _service = const AnalysisService();

  Timer? _timer;
  bool _finished = false;
  int _consecutiveErrors = 0;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _startPolling();
  }

  void _startPolling() {
    _timer?.cancel();

    _pollOnce();

    _timer = Timer.periodic(
      Duration(seconds: widget.pollingSeconds),
      (_) => _pollOnce(),
    );
  }

  /// Chuyển màn một lần duy nhất và dừng polling.
  void _finishWith(Widget screen) {
    if (!mounted || _finished) return;

    _finished = true;
    _timer?.cancel();

    Navigator.of(context).pushReplacement(
      MaterialPageRoute(builder: (_) => screen),
    );
  }

  Future<void> _pollOnce() async {
    if (!mounted || _finished) return;

    try {
      final result = await _service.getAnalysis(
        accessToken: widget.accessToken,
        sessionId: widget.sessionId,
      );

      if (!mounted || _finished) return;

      _consecutiveErrors = 0;

      if (_errorMessage != null) {
        setState(() => _errorMessage = null);
      }

      if (result.isCompleted) {
        _finishWith(
          ResultScreen(
            accessToken: widget.accessToken,
            result: result,
          ),
        );
        return;
      }

      if (result.isFailed) {
        _finishWith(
          AnalysisFailedScreen(
            message: result.error?.message ??
                'Dịch vụ phân tích tạm thời không khả dụng. Vui lòng thử lại.',
          ),
        );
        return;
      }

      // Backend vẫn đang phân tích: tiếp tục polling.
    } on ApiException catch (e) {
      if (!mounted || _finished) return;

      if (e.statusCode == 410 || e.code == 'SESSION_EXPIRED') {
        _finishWith(const SessionExpiredScreen());
        return;
      }

      if (e.statusCode == 404 || e.code == 'NOT_FOUND') {
        _timer?.cancel();
        setState(() {
          _errorMessage = 'Không tìm thấy phiên phân tích.';
        });
        return;
      }

      _registerTransientError(e.message);
    } catch (_) {
      if (!mounted || _finished) return;

      _registerTransientError(
        'Không thể kết nối tới máy chủ.',
      );
    }
  }

  /// Lỗi tạm thời: mất mạng hoặc máy chủ gặp sự cố.
  void _registerTransientError(String message) {
    _consecutiveErrors++;

    if (_consecutiveErrors >= _maxConsecutiveErrors) {
      _timer?.cancel();

      setState(() {
        _errorMessage = message;
      });
    }
  }

  void _retry() {
    setState(() {
      _errorMessage = null;
      _consecutiveErrors = 0;
      _finished = false;
    });

    _startPolling();
  }

  void _goHome() {
    _timer?.cancel();

    final navigator = Navigator.of(context);

    if (navigator.canPop()) {
      navigator.popUntil((route) => route.isFirst);
    } else {
      navigator.pushNamedAndRemoveUntil(
        '/home',
        (route) => false,
      );
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: _bg,
      appBar: AppBar(
        backgroundColor: _bg,
        foregroundColor: _ink,
        elevation: 0,
        title: const Text('Đang phân tích'),
      ),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: _errorMessage == null
                ? _buildWaiting()
                : _buildError(_errorMessage!),
          ),
        ),
      ),
    );
  }

  Widget _buildWaiting() {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Stack(
          alignment: Alignment.center,
          children: [
            const SizedBox(
              width: 110,
              height: 110,
              child: CircularProgressIndicator(
                valueColor: AlwaysStoppedAnimation<Color>(_gold),
                backgroundColor: Color(0xFFEAE5DC),
                strokeWidth: 3.5,
              ),
            ),
            Container(
              width: 78,
              height: 78,
              decoration: const BoxDecoration(
                color: Color(0xFFEFECE5),
                shape: BoxShape.circle,
              ),
              child: const Icon(
                Icons.balance,
                color: _gold,
                size: 32,
              ),
            ),
          ],
        ),
        const SizedBox(height: 28),
        const Text(
          'LexGuard đang phân tích hợp đồng...',
          textAlign: TextAlign.center,
          style: TextStyle(
            color: _ink,
            fontSize: 18,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(height: 8),
        const Text(
          'Thường mất dưới 60 giây. Vui lòng không đóng ứng dụng.',
          textAlign: TextAlign.center,
          style: TextStyle(
            color: _muted,
            fontSize: 13,
            height: 1.4,
          ),
        ),
        const SizedBox(height: 24),
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: _border),
          ),
          child: const Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Các bước đang chạy:',
                style: TextStyle(
                  color: _ink,
                  fontWeight: FontWeight.w600,
                  fontSize: 13,
                ),
              ),
              SizedBox(height: 10),
              _StageLine('Tách hợp đồng thành từng điều khoản'),
              SizedBox(height: 8),
              _StageLine('Tra cứu điều luật liên quan (GraphRAG)'),
              SizedBox(height: 8),
              _StageLine('Đánh giá rủi ro và kiểm chứng trích dẫn'),
            ],
          ),
        ),
        const SizedBox(height: 20),
        const Text(
          'Bạn có thể rời màn này — kết quả vẫn được lưu trong phiên.',
          textAlign: TextAlign.center,
          style: TextStyle(
            color: Color(0xFF9E9484),
            fontSize: 12,
          ),
        ),
      ],
    );
  }

  Widget _buildError(String message) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Icon(
          Icons.wifi_off_rounded,
          size: 44,
          color: Color(0xFFC2583D),
        ),
        const SizedBox(height: 16),
        const Text(
          'Không thể lấy trạng thái phân tích',
          textAlign: TextAlign.center,
          style: TextStyle(
            color: _ink,
            fontSize: 18,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(height: 10),
        Text(
          message,
          textAlign: TextAlign.center,
          style: const TextStyle(
            color: _muted,
            height: 1.4,
          ),
        ),
        const SizedBox(height: 22),
        SizedBox(
          width: double.infinity,
          child: ElevatedButton(
            onPressed: _retry,
            style: ElevatedButton.styleFrom(
              backgroundColor: _ink,
              foregroundColor: Colors.white,
              padding: const EdgeInsets.symmetric(vertical: 15),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
              ),
            ),
            child: const Text('Thử lại'),
          ),
        ),
        const SizedBox(height: 10),
        SizedBox(
          width: double.infinity,
          child: OutlinedButton(
            onPressed: _goHome,
            style: OutlinedButton.styleFrom(
              foregroundColor: _ink,
              side: const BorderSide(
                color: Color(0xFFCFD3DE),
              ),
              padding: const EdgeInsets.symmetric(vertical: 15),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
              ),
            ),
            child: const Text('Về trang chủ'),
          ),
        ),
      ],
    );
  }
}

/// Mô tả công đoạn, không hiển thị tiến độ giả.
class _StageLine extends StatelessWidget {
  const _StageLine(this.text);

  final String text;

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          margin: const EdgeInsets.only(top: 6),
          width: 7,
          height: 7,
          decoration: const BoxDecoration(
            color: Color(0xFFC79A3C),
            shape: BoxShape.circle,
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            text,
            style: const TextStyle(
              color: Color(0xFF5B5B5B),
              fontSize: 13,
            ),
          ),
        ),
      ],
    );
  }
}
