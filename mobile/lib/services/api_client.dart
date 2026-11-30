// Lớp gọi HTTP dùng chung: gắn token, xử lý khuôn lỗi thống nhất.
//
// Hai nhóm hàm:
// - get/post/put/patch/delete (dart:io, đường dẫn tương đối): dùng cho Auth,
//   tự gắn Bearer token đã lưu bằng setAccessToken.
// - getJson/postJson/putJson/postMultipart (package:http, URL đầy đủ trong
//   ApiConfig): dùng cho Analysis, Contract và Chat, truyền accessToken từng
//   lần gọi.

import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../config/api_config.dart';

class ApiException implements Exception {
  final String code;
  final String message;
  final Map<String, dynamic> fields;
  final int? statusCode;

  const ApiException({
    required this.message,
    this.code = 'UNKNOWN_ERROR',
    this.fields = const {},
    this.statusCode,
  });

  @override
  String toString() => message;
}

class ApiClient {
  const ApiClient();
  // URL gốc đọc từ `.env` qua ApiConfig, không hardcode IP.
  // Dùng static để mọi ApiClient trong app dùng chung access token.
  static String get baseUrl => ApiConfig.baseUrl;

  static String? _accessToken;
  static String? _refreshToken;

  static void setAccessToken(String token) {
    _accessToken = token;
  }

  static void setRefreshToken(String token) {
    _refreshToken = token;
  }

  // Logout / xóa tài khoản xóa luôn refresh token.
  static void clearAccessToken() {
    _accessToken = null;
    _refreshToken = null;
  }

  static String? get accessToken => _accessToken;

  /// Đổi refresh token lấy access token mới (API Contract 2.4).
  /// Ném 401 nếu refresh token cũng hết hạn — app nên đưa về màn đăng nhập.
  static Future<void> refreshSession() async {
    if (_refreshToken == null || _refreshToken!.isEmpty) {
      throw const ApiException(
        statusCode: 401,
        code: 'UNAUTHENTICATED',
        message: 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.',
      );
    }

    final res = await http.post(
      Uri.parse('$baseUrl/api/auth/refresh'),
      headers: const {'Content-Type': 'application/json'},
      body: jsonEncode({'refresh_token': _refreshToken}),
    );

    if (res.statusCode != 200) {
      throw const ApiException(
        statusCode: 401,
        code: 'UNAUTHENTICATED',
        message: 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.',
      );
    }

    final data = jsonDecode(res.body) as Map<String, dynamic>;
    _accessToken = data['access_token'] as String;
  }

  /// Gọi tự làm mới một lần khi nhận 401 (access token hết hạn sau 30 phút)
  /// rồi thử lại bằng token chung vừa refresh.
  Future<Map<String, dynamic>> _retryOn401(
    Future<Map<String, dynamic>> Function(String? token) call,
    String? accessToken,
  ) async {
    try {
      return await call(accessToken);
    } on ApiException catch (error) {
      // 401 của login / quên mật khẩu khi chưa đăng nhập: giữ lỗi gốc.
      if (error.statusCode != 401 || _refreshToken == null) {
        rethrow;
      }
      await ApiClient.refreshSession();
      return call(ApiClient.accessToken);
    }
  }

  // Token chung (đặt lúc đăng nhập, cập nhật sau refresh) luôn mới hơn bản sao
  // mà các màn hình giữ lại, nên được ưu tiên; token truyền vào chỉ dùng khi
  // chưa đăng nhập.
  static String? _resolveToken(String? accessToken) {
    if (_accessToken != null && _accessToken!.isNotEmpty) {
      return _accessToken;
    }
    if (accessToken != null && accessToken.isNotEmpty) {
      return accessToken;
    }
    return null;
  }

  // ---------------- Nhóm dùng package:http (Analysis / Chat) ----------------

  Future<Map<String, dynamic>> getJson(
    String url, {
    String? accessToken,
  }) {
    return _retryOn401((token) async {
      final res = await http.get(
        Uri.parse(url),
        headers: _jsonHeaders(accessToken: token),
      );
      return _handle(res.statusCode, res.body);
    }, accessToken);
  }

  Future<Map<String, dynamic>> postJson(
    String url, {
    String? accessToken,
    Map<String, dynamic>? body,
  }) {
    return _retryOn401((token) async {
      final res = await http.post(
        Uri.parse(url),
        headers: _jsonHeaders(accessToken: token),
        body: jsonEncode(body ?? const {}),
      );
      return _handle(res.statusCode, res.body);
    }, accessToken);
  }

  Future<Map<String, dynamic>> putJson(
    String url, {
    String? accessToken,
    Map<String, dynamic>? body,
  }) {
    return _retryOn401((token) async {
      final res = await http.put(
        Uri.parse(url),
        headers: _jsonHeaders(accessToken: token),
        body: jsonEncode(body ?? const {}),
      );
      return _handle(res.statusCode, res.body);
    }, accessToken);
  }

  /// multipart/form-data, dùng cho POST /api/contracts/upload.
  /// MultipartRequest tự đặt Content-Type kèm boundary nên không được dùng
  /// _jsonHeaders cho loại request này.
  Future<Map<String, dynamic>> postMultipart(
    String url, {
    required Map<String, String> fields,
    required String fileField,
    required String filename,
    required List<int> bytes,
    String? accessToken,
  }) {
    return _retryOn401(
      (token) => _postMultipart(
        url,
        fields: fields,
        fileField: fileField,
        filename: filename,
        bytes: bytes,
        accessToken: token,
      ),
      accessToken,
    );
  }

  Future<Map<String, dynamic>> _postMultipart(
    String url, {
    required Map<String, String> fields,
    required String fileField,
    required String filename,
    required List<int> bytes,
    String? accessToken,
  }) async {
    final request = http.MultipartRequest('POST', Uri.parse(url))
      ..fields.addAll(fields)
      ..files.add(
        http.MultipartFile.fromBytes(fileField, bytes, filename: filename),
      );

    final token = _resolveToken(accessToken);

    if (token != null && token.isNotEmpty) {
      request.headers['Authorization'] = 'Bearer $token';
    }

    final http.StreamedResponse streamed;
    try {
      streamed = await request.send().timeout(const Duration(seconds: 60));
    } on SocketException {
      throw const ApiException(
        statusCode: 0,
        message:
            'Không thể kết nối đến server. Hãy kiểm tra Backend và kết nối mạng.',
      );
    }

    return _handle(streamed.statusCode, await streamed.stream.bytesToString());
  }

  Map<String, String> _jsonHeaders({String? accessToken}) {
    final headers = <String, String>{'Content-Type': 'application/json'};
    final token = _resolveToken(accessToken);
    if (token != null && token.isNotEmpty) {
      headers['Authorization'] = 'Bearer $token';
    }
    return headers;
  }

  // ---------------- Nhóm dùng dart:io (Auth) ----------------

  Future<Map<String, dynamic>> get(String path) {
    return _retryOn401((token) => _send('GET', path, accessToken: token), null);
  }

  Future<Map<String, dynamic>> post(
    String path, {
    Map<String, dynamic>? body,
  }) {
    return _retryOn401(
      (token) => _send('POST', path, body: body, accessToken: token),
      null,
    );
  }

  // PUT: dùng để cập nhật thông tin cá nhân.
  Future<Map<String, dynamic>> put(
    String path, {
    Map<String, dynamic>? body,
  }) {
    return _retryOn401(
      (token) => _send('PUT', path, body: body, accessToken: token),
      null,
    );
  }

  Future<Map<String, dynamic>> patch(
    String path, {
    Map<String, dynamic>? body,
    String? accessToken,
  }) {
    return _retryOn401(
      (token) => _send('PATCH', path, body: body, accessToken: token),
      accessToken,
    );
  }

  /// Dùng cho: DELETE /api/auth/me
  Future<Map<String, dynamic>> delete(String path) {
    return _retryOn401(
      (token) => _send('DELETE', path, accessToken: token),
      null,
    );
  }

  Future<Map<String, dynamic>> _send(
    String method,
    String path, {
    Map<String, dynamic>? body,
    String? accessToken,
  }) async {
    // Không đặt timeout thì một địa chỉ IP sai sẽ treo máy khách ~2 phút thay vì
    // báo lỗi, biểu hiện ra UI là nút bấm "đơ" không nhả.
    final client = HttpClient()
      ..connectionTimeout = const Duration(seconds: 10);

    try {
      final uri = Uri.parse('$baseUrl$path');

      final HttpClientRequest request;
      switch (method) {
        case 'GET':
          request = await client.getUrl(uri);
          break;
        case 'POST':
          request = await client.postUrl(uri);
          break;
        case 'PUT':
          request = await client.putUrl(uri);
          break;
        case 'PATCH':
          request = await client.patchUrl(uri);
          break;
        case 'DELETE':
          request = await client.deleteUrl(uri);
          break;
        default:
          throw ArgumentError('Unsupported method: $method');
      }

      _addHeaders(request, accessToken: accessToken);

      if (body != null) {
        request.write(jsonEncode(body));
      }

      final response = await request.close();
      final responseBody = await response.transform(utf8.decoder).join();

      return _handle(response.statusCode, responseBody);
    } on ApiException {
      rethrow;
    } on SocketException {
      throw const ApiException(
        statusCode: 0,
        message:
            'Không thể kết nối đến server. Hãy kiểm tra Backend và kết nối mạng.',
      );
    } on HttpException {
      throw const ApiException(
        statusCode: 0,
        message: 'Không thể kết nối đến server.',
      );
    } catch (_) {
      throw const ApiException(
        statusCode: 0,
        message: 'Đã xảy ra lỗi khi kết nối đến server.',
      );
    } finally {
      client.close(force: true);
    }
  }

  void _addHeaders(
    HttpClientRequest request, {
    String? accessToken,
  }) {
    request.headers.contentType = ContentType.json;

    final token = _resolveToken(accessToken);

    if (token != null && token.isNotEmpty) {
      request.headers.set(
        HttpHeaders.authorizationHeader,
        'Bearer $token',
      );
    }
  }

  // ---------------- Xử lý response chung ----------------

  Map<String, dynamic> _handle(int status, String body) {
    Map<String, dynamic> data = {};

    // 204 No Content không có body.
    if (body.trim().isNotEmpty) {
      try {
        final decoded = jsonDecode(body);
        if (decoded is Map<String, dynamic>) {
          data = decoded;
        }
      } catch (_) {
        // Body không phải JSON (lỗi 500 dạng plain text, HTML từ proxy...).
        if (status < 200 || status >= 300) {
          throw ApiException(
            statusCode: status,
            message:
                'Máy chủ gặp sự cố ($status). Hãy kiểm tra backend và database đang chạy.',
          );
        }
      }
    }

    if (status < 200 || status >= 300) {
      throw _errorFromMap(status, data);
    }

    return data;
  }
}

/// Chuyển body lỗi thành ApiException.
/// Chấp nhận khuôn lỗi của dự án {"error": {"code", "message", "details"}}
/// và khuôn mặc định của FastAPI {"detail": "..."}.
ApiException parseApiError(int statusCode, String body) {
  try {
    final decoded = jsonDecode(body);
    if (decoded is Map<String, dynamic>) {
      return _errorFromMap(statusCode, decoded);
    }
  } catch (_) {}

  return ApiException(
    statusCode: statusCode,
    message: 'Có lỗi xảy ra. Vui lòng thử lại.',
  );
}

ApiException _errorFromMap(int statusCode, Map<String, dynamic> data) {
  final error = data['error'];

  if (error is Map<String, dynamic>) {
    final details = error['details'];
    final fields = details is Map<String, dynamic> ? details['fields'] : null;

    return ApiException(
      statusCode: statusCode,
      code: (error['code'] as String?) ?? 'UNKNOWN_ERROR',
      message:
          (error['message'] as String?) ?? 'Có lỗi xảy ra. Vui lòng thử lại.',
      fields: fields is Map ? Map<String, dynamic>.from(fields) : const {},
    );
  }

  final detail = data['detail'];
  String message = 'Có lỗi xảy ra.';

  if (detail is String && detail.isNotEmpty) {
    message = detail;
  } else if (detail is List && detail.isNotEmpty) {
    message = detail.first.toString();
  }

  return ApiException(statusCode: statusCode, message: message);
}
