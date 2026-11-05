// Trang chủ (TẠM) — chỉ để kiểm thử luồng:
//   đăng nhập → trang chủ → hỏi về điều khoản (Chat).
//
// TODO(Sprint 1): người phụ trách màn Home thay bằng trang thật
// (quét mới, tạo hợp đồng, danh sách gần đây) khi gộp nhánh.
import 'package:flutter/material.dart';

import '../models/analysis.dart';
import '../theme/app_theme.dart';
import 'analyzing_screen.dart';
import 'chat_screen.dart';
import 'result_screen.dart';
import 'session_expired_screen.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  // Dữ liệu TẠM để mở được màn Chat trước khi luồng
  // upload → analyze → result hoàn thành.
  // Lấy từ backend/tests/seed_chat_test.sql (gắn với tài khoản đang test).
  static const _demoSessionId = '33333333-3333-4333-8333-333333333333';
  static const _demoClauseId = 'f7162e5e-0000-4000-8000-000000000003';

  void _openChat(BuildContext context, String? accessToken) {
    if (!_ensureToken(context, accessToken)) return;

    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => ChatScreen(
          accessToken: accessToken!,
          sessionId: _demoSessionId,
          clauseId: _demoClauseId,
          clauseNo: 3,
          clauseRiskLevel: 'HIGH',
          clauseLabel: 'Thời gian thử việc của người lao động là 90 ngày.',
        ),
      ),
    );
  }

  /// Trả về true nếu có token; nếu không thì nhắc đăng nhập lại.
  bool _ensureToken(BuildContext context, String? accessToken) {
    if (accessToken == null || accessToken.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Chưa có token đăng nhập — hãy đăng nhập lại.'),
        ),
      );
      return false;
    }
    return true;
  }

  void _openAnalyzing(BuildContext context, String? accessToken) {
    if (!_ensureToken(context, accessToken)) return;
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => AnalyzingScreen(
          sessionId: _demoSessionId,
          accessToken: accessToken!,
        ),
      ),
    );
  }

  void _openResult(BuildContext context, String? accessToken) {
    if (!_ensureToken(context, accessToken)) return;
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => ResultScreen(
          accessToken: accessToken!,
          result: _demoResult(),
        ),
      ),
    );
  }

  /// Kết quả GIẢ (lấy nguyên khuôn từ API Contract mục 4.2) để xem trước
  /// màn Result + trích dẫn, không cần chạy phân tích thật.
  AnalysisResult _demoResult() {
    return const AnalysisResult(
      sessionId: _demoSessionId,
      status: 'completed',
      contractType: 'labor',
      processingTimeMs: 38500,
      error: null,
      summary: AnalysisSummary(
        totalClauses: 2,
        high: 1,
        medium: 0,
        low: 0,
        insufficient: 1,
      ),
      clauses: [
        AnalysisClause(
          clauseId: 'f7162e5e-0000-4000-8000-000000000003',
          clauseNo: 3,
          content: 'Thời gian thử việc của người lao động là 90 ngày.',
          assessmentStatus: 'ASSESSED',
          riskLevel: 'HIGH',
          isViolation: true,
          reason: 'Thời gian thử việc vượt quá giới hạn pháp luật cho phép.',
          confidence: 0.86,
          citations: [
            Citation(
              legalChunkId: 'c4d5e6f7-0000-4000-8000-000000000025',
              law: 'Bộ luật Lao động 2019',
              article: 'Điều 25',
              quote:
                  'Thời gian thử việc không quá 60 ngày đối với công việc có chức danh nghề nghiệp cần trình độ chuyên môn, kỹ thuật từ cao đẳng trở lên.',
            ),
          ],
        ),
        AnalysisClause(
          clauseId: 'a1b2c3d4-0000-4000-8000-000000000007',
          clauseNo: 7,
          content: 'Hai bên thoả thuận về các nội dung khác theo phụ lục.',
          assessmentStatus: 'INSUFFICIENT_EVIDENCE',
          riskLevel: null,
          isViolation: null,
          reason: 'Không đủ căn cứ để đánh giá điều khoản này.',
          confidence: null,
          citations: [],
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    // accessToken được LoginScreen truyền sang qua route arguments.
    final accessToken =
        ModalRoute.of(context)?.settings.arguments as String?;

    return Scaffold(
      backgroundColor: AppColors.cream,
      appBar: AppBar(
        backgroundColor: AppColors.cream,
        foregroundColor: AppColors.ink,
        elevation: 0,
        title: const Text('LexGuard AI'),
      ),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SizedBox(height: 8),
              const Text(
                'Trang chủ (tạm)',
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.w700,
                  color: AppColors.ink,
                ),
              ),
              const SizedBox(height: 6),
              const Text(
                'Dùng để kiểm thử luồng: đăng nhập → trang chủ → hỏi về điều khoản.',
                style: TextStyle(fontSize: 13, color: AppColors.inkMuted),
              ),
              const SizedBox(height: 28),
              ElevatedButton.icon(
                onPressed: () => _openChat(context, accessToken),
                icon: const Icon(Icons.chat_bubble_outline),
                label: const Text('Hỏi về điều khoản (Chat)'),
              ),
              const SizedBox(height: 12),
              // 2 nút TẠM xem trước luồng Analyzing / Result.
              // "Đang phân tích" gọi API thật (session seed phải còn hạn);
              // "Kết quả phân tích" dùng dữ liệu giả để xem giao diện.
              OutlinedButton.icon(
                onPressed: () => _openAnalyzing(context, accessToken),
                icon: const Icon(Icons.autorenew),
                label: const Text('Xem màn Đang phân tích'),
              ),
              const SizedBox(height: 12),
              OutlinedButton.icon(
                onPressed: () => _openResult(context, accessToken),
                icon: const Icon(Icons.list_alt),
                label: const Text('Xem màn Kết quả phân tích'),
              ),
              const SizedBox(height: 12),
              // Nút TẠM để xem trước màn "Phiên đã hết hạn".
              // (Khi chạy thật, màn này tự mở khi backend trả 410 SESSION_EXPIRED.)
              OutlinedButton.icon(
                onPressed: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => const SessionExpiredScreen(),
                    ),
                  );
                },
                icon: const Icon(Icons.lock_clock_outlined),
                label: const Text('Xem màn Phiên đã hết hạn'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}