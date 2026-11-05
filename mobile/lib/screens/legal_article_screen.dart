import 'package:flutter/material.dart';

import '../models/analysis.dart';
import '../services/analysis_service.dart';
import '../services/api_client.dart';
import 'session_expired_screen.dart';

class LegalArticleScreen extends StatefulWidget {
  const LegalArticleScreen({
    super.key,
    required this.chunkId,
    required this.accessToken,
  });

  final String chunkId;
  final String accessToken;

  @override
  State<LegalArticleScreen> createState() => _LegalArticleScreenState();
}

class _LegalArticleScreenState extends State<LegalArticleScreen> {
  final _service = const AnalysisService();
  LegalArticle? _article;
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final article = await _service.getLegalArticle(
        accessToken: widget.accessToken,
        chunkId: widget.chunkId,
      );
      if (!mounted) return;
      setState(() => _article = article);
    } on ApiException catch (e) {
      if (!mounted) return;
      if (e.statusCode == 410 || e.code == 'SESSION_EXPIRED') {
        Navigator.of(context).pushReplacement(
          MaterialPageRoute(builder: (_) => const SessionExpiredScreen()),
        );
        return;
      }
      setState(() => _error = e.message);
    } catch (_) {
      if (!mounted) return;
      setState(() => _error = 'Không thể tải điều luật.');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final article = _article;

    return Scaffold(
      backgroundColor: const Color(0xFFF4F2EE),
      appBar: AppBar(
        backgroundColor: const Color(0xFFF4F2EE),
        foregroundColor: const Color(0xFF1B2D4E),
        elevation: 0,
        title: const Text('Legal article'),
      ),
      body: _loading
          ? const Center(
              child: CircularProgressIndicator(color: Color(0xFF1B2D4E)),
            )
          : _error != null
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Text(_error!, textAlign: TextAlign.center),
                  ),
                )
              : article == null
                  ? const Center(child: Text('Không có dữ liệu điều luật.'))
                  : SingleChildScrollView(
                      padding: const EdgeInsets.all(16),
                      child: Container(
                        padding: const EdgeInsets.all(16),
                        decoration: BoxDecoration(
                          color: Colors.white,
                          borderRadius: BorderRadius.circular(16),
                          border: Border.all(color: const Color(0xFFE4DECF)),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              article.law,
                              style: const TextStyle(
                                fontWeight: FontWeight.w700,
                                color: Color(0xFF1B2D4E),
                                fontSize: 18,
                              ),
                            ),
                            const SizedBox(height: 6),
                            Text(
                              '${article.articleNumber} — ${article.title}',
                              style: const TextStyle(
                                fontWeight: FontWeight.w600,
                                color: Color(0xFFAD5A42),
                              ),
                            ),
                            if (article.chapter.isNotEmpty) ...[
                              const SizedBox(height: 6),
                              Text(
                                article.chapter,
                                style: const TextStyle(
                                    color: Color(0xFF7A7A7A), fontSize: 13),
                              ),
                            ],
                            const SizedBox(height: 14),
                            Text(
                              article.content,
                              style: const TextStyle(
                                color: Color(0xFF2A2A2A),
                                height: 1.5,
                              ),
                            ),
                            if ((article.effectiveDate ?? '').isNotEmpty) ...[
                              const SizedBox(height: 14),
                              Text(
                                'Hiệu lực: ${article.effectiveDate}',
                                style: const TextStyle(
                                    fontSize: 12, color: Color(0xFF7A7A7A)),
                              ),
                            ],
                          ],
                        ),
                      ),
                    ),
    );
  }
}
