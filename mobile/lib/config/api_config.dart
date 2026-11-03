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
}