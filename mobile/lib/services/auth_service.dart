// Đăng nhập thường, đăng nhập Google và đăng ký tài khoản.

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

    final result = LoginResult.fromJson(response);

    // Lưu access token để các API phía sau
    // tự động gửi Authorization: Bearer <token>.
    ApiClient.setAccessToken(result.accessToken);

    return result;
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

      final result = LoginResult.fromJson(response);

      // Lưu access token sau khi Google Login thành công.
      ApiClient.setAccessToken(result.accessToken);

      return result;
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

  void clearSession() {
    ApiClient.clearAccessToken();
  }
}