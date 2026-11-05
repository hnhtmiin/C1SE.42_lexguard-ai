// Địa chỉ backend và các đường dẫn endpoint (xem API Contract).
//
// 10.0.2.2 là địa chỉ đặc biệt để MÁY ẢO Android trỏ ngược về "localhost"
// của máy tính chạy backend. Nếu bạn chạy trên điện thoại thật, đổi thành
// địa chỉ IP LAN của máy tính (vd 192.168.x.x), KHÔNG dùng localhost/10.0.2.2.

class ApiConfig {
  static const String API_BASE_URL = 'http://10.0.2.2:8000/api';

  // --- Auth: Quên mật khẩu ---
  static const String forgotPassword = '$API_BASE_URL/auth/forgot-password';
  static const String verifyResetOtp = '$API_BASE_URL/auth/verify-reset-otp';
  static const String resetPassword = '$API_BASE_URL/auth/reset-password';

  // --- Auth: Đổi mật khẩu (khi đã đăng nhập) ---
  static const String changePassword = '$API_BASE_URL/auth/password';

  // --- Analysis ---
  static String analysisBySession(String sessionId) =>
      '$API_BASE_URL/analysis/$sessionId';
  static String analysisReport(String sessionId) =>
      '$API_BASE_URL/analysis/$sessionId/report';
  static String legalChunkById(String chunkId) =>
      '$API_BASE_URL/legal-chunks/$chunkId';

  // --- Chat ---
  static String clauseChat(String sessionId, String clauseId) =>
      '$API_BASE_URL/analysis/$sessionId/clauses/$clauseId/chat';

  static String clauseMessages(String sessionId, String clauseId) =>
      '$API_BASE_URL/analysis/$sessionId/clauses/$clauseId/messages';
}
