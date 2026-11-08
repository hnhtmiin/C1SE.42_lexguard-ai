import 'package:flutter_test/flutter_test.dart';
import 'package:lexguard_mobile/config/api_config.dart';

void main() {
  // Trước đây từng nối nhầm thành .../api/api/auth/register -> 404 "Not Found".
  test('endpoint contract nối đúng một lần "/api"', () {
    expect(ApiConfig.apiBaseUrl.endsWith('/api'), isTrue);
    expect(ApiConfig.apiOrigin.endsWith('/api'), isFalse);

    expect(
      ApiConfig.contractsUpload,
      '${ApiConfig.apiBaseUrl}/contracts/upload',
    );
    expect(
      ApiConfig.contractText('sid'),
      '${ApiConfig.apiBaseUrl}/contracts/sid/text',
    );
    expect(
      ApiConfig.contractAnalyze('sid'),
      '${ApiConfig.apiBaseUrl}/contracts/sid/analyze',
    );
    expect(
      ApiConfig.contractSession('sid'),
      '${ApiConfig.apiBaseUrl}/contracts/sid',
    );
    expect(
      ApiConfig.analysisBySession('sid'),
      '${ApiConfig.apiBaseUrl}/analysis/sid',
    );
  });
}
