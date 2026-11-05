import 'package:flutter/material.dart';

import '../models/analysis.dart';

class CitationCard extends StatelessWidget {
  const CitationCard({
    super.key,
    required this.citation,
    this.onTap,
  });

  final Citation citation;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(999),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        decoration: BoxDecoration(
          color: const Color(0xFFEFE9D8),
          borderRadius: BorderRadius.circular(999),
          border: Border.all(color: const Color(0xFFDDD2B4)),
        ),
        child: Text(
          '⚖ ${citation.law}, ${citation.article}',
          style: const TextStyle(
            color: Color(0xFF7C6A34),
            fontSize: 12,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
    );
  }
}
