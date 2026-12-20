// Canonical parsing for GET .../telemetry/history (Phase 7).

class TelemetryPoint {
  TelemetryPoint({
    required this.ts,
    required this.raw,
    this.numeric,
    this.digital = false,
    this.quality,
  });

  final DateTime ts;
  final Object? raw;
  final double? numeric;
  final bool digital;
  final String? quality;

  bool get isOn => digital && raw == true;
}

List<TelemetryPoint> normalizeHistoryPoints(List<dynamic> points) {
  final out = <TelemetryPoint>[];
  for (final p in points) {
    if (p is! Map) continue;
    final tsRaw = p['ts'];
    final ts = tsRaw is String ? DateTime.tryParse(tsRaw)?.toUtc() : null;
    if (ts == null) continue;
    final raw = p['value'] ?? p['avg'];
    if (raw == null) continue;
    if (raw is bool) {
      out.add(TelemetryPoint(ts: ts, raw: raw, digital: true, numeric: raw ? 1 : 0,
          quality: p['quality']?.toString()));
      continue;
    }
    if (raw is num) {
      out.add(TelemetryPoint(ts: ts, raw: raw, numeric: raw.toDouble(),
          quality: p['quality']?.toString()));
    }
  }
  out.sort((a, b) => a.ts.compareTo(b.ts));
  return out;
}

bool isDigitalSeries(List<TelemetryPoint> points) =>
    points.isNotEmpty && points.every((p) => p.digital);

/// Upper bound for custom picker (must match web `MAX_CUSTOM_MS` and hub policy).
const Duration heroMaxCustomRange = Duration(days: 31);

Duration rangeToDuration(String rangeId) {
  switch (rangeId) {
    case '1h':
      return const Duration(hours: 1);
    case '6h':
      return const Duration(hours: 6);
    case '7d':
      return const Duration(days: 7);
    case '30d':
      return const Duration(days: 30);
    case '24h':
    default:
      return const Duration(hours: 24);
  }
}