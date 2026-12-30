import 'package:flutter_test/flutter_test.dart';
import 'package:titiswitch/hero/telemetry_range.dart';

void main() {
  test('validateCustomRange rejects inverted range', () {
    final v = validateCustomRange(
      DateTime(2026, 2, 2),
      DateTime(2026, 2, 1),
    );
    expect(v.isOk, isFalse);
    expect(v.errorKey, 'hero.range_invalid');
  });

  test('validateCustomRange rejects span over 31 days', () {
    final start = DateTime(2026, 1, 1);
    final v = validateCustomRange(start, start.add(const Duration(days: 32)));
    expect(v.errorKey, 'hero.range_too_long');
  });

  test('validateCustomRange accepts 7 days', () {
    final start = DateTime(2026, 1, 1, 12);
    final v = validateCustomRange(start, start.add(const Duration(days: 7)));
    expect(v.isOk, isTrue);
    expect(v.end!.isAfter(v.start!), isTrue);
  });
}