import 'package:flutter/material.dart';

import '../models/analysis.dart';
import '../services/analysis_service.dart';
import '../services/api_client.dart';
import '../services/chat_service.dart';
import '../widgets/citation_card.dart';
import 'analyzing_screen.dart';
import 'legal_article_screen.dart';
import 'session_expired_screen.dart';

class ChatScreen extends StatefulWidget {
  const ChatScreen({
    super.key,
    required this.accessToken,
    required this.sessionId,
    required this.clauseId,
    required this.clauseNo,
    required this.clauseRiskLevel,
    required this.clauseLabel,
    this.maxQuestions = 20,
  });

  final String accessToken;
  final String sessionId;
  final String clauseId;
  final int clauseNo;
  final String clauseRiskLevel;
  final String clauseLabel;
  final int maxQuestions;

  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  static const _bg = Color(0xFFF4F2EE);
  static const _ink = Color(0xFF1B2D4E);
  static const _bubbleUser = Color(0xFF1F2747);
  static const _bubbleAssistant = Colors.white;

  final _service = const ChatService();
  final _controller = TextEditingController();
  final _scrollController = ScrollController();

  List<ChatMessage> _messages = [];
  bool _loading = true;
  bool _sending = false;
  bool _isReanalyzing = false;
  String? _error;
  int? _remainingQuestions; // null = chưa load xong

  bool get _limitReached => _remainingQuestions != null && _remainingQuestions! <= 0;
  String get _riskLabel => widget.clauseRiskLevel.toUpperCase();

  @override
  void initState() {
    super.initState();
    _loadMessages();
  }

  @override
  void dispose() {
    _controller.dispose();
    _scrollController.dispose();
    super.dispose();
  }

  Future<void> _loadMessages() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final page = await _service.getMessages(
        accessToken: widget.accessToken,
        sessionId: widget.sessionId,
        clauseId: widget.clauseId,
      );
      if (!mounted) return;
      setState(() {
        _messages = page.items;
        _remainingQuestions = page.remainingQuestions;
      });
      _scrollToBottom();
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
      setState(() => _error = 'Không thể tải hội thoại.');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _send() async {
    final text = _controller.text.trim();
    if (text.isEmpty || _sending || _limitReached) return;

    setState(() {
      _sending = true;
      _error = null;
      _messages = [
        ..._messages,
        ChatMessage(
          id: 'local-user-${DateTime.now().millisecondsSinceEpoch}',
          role: 'user',
          content: text,
          answerStatus: null,
          citations: const [],
          createdAt: DateTime.now(),
        ),
      ];
    });
    _controller.clear();
    _scrollToBottom();

    try {
      final reply = await _service.sendQuestion(
        accessToken: widget.accessToken,
        sessionId: widget.sessionId,
        clauseId: widget.clauseId,
        message: text,
      );
      if (!mounted) return;

      setState(() {
        _remainingQuestions = reply.remainingQuestions;
        _messages = [
          ..._messages,
          ChatMessage(
            id: reply.messageId,
            role: 'assistant',
            content: reply.answer,
            answerStatus: reply.answerStatus,
            citations: reply.citations,
            createdAt: DateTime.now(),
          ),
        ];
      });
      _scrollToBottom();
    } on ApiException catch (e) {
      if (!mounted) return;
      if (e.statusCode == 410 || e.code == 'SESSION_EXPIRED') {
        Navigator.of(context).pushReplacement(
          MaterialPageRoute(builder: (_) => const SessionExpiredScreen()),
        );
        return;
      }
      if (e.code == 'CHAT_LIMIT_EXCEEDED') {
        setState(() {
          _remainingQuestions = 0;
          _error = null;
        });
      } else {
        setState(() => _error = e.message);
      }
    } catch (_) {
      if (!mounted) return;
      setState(() => _error = 'Không thể gửi câu hỏi.');
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scrollController.hasClients) return;
      _scrollController.animateTo(
        _scrollController.position.maxScrollExtent + 180,
        duration: const Duration(milliseconds: 220),
        curve: Curves.easeOut,
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: _bg,
      appBar: AppBar(
        backgroundColor: _bg,
        foregroundColor: _ink,
        elevation: 0,
        titleSpacing: 0,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Ask about this clause',
              style: TextStyle(fontSize: 28, fontWeight: FontWeight.w700),
            ),
            Text(
              'Article ${widget.clauseNo} — ${widget.clauseLabel} · $_riskLabel',
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontSize: 15,
                color: Color(0xFFB55B44),
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 10),
            child: Align(
              alignment: Alignment.centerRight,
              child: Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                decoration: BoxDecoration(
                  color: _limitReached
                      ? const Color(0xFFC45A49)
                      : const Color(0xFFEFE6D3),
                  borderRadius: BorderRadius.circular(999),
                ),
                child: Text(
                  _remainingQuestions == null
                      ? '...'
                      : '$_remainingQuestions/${widget.maxQuestions} questions left',
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w700,
                    color:
                        _limitReached ? Colors.white : const Color(0xFF8D7443),
                  ),
                ),
              ),
            ),
          ),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Text(
                _error!,
                style: const TextStyle(color: Colors.red, fontSize: 13),
              ),
            ),
          Expanded(
            child: _loading
                ? const Center(
                    child: CircularProgressIndicator(color: _ink),
                  )
                : ListView.separated(
                    controller: _scrollController,
                    padding: const EdgeInsets.fromLTRB(14, 0, 14, 12),
                    itemCount: _messages.length + (_limitReached ? 1 : 0),
                    separatorBuilder: (_, __) => const SizedBox(height: 8),
                    itemBuilder: (context, index) {
                      if (_limitReached && index == _messages.length) {
                        return _buildLimitReachedCard();
                      }
                      final msg = _messages[index];
                      return _buildMessage(msg);
                    },
                  ),
          ),
          _buildInputArea(),
        ],
      ),
    );
  }

  Widget _buildMessage(ChatMessage message) {
    final isUser = message.isUser;
    return Column(
      crossAxisAlignment:
          isUser ? CrossAxisAlignment.end : CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment:
              isUser ? MainAxisAlignment.end : MainAxisAlignment.start,
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            if (!isUser)
              Container(
                width: 24,
                height: 24,
                alignment: Alignment.center,
                margin: const EdgeInsets.only(right: 8),
                decoration: const BoxDecoration(
                  color: Color(0xFFEEE2C4),
                  shape: BoxShape.circle,
                ),
                child:
                    const Text('✦', style: TextStyle(color: Color(0xFF90733A))),
              ),
            Flexible(
              child: Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                decoration: BoxDecoration(
                  color: isUser ? _bubbleUser : _bubbleAssistant,
                  borderRadius: BorderRadius.circular(16),
                  border: isUser
                      ? null
                      : Border.all(color: const Color(0xFFE5E0D2)),
                ),
                child: Text(
                  message.content,
                  style: TextStyle(
                    color: isUser ? Colors.white : const Color(0xFF2F2F2F),
                    height: 1.35,
                    fontSize: 16,
                  ),
                ),
              ),
            ),
          ],
        ),
        if (!isUser && message.citations.isNotEmpty) ...[
          const SizedBox(height: 6),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: message.citations
                .map(
                  (citation) => CitationCard(
                    citation: citation,
                    onTap: () {
                      Navigator.of(context).push(
                        MaterialPageRoute(
                          builder: (_) => LegalArticleScreen(
                            chunkId: citation.legalChunkId,
                            accessToken: widget.accessToken,
                          ),
                        ),
                      );
                    },
                  ),
                )
                .toList(),
          ),
        ],
      ],
    );
  }

  Future<void> _startNewAnalysis() async {
    if (_isReanalyzing) return;
    setState(() => _isReanalyzing = true);
    try {
      await const AnalysisService().reAnalyze(
        accessToken: widget.accessToken,
        sessionId: widget.sessionId,
      );
    } catch (_) {
      // Tiếp tục điều hướng sang màn AnalyzingScreen để thực hiện polling
    }
    if (!mounted) return;
    Navigator.of(context).pushReplacement(
      MaterialPageRoute(
        builder: (_) => AnalyzingScreen(
          sessionId: widget.sessionId,
          accessToken: widget.accessToken,
        ),
      ),
    );
  }

  Widget _buildLimitReachedCard() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(18, 20, 18, 16),
      decoration: BoxDecoration(
        color: const Color(0xFFEEEAE2),
        borderRadius: BorderRadius.circular(18),
      ),
      child: Column(
        children: [
          const Icon(Icons.warning_amber_rounded,
              size: 34, color: Color(0xFF7A6A46)),
          const SizedBox(height: 8),
          Text(
            "You've used all ${widget.maxQuestions} questions",
            style: const TextStyle(
              color: _ink,
              fontSize: 20,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 4),
          const Text(
            'Start a new analysis to keep going.',
            textAlign: TextAlign.center,
            style:
                TextStyle(color: Color(0xFF8A8A8A), fontSize: 16, height: 1.35),
          ),
          const SizedBox(height: 14),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              onPressed: _isReanalyzing ? null : _startNewAnalysis,
              style: ElevatedButton.styleFrom(
                backgroundColor: _ink,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14)),
                padding: const EdgeInsets.symmetric(vertical: 16),
              ),
              child: _isReanalyzing
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                          strokeWidth: 2, color: Colors.white),
                    )
                  : const Text(
                      'New analysis',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildInputArea() {
    final inputDisabled = _limitReached || _sending;
    return Container(
      color: _bg,
      padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
      child: SafeArea(
        top: false,
        child: Column(
          children: [
            Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _controller,
                    enabled: !inputDisabled,
                    minLines: 1,
                    maxLines: 3,
                    decoration: InputDecoration(
                      hintText: _limitReached
                          ? 'Question limit reached'
                          : 'Ask about this clause...',
                      filled: true,
                      fillColor: const Color(0xFFEFEBE2),
                      contentPadding: const EdgeInsets.symmetric(
                          horizontal: 16, vertical: 12),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(999),
                        borderSide: BorderSide.none,
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Material(
                  color: inputDisabled ? const Color(0xFFD7D2C4) : _ink,
                  borderRadius: BorderRadius.circular(999),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(999),
                    onTap: inputDisabled ? null : _send,
                    child: const SizedBox(
                      width: 44,
                      height: 44,
                      child: Icon(Icons.send_rounded, color: Colors.white),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              'Limited to ${widget.maxQuestions} questions per session · answers may say “not enough evidence”',
              style: const TextStyle(fontSize: 12, color: Color(0xFF8C8679)),
            ),
          ],
        ),
      ),
    );
  }
}
