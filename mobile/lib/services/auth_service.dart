// Gọi các API thuộc nhóm Auth: đăng nhập, đăng ký, làm mới token (TODO — người
// làm task đăng nhập bổ sung), và Quên/Đổi mật khẩu (đã có sẵn dưới đây).
import 'dart:convert';
import 'package:http/http.dart' as http;

import '../config/api_config.dart';

/// Lỗi từ API, giữ nguyên khuôn { error: { code, message, details.fields } }
/// theo API Contract mục 1.5, để UI tô đỏ đúng ô nhập hoặc hiện đúng message.
class ApiException implements Exception {
  final String code;
  final String message;
  final Map<String, dynamic> fields;

  ApiException(this.code, this.message, {this.fields = const {}});

  @override
  String toString() => message;
}

class AuthService {
  const AuthService();

  // TODO (người làm task đăng ký/đăng nhập): thêm login(), register(),
  // loginWithGoogle(), refreshToken(), logout(), getMe() theo mục 2.1–2.6.

  // --- Quên mật khẩu — mục 2.9 (đề xuất) ---
  Future<void> requestPasswordResetOtp(String email) async {
    final res = await http.post(
      Uri.parse(ApiConfig.forgotPassword),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'email': email.trim()}),
    );
    if (res.statusCode >= 400) throw _fromResponseBody(res.body);
  }

  /// Xác thực mã OTP THẬT với server — mục 2.11 (đề xuất). KHÔNG đánh dấu mã
  /// đã dùng, chỉ kiểm tra còn hợp lệ hay không, để dùng lại ở resetPassword().
  Future<void> verifyPasswordResetOtp({
    required String email,
    required String otp,
  }) async {
    final res = await http.post(
      Uri.parse(ApiConfig.verifyResetOtp),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'email': email.trim(), 'code': otp.trim()}),
    );
    if (res.statusCode >= 400 && res.statusCode != 204) throw _fromResponseBody(res.body);
  }

  // --- Đặt lại mật khẩu (sau khi quên) — mục 2.10 (đề xuất) ---
  Future<void> resetPassword({
    required String email,
    required String otp,
    required String newPassword,
  }) async {
    final res = await http.post(
      Uri.parse(ApiConfig.resetPassword),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'email': email.trim(),
        'code': otp.trim(),
        'new_password': newPassword,
      }),
    );
    if (res.statusCode >= 400 && res.statusCode != 204) throw _fromResponseBody(res.body);
  }

  // --- Đổi mật khẩu khi đã đăng nhập — mục 2.7 (đã có trong contract) ---
  Future<void> changePassword({
    required String currentPassword,
    required String newPassword,
    required String accessToken,
  }) async {
    final res = await http.patch(
      Uri.parse(ApiConfig.changePassword),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $accessToken',
      },
      body: jsonEncode({
        'current_password': currentPassword,
        'new_password': newPassword,
      }),
    );
    if (res.statusCode >= 400 && res.statusCode != 204) throw _fromResponseBody(res.body);
  }

  ApiException _fromResponseBody(String body) {
    try {
      final decoded = jsonDecode(body) as Map<String, dynamic>;
      final error = decoded['error'] as Map<String, dynamic>? ?? {};
      final details = error['details'] as Map<String, dynamic>? ?? {};
      return ApiException(
        (error['code'] as String?) ?? 'UNKNOWN_ERROR',
        (error['message'] as String?) ?? 'Có lỗi xảy ra. Vui lòng thử lại.',
        fields: Map<String, dynamic>.from(details['fields'] ?? {}),
      );
    } catch (_) {
      return ApiException('UNKNOWN_ERROR', 'Có lỗi xảy ra. Vui lòng thử lại.');
    }
  }
}