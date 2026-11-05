class AnalysisErrorInfo {
  final String code;
  final String message;

  const AnalysisErrorInfo({
    required this.code,
    required this.message,
  });

  factory AnalysisErrorInfo.fromJson(Map<String, dynamic> json) {
    return AnalysisErrorInfo(
      code: (json['code'] ?? '').toString(),
      message: (json['message'] ?? '').toString(),
    );
  }
}

class Citation {
  final String legalChunkId;
  final String law;
  final String article;
  final String quote;

  const Citation({
    required this.legalChunkId,
    required this.law,
    required this.article,
    required this.quote,
  });

  factory Citation.fromJson(Map<String, dynamic> json) {
    return Citation(
      legalChunkId: (json['legal_chunk_id'] ?? '').toString(),
      law: (json['law'] ?? '').toString(),
      article: (json['article'] ?? '').toString(),
      quote: (json['quote'] ?? '').toString(),
    );
  }
}

class AnalysisClause {
  final String clauseId;
  final int clauseNo;
  final String content;
  final String assessmentStatus;
  final String? riskLevel;
  final bool? isViolation;
  final String reason;
  final double? confidence;
  final List<Citation> citations;

  const AnalysisClause({
    required this.clauseId,
    required this.clauseNo,
    required this.content,
    required this.assessmentStatus,
    required this.riskLevel,
    required this.isViolation,
    required this.reason,
    required this.confidence,
    required this.citations,
  });

  factory AnalysisClause.fromJson(Map<String, dynamic> json) {
    final rawCitations = (json['citations'] as List<dynamic>? ?? const []);
    return AnalysisClause(
      clauseId: (json['clause_id'] ?? '').toString(),
      clauseNo: (json['clause_no'] as num?)?.toInt() ?? 0,
      content: (json['content'] ?? '').toString(),
      assessmentStatus: (json['assessment_status'] ?? '').toString(),
      riskLevel: json['risk_level']?.toString(),
      isViolation: json['is_violation'] as bool?,
      reason: (json['reason'] ?? '').toString(),
      confidence: (json['confidence'] as num?)?.toDouble(),
      citations: rawCitations
          .whereType<Map<String, dynamic>>()
          .map(Citation.fromJson)
          .toList(),
    );
  }
}

class AnalysisSummary {
  final int totalClauses;
  final int high;
  final int medium;
  final int low;
  final int insufficient;

  const AnalysisSummary({
    required this.totalClauses,
    required this.high,
    required this.medium,
    required this.low,
    required this.insufficient,
  });

  factory AnalysisSummary.fromJson(Map<String, dynamic> json) {
    return AnalysisSummary(
      totalClauses: (json['total_clauses'] as num?)?.toInt() ?? 0,
      high: (json['high'] as num?)?.toInt() ?? 0,
      medium: (json['medium'] as num?)?.toInt() ?? 0,
      low: (json['low'] as num?)?.toInt() ?? 0,
      insufficient: (json['insufficient'] as num?)?.toInt() ?? 0,
    );
  }
}

class AnalysisResult {
  final String sessionId;
  final String status;
  final String? contractType;
  final int? processingTimeMs;
  final AnalysisSummary? summary;
  final List<AnalysisClause> clauses;
  final AnalysisErrorInfo? error;

  const AnalysisResult({
    required this.sessionId,
    required this.status,
    required this.contractType,
    required this.processingTimeMs,
    required this.summary,
    required this.clauses,
    required this.error,
  });

  bool get isAnalyzing => status == 'analyzing';
  bool get isCompleted => status == 'completed';
  bool get isFailed => status == 'failed';

  factory AnalysisResult.fromJson(Map<String, dynamic> json) {
    final rawClauses = (json['clauses'] as List<dynamic>? ?? const []);
    final summaryMap = json['summary'] as Map<String, dynamic>?;
    final errorMap = json['error'] as Map<String, dynamic>?;

    return AnalysisResult(
      sessionId: (json['session_id'] ?? '').toString(),
      status: (json['status'] ?? '').toString(),
      contractType: json['contract_type']?.toString(),
      processingTimeMs: (json['processing_time_ms'] as num?)?.toInt(),
      summary: summaryMap == null ? null : AnalysisSummary.fromJson(summaryMap),
      clauses: rawClauses
          .whereType<Map<String, dynamic>>()
          .map(AnalysisClause.fromJson)
          .toList(),
      error: errorMap == null ? null : AnalysisErrorInfo.fromJson(errorMap),
    );
  }
}

class ChatMessage {
  final String id;
  final String role;
  final String content;
  final String? answerStatus;
  final List<Citation> citations;
  final DateTime? createdAt;

  const ChatMessage({
    required this.id,
    required this.role,
    required this.content,
    required this.answerStatus,
    required this.citations,
    required this.createdAt,
  });

  bool get isUser => role == 'user';

  factory ChatMessage.fromJson(Map<String, dynamic> json) {
    final rawCitations = (json['citations'] as List<dynamic>? ?? const []);
    final createdAtRaw = json['created_at']?.toString();
    return ChatMessage(
      id: (json['id'] ?? '').toString(),
      role: (json['role'] ?? '').toString(),
      content: (json['content'] ?? '').toString(),
      answerStatus: json['answer_status']?.toString(),
      citations: rawCitations
          .whereType<Map<String, dynamic>>()
          .map(Citation.fromJson)
          .toList(),
      createdAt: createdAtRaw == null ? null : DateTime.tryParse(createdAtRaw),
    );
  }
}

class ChatMessagesPage {
  final String sessionId;
  final String clauseId;
  final int remainingQuestions;
  final int page;
  final int pageSize;
  final int total;
  final List<ChatMessage> items;

  const ChatMessagesPage({
    required this.sessionId,
    required this.clauseId,
    required this.remainingQuestions,
    required this.page,
    required this.pageSize,
    required this.total,
    required this.items,
  });

  factory ChatMessagesPage.fromJson(Map<String, dynamic> json) {
    final rawItems = (json['items'] as List<dynamic>? ?? const []);
    return ChatMessagesPage(
      sessionId: (json['session_id'] ?? '').toString(),
      clauseId: (json['clause_id'] ?? '').toString(),
      remainingQuestions: (json['remaining_questions'] as num?)?.toInt() ?? 0,
      page: (json['page'] as num?)?.toInt() ?? 1,
      pageSize: (json['page_size'] as num?)?.toInt() ?? 20,
      total: (json['total'] as num?)?.toInt() ?? 0,
      items: rawItems
          .whereType<Map<String, dynamic>>()
          .map(ChatMessage.fromJson)
          .toList(),
    );
  }
}

class ChatReply {
  final String messageId;
  final String answerStatus;
  final String answer;
  final int remainingQuestions;
  final List<Citation> citations;

  const ChatReply({
    required this.messageId,
    required this.answerStatus,
    required this.answer,
    required this.remainingQuestions,
    required this.citations,
  });

  factory ChatReply.fromJson(Map<String, dynamic> json) {
    final rawCitations = (json['citations'] as List<dynamic>? ?? const []);
    return ChatReply(
      messageId: (json['message_id'] ?? '').toString(),
      answerStatus: (json['answer_status'] ?? '').toString(),
      answer: (json['answer'] ?? '').toString(),
      remainingQuestions: (json['remaining_questions'] as num?)?.toInt() ?? 0,
      citations: rawCitations
          .whereType<Map<String, dynamic>>()
          .map(Citation.fromJson)
          .toList(),
    );
  }
}

class LegalArticle {
  final String id;
  final String law;
  final String lawType;
  final String chapter;
  final String articleNumber;
  final String title;
  final String content;
  final String? effectiveDate;
  final String? source;

  const LegalArticle({
    required this.id,
    required this.law,
    required this.lawType,
    required this.chapter,
    required this.articleNumber,
    required this.title,
    required this.content,
    required this.effectiveDate,
    required this.source,
  });

  factory LegalArticle.fromJson(Map<String, dynamic> json) {
    return LegalArticle(
      id: (json['id'] ?? '').toString(),
      law: (json['law'] ?? '').toString(),
      lawType: (json['law_type'] ?? '').toString(),
      chapter: (json['chapter'] ?? '').toString(),
      articleNumber: (json['article_number'] ?? '').toString(),
      title: (json['title'] ?? '').toString(),
      content: (json['content'] ?? '').toString(),
      effectiveDate: json['effective_date']?.toString(),
      source: json['source']?.toString(),
    );
  }
}
