// Đăng nhập thường, đăng nhập Google, đăng ký, lấy thông tin người dùng,
// cập nhật hồ sơ, đăng xuất, xóa tài khoản, quên mật khẩu và đổi mật khẩu.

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
      : _apiClient = apiClient ?? const ApiClient();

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

    final result = LoginResult.fromJson(response);
    ApiClient.setAccessToken(result.accessToken);
    ApiClient.setRefreshToken(result.refreshToken);

    return result;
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
    final GoogleSignInAccount? googleUser = await _googleSignIn.signIn();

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

      final result = LoginResult.fromJson(response);
      ApiClient.setAccessToken(result.accessToken);
      ApiClient.setRefreshToken(result.refreshToken);

      return result;
    } catch (_) {
      await _googleSignIn.signOut();
      rethrow;
    }
  }

  /// Lấy thông tin user hiện tại từ backend.
  ///
  /// Backend:
  /// GET /api/auth/me
  Future<UserInfo> getCurrentUser() async {
    final response = await _apiClient.get(
      '/api/auth/me',
    );

    return UserInfo.fromJson(response);
  }

  // ---------------- Hồ sơ cá nhân ----------------

  /// Lấy hồ sơ cá nhân của tài khoản đang đăng nhập.
  ///
  /// Backend:
  /// GET /api/auth/profile
  Future<Map<String, dynamic>> getProfile() async {
    return await _apiClient.get('/api/auth/profile');
  }

  /// Cập nhật hồ sơ cá nhân.
  ///
  /// Backend:
  /// PUT /api/auth/profile
  ///
  /// birthDate phải có định dạng YYYY-MM-DD.
  Future<Map<String, dynamic>> updateProfile({
    required String name,
    String? gender,
    String? birthDate,
  }) async {
    return await _apiClient.put(
      '/api/auth/profile',
      body: {
        'name': name,
        'gender': gender,
        'birth_date': birthDate,
      },
    );
  }

  // ---------------- Đăng xuất và xóa tài khoản ----------------

  /// Đăng xuất khỏi phiên hiện tại.
  ///
  /// Backend:
  /// POST /api/auth/logout
  ///
  /// Luôn xóa token local và đăng xuất Google,
  /// kể cả khi request logout tới backend gặp lỗi.
  Future<void> logout() async {
    try {
      await _apiClient.post(
        '/api/auth/logout',
      );
    } finally {
      // Xóa session LexGuard.
      ApiClient.clearAccessToken();

      // Xóa phiên Google để lần đăng nhập sau
      // có thể chọn tài khoản Google khác.
      try {
        await _googleSignIn.signOut();
      } catch (_) {
        // Không để lỗi Google Sign-Out cản trở Logout.
      }
    }
  }

  /// Xóa vĩnh viễn tài khoản hiện tại.
  ///
  /// Backend:
  /// DELETE /api/auth/me
  Future<void> deleteAccount() async {
    await _apiClient.delete(
      '/api/auth/me',
    );

    ApiClient.clearAccessToken();
  }

  Future<void> signOutGoogle() async {
    await _googleSignIn.signOut();
  }

  // ---------------- Quên mật khẩu ----------------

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

  // ---------------- Đổi mật khẩu ----------------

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

  // Xóa access token khỏi bộ nhớ ứng dụng.
  void clearSession() {
    ApiClient.clearAccessToken();
  }
}
