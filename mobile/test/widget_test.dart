import 'package:flutter_test/flutter_test.dart';
import 'package:lexguard_mobile/screens/login_screen.dart';

void main() {
  testWidgets('Login screen displays correctly', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(const LoginScreen());

    expect(find.text('Continue with Google'), findsOneWidget);
  });
}