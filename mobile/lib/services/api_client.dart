import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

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

  static String get baseUrl => ApiConfig.baseUrl;

  static String? _accessToken;
  static String? _refreshToken;

  static void setAccessToken(String token) {
    _accessToken = token;
  }

  static void setRefreshToken(String token) {
    _refreshToken = token;
  }

  static void clearAccessToken() {
    _accessToken = null;
    _refreshToken = null;
  }

  static String? get accessToken => _accessToken;

  /// Đổi refresh token lấy access token mới.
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

  Future<Map<String, dynamic>> _retryOn401(
    Future<Map<String, dynamic>> Function(String? token) call,
    String? accessToken,
  ) async {
    try {
      return await call(accessToken);
    } on ApiException catch (error) {
      if (error.statusCode != 401 || _refreshToken == null) {
        rethrow;
      }

      await ApiClient.refreshSession();
      return call(ApiClient.accessToken);
    }
  }

  static String? _resolveToken(String? accessToken) {
    if (_accessToken != null && _accessToken!.isNotEmpty) {
      return _accessToken;
    }

    if (accessToken != null && accessToken.isNotEmpty) {
      return accessToken;
    }

    return null;
  }

  // ---------------- Nhóm dùng package:http ----------------

  /// Tải dữ liệu dạng bytes, dùng cho file PDF và các file nhị phân.
  /// Tự refresh access token một lần nếu server trả về HTTP 401.
  Future<Uint8List> getBytes(
    String url, {
    String? accessToken,
  }) async {
    Future<http.Response> send(String? token) {
      final headers = <String, String>{
        'Accept': 'application/pdf',
      };

      final resolvedToken = _resolveToken(token);

      if (resolvedToken != null && resolvedToken.isNotEmpty) {
        headers['Authorization'] = 'Bearer $resolvedToken';
      }

      return http
          .get(
            Uri.parse(url),
            headers: headers,
          )
          .timeout(const Duration(seconds: 60));
    }

    http.Response response;

    try {
      response = await send(_resolveToken(accessToken));

      if (response.statusCode == 401 && _refreshToken != null) {
        await ApiClient.refreshSession();
        response = await send(ApiClient.accessToken);
      }
    } on SocketException {
      throw const ApiException(
        statusCode: 0,
        message:
            'Không thể kết nối đến server. Hãy kiểm tra Backend và kết nối mạng.',
      );
    } on http.ClientException {
      throw const ApiException(
        statusCode: 0,
        message:
            'Không thể kết nối đến server. Hãy kiểm tra Backend và kết nối mạng.',
      );
    } on TimeoutException {
      throw const ApiException(
        statusCode: 0,
        message: 'Yêu cầu tải file quá thời gian chờ. Vui lòng thử lại.',
      );
    }

    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw parseApiError(
        response.statusCode,
        utf8.decode(response.bodyBytes, allowMalformed: true),
      );
    }

    return Uint8List.fromList(response.bodyBytes);
  }
  Future<Uint8List> postBytes(
    String url, {
    required Map<String, dynamic> body,
    String? accessToken,
  }) async {
    Future<http.Response> send(String? token) {
      final headers = <String, String>{
        'Content-Type': 'application/json',
        'Accept': 'application/pdf',
      };

      final resolvedToken = _resolveToken(token);

      if (resolvedToken != null && resolvedToken.isNotEmpty) {
        headers['Authorization'] = 'Bearer $resolvedToken';
      }

      return http
          .post(
            Uri.parse(url),
            headers: headers,
            body: jsonEncode(body),
          )
          .timeout(const Duration(seconds: 60));
    }

    http.Response response;

    try {
      response = await send(_resolveToken(accessToken));

      if (response.statusCode == 401 && _refreshToken != null) {
        await ApiClient.refreshSession();
        response = await send(ApiClient.accessToken);
      }
    } on SocketException {
      throw const ApiException(
        statusCode: 0,
        message:
            'Không thể kết nối đến server. Hãy kiểm tra Backend và kết nối mạng.',
      );
    } on http.ClientException {
      throw const ApiException(
        statusCode: 0,
        message:
            'Không thể kết nối đến server. Hãy kiểm tra Backend và kết nối mạng.',
      );
    } on TimeoutException {
      throw const ApiException(
        statusCode: 0,
        message: 'Yêu cầu xuất PDF quá thời gian chờ. Vui lòng thử lại.',
      );
    }

    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw parseApiError(
        response.statusCode,
        utf8.decode(response.bodyBytes, allowMalformed: true),
      );
    }

    return Uint8List.fromList(response.bodyBytes);
  }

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
  Future<Map<String, dynamic>> postMultipart(
    String url, {
    required Map<String, String> fields,
    required String fileField,
    required String filename,
    required List<int> bytes,
    String? accessToken,
    Duration timeout = const Duration(seconds: 60),
  }) {
    return _retryOn401(
      (token) => _postMultipart(
        url,
        fields: fields,
        fileField: fileField,
        filename: filename,
        bytes: bytes,
        accessToken: token,
        timeout: timeout,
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
    required Duration timeout,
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
      streamed = await request.send().timeout(timeout);
    } on SocketException {
      throw const ApiException(
        statusCode: 0,
        message:
            'Không thể kết nối đến server. Hãy kiểm tra Backend và kết nối mạng.',
      );
    }

    return _handle(
      streamed.statusCode,
      await streamed.stream.bytesToString(),
    );
  }

  Map<String, String> _jsonHeaders({String? accessToken}) {
    final headers = <String, String>{
      'Content-Type': 'application/json',
    };

    final token = _resolveToken(accessToken);

    if (token != null && token.isNotEmpty) {
      headers['Authorization'] = 'Bearer $token';
    }

    return headers;
  }

  // ---------------- Nhóm dùng dart:io (Auth) ----------------

  Future<Map<String, dynamic>> get(String path) {
    return _retryOn401(
      (token) => _send('GET', path, accessToken: token),
      null,
    );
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

    if (body.trim().isNotEmpty) {
      try {
        final decoded = jsonDecode(body);

        if (decoded is Map<String, dynamic>) {
          data = decoded;
        }
      } catch (_) {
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

ApiException _errorFromMap(
  int statusCode,
  Map<String, dynamic> data,
) {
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

  return ApiException(
    statusCode: statusCode,
    message: message,
  );
}
