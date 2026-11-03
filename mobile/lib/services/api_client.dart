
// Lớp gọi HTTP dùng chung: gắn token, xử lý lỗi thống nhất.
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
  String toString() => 'ApiException($statusCode): $message';
}

class ApiClient {
  static const String baseUrl = 'http://10.0.2.2:8000';

  Future<Map<String, dynamic>> post(
    String path, {
    Map<String, dynamic>? body,
  }) {
    return _send('POST', path, body: body);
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

  Future<Map<String, dynamic>> _send(
    String method,
    String path, {
    Map<String, dynamic>? body,
    String? accessToken,
  }) async {
    final client = HttpClient();

    try {
      final uri = Uri.parse('$baseUrl$path');
      final request = method == 'PATCH'
          ? await client.patchUrl(uri)
          : await client.postUrl(uri);

      request.headers.contentType = ContentType.json;

      if (accessToken != null && accessToken.isNotEmpty) {
        request.headers.set(
          HttpHeaders.authorizationHeader,
          'Bearer $accessToken',
        );
      }

      if (body != null) {
        request.write(jsonEncode(body));
      }

      final response = await request.close();
      final responseBody =
          await response.transform(utf8.decoder).join();

      Map<String, dynamic> data = {};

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
        final error = data['error'];

        if (detail is String && detail.isNotEmpty) {
          message = detail;
        } else if (detail is List && detail.isNotEmpty) {
          message = detail.first.toString();
        } else if (error is Map<String, dynamic>) {
          message = error['message'] as String? ?? message;
        }

        throw ApiException(
          statusCode: response.statusCode,
          message: message,
        );
      }

      return data;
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
}
