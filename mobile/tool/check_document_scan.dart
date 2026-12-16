import 'dart:io';
import 'dart:typed_data';
import 'package:lexguard_mobile/services/document_scan.dart';

void expect(bool ok, String reason) {
  if (!ok) throw StateError(reason);
}

void main() {
  const w = 420, h = 560;
  final plane = Uint8List((w + 12) * h);
  for (var y = 60; y < 480; y++) {
    plane.fillRange(y * (w + 12) + 40, y * (w + 12) + 340, 210);
  }
  final sheet = detectSheet(plane, w, h, w + 12, 1, 0, 0, false);
  expect(sheet.length == 4 && (sheet.first.x - 40 / w).abs() < .015,
      'Y plane stride');
  final rotated = detectSheet(plane, w, h, w + 12, 1, 0, 1, true);
  expect(rotated.length == 4 && (rotated.first.x - sheet.first.y).abs() < .001,
      'rotation + mirror');
  expect(detectSheet(Uint8List(w * h), w, h, w, 1, 0, 0, false).isEmpty,
      'blank frame');
  final close = Uint8List(w * h);
  for (var y = 12; y < h - 12; y++) {
    close.fillRange(y * w + 10, (y + 1) * w - 10, 220);
  }
  expect(detectSheet(close, w, h, w, 1, 0, 0, false).length == 4,
      'paper filling more than 90% of frame');
  stdout.writeln('4 scanner checks passed');
}
