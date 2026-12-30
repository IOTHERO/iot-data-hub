// Custom telemetry history windows (aligned with hub _window and hero presets).

import 'telemetry_normalize.dart' show heroMaxCustomRange;

const int heroHistoryLimit = 2000;

class RangeValidation {
  const RangeValidation.ok(this.start, this.end) : errorKey = null;

  const RangeValidation.err(this.errorKey) : start = null, end = null;

  final DateTime? start;
  final DateTime? end;
  final String? errorKey;

  bool get isOk => errorKey == null;
}

/// [start] and [end] are interpreted in local time then sent as UTC ISO to the hub.
RangeValidation validateCustomRange(DateTime startLocal, DateTime endLocal) {
  final start = startLocal.toUtc();
  final end = endLocal.toUtc();
  if (!end.isAfter(start)) {
    return const RangeValidation.err('hero.range_invalid');
  }
  if (end.difference(start) > heroMaxCustomRange) {
    return const RangeValidation.err('hero.range_too_long');
  }
  return RangeValidation.ok(start, end);
}