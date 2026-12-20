import 'package:flutter_test/flutter_test.dart';
import 'package:titiswitch/hero/models.dart';

void main() {
  test('UnifiedAlarm parses composite id', () {
    final a = UnifiedAlarm({
      'source': 'telemetry',
      'source_alarm_id': 9,
      'composite_id': 'telemetry:9',
      'device_id': 'dabc',
      'severity': 'critical',
      'state': 'ACTIVE',
      'message': 'high',
      'raised_at': '2026-01-01T12:00:00Z',
    });
    expect(a.compositeId, 'telemetry:9');
    expect(a.isCritical, isTrue);
  });

  test('dashboardFromSummary', () {
    final s = dashboardFromSummary({'devices': 3, 'online': 2}, 1);
    expect(s.devices, 3);
    expect(s.online, 2);
    expect(s.alarmsActive, 1);
  });
}