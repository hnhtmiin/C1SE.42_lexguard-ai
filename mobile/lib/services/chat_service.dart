import '../config/api_config.dart';
import '../models/analysis.dart';
import 'api_client.dart';

class ChatService {
  const ChatService({
    ApiClient client = const ApiClient(),
  }) : _client = client;

  final ApiClient _client;

  Future<ChatMessagesPage> getMessages({
    required String accessToken,
    required String sessionId,
    required String clauseId,
    int page = 1,
    int pageSize = 20,
  }) async {
    final base = ApiConfig.clauseMessages(sessionId, clauseId);
    final url = '$base?page=$page&page_size=$pageSize';
    final json = await _client.getJson(url, accessToken: accessToken);
    return ChatMessagesPage.fromJson(json);
  }

  Future<ChatReply> sendQuestion({
    required String accessToken,
    required String sessionId,
    required String clauseId,
    required String message,
  }) async {
    final json = await _client.postJson(
      ApiConfig.clauseChat(sessionId, clauseId),
      accessToken: accessToken,
      body: {'message': message},
    );
    return ChatReply.fromJson(json);
  }
}
