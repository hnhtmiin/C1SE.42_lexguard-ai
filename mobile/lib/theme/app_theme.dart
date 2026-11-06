import 'package:flutter/material.dart';

/// Bảng màu & kiểu chữ dùng chung cho toàn bộ app LexGuard AI,
/// lấy theo bản thiết kế: nền kem, khối điều hướng/nút navy đậm,
/// điểm nhấn vàng đồng, và các mã màu cảnh báo rủi ro (đỏ/cam/xanh lá).
class AppColors {
  AppColors._();

  static const Color cream = Color(0xFFF6F2EA);       // nền chính (mobile)
  static const Color navy = Color(0xFF14203B);        // nền/khối điều hướng đậm (web admin, nút chính)
  static const Color navySoft = Color(0xFF1D2C4F);     // biến thể navy nhạt hơn 1 chút
  static const Color gold = Color(0xFFC79A3C);         // điểm nhấn logo / icon
  static const Color ink = Color(0xFF1A1A1A);          // chữ chính trên nền sáng
  static const Color inkMuted = Color(0xFF6B6B6B);     // chữ phụ / placeholder
  static const Color border = Color(0xFFE1DACB);       // viền input trên nền kem

  static const Color riskHigh = Color(0xFFC0392B);     // đỏ — rủi ro cao
  static const Color riskMedium = Color(0xFFD98A2B);   // cam — rủi ro trung bình
  static const Color riskLow = Color(0xFF3F8F5F);      // xanh lá — rủi ro thấp
}

class AppTheme {
  AppTheme._();

  static ThemeData light() {
    final base = ThemeData(useMaterial3: true, brightness: Brightness.light);
    return base.copyWith(
      scaffoldBackgroundColor: AppColors.cream,
      colorScheme: base.colorScheme.copyWith(
        primary: AppColors.navy,
        secondary: AppColors.gold,
        surface: AppColors.cream,
        error: AppColors.riskHigh,
      ),
      textTheme: base.textTheme.apply(
        bodyColor: AppColors.ink,
        displayColor: AppColors.ink,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: AppColors.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: AppColors.border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: const BorderSide(color: AppColors.navy, width: 1.4),
        ),
        labelStyle: const TextStyle(color: AppColors.inkMuted, fontSize: 13),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: AppColors.navy,
          foregroundColor: Colors.white,
          minimumSize: const Size.fromHeight(50),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
          textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: AppColors.ink,
          minimumSize: const Size.fromHeight(50),
          side: const BorderSide(color: AppColors.border),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
          textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w500),
        ),
      ),
    );
  }
}