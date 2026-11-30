// Địa chỉ backend và các đường dẫn endpoint (xem API Contract).
//
// API_BASE_URL đọc từ file `.env` (flutter_dotenv) — chỉ sửa ở 1 chỗ.
// Xem `.env.example` để biết cách chọn đúng URL (emulator / máy thật / cloud).
import 'package:flutter_dotenv/flutter_dotenv.dart';

class ApiConfig {
  static String get API_BASE_URL =>
      dotenv.env['API_BASE_URL'] ?? 'http://10.0.2.2:8000/api';

  // URL gốc (bỏ phần /api) — dùng cho nhóm auth ghép path thủ công.
  static String get baseUrl {
    const suffix = '/api';
    final url = API_BASE_URL;
    return url.endsWith(suffix)
        ? url.substring(0, url.length - suffix.length)
        : url;
  }

  // --- Auth: Quên mật khẩu ---
  static String get forgotPassword => '$API_BASE_URL/auth/forgot-password';
  static String get verifyResetOtp => '$API_BASE_URL/auth/verify-reset-otp';
  static String get resetPassword => '$API_BASE_URL/auth/reset-password';

  // --- Auth: Đổi mật khẩu (khi đã đăng nhập) ---
  static String get changePassword => '$API_BASE_URL/auth/password';

  // --- Analysis ---
  static String analysisBySession(String sessionId) =>
      '$API_BASE_URL/analysis/$sessionId';
  static String analysisReport(String sessionId) =>
      '$API_BASE_URL/analysis/$sessionId/report';
  static String reAnalyze(String sessionId) =>
      '$API_BASE_URL/analysis/$sessionId/re-analyze';
  static String legalChunkById(String chunkId) =>
      '$API_BASE_URL/legal-chunks/$chunkId';

  // --- Chat ---
  static String clauseChat(String sessionId, String clauseId) =>
      '$API_BASE_URL/analysis/$sessionId/clauses/$clauseId/chat';

  static String clauseMessages(String sessionId, String clauseId) =>
      '$API_BASE_URL/analysis/$sessionId/clauses/$clauseId/messages';
}
