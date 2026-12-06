// Địa chỉ backend và các đường dẫn endpoint (xem API Contract).
//
// Ưu tiên đọc API_BASE_URL từ file mobile/.env (được nạp tự động lúc khởi
// động — xem main.dart; copy mobile/.env.example thành mobile/.env rồi điền).
// Nếu chưa có .env (vd khi chạy unit test), fallback về --dart-define=API_BASE_URL,
// rồi về mặc định emulator bên dưới.

import 'package:flutter_dotenv/flutter_dotenv.dart';

class ApiConfig {
  // Địa chỉ backend, kèm sẵn "/api" (đúng chuẩn ghi trong AGENTS.md).
  static final String apiBaseUrl = _docApiBaseUrl();

  static String _docApiBaseUrl() {
    // dotenv chỉ được nạp trong main(); ngoài app thì isInitialized = false.
    if (dotenv.isInitialized) {
      final fromEnv = dotenv.env['API_BASE_URL']?.trim();
      if (fromEnv != null && fromEnv.isNotEmpty) return fromEnv;
    }
    // 10.0.2.2 = localhost của máy chạy backend, dùng riêng cho emulator Android.
    // Điện thoại thật: dùng IP mạng LAN của máy host, hoặc 127.0.0.1 khi đã adb reverse.
    return const String.fromEnvironment(
      'API_BASE_URL',
      defaultValue: 'http://10.0.2.2:8000/api',
    );
  }

  // Phần gốc (không kèm "/api"). ApiClient cần cái này vì các đường dẫn Auth
  // đã tự mang theo "/api/..." trong chuỗi path của chúng.
  static final String apiOrigin = apiBaseUrl.endsWith('/api')
      ? apiBaseUrl.substring(0, apiBaseUrl.length - '/api'.length)
      : apiBaseUrl;

  // Tên cũ (code từ nhánh vanhai gọi qua ApiClient.baseUrl) — cùng nghĩa apiOrigin.
  static String get baseUrl => apiOrigin;

  // --- Auth: Quên mật khẩu ---
  static final String forgotPassword = '$apiBaseUrl/auth/forgot-password';
  static final String verifyResetOtp = '$apiBaseUrl/auth/verify-reset-otp';
  static final String resetPassword = '$apiBaseUrl/auth/reset-password';

  // --- Auth: Đổi mật khẩu (khi đã đăng nhập) ---
  static final String changePassword = '$apiBaseUrl/auth/password';

  // --- Contract: vòng đời một phiên phân tích (API Contract nhóm 3) ---
  static final String contractsUpload = '$apiBaseUrl/contracts/upload';
  static String contractSession(String sessionId) =>
      '$apiBaseUrl/contracts/$sessionId';
  static String contractText(String sessionId) =>
      '$apiBaseUrl/contracts/$sessionId/text';
  static String contractAnalyze(String sessionId) =>
      '$apiBaseUrl/contracts/$sessionId/analyze';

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
