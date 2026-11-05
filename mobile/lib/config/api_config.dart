// Địa chỉ backend và các đường dẫn endpoint (xem API Contract).
//
// 10.0.2.2 là địa chỉ đặc biệt để MÁY ẢO Android trỏ ngược về "localhost"
// của máy tính chạy backend. Nếu bạn chạy trên điện thoại thật, đổi thành
// địa chỉ IP LAN của máy tính (vd 192.168.x.x), KHÔNG dùng localhost/10.0.2.2.

class ApiConfig {
  static const String apiBaseUrl = 'http://10.0.2.2:8000/api';

  // --- Auth: Quên mật khẩu ---
  static const String forgotPassword = '$apiBaseUrl/auth/forgot-password';
  static const String verifyResetOtp = '$apiBaseUrl/auth/verify-reset-otp';
  static const String resetPassword = '$apiBaseUrl/auth/reset-password';

  // --- Auth: Đổi mật khẩu (khi đã đăng nhập) ---
  static const String changePassword = '$apiBaseUrl/auth/password';

  // --- Analysis ---
  static String analysisBySession(String sessionId) =>
      '$apiBaseUrl/analysis/$sessionId';
  static String analysisReport(String sessionId) =>
      '$apiBaseUrl/analysis/$sessionId/report';
  static String legalChunkById(String chunkId) =>
      '$apiBaseUrl/legal-chunks/$chunkId';

  // --- Chat ---
  static String clauseChat(String sessionId, String clauseId) =>
      '$apiBaseUrl/analysis/$sessionId/clauses/$clauseId/chat';

  static String clauseMessages(String sessionId, String clauseId) =>
      '$apiBaseUrl/analysis/$sessionId/clauses/$clauseId/messages';
}