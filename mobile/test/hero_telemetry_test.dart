import 'package:flutter_test/flutter_test.dart';
import 'package:titiswitch/hero/telemetry_normalize.dart';

void main() {
  test('normalizeHistoryPoints skips nulls and sorts', () {
    final pts = normalizeHistoryPoints([
      {'ts': '2026-01-02T12:00:00Z', 'value': 2.0},
      {'ts': '2026-01-02T11:00:00Z', 'avg': 1.5},
      {'ts': 'bad', 'value': 9},
      {'ts': '2026-01-02T13:00:00Z', 'value': null},
    ]);
    expect(pts.length, 2);
    expect(pts.first.numeric, 1.5);
    expect(isDigitalSeries(pts), isFalse);
  });

  test('digital series', () {
    final pts = normalizeHistoryPoints([
      {'ts': '2026-01-02T12:00:00Z', 'value': true},
      {'ts': '2026-01-02T12:01:00Z', 'value': false},
    ]);
    expect(isDigitalSeries(pts), isTrue);
    expect(pts.first.isOn, isTrue);
  });
}