import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lexguard_mobile/screens/history_screen.dart';
import 'package:lexguard_mobile/screens/home_screen.dart';
import 'package:lexguard_mobile/screens/profile_screen.dart';

void main() {
  testWidgets('Returns to Home and can open the other tabs again',
      (tester) async {
    await tester.pumpWidget(const MaterialApp(home: HomeScreen()));
    final navigation = find.byType(BottomNavigationBar);

    Future<void> select(String label, Type screen) async {
      await tester
          .tap(find.descendant(of: navigation, matching: find.text(label)));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 350));
      expect(find.byType(screen), findsOneWidget);
      expect(tester.takeException(), isNull);
    }

    await select('History', HistoryScreen);
    expect(find.byType(HomeContentTab), findsNothing);
    await select('Home', HomeContentTab);
    await select('Profile', ProfileScreen);
    await select('Home', HomeContentTab);
    await select('History', HistoryScreen);
    await select('Profile', ProfileScreen);
  });
}
