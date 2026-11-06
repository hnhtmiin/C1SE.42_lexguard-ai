// Lớp gọi HTTP dùng chung: gắn token, xử lý khuôn lỗi thống nhất.
//
// Hai nhóm hàm:
// - get/post/put/patch/delete (dart:io, đường dẫn tương đối): dùng cho Auth,
//   tự gắn Bearer token đã lưu bằng setAccessToken.
// - getJson/postJson (package:http, URL đầy đủ trong ApiConfig): dùng cho
//   Analysis và Chat, truyền accessToken từng lần gọi.

import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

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
///
  // Android Emulator: 10.0.2.2 trỏ tới máy Windows đang chạy FastAPI.
  static const String baseUrl = 'http://192.168.0.104:8000';

  // Dùng static để mọi ApiClient trong app dùng chung access token.
  static String? _accessToken;

  static void setAccessToken(String token) {
    _accessToken = token;
  }

  static void clearAccessToken() {
    _accessToken = null;
  }

  static String? get accessToken => _accessToken;

  // ---------------- Nhóm dùng package:http (Analysis / Chat) ----------------

  Future<Map<String, dynamic>> getJson(
    String url, {
    String? accessToken,
  }) async {
    final res = await http.get(
      Uri.parse(url),
      headers: _jsonHeaders(accessToken: accessToken),
    );
    return _handle(res.statusCode, res.body);
  }

  Future<Map<String, dynamic>> postJson(
    String url, {
    String? accessToken,
    Map<String, dynamic>? body,
  }) async {
    final res = await http.post(
      Uri.parse(url),
      headers: _jsonHeaders(accessToken: accessToken),
      body: jsonEncode(body ?? const {}),
    );
    return _handle(res.statusCode, res.body);
  }

  Map<String, String> _jsonHeaders({String? accessToken}) {
    final headers = <String, String>{'Content-Type': 'application/json'};
    if (accessToken != null && accessToken.isNotEmpty) {
      headers['Authorization'] = 'Bearer $accessToken';
    }
    return headers;
  }

  // ---------------- Nhóm dùng dart:io (Auth) ----------------

  Future<Map<String, dynamic>> get(String path) {
    return _send('GET', path);
  }

  Future<Map<String, dynamic>> post(
    String path, {
    Map<String, dynamic>? body,
  }) {
    return _send('POST', path, body: body);
  }

  // PUT: dùng để cập nhật thông tin cá nhân.
  Future<Map<String, dynamic>> put(
    String path, {
    Map<String, dynamic>? body,
  }) {
    return _send('PUT', path, body: body);
  }

  Future<Map<String, dynamic>> patch(
    String path, {
    Map<String, dynamic>? body,
    String? accessToken,
  }) {
    return _send(
      'PATCH',
      path,
      body: body,
      accessToken: accessToken,
    );
  }

  /// Dùng cho: DELETE /api/auth/me
  Future<Map<String, dynamic>> delete(String path) {
    return _send('DELETE', path);
  }

  Future<Map<String, dynamic>> _send(
    String method,
    String path, {
    Map<String, dynamic>? body,
    String? accessToken,
  }) async {
    final client = HttpClient();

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

    // Token truyền trực tiếp được ưu tiên, nếu không có thì dùng token chung.
    final token = (accessToken != null && accessToken.isNotEmpty)
        ? accessToken
        : _accessToken;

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