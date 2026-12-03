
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

  // URL API có hậu tố /api.
  static String get apiBaseUrl => API_BASE_URL;

  // URL gốc của backend, không có hậu tố /api.
  static String get apiOrigin => baseUrl;

  // --- Auth: Quên mật khẩu ---
  static String get forgotPassword => '$apiBaseUrl/auth/forgot-password';
  static String get verifyResetOtp => '$apiBaseUrl/auth/verify-reset-otp';
  static String get resetPassword => '$apiBaseUrl/auth/reset-password';

  // --- Auth: Đổi mật khẩu ---
  static String get changePassword => '$apiBaseUrl/auth/password';

  // --- Contracts ---
  static String get contractsUpload => '$apiBaseUrl/contracts/upload';

  static String contractText(String sessionId) =>
      '$apiBaseUrl/contracts/$sessionId/text';

  static String contractAnalyze(String sessionId) =>
      '$apiBaseUrl/contracts/$sessionId/analyze';

  static String contractSession(String sessionId) =>
      '$apiBaseUrl/contracts/$sessionId';

  // --- Analysis ---
  static String analysisBySession(String sessionId) =>
      '$apiBaseUrl/analysis/$sessionId';

  static String analysisReport(String sessionId) =>
      '$apiBaseUrl/analysis/$sessionId/report';

  static String reAnalyze(String sessionId) =>
      '$apiBaseUrl/analysis/$sessionId/re-analyze';

  static String legalChunkById(String chunkId) =>
      '$apiBaseUrl/legal-chunks/$chunkId';

  // --- Chat ---
  static String clauseChat(String sessionId, String clauseId) =>
      '$apiBaseUrl/analysis/$sessionId/clauses/$clauseId/chat';

  static String clauseMessages(String sessionId, String clauseId) =>
      '$apiBaseUrl/analysis/$sessionId/clauses/$clauseId/messages';
}
