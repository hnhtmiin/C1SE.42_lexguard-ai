import 'dart:math';
import 'dart:typed_data';

typedef Corner = Point<double>;

/// Sample the Y plane (Android) or green channel (iOS BGRA) without copying a full frame.
List<Corner> detectSheet(Uint8List bytes, int width, int height, int stride,
    int pixelStride, int offset, int turns, bool mirror) {
  final step = max(1, max(width, height) ~/ 180);
  final w = width ~/ step, h = height ~/ step;
  if (min(w, h) < 20 ||
      bytes.length <=
          (h - 1) * step * stride + (w - 1) * step * pixelStride + offset) {
    return [];
  }
  final grid = Uint8List(w * h);
  final hist = List.filled(256, 0);
  for (var y = 0; y < h; y++) {
    for (var x = 0; x < w; x++) {
      final v = bytes[(y * stride + x * pixelStride) * step + offset];
      grid[y * w + x] = v;
      hist[v]++;
    }
  }
  int percentile(double p) {
    var n = (grid.length * p).ceil();
    for (var i = 0; i < 256; i++) {
      n -= hist[i];
      if (n <= 0) return i;
    }
    return 255;
  }

  // A tightly framed page can leave less than 12% background visible.
  final light = percentile(.85), dark = percentile(.05);
  if (light < 110 || light - dark < 35) return [];
  final threshold = max(light - 52, (light + dark) ~/ 2);
  final queue = Int32List(grid.length);
  var largest = 0;
  List<Corner> result = [];
  for (var start = 0; start < grid.length; start++) {
    if (grid[start] < threshold) continue;
    var count = 0;
    void add(int k) {
      if (grid[k] >= threshold) {
        grid[k] = 0;
        queue[count++] = k;
      }
    }

    add(start);
    var sumMin = w + h, sumMax = 0, diffMin = w, diffMax = -h;
    final indices = List.filled(4, start);
    for (var i = 0; i < count; i++) {
      final k = queue[i], x = k % w, y = k ~/ w;
      if (x > 0) add(k - 1);
      if (x + 1 < w) add(k + 1);
      if (y > 0) add(k - w);
      if (y + 1 < h) add(k + w);
      if (x + y < sumMin) {
        sumMin = x + y;
        indices[0] = k;
      }
      if (x - y > diffMax) {
        diffMax = x - y;
        indices[1] = k;
      }
      if (x + y > sumMax) {
        sumMax = x + y;
        indices[2] = k;
      }
      if (x - y < diffMin) {
        diffMin = x - y;
        indices[3] = k;
      }
    }
    if (count <= largest ||
        count < grid.length * .18 ||
        indices.toSet().length != 4) {
      continue;
    }
    final points = indices.map((k) {
      var x = (k % w + .5) / w, y = (k ~/ w + .5) / h;
      for (var i = 0; i < turns % 4; i++) {
        final old = x;
        x = 1 - y;
        y = old;
      }
      return Point(mirror ? 1 - x : x, y);
    }).toList();
    if (points
        .any((p) => p.x < .012 || p.x > .988 || p.y < .012 || p.y > .988)) {
      continue;
    }
    var area = 0.0;
    for (var i = 0; i < 4; i++) {
      final a = points[i], b = points[(i + 1) % 4];
      area += a.x * b.y - b.x * a.y;
    }
    area = area.abs() / 2;
    if (area < .22 ||
        count < area * grid.length * .55 ||
        count > area * grid.length * 1.2) {
      continue;
    }
    largest = count;
    result = points;
  }
  return result;
}
