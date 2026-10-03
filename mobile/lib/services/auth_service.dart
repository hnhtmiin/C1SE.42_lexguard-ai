// Đăng nhập thường, đăng nhập Google và đăng ký tài khoản.
import 'package:google_sign_in/google_sign_in.dart';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'api_client.dart';
import '../config/api_config.dart';

class ApiException implements Exception {
  final String code;
  final String message;
  final Map<String, dynamic> fields;

  ApiException(this.code, this.message, {this.fields = const {}});

  @override
  String toString() => message;
}

class LoginResult {
  final String accessToken;
  final String refreshToken;
  final String tokenType;
  final int expiresIn;
  final UserInfo user;

  const LoginResult({
    required this.accessToken,
    required this.refreshToken,
    required this.tokenType,
    required this.expiresIn,
    required this.user,
  });

  factory LoginResult.fromJson(Map<String, dynamic> json) {
    return LoginResult(
      accessToken: json['access_token'] as String,
      refreshToken: json['refresh_token'] as String,
      tokenType: json['token_type'] as String? ?? 'bearer',
      expiresIn: json['expires_in'] as int? ?? 0,
      user: UserInfo.fromJson(
        json['user'] as Map<String, dynamic>,
      ),
    );
  }
}

class UserInfo {
  final String id;
  final String email;
  final String role;
  final bool isActive;

  const UserInfo({
    required this.id,
    required this.email,
    required this.role,
    required this.isActive,
  });

  factory UserInfo.fromJson(Map<String, dynamic> json) {
    return UserInfo(
      id: json['id'] as String,
      email: json['email'] as String,
      role: json['role'] as String,
      isActive: json['is_active'] as bool? ?? true,
    );
  }
}

class AuthService {
  final ApiClient _apiClient;

  AuthService({
    ApiClient? apiClient,
  }) : _apiClient = apiClient ?? ApiClient();

  // Web OAuth Client ID.
  //
  // Đây là serverClientId dùng để lấy ID token
  // mà Backend có thể verify bằng GOOGLE_CLIENT_ID.
  static const String _serverClientId =
      '393854530730-pof9uubp8or4srldu290utq55ckj3jhs.apps.googleusercontent.com';

  late final GoogleSignIn _googleSignIn = GoogleSignIn(
    scopes: <String>[
      'email',
    ],
    serverClientId: _serverClientId,
  );

  Future<LoginResult> login({
    required String email,
    required String password,
  }) async {
    final response = await _apiClient.post(
      '/api/auth/login',
      body: {
        'email': email.trim(),
        'password': password,
      },
    );

    return LoginResult.fromJson(response);
  }

  Future<void> register({
    required String email,
    required String password,
  }) async {
    await _apiClient.post(
      '/api/auth/register',
      body: {
        'email': email.trim(),
        'password': password,
      },
    );
  }

  Future<LoginResult?> loginWithGoogle() async {
    // Mở Google account picker.
    final GoogleSignInAccount? googleUser =
        await _googleSignIn.signIn();

    // Người dùng đóng account picker hoặc bấm Cancel.
    if (googleUser == null) {
      return null;
    }

    final GoogleSignInAuthentication googleAuth =
        await googleUser.authentication;

    final String? idToken = googleAuth.idToken;

    if (idToken == null || idToken.isEmpty) {
      throw const ApiException(
        statusCode: 401,
        message: 'Không lấy được Google ID token.',
      );
    }

    try {
      // Gửi ID token sang Backend.
      final response = await _apiClient.post(
        '/api/auth/google',
        body: {
          'id_token': idToken,
        },
      );

      return LoginResult.fromJson(response);
    } catch (_) {
      // Backend từ chối token hoặc xảy ra lỗi.
      // Sign out để lần sau có thể chọn lại tài khoản.
      await _googleSignIn.signOut();
      rethrow;
    }
  }

  Future<void> signOutGoogle() async {
    await _googleSignIn.signOut();
  }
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