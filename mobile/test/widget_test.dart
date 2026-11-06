import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lexguard_mobile/screens/login_screen.dart';

void main() {
  testWidgets('Login screen displays correctly', (
    WidgetTester tester,
  ) async {
    // LoginScreen dựng Scaffold nên phải có MaterialApp bao ngoài (cấp Directionality)
    await tester.pumpWidget(const MaterialApp(home: LoginScreen()));

    expect(find.text('Continue with Google'), findsOneWidget);
  });
}
