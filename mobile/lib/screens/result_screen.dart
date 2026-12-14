import 'package:flutter/material.dart';

import '../models/analysis.dart';
import '../widgets/citation_card.dart';
import '../widgets/risk_badge.dart';
import '../widgets/export_pdf_button.dart';
import 'chat_screen.dart';
import 'legal_article_screen.dart';

class ResultScreen extends StatelessWidget {
  const ResultScreen({
    super.key,
    required this.result,
    required this.accessToken,
  });

  final AnalysisResult result;
  final String accessToken;

  @override
  Widget build(BuildContext context) {
    final summary = result.summary;

    return Scaffold(
      backgroundColor: const Color(0xFFF4F2EE),
      appBar: AppBar(
        backgroundColor: const Color(0xFFF4F2EE),
        foregroundColor: const Color(0xFF1B2D4E),
        elevation: 0,
        title: const Text('Analysis result'),
      ),
      body: Column(
        children: [
          if (summary != null)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
              child: Row(
                children: [
                  _summaryCard(
                    'High',
                    summary.high,
                    const Color(0xFFD8684E),
                  ),
                  const SizedBox(width: 8),
                  _summaryCard(
                    'Medium',
                    summary.medium,
                    const Color(0xFFE8B552),
                  ),
                  const SizedBox(width: 8),
                  _summaryCard(
                    'Low',
                    summary.low,
                    const Color(0xFF7FBC8C),
                  ),
                  const SizedBox(width: 8),
                  _summaryCard(
                    'No evidence',
                    summary.insufficient,
                    const Color(0xFFB7B7B7),
                  ),
                ],
              ),
            ),
          Expanded(
            child: result.clauses.isEmpty
                ? const Center(
                    child: Padding(
                      padding: EdgeInsets.all(24),
                      child: Text(
                        'Không có điều khoản nào để hiển thị.',
                        textAlign: TextAlign.center,
                        style: TextStyle(
                          color: Color(0xFF6B6B6B),
                        ),
                      ),
                    ),
                  )
                : ListView.separated(
                    padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                    itemCount: result.clauses.length,
                    separatorBuilder: (_, __) => const SizedBox(height: 10),
                    itemBuilder: (context, index) {
                      final clause = result.clauses[index];

                      return Container(
                        padding: const EdgeInsets.all(14),
                        decoration: BoxDecoration(
                          color: Colors.white,
                          borderRadius: BorderRadius.circular(14),
                          border: Border.all(
                            color: const Color(0xFFE5E0D2),
                          ),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Text(
                                  'Article ${clause.clauseNo}',
                                  style: const TextStyle(
                                    fontWeight: FontWeight.w700,
                                    color: Color(0xFF1B2D4E),
                                  ),
                                ),
                                const Spacer(),
                                RiskBadge(level: clause.riskLevel),
                              ],
                            ),
                            const SizedBox(height: 8),
                            Text(
                              clause.content,
                              style: const TextStyle(
                                color: Color(0xFF3A3A3A),
                                height: 1.4,
                              ),
                            ),
                            const SizedBox(height: 8),
                            Text(
                              clause.reason,
                              style: const TextStyle(
                                color: Color(0xFF6B6B6B),
                                fontSize: 13,
                                height: 1.4,
                              ),
                            ),
                            if (clause.citations.isNotEmpty) ...[
                              const SizedBox(height: 10),
                              Wrap(
                                spacing: 6,
                                runSpacing: 6,
                                children: clause.citations
                                    .map(
                                      (citation) => CitationCard(
                                        citation: citation,
                                        onTap: () {
                                          Navigator.of(context).push(
                                            MaterialPageRoute(
                                              builder: (_) =>
                                                  LegalArticleScreen(
                                                chunkId: citation.legalChunkId,
                                                accessToken: accessToken,
                                              ),
                                            ),
                                          );
                                        },
                                      ),
                                    )
                                    .toList(),
                              ),
                            ],
                            const SizedBox(height: 10),
                            SizedBox(
                              width: double.infinity,
                              child: OutlinedButton(
                                onPressed: () {
                                  Navigator.of(context).push(
                                    MaterialPageRoute(
                                      builder: (_) => ChatScreen(
                                        accessToken: accessToken,
                                        sessionId: result.sessionId,
                                        clauseId: clause.clauseId,
                                        clauseNo: clause.clauseNo,
                                        clauseRiskLevel: clause.riskLevel ??
                                            'INSUFFICIENT_EVIDENCE',
                                        clauseLabel: clause.content,
                                      ),
                                    ),
                                  );
                                },
                                style: OutlinedButton.styleFrom(
                                  foregroundColor: const Color(0xFF1B2D4E),
                                  side: const BorderSide(
                                    color: Color(0xFFCFD3DE),
                                  ),
                                  shape: RoundedRectangleBorder(
                                    borderRadius: BorderRadius.circular(12),
                                  ),
                                ),
                                child: const Text(
                                  'Ask about this clause',
                                ),
                              ),
                            ),
                          ],
                        ),
                      );
                    },
                  ),
          ),

          // Chỉ hiển thị xuất PDF khi phân tích hoàn tất.
          if (result.isCompleted)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
              child: ExportPdfButton(
                accessToken: accessToken,
                sessionId: result.sessionId,
              ),
            ),

          Padding(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
            child: SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: () => _goHome(context),
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF1B2D4E),
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                child: const Text('Return to home page'),
              ),
            ),
          ),
        ],
      ),
    );
  }

  void _goHome(BuildContext context) {
    final navigator = Navigator.of(context);

    if (navigator.canPop()) {
      navigator.popUntil((route) => route.isFirst);
    } else {
      navigator.pushNamedAndRemoveUntil(
        '/home',
        (route) => false,
      );
    }
  }

  Widget _summaryCard(String label, int value, Color color) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 10),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: const Color(0xFFE5E0D2),
          ),
        ),
        child: Column(
          children: [
            Text(
              '$value',
              style: TextStyle(
                color: color,
                fontWeight: FontWeight.w800,
                fontSize: 18,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              label,
              style: const TextStyle(
                color: Color(0xFF666666),
                fontSize: 11,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
