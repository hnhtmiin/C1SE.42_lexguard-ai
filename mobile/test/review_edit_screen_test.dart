import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lexguard_mobile/screens/review_edit_screen.dart';

void main() {
  testWidgets('OCR text is editable without confirmation', (tester) async {
    await tester.pumpWidget(const MaterialApp(
      home: ReviewEditScreen(
        sessionId: 'scan',
        text: 'Điều 1. Thời hạn',
        accessToken: 'test',
      ),
    ));
    final editor = find.byType(TextField);
    final submit = find.widgetWithText(ElevatedButton, 'Check for Risks');
    expect(tester.widget<TextField>(editor).controller!.text, 'Điều 1. Thời hạn');
    expect(find.byType(Checkbox), findsNothing);
    expect(find.textContaining('Nên chụp lại'), findsNothing);
    expect(tester.widget<ElevatedButton>(submit).onPressed, isNotNull);
    await tester.enterText(editor, 'Điều 1. Thời hạn 12 tháng');
    await tester.pump();
    expect(tester.widget<ElevatedButton>(submit).onPressed, isNotNull);
  });
}
