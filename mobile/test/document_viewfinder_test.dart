import 'dart:math';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lexguard_mobile/screens/camera_screen.dart';

void main() {
  for (final action in ['Chụp lại', 'Dùng ảnh', 'Back']) {
    testWidgets('Capture waits for a decision: $action', (tester) async {
      bool? result;
      var finished = false;
      await tester.pumpWidget(MaterialApp(home: Builder(builder: (context) {
        return Scaffold(
            body: TextButton(
          onPressed: () async {
            result = await Navigator.push<bool>(
                context,
                MaterialPageRoute(
                  builder: (_) => const CaptureReview(
                      photo: ColoredBox(color: Colors.grey)),
                ));
            finished = true;
          },
          child: const Text('Capture'),
        ));
      })));
      await tester.tap(find.text('Capture'));
      await tester.pumpAndSettle();
      await tester.pump(const Duration(seconds: 10));
      expect(finished, isFalse);
      expect(find.text('Chụp lại'), findsOneWidget);
      expect(find.text('Dùng ảnh'), findsOneWidget);
      if (action == 'Back') {
        await tester.binding.handlePopRoute();
      } else {
        await tester.tap(find.text(action));
      }
      await tester.pumpAndSettle();
      expect(finished, isTrue);
      expect(result == true, action == 'Dùng ảnh');
    });
  }
  for (final portrait in [true, false]) {
    testWidgets('Preview and photo share framing, portrait=$portrait',
        (tester) async {
      final size = portrait ? const Size(390, 844) : const Size(844, 390);
      final aspect = portrait ? 9 / 16 : 16 / 9;
      await tester.binding.setSurfaceSize(size);
      addTearDown(() => tester.binding.setSurfaceSize(null));
      const key = ValueKey('preview');
      Offset? focus;
      Future<void> show(double margin, {bool frozen = false}) =>
          tester.pumpWidget(MaterialApp(
            home: Scaffold(
                body: CameraStage(
                    controls: const SizedBox.shrink(),
                    content: DocumentViewfinder(
                      preview: const ColoredBox(key: key, color: Colors.grey),
                      aspect: aspect,
                      onFocus: (point) => focus = point,
                      focusPoint: focus,
                      frozen: frozen,
                      sheet: [
                        Point(margin, margin),
                        Point(1 - margin, margin),
                        Point(1 - margin, 1 - margin),
                        Point(margin, 1 - margin)
                      ],
                    ))),
          ));
      await show(.02);
      final rect = tester.getRect(find.byKey(key));
      expect(rect.width, lessThanOrEqualTo(size.width));
      expect(rect.height, lessThanOrEqualTo(size.height));
      expect(max(rect.width / size.width, rect.height / size.height),
          closeTo(1, .001));
      expect(rect.size.aspectRatio, closeTo(aspect, .001));
      final tap = Offset(size.width * .25, size.height * .68);
      await tester.tapAt(tap);
      expect(focus!.dx, closeTo((tap.dx - rect.left) / rect.width, .001));
      expect(focus!.dy, closeTo((tap.dy - rect.top) / rect.height, .001));
      expect(find.byType(Text), findsNothing);
      await show(.16);
      expect(tester.getCenter(find.byIcon(Icons.crop_free)).dx,
          closeTo(tap.dx, .01));
      final previous = focus;
      await show(.16, frozen: true);
      await tester.tapAt(size.center(Offset.zero));
      expect(focus, previous);
      expect(find.byIcon(Icons.crop_free), findsNothing);
      expect(find.byType(Text), findsNothing);
      const photoKey = ValueKey('photo');
      await tester.pumpWidget(MaterialApp(
          home: CaptureReview(
        photo: Center(
            child: AspectRatio(
                aspectRatio: aspect,
                child: const ColoredBox(key: photoKey, color: Colors.grey))),
      )));
      final photo = tester.getRect(find.byKey(photoKey));
      expect((photo.topLeft - rect.topLeft).distance, lessThan(.01));
      expect((photo.bottomRight - rect.bottomRight).distance, lessThan(.01));
      expect(tester.takeException(), isNull);
    });
  }
}
