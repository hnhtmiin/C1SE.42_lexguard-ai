// Thông báo nổi ở giữa màn hình, tự biến mất sau vài giây — dùng chung cho
// "Đã gửi mã OTP" (có icon + phụ đề) và "Mật khẩu đã đổi thành công" (chỉ có
// 1 dòng chữ). Trả về Future để nơi gọi `await` xong rồi mới chuyển màn,
// đúng yêu cầu "hiện vài giây rồi biến mất ĐỒNG THỜI chuyển hướng".
import 'dart:async';
import 'package:flutter/material.dart';

Future<void> showCenterToast(
    BuildContext context, {
      required String title,
      String? subtitle,
      bool showCheckIcon = false,
      Duration duration = const Duration(seconds: 2),
    }) {
  final overlay = Overlay.of(context);
  final completer = Completer<void>();
  late OverlayEntry entry;

  entry = OverlayEntry(
    builder: (_) => Positioned.fill(
      child: IgnorePointer(
        child: Center(
          child: Container(
            margin: const EdgeInsets.symmetric(horizontal: 40),
            padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 20),
            decoration: BoxDecoration(
              color: const Color(0xFFEAE0C8),
              borderRadius: BorderRadius.circular(12),
              boxShadow: [
                BoxShadow(
                  color: Colors.black.withValues(alpha: 0.15),
                  blurRadius: 12,
                  offset: const Offset(0, 4),
                ),
              ],
            ),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  title,
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 15,
                    color: Color(0xFF16213E),
                  ),
                ),
                if (subtitle != null) ...[
                  const SizedBox(height: 6),
                  Text(
                    subtitle,
                    textAlign: TextAlign.center,
                    style: const TextStyle(color: Colors.black54, fontSize: 13),
                  ),
                ],
                if (showCheckIcon) ...[
                  const SizedBox(height: 12),
                  Container(
                    width: 36,
                    height: 36,
                    decoration: const BoxDecoration(
                      color: Color(0xFFA9863D),
                      shape: BoxShape.circle,
                    ),
                    child: const Icon(Icons.check, color: Colors.white, size: 18),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    ),
  );

  overlay.insert(entry);
  Future.delayed(duration, () {
    entry.remove();
    if (!completer.isCompleted) completer.complete();
  });
  return completer.future;
}