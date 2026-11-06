// Địa chỉ backend và các đường dẫn endpoint (xem API Contract).
//
// 10.0.2.2 là địa chỉ đặc biệt để MÁY ẢO Android trỏ ngược về "localhost"
// của máy tính chạy backend. Nếu bạn chạy trên điện thoại thật, đổi thành
// địa chỉ IP LAN của máy tính (vd 192.168.x.x), KHÔNG dùng localhost/10.0.2.2.

class ApiConfig {
  // Địa chỉ backend, kèm sẵn "/api" (đúng chuẩn ghi trong AGENTS.md).
  // Mặc định là emulator Android (10.0.2.2 = localhost của máy chạy backend).
  // Chạy trên Waydroid hoặc điện thoại thật thì truyền IP máy host, ví dụ:
  //   flutter run --dart-define=API_BASE_URL=http://192.168.240.1:8000/api
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000/api',
  );

  // Phần gốc (không kèm "/api"). ApiClient cần cái này vì các đường dẫn Auth
  // đã tự mang theo "/api/..." trong chuỗi path của chúng.
  static final String apiOrigin = apiBaseUrl.endsWith('/api')
      ? apiBaseUrl.substring(0, apiBaseUrl.length - '/api'.length)
      : apiBaseUrl;

  // --- Auth: Quên mật khẩu ---
  static const String forgotPassword = '$apiBaseUrl/auth/forgot-password';
  static const String verifyResetOtp = '$apiBaseUrl/auth/verify-reset-otp';
  static const String resetPassword = '$apiBaseUrl/auth/reset-password';

  // --- Auth: Đổi mật khẩu (khi đã đăng nhập) ---
  static const String changePassword = '$apiBaseUrl/auth/password';

  // --- Contract: vòng đời một phiên phân tích (API Contract nhóm 3) ---
  static const String contractsUpload = '$apiBaseUrl/contracts/upload';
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
  static String legalChunkById(String chunkId) =>
      '$apiBaseUrl/legal-chunks/$chunkId';

  // --- Chat ---
  static String clauseChat(String sessionId, String clauseId) =>
      '$apiBaseUrl/analysis/$sessionId/clauses/$clauseId/chat';

  static String clauseMessages(String sessionId, String clauseId) =>
      '$apiBaseUrl/analysis/$sessionId/clauses/$clauseId/messages';
}