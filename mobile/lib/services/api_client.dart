// Lớp gọi HTTP dùng chung: gắn token, xử lý khuôn lỗi thống nhất.
//
// File này phục vụ hai nhóm service:
// - Auth (auth_service.dart) dùng `post(path)` với base URL cố định.
// - Analysis/Chat (analysis_service.dart, chat_service.dart) dùng
//   `getJson(url)` / `postJson(url)` theo đường dẫn đầy đủ trong ApiConfig.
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

  // URL gốc đọc từ `.env` qua ApiConfig — không hardcode IP ở đây nữa.
  static String get baseUrl => ApiConfig.baseUrl;

  // ---------------- Nhóm dùng package:http (Analysis / Chat) ----------------

  Future<Map<String, dynamic>> getJson(
    String url, {
    String? accessToken,
  }) async {
    final res = await http.get(
      Uri.parse(url),
      headers: _headers(accessToken: accessToken),
    );
    return _parseMapResponse(res);
  }

  Future<Map<String, dynamic>> postJson(
    String url, {
    String? accessToken,
    Map<String, dynamic>? body,
  }) async {
    final res = await http.post(
      Uri.parse(url),
      headers: _headers(accessToken: accessToken),
      body: jsonEncode(body ?? const {}),
    );
    return _parseMapResponse(res);
  }

  Map<String, dynamic> _parseMapResponse(http.Response res) {
    if (res.statusCode >= 400) {
      throw parseApiError(res.statusCode, res.body);
    }
    if (res.body.trim().isEmpty) return {};
    final decoded = jsonDecode(res.body);
    if (decoded is Map<String, dynamic>) return decoded;
    throw ApiException(
      code: 'INVALID_RESPONSE',
      message: 'Phản hồi không đúng định dạng JSON object.',
      statusCode: res.statusCode,
    );
  }

  Map<String, String> _headers({String? accessToken}) {
    final headers = <String, String>{'Content-Type': 'application/json'};
    if (accessToken != null && accessToken.isNotEmpty) {
      headers['Authorization'] = 'Bearer $accessToken';
    }
    return headers;
  }

  // ---------------- Nhóm dùng dart:io (Auth) ----------------

  Future<Map<String, dynamic>> post(
    String path, {
    Map<String, dynamic>? body,
  }) async {
    final client = HttpClient();

    try {
      final uri = Uri.parse('$baseUrl$path');

      final request = await client.postUrl(uri);

      request.headers.contentType = ContentType.json;

      if (body != null) {
        request.write(jsonEncode(body));
      }

      final response = await request.close();

      final responseBody = await response.transform(utf8.decoder).join();

      Map<String, dynamic> data = {};

      if (responseBody.isNotEmpty) {
        try {
          final decoded = jsonDecode(responseBody);

          if (decoded is Map<String, dynamic>) {
            data = decoded;
          }
        } catch (_) {
          // Body không phải JSON (thường là lỗi 500 dạng plain text của
          // server, hoặc HTML từ proxy). Nếu response là lỗi thì báo lỗi
          // thật của server thay vì đổ cho "dữ liệu không hợp lệ".
          if (response.statusCode < 200 || response.statusCode >= 300) {
            throw ApiException(
              statusCode: response.statusCode,
              message:
                  'Máy chủ gặp sự cố (${response.statusCode}). Hãy kiểm tra backend và database đang chạy.',
            );
          }
          data = {};
        }
      }

      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw ApiException(
          statusCode: response.statusCode,
          message: _extractErrorMessage(data),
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

/// Đọc thông điệp lỗi từ response, chấp nhận cả hai khuôn:
/// - Khuôn lỗi thống nhất của dự án: {"error": {"code", "message"}}
/// - Khuôn mặc định của FastAPI:     {"detail": "..."}
String _extractErrorMessage(Map<String, dynamic> data) {
  final error = data['error'];
  if (error is Map<String, dynamic>) {
    final message = error['message'];
    if (message is String && message.isNotEmpty) return message;
  }

  final detail = data['detail'];
  if (detail is String && detail.isNotEmpty) return detail;
  if (detail is List && detail.isNotEmpty) return detail.first.toString();

  return 'Có lỗi xảy ra.';
}

/// Chuyển body lỗi thành ApiException theo khuôn lỗi thống nhất (mục 1.5).
ApiException parseApiError(int statusCode, String body) {
  try {
    final decoded = jsonDecode(body) as Map<String, dynamic>;
    final error = decoded['error'] as Map<String, dynamic>? ?? {};
    final details = error['details'] as Map<String, dynamic>? ?? {};
    return ApiException(
      code: (error['code'] as String?) ?? 'UNKNOWN_ERROR',
      message: (error['message'] as String?) ?? 'Có lỗi xảy ra. Vui lòng thử lại.',
      fields: Map<String, dynamic>.from(details['fields'] ?? {}),
      statusCode: statusCode,
    );
  } catch (_) {
    return ApiException(
      statusCode: statusCode,
      message: 'Có lỗi xảy ra. Vui lòng thử lại.',
    );
  }
}