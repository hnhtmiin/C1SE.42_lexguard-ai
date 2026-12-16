import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lexguard_mobile/screens/camera_screen.dart';

void main() {
  testWidgets('Pointer down pins the displayed frame even with a pending frame',
      (tester) async {
    const permission = MethodChannel('flutter.baseflow.com/permissions/methods');
    const camera = MethodChannel('lexguard/document_camera');
    final messenger = tester.binding.defaultBinaryMessenger;
    final pending = Completer<Map<String, Object>>();
    final saved = Completer<String>();
    final bytes = base64Decode(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=');
    var requests = 0;
    Map? captured;
    messenger.setMockMethodCallHandler(permission, (call) async {
      return {(call.arguments as List).first: 1};
    });
    messenger.setMockMethodCallHandler(camera, (call) async {
      switch (call.method) {
        case 'open':
          return {'focus': true, 'flash': false};
        case 'next':
          if (++requests == 1) return {'stamp': 42, 'turns': 1, 'jpeg': bytes};
          return pending.future;
        case 'capture':
          captured = call.arguments as Map;
          return saved.future;
        default:
          return null;
      }
    });
    addTearDown(() {
      messenger.setMockMethodCallHandler(camera, null);
      messenger.setMockMethodCallHandler(permission, null);
    });
    await tester.pumpWidget(const MaterialApp(home: CameraScreen()));
    for (var i = 0; i < 30 && requests < 2; i++) {
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10)));
      await tester.pump();
    }
    expect(requests, 2);
    final shutter = find.bySemanticsLabel('Chụp tài liệu');
    final finger = await tester.startGesture(tester.getCenter(shutter));
    await tester.pump();
    expect(captured, {'stamp': 42, 'turns': 1});
    final frozen = tester.widget<RawImage>(find.byType(RawImage)).image;
    pending.complete({'stamp': 43, 'turns': 1, 'jpeg': bytes});
    await tester.pump(const Duration(seconds: 2));
    expect(tester.widget<RawImage>(find.byType(RawImage)).image, same(frozen));
    expect(requests, 2);
    await finger.up();
    await tester.pumpWidget(const SizedBox());
    saved.complete('unused.jpg');
    await tester.pump();
  });
}
