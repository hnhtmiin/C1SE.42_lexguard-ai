// Màn hình KẾT QUẢ phân tích rủi ro sau khi AI phân tích xong.
// Số liệu lấy thật từ `GET /api/analysis/{session_id}` (xem AnalysisResult).
import 'package:flutter/material.dart';

import '../models/analysis.dart';
import 'chat_screen.dart';
import 'clause_detail_screen.dart';
import 'legal_article_screen.dart';
import '../widgets/risk_badge.dart';

class RiskAnalysisScreen extends StatelessWidget {
  final AnalysisResult result;
  final String accessToken;

  const RiskAnalysisScreen({
    super.key,
    required this.result,
    required this.accessToken,
  });

  // Design dùng 3 ô đếm, backend trả 4 nhóm (high/medium/low/insufficient)
  // -> "Cần lưu ý" là gộp medium + insufficient.
  String get _contractName {
    switch (result.contractType) {
      case 'labor':
        return 'Labor contract, ABC Co.';
      case 'lease':
        return 'Lease contract, ABC Co.';
      default:
        return 'Kết quả phân tích';
    }
  }

  @override
  Widget build(BuildContext context) {
    final summary = result.summary;
    final total = summary?.totalClauses ?? result.clauses.length;
    final good = summary?.low ?? 0;
    final mustFix = summary?.high ?? 0;
    final attention = (summary?.medium ?? 0) + (summary?.insufficient ?? 0);

    final String verdict;
    final Color verdictColor;
    if (mustFix > 0) {
      verdict = 'CẦN CHUẨN BỊ THÊM';
      verdictColor = const Color(0xFFD8684E);
    } else if (attention > 0) {
      verdict = 'CẦN XEM LẠI';
      verdictColor = const Color(0xFFE8B552);
    } else {
      verdict = 'TỐT';
      verdictColor = const Color(0xFF7FBC8C);
    }

    final String overview;
    if (mustFix > 0) {
      overview =
          'Hợp đồng này cần chỉnh sửa nhưng vẫn có $attention điểm chưa chắc '
          'chắn cần xem lại trước khi ký.';
    } else if (attention > 0) {
      overview =
          'Chưa phát hiện vi phạm nghiêm trọng, còn $attention điểm cần xem '
          'lại trước khi ký.';
    } else {
      overview =
          'Không phát hiện vi phạm trong $total điều khoản đã phân tích.';
    }

    return Scaffold(
      backgroundColor: const Color(0xFFF7F5F0),
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0.5,
        leading: IconButton(
          icon: const Icon(
            Icons.arrow_back_ios,
            color: Color(0xFF151E32),
            size: 20,
          ),
          onPressed: () => Navigator.pop(context),
        ),
        title: Text(
          _contractName,
          style: const TextStyle(
            color: Color(0xFF151E32),
            fontWeight: FontWeight.bold,
            fontSize: 16,
          ),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Expanded(
                  child: Text(
                    'Tổng quan',
                    style: TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                      color: Color(0xFF151E32),
                    ),
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 4,
                  ),
                  decoration: BoxDecoration(
                    color: verdictColor.withValues(alpha: 0.15),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(
                    verdict,
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: verdictColor,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              overview,
              style: const TextStyle(
                fontSize: 13,
                color: Color(0xFF7A7062),
                height: 1.4,
              ),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: _counterTile(
                      'Điều tốt', good, total, const Color(0xFF7FBC8C)),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: _counterTile(
                      'Cần sửa', mustFix, total, const Color(0xFFD8684E)),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: _counterTile(
                      'Cần lưu ý', attention, total, const Color(0xFFE8B552)),
                ),
              ],
            ),
            const SizedBox(height: 16),
            for (final clause in result.clauses) _clauseCard(context, clause),
            const SizedBox(height: 8),
            // Backend chưa có endpoint xuất báo cáo (ApiConfig.analysisReport
            // trỏ tới /report chưa tồn tại) -> nút này vẫn chỉ là placeholder.
            SizedBox(
              width: double.infinity,
              height: 48,
              child: ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF151E32),
                  elevation: 0,
                ),
                onPressed: () {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                      content: Text(
                        'Đang xuất báo cáo phân tích rủi ro...',
                      ),
                      backgroundColor: Colors.green,
                    ),
                  );
                },
                icon: const Icon(
                  Icons.picture_as_pdf_outlined,
                  color: Colors.white,
                ),
                label: const Text(
                  'Export PDF report',
                  style: TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.bold,
                    fontSize: 14,
                  ),
                ),
              ),
            ),
            const SizedBox(height: 12),
            Center(
              child: Text(
                'Reference tool only – not a substitute for a lawyer.',
                style: TextStyle(
                  fontSize: 11,
                  color: Colors.grey.shade600,
                  fontStyle: FontStyle.italic,
                ),
              ),
            ),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  Widget _counterTile(String label, int value, int total, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        children: [
          Text(
            '$value/$total',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: color,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            label,
            style: const TextStyle(
              fontSize: 11,
              color: Color(0xFF7A7062),
            ),
          ),
        ],
      ),
    );
  }

  Color _riskColor(String? level) {
    switch (level) {
      case 'HIGH':
        return const Color(0xFFD8684E);
      case 'MEDIUM':
        return const Color(0xFFE8B552);
      case 'LOW':
        return const Color(0xFF7FBC8C);
      default:
        return const Color(0xFFB7B7B7);
    }
  }

  Widget _clauseCard(BuildContext context, AnalysisClause clause) {
    final firstCitation =
        clause.citations.isEmpty ? null : clause.citations.first;

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      // Vẽ thanh accent bằng border trái thay cho Row + stretch. Row stretch nằm
      // trong SingleChildScrollView có chiều cao vô hạn sẽ crash
      // "BoxConstraints forces an infinite height" và cả body không vẽ gì.
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border(
          left: BorderSide(color: _riskColor(clause.riskLevel), width: 4),
        ),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: () {
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (context) => ClauseDetailScreen(
                articleTitle: 'Article ${clause.clauseNo}',
                riskLevel: clause.riskLevel ?? 'INSUFFICIENT_EVIDENCE',
                description: clause.reason,
                lawReference: firstCitation == null
                    ? ''
                    : '${firstCitation.law}, ${firstCitation.article}',
              ),
            ),
          );
        },
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      'Article ${clause.clauseNo}',
                      style: const TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.bold,
                        color: Color(0xFF151E32),
                      ),
                    ),
                  ),
                  RiskBadge(level: clause.riskLevel),
                ],
              ),
              const SizedBox(height: 6),
              Text(
                clause.reason.isEmpty ? clause.content : clause.reason,
                style: const TextStyle(
                  fontSize: 13,
                  color: Colors.black87,
                  height: 1.4,
                ),
              ),
              const SizedBox(height: 8),
              if (clause.citations.isEmpty)
                Text(
                  'Insufficient evidence to assess this clause',
                  style: TextStyle(
                    fontSize: 12,
                    fontStyle: FontStyle.italic,
                    color: Colors.grey.shade600,
                  ),
                )
              else
                for (final citation in clause.citations)
                  _citationRow(context, clause, citation),
              _askRow(context, clause),
            ],
          ),
        ),
      ),
    );
  }

  Widget _citationRow(
    BuildContext context,
    AnalysisClause clause,
    Citation citation,
  ) {
    // legal_chunk_id rỗng chỉ xảy ra khi backend trả trích dẫn không liên kết
    // được điều luật -> không có gì để mở, nên tắt va chạm.
    final chunkId = citation.legalChunkId;

    return InkWell(
      onTap: chunkId.isEmpty
          ? null
          : () {
              Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (context) => LegalArticleScreen(
                    chunkId: chunkId,
                    accessToken: accessToken,
                  ),
                ),
              );
            },
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 6),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(
                  Icons.balance,
                  size: 18,
                  color: Color(0xFF1B2D4E),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    '${citation.law}, ${citation.article}',
                    style: const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: Color(0xFFAD5A42),
                    ),
                  ),
                ),
                if (clause.confidence != null)
                  Text(
                    'Confidence ${clause.confidence!.toStringAsFixed(2)}',
                    style: TextStyle(
                      fontSize: 11,
                      color: Colors.grey.shade600,
                    ),
                  ),
              ],
            ),
            const SizedBox(height: 2),
            const Padding(
              padding: EdgeInsets.only(left: 26),
              child: Text(
                'View full article ›',
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: Color(0xFF1B2D4E),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _askRow(BuildContext context, AnalysisClause clause) {
    return InkWell(
      onTap: () {
        Navigator.push(
          context,
          MaterialPageRoute(
            builder: (context) => ChatScreen(
              accessToken: accessToken,
              sessionId: result.sessionId,
              clauseId: clause.clauseId,
              clauseNo: clause.clauseNo,
              clauseRiskLevel: clause.riskLevel ?? 'INSUFFICIENT_EVIDENCE',
              clauseLabel: clause.content,
            ),
          ),
        );
      },
      child: Padding(
        padding: const EdgeInsets.only(top: 8),
        child: Row(
          children: [
            Icon(
              Icons.check_box_outline_blank,
              size: 18,
              color: Colors.grey.shade500,
            ),
            const SizedBox(width: 8),
            const Text(
              'Ask more about this clause',
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: Color(0xFF1B2D4E),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
