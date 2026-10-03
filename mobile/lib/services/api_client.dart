// Lớp gọi HTTP dùng chung.
// Hỗ trợ GET, POST, DELETE và tự động gắn Bearer token.

import 'dart:convert';
import 'dart:io';

class ApiException implements Exception {
  final int statusCode;
  final String message;

  const ApiException({
    required this.statusCode,
    required this.message,
  });

  @override
  String toString() {
    return 'ApiException($statusCode): $message';
  }
}

class ApiClient {
  // Android Emulator:
  // 10.0.2.2 trỏ tới máy Windows đang chạy FastAPI.
  static const String baseUrl = 'http://10.0.2.2:8000';

  // Dùng static để mọi ApiClient trong app dùng chung access token.
  static String? _accessToken;

  static void setAccessToken(String token) {
    _accessToken = token;
  }

  static void clearAccessToken() {
    _accessToken = null;
  }

  static String? get accessToken => _accessToken;

  Future<Map<String, dynamic>> get(
    String path,
  ) async {
    final client = HttpClient();

    try {
      final uri = Uri.parse('$baseUrl$path');
      final request = await client.getUrl(uri);

      _addHeaders(request);

      final response = await request.close();

      return await _parseResponse(response);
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

  Future<Map<String, dynamic>> post(
    String path, {
    Map<String, dynamic>? body,
  }) async {
    final client = HttpClient();

    try {
      final uri = Uri.parse('$baseUrl$path');
      final request = await client.postUrl(uri);

      _addHeaders(request);

      if (body != null) {
        request.write(jsonEncode(body));
      }

      final response = await request.close();

      return await _parseResponse(response);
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

  /// Gửi DELETE request.
  ///
  /// Dùng cho:
  /// DELETE /api/auth/me
  Future<Map<String, dynamic>> delete(
    String path,
  ) async {
    final client = HttpClient();

    try {
      final uri = Uri.parse('$baseUrl$path');
      final request = await client.deleteUrl(uri);

      _addHeaders(request);

      final response = await request.close();

      return await _parseResponse(response);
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

  void _addHeaders(HttpClientRequest request) {
    request.headers.contentType = ContentType.json;

    final token = _accessToken;

    if (token != null && token.isNotEmpty) {
      request.headers.set(
        HttpHeaders.authorizationHeader,
        'Bearer $token',
      );
    }
  }

  Future<Map<String, dynamic>> _parseResponse(
    HttpClientResponse response,
  ) async {
    final responseBody =
        await response.transform(utf8.decoder).join();

    Map<String, dynamic> data = {};

    // 204 No Content không có response body.
    if (responseBody.isNotEmpty) {
      try {
        final decoded = jsonDecode(responseBody);

        if (decoded is Map<String, dynamic>) {
          data = decoded;
        }
      } catch (_) {
        throw const ApiException(
          statusCode: 500,
          message: 'Server trả về dữ liệu không hợp lệ.',
        );
      }
    }

    if (response.statusCode < 200 ||
        response.statusCode >= 300) {
      String message = 'Có lỗi xảy ra.';

      final detail = data['detail'];

      if (detail is String && detail.isNotEmpty) {
        message = detail;
      } else if (detail is List && detail.isNotEmpty) {
        message = detail.first.toString();
      }

      throw ApiException(
        statusCode: response.statusCode,
        message: message,
      );
    }

    return data;
  }
}