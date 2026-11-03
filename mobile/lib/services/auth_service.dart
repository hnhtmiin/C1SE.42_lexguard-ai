
// Đăng nhập, đăng ký, Google OAuth, quên mật khẩu và đổi mật khẩu.

import 'package:google_sign_in/google_sign_in.dart';

import 'api_client.dart';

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

  AuthService({ApiClient? apiClient})
      : _apiClient = apiClient ?? ApiClient();

  static const String _serverClientId =
      '393854530730-pof9uubp8or4srldu290utq55ckj3jhs.apps.googleusercontent.com';

  late final GoogleSignIn _googleSignIn = GoogleSignIn(
    scopes: <String>['email'],
    serverClientId: _serverClientId,
  );

  // Đăng nhập bằng email và mật khẩu.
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

  // Đăng ký tài khoản.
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

  // Đăng nhập Google.
  Future<LoginResult?> loginWithGoogle() async {
    final GoogleSignInAccount? googleUser =
        await _googleSignIn.signIn();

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
      final response = await _apiClient.post(
        '/api/auth/google',
        body: {'id_token': idToken},
      );

      return LoginResult.fromJson(response);
    } catch (_) {
      await _googleSignIn.signOut();
      rethrow;
    }
  }

  Future<void> signOutGoogle() async {
    await _googleSignIn.signOut();
  }

  // Gửi mã OTP quên mật khẩu.
  Future<void> requestPasswordResetOtp(String email) async {
    await _apiClient.post(
      '/api/auth/forgot-password',
      body: {'email': email.trim()},
    );
  }

  // Xác thực OTP.
  Future<void> verifyPasswordResetOtp({
    required String email,
    required String otp,
  }) async {
    await _apiClient.post(
      '/api/auth/verify-reset-otp',
      body: {
        'email': email.trim(),
        'code': otp.trim(),
      },
    );
  }

  // Đặt lại mật khẩu sau khi quên.
  Future<void> resetPassword({
    required String email,
    required String otp,
    required String newPassword,
  }) async {
    await _apiClient.post(
      '/api/auth/reset-password',
      body: {
        'email': email.trim(),
        'code': otp.trim(),
        'new_password': newPassword,
      },
    );
  }

  // Đổi mật khẩu khi đã đăng nhập.
  Future<void> changePassword({
    required String currentPassword,
    required String newPassword,
    required String accessToken,
  }) async {
    await _apiClient.patch(
      '/api/auth/password',
      accessToken: accessToken,
      body: {
        'current_password': currentPassword,
        'new_password': newPassword,
      },
    );
  }
}
