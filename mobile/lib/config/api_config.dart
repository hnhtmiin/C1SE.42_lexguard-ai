import 'package:flutter_dotenv/flutter_dotenv.dart';

class ApiConfig {
  // Địa chỉ backend, kèm sẵn "/api".
  //
  // Ưu tiên đọc API_BASE_URL từ mobile/.env.
  // Nếu chưa có .env, sử dụng --dart-define=API_BASE_URL.
  // Mặc định dành cho Android Emulator.

  static final String apiBaseUrl = _docApiBaseUrl();

  static String _docApiBaseUrl() {
    if (dotenv.isInitialized) {
      final fromEnv = dotenv.env['API_BASE_URL']?.trim();
      if (fromEnv != null && fromEnv.isNotEmpty) return fromEnv;
    }

    return const String.fromEnvironment(
      'API_BASE_URL',
      defaultValue: 'http://10.0.2.2:8000/api',
    );
  }

  // Địa chỉ gốc, không bao gồm "/api".
  static final String apiOrigin = apiBaseUrl.endsWith('/api')
      ? apiBaseUrl.substring(0, apiBaseUrl.length - '/api'.length)
      : apiBaseUrl;

  static String get baseUrl => apiOrigin;

  // --- Auth: Quên mật khẩu ---

  static final String forgotPassword = '$apiBaseUrl/auth/forgot-password';

  static final String verifyResetOtp = '$apiBaseUrl/auth/verify-reset-otp';

  static final String resetPassword = '$apiBaseUrl/auth/reset-password';

  // --- Auth: Đổi mật khẩu ---

  static final String changePassword = '$apiBaseUrl/auth/password';

  // --- Contract ---
  static final String exportContractPdf = '$apiBaseUrl/contracts/export-pdf';

  static final String contractsUpload = '$apiBaseUrl/contracts/upload';

  static final String createGeneratedDraft =
      '$apiBaseUrl/contracts/analyze-draft';

  static String contractSession(String sessionId) =>
      '$apiBaseUrl/contracts/$sessionId';

  static String contractText(String sessionId) =>
      '$apiBaseUrl/contracts/$sessionId/text';

  static String contractAnalyze(String sessionId) =>
      '$apiBaseUrl/contracts/$sessionId/analyze';

  // --- Analysis ---

  static String analysisBySession(String sessionId) =>
      '$apiBaseUrl/analysis/$sessionId';

  // Xuất báo cáo PDF.
  // Backend: GET /api/analysis/{session_id}/report.pdf
  static String analysisReport(String sessionId) =>
      '$apiBaseUrl/analysis/$sessionId/report.pdf';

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