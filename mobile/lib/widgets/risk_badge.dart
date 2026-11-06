import 'package:flutter/material.dart';

class RiskBadge extends StatelessWidget {
  const RiskBadge({
    super.key,
    required this.level,
  });

  final String? level;

  Color get _bg {
    switch (level?.toUpperCase()) {
      case 'HIGH':
        return const Color(0xFFD8684E);
      case 'MEDIUM':
        return const Color(0xFFE8B552);
      case 'LOW':
        return const Color(0xFF7FBC8C);
      default:
        return const Color(0xFFB7B7B7);
    }
  }

  @override
  Widget build(BuildContext context) {
    final text = (level == null || level!.isEmpty)
        ? 'INSUFFICIENT'
        : level!.toUpperCase();
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: _bg,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        text,
        style: const TextStyle(
          color: Colors.white,
          fontSize: 12,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }
}
