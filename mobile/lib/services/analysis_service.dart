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
    final json = await _client.getJson(ApiConfig.analysisBySession(sessionId),
        accessToken: accessToken);
    return AnalysisResult.fromJson(json);
  }

  /// Gửi lại văn bản đã sửa trước khi phân tích.
  /// Backend: PUT /api/contracts/{session_id}/text (chỉ được sửa khi phiên
  /// còn ở trạng thái "extracted").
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
  /// Backend: POST /api/contracts/{session_id}/analyze trả 202, kết quả lấy
  /// bằng getAnalysis (poll).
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
