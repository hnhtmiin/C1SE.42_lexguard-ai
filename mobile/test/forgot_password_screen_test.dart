import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lexguard_mobile/screens/forgot_password_screen.dart';
import 'package:lexguard_mobile/services/auth_service.dart';
import 'package:lexguard_mobile/theme/app_theme.dart';

class _AuthService extends Fake implements AuthService {
  @override
  Future<void> requestPasswordResetOtp(String email) async {}
}

void main() {
  testWidgets('Email and OTP remain usable above the keyboard', (tester) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(360, 800);
    tester.view.viewInsets = const FakeViewPadding(bottom: 340);
    addTearDown(tester.view.reset);

    await tester.pumpWidget(MaterialApp(
      theme: AppTheme.light(),
      home: ForgotPasswordScreen(authService: _AuthService()),
    ));

    await tester.enterText(find.byType(TextFormField), 'otp@example.com');
    final send = find.text('Gửi OTP');
    await tester.ensureVisible(send);
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    await tester.tap(send);
    await tester.pump();
    await tester.pump(const Duration(seconds: 2));
    await tester.pumpAndSettle();

    final fields = find.byType(TextFormField);
    expect(fields, findsNWidgets(6));
    for (var index = 0; index < 6; index++) {
      await tester.enterText(fields.at(index), '${index + 1}');
      await tester.pump();
      final editable = find.descendant(
          of: fields.at(index), matching: find.byType(EditableText));
      expect(tester.widget<EditableText>(editable).controller.text,
          '${index + 1}');
      expect(tester.getSize(editable).width, greaterThan(20));
    }
    expect(tester.takeException(), isNull);
  });
}
