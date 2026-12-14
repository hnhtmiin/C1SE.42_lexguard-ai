import 'dart:typed_data';

import '../config/api_config.dart';
import '../models/analysis.dart';
import 'api_client.dart';

class AnalysisService {
  const AnalysisService({
    ApiClient client = const ApiClient(),
  }) : _client = client;

  final ApiClient _client;

  Future<AnalysisResult> getAnalysis({
    required String accessToken,
    required String sessionId,
  }) async {
    final json = await _client.getJson(
      ApiConfig.analysisBySession(sessionId),
      accessToken: accessToken,
    );
    return AnalysisResult.fromJson(json);
  }

  /// Tải báo cáo phân tích dưới dạng PDF.
  /// Backend: GET /api/analysis/{session_id}/report.pdf
  Future<Uint8List> getAnalysisReportPdf({
    required String accessToken,
    required String sessionId,
  }) {
    return _client.getBytes(
      ApiConfig.analysisReport(sessionId),
      accessToken: accessToken,
    );
  }

  /// Gửi lại văn bản đã sửa trước khi phân tích.
  /// Backend: PUT /api/contracts/{session_id}/text
  Future<void> updateText({
    required String accessToken,
    required String sessionId,
    required String text,
  }) async {
    await _client.putJson(
      ApiConfig.contractText(sessionId),
      accessToken: accessToken,
      body: {'text': text},
    );
  }

  /// Khởi động phân tích.
  /// Backend: POST /api/contracts/{session_id}/analyze
  Future<void> startAnalysis({
    required String accessToken,
    required String sessionId,
  }) async {
    await _client.postJson(
      ApiConfig.contractAnalyze(sessionId),
      accessToken: accessToken,
    );
  }

  Future<LegalArticle> getLegalArticle({
    required String accessToken,
    required String chunkId,
  }) async {
    final json = await _client.getJson(
      ApiConfig.legalChunkById(chunkId),
      accessToken: accessToken,
    );
    return LegalArticle.fromJson(json);
  }

  Future<void> reAnalyze({
    required String accessToken,
    required String sessionId,
  }) async {
    await _client.postJson(
      ApiConfig.reAnalyze(sessionId),
      accessToken: accessToken,
    );
  }
}
