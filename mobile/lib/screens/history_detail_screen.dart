import 'package:flutter/material.dart';

import '../config/api_config.dart';
import '../models/history.dart';
import '../services/analysis_service.dart';
import '../services/api_client.dart';
import 'analyzing_screen.dart';
import 'result_screen.dart';
import 'review_edit_screen.dart';
import 'session_expired_screen.dart';

class HistoryDetailScreen extends StatefulWidget {
  const HistoryDetailScreen({super.key, required this.entry});

  final HistoryEntry entry;

  @override
  State<HistoryDetailScreen> createState() => _HistoryDetailScreenState();
}

class _HistoryDetailScreenState extends State<HistoryDetailScreen> {
  late Future<Widget> _detail = _loadDetail();

  Future<Widget> _loadDetail() async {
    final token = ApiClient.accessToken;
    if (token == null || token.isEmpty) {
      throw const ApiException(message: 'Phiên đăng nhập đã hết hạn.');
    }

    final id = widget.entry.id;
    final session = await const ApiClient().getJson(
      ApiConfig.contractSession(id),
      accessToken: token,
    );
    switch (session['status']) {
      case 'extracted':
      case 'failed':
        return ReviewEditScreen(
          sessionId: id,
          text: session['text'] as String,
          accessToken: token,
        );
      case 'analyzing':
        return AnalyzingScreen(
          sessionId: id,
          accessToken: token,
          contractTitle: widget.entry.displayName,
        );
      case 'completed':
        final result = await const AnalysisService().getAnalysis(
          accessToken: token,
          sessionId: id,
        );
        return ResultScreen(result: result, accessToken: token);
      default:
        throw const ApiException(message: 'Trạng thái hợp đồng không hợp lệ.');
    }
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<Widget>(
      future: _detail,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return Scaffold(
              appBar: AppBar(),
              body: const Center(child: CircularProgressIndicator()));
        }
        if (snapshot.hasData) return snapshot.requireData;

        final error = snapshot.error;
        if (error is ApiException &&
            (error.statusCode == 404 || error.statusCode == 410)) {
          return const SessionExpiredScreen();
        }
        return Scaffold(
          appBar: AppBar(title: Text(widget.entry.displayName)),
          body: Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(error is ApiException
                    ? error.message
                    : 'Không mở được hợp đồng.'),
                TextButton(
                  onPressed: () => setState(() => _detail = _loadDetail()),
                  child: const Text('Thử lại'),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}
