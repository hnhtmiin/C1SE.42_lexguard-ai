import 'package:flutter/material.dart';

import 'clause_detail_screen.dart';

class RiskAnalysisScreen extends StatelessWidget {
  final String contractName;

  const RiskAnalysisScreen({
    super.key,
    this.contractName = 'Labor contract — ABC Co.',
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF7F5F0),
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0.5,
        leading: IconButton(
          icon: const Icon(
            Icons.arrow_back_ios,
            color: Color(0xFF151E32),
            size: 20,
          ),
          onPressed: () => Navigator.pop(context),
        ),
        title: Text(
          contractName,
          style: const TextStyle(
            color: Color(0xFF151E32),
            fontWeight: FontWeight.bold,
            fontSize: 16,
          ),
        ),
        actions: [
          Center(
            child: Padding(
              padding: const EdgeInsets.only(right: 16.0),
              child: Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 4,
                ),
                decoration: BoxDecoration(
                  color: Colors.green.shade100,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: const Text(
                  'ANALYZED',
                  style: TextStyle(
                    color: Colors.green,
                    fontSize: 11,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Processed 01/10/2026',
              style: TextStyle(
                color: Color(0xFF7A7062),
                fontSize: 12,
              ),
            ),
            const SizedBox(height: 12),

            // SOURCE METADATA
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
                boxShadow: [
                  BoxShadow(
                    color: Colors.grey.shade200,
                    blurRadius: 6,
                    offset: const Offset(0, 2),
                  ),
                ],
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'SOURCE METADATA',
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: Colors.grey,
                    ),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      _buildMetaItem(
                        'OCR CONFIDENCE',
                        '98.6%',
                        const Color(0xFF1B2A4A),
                      ),
                      _buildMetaItem(
                        'PAGE COUNT',
                        '3 Pages',
                        Colors.black87,
                      ),
                      _buildMetaItem(
                        'FILE SIZE',
                        '2.4 MB',
                        Colors.black87,
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),

            // DETECTED PARAMETERS
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
                boxShadow: [
                  BoxShadow(
                    color: Colors.grey.shade200,
                    blurRadius: 6,
                    offset: const Offset(0, 2),
                  ),
                ],
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'DETECTED PARAMETERS',
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                      color: Colors.grey,
                    ),
                  ),
                  const SizedBox(height: 12),
                  _buildParameterRow(
                    'Type:',
                    'Fixed-term Labor Contract',
                  ),
                  const SizedBox(height: 6),
                  _buildParameterRow(
                    'Party A:',
                    'ABC Trading Co., Ltd.',
                  ),
                  const SizedBox(height: 6),
                  _buildParameterRow(
                    'Party B:',
                    'Nguyen Van Minh',
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            const Text(
              'Detected Clauses & Risk Analysis',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
                color: Color(0xFF151E32),
              ),
            ),
            const SizedBox(height: 12),

            // HIGH RISK
            _buildClauseCard(
              context: context,
              articleTitle: 'Article 4. Probation Period',
              riskLevel: 'HIGH',
              riskColor: Colors.red,
              description:
                  'Probation is set at 90 days for a role that doesn\'t require it according to standard regulations.',
              aiAdvice:
                  'Labor Code 2019, Article 25 • View full article',
            ),
            const SizedBox(height: 12),

            // MEDIUM RISK
            _buildClauseCard(
              context: context,
              articleTitle: 'Article 9. Termination of Contract',
              riskLevel: 'MEDIUM',
              riskColor: Colors.orange,
              description:
                  'Employer may end the contract with only 3 days\' notice. This might violate minimum notice requirements.',
              aiAdvice:
                  'Labor Code 2019, Article 36 • View full article',
            ),
            const SizedBox(height: 12),

            // LOW RISK
            _buildClauseCard(
              context: context,
              articleTitle: 'Article 15. Non-compete Clause',
              riskLevel: 'LOW',
              riskColor: Colors.green,
              description:
                  'Clause references a non-compete term not covered by the retrieved law.',
              aiAdvice: 'Standard legal check passed.',
            ),
            const SizedBox(height: 24),

            // EXPORT PDF
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xFF151E32),
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                  ),
                  elevation: 0,
                ),
                onPressed: () {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                      content: Text(
                        'Đang xuất báo cáo phân tích rủi ro...',
                      ),
                      backgroundColor: Colors.green,
                    ),
                  );
                },
                icon: const Icon(
                  Icons.picture_as_pdf_outlined,
                  color: Colors.white,
                ),
                label: const Text(
                  'Export PDF Report',
                  style: TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.bold,
                    fontSize: 14,
                  ),
                ),
              ),
            ),
            const SizedBox(height: 12),
            Center(
              child: Text(
                'Reference tool only – not a substitute for a lawyer.',
                style: TextStyle(
                  fontSize: 11,
                  color: Colors.grey.shade600,
                  fontStyle: FontStyle.italic,
                ),
              ),
            ),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  Widget _buildMetaItem(
    String label,
    String value,
    Color valueColor,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: const TextStyle(
            fontSize: 10,
            color: Colors.grey,
            fontWeight: FontWeight.w600,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          value,
          style: TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.bold,
            color: valueColor,
          ),
        ),
      ],
    );
  }

  Widget _buildParameterRow(
    String label,
    String value,
  ) {
    return Row(
      children: [
        SizedBox(
          width: 70,
          child: Text(
            label,
            style: TextStyle(
              fontSize: 13,
              color: Colors.grey.shade600,
            ),
          ),
        ),
        Expanded(
          child: Text(
            value,
            style: const TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: Colors.black87,
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildClauseCard({
    required BuildContext context,
    required String articleTitle,
    required String riskLevel,
    required Color riskColor,
    required String description,
    required String aiAdvice,
  }) {
    return InkWell(
      onTap: () {
        Navigator.push(
          context,
          MaterialPageRoute(
            builder:
                (context) => ClauseDetailScreen(
                  articleTitle: articleTitle,
                  riskLevel: riskLevel,
                  description: description,
                  lawReference: aiAdvice,
                ),
          ),
        );
      },
      borderRadius: BorderRadius.circular(12),
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(12),
          boxShadow: [
            BoxShadow(
              color: Colors.grey.shade200,
              blurRadius: 6,
              offset: const Offset(0, 2),
            ),
          ],
          border: Border.all(
            color: riskColor.withValues(alpha: 0.3),
            width: 1,
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(
                  child: Text(
                    articleTitle,
                    style: const TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.bold,
                      color: Color(0xFF151E32),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 2,
                  ),
                  decoration: BoxDecoration(
                    color: riskColor.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(
                    riskLevel,
                    style: TextStyle(
                      fontSize: 10,
                      fontWeight: FontWeight.bold,
                      color: riskColor,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(
              description,
              style: TextStyle(
                fontSize: 13,
                color: Colors.grey.shade700,
                height: 1.4,
              ),
            ),
            const Divider(height: 20),
            Row(
              children: [
                const Icon(
                  Icons.auto_awesome,
                  size: 14,
                  color: Colors.amber,
                ),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(
                    aiAdvice,
                    style: const TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w500,
                      color: Colors.blueAccent,
                    ),
                  ),
                ),
                const Icon(
                  Icons.arrow_forward_ios,
                  size: 12,
                  color: Colors.grey,
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}