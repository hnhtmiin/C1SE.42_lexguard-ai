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
