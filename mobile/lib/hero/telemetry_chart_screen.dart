import 'dart:async';

import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../ui/kit.dart';
import 'api.dart';
import 'live_bus.dart';
import 'telemetry_normalize.dart';
import 'telemetry_range.dart';

class HeroTelemetryChartScreen extends StatefulWidget {
  const HeroTelemetryChartScreen({super.key, required this.state});

  final AppState state;

  @override
  State<HeroTelemetryChartScreen> createState() => _HeroTelemetryChartScreenState();
}

class _HeroTelemetryChartScreenState extends State<HeroTelemetryChartScreen> {
  List<Map<String, dynamic>> devices = [];
  String? deviceId;
  String? paramKey;
  String rangeId = '24h';
  List<String> tagKeys = [];
  DateTime customStart = DateTime.now().subtract(const Duration(hours: 24));
  DateTime customEnd = DateTime.now();
  List<TelemetryPoint> points = [];
  Map<String, dynamic>? latest;
  String? error;
  bool loading = true;
  StreamSubscription<HeroLiveEvent>? _liveSub;

  HeroApi get _api => HeroApi(widget.state.api);

  @override
  void initState() {
    super.initState();
    _liveSub = HeroLiveBus.instance.stream.listen((e) {
      if (e.type == 'samples' || e.type == 'status') return;
      if (deviceId != null && e.data is Map) {
        final d = (e.data as Map)['device_id'];
        if (d != null && d != deviceId) return;
      }
      _loadHistory();
    });
    _bootstrap();
  }

  @override
  void dispose() {
    _liveSub?.cancel();
    super.dispose();
  }

  Future<void> _bootstrap() async {
    final s = widget.state;
    try {
      devices = (await s.api.call('GET', '/api/platform/my/devices${s.query()}') as List)
          .cast<Map<String, dynamic>>();
      if (devices.isNotEmpty) {
        deviceId = devices.first['device_id'] as String;
        await _loadParams();
        await _loadHistory();
      }
    } catch (e) {
      error = '$e';
    }
    if (mounted) setState(() => loading = false);
  }

  Future<void> _loadParams() async {
    final id = deviceId;
    if (id == null) return;
    final view = await widget.state.api
        .call('GET', '/api/platform/my/devices/$id/view') as Map<String, dynamic>;
    final tags = (view['tags'] as List?)?.cast<Map<String, dynamic>>() ?? [];
    tagKeys = [for (final t in tags) t['key'] as String];
    if (tagKeys.isNotEmpty && (paramKey == null || !tagKeys.contains(paramKey))) {
      paramKey = tagKeys.first;
    }
  }

  Future<void> _pickCustom(bool start) async {
    final initial = start ? customStart : customEnd;
    final date = await showDatePicker(
      context: context,
      initialDate: initial,
      firstDate: DateTime(2020),
      lastDate: DateTime.now().add(const Duration(days: 1)),
    );
    if (date == null || !mounted) return;
    final time = await showTimePicker(context: context, initialTime: TimeOfDay.fromDateTime(initial));
    if (time == null || !mounted) return;
    final picked = DateTime(date.year, date.month, date.day, time.hour, time.minute);
    setState(() {
      if (start) {
        customStart = picked;
      } else {
        customEnd = picked;
      }
      rangeId = 'custom';
    });
    await _loadHistory();
  }

  Future<void> _loadHistory() async {
    final id = deviceId;
    final key = paramKey;
    final s = widget.state;
    if (id == null || key == null) return;
    setState(() => loading = true);
    try {
      late DateTime start;
      late DateTime end;
      if (rangeId == 'custom') {
        final check = validateCustomRange(customStart, customEnd);
        if (!check.isOk) {
          error = s.t(check.errorKey!);
          points = [];
          if (mounted) setState(() => loading = false);
          return;
        }
        start = check.start!;
        end = check.end!;
      } else {
        end = DateTime.now().toUtc();
        start = end.subtract(rangeToDuration(rangeId));
      }
      final hist = await _api.telemetryHistory(id, key, start: start, end: end, limit: heroHistoryLimit);
      points = normalizeHistoryPoints((hist['points'] as List?) ?? []);
      latest = (await _api.telemetryLatest(id, keys: [key]))['values']?[key]
          as Map<String, dynamic>?;
      error = null;
    } catch (e) {
      error = '$e';
      points = [];
    }
    if (mounted) setState(() => loading = false);
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    final tk = Tk.of(context);
  return Scaffold(
      appBar: AppBar(title: Text(s.t('hero.chart_title'))),
      body: RefreshIndicator(
        onRefresh: _loadHistory,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (devices.isEmpty)
              Text(s.t('hero.no_data'), style: TextStyle(color: tk.muted))
            else ...[
              DropdownButtonFormField<String>(
                // Controlled selection; `value` remains correct until FormField initialValue migration.
                // ignore: deprecated_member_use
                value: deviceId,
                decoration: InputDecoration(labelText: s.t('hero.pick_device')),
                items: [
                  for (final d in devices)
                    DropdownMenuItem(
                        value: d['device_id'] as String,
                        child: Text(d['name'] as String? ?? d['device_id'] as String)),
                ],
                onChanged: (v) async {
                  deviceId = v;
                  await _loadParams();
                  await _loadHistory();
                  setState(() {});
                },
              ),
              DropdownButtonFormField<String>(
                // ignore: deprecated_member_use
                value: paramKey,
                decoration: InputDecoration(labelText: s.t('hero.pick_parameter')),
                items: [
                  for (final k in tagKeys) DropdownMenuItem(value: k, child: Text(k)),
                ],
                onChanged: (v) {
                  paramKey = v;
                  _loadHistory();
                  setState(() {});
                },
              ),
              Wrap(spacing: 8, children: [
                for (final id in ['1h', '6h', '24h', '7d', '30d'])
                  ChoiceChip(
                    label: Text(s.t('hero.range_$id')),
                    selected: rangeId == id,
                    onSelected: (_) {
                      rangeId = id;
                      _loadHistory();
                      setState(() {});
                    },
                  ),
                ChoiceChip(
                  label: Text(s.t('hero.range_custom')),
                  selected: rangeId == 'custom',
                  onSelected: (_) => _pickCustom(false),
                ),
              ]),
              if (rangeId == 'custom')
                Row(children: [
                  Expanded(
                      child: OutlinedButton(
                          onPressed: () => _pickCustom(true),
                          child: Text(s.t('hero.custom_start')))),
                  const SizedBox(width: 8),
                  Expanded(
                      child: OutlinedButton(
                          onPressed: () => _pickCustom(false),
                          child: Text(s.t('hero.custom_end')))),
                ]),
              if (error != null) Text(error!, style: TextStyle(color: tk.warn)),
              if (latest != null)
                Text(
                  '${latest!['value']}',
                  style: TextStyle(fontSize: 28, fontWeight: FontWeight.w800, color: tk.text),
                ),
              const SizedBox(height: 12),
              if (loading)
                const Center(child: CircularProgressIndicator())
              else if (points.length < 2)
                Text(s.t('hero.no_data'), style: TextStyle(color: tk.muted))
              else if (isDigitalSeries(points))
                _DigitalTimeline(points: points, tk: tk)
              else
                SizedBox(
                  height: 180,
                  child: CustomPaint(
                    painter: _LineChart(points, tk.accent),
                    size: Size.infinite,
                  ),
                ),
              Text(s.t('hero.canonical_api'), style: TextStyle(fontSize: 11, color: tk.muted)),
            ],
          ],
        ),
      ),
    );
  }
}

class _LineChart extends CustomPainter {
  _LineChart(this.points, this.color);

  final List<TelemetryPoint> points;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final nums = points.where((p) => p.numeric != null).toList();
    if (nums.length < 2) return;
    final t0 = nums.first.ts.millisecondsSinceEpoch;
    final t1 = nums.last.ts.millisecondsSinceEpoch;
    final span = (t1 - t0).clamp(1, 1 << 62);
    final lo = nums.map((p) => p.numeric!).reduce((a, b) => a < b ? a : b);
    final hi = nums.map((p) => p.numeric!).reduce((a, b) => a > b ? a : b);
    double y(double v) => size.height - 8 - (size.height - 16) * (v - lo) / ((hi - lo) == 0 ? 1 : hi - lo);
    final path = Path();
    for (var i = 0; i < nums.length; i++) {
      final x = size.width * (nums[i].ts.millisecondsSinceEpoch - t0) / span;
      if (i == 0) {
        path.moveTo(x, y(nums[i].numeric!));
      } else {
        path.lineTo(x, y(nums[i].numeric!));
      }
    }
    canvas.drawPath(
        path,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.2);
  }

  @override
  bool shouldRepaint(_LineChart old) => old.points != points;
}

class _DigitalTimeline extends StatelessWidget {
  const _DigitalTimeline({required this.points, required this.tk});

  final List<TelemetryPoint> points;
  final Tk tk;

  @override
  Widget build(BuildContext context) {
    final t0 = points.first.ts;
    final t1 = points.last.ts;
    final span = t1.difference(t0).inMilliseconds.clamp(1, 1 << 62);
    return SizedBox(
      height: 48,
      child: Stack(
        children: [
          for (final p in points)
            Positioned(
              left: 0,
              width: 4,
              child: Container(
                height: 48,
                margin: EdgeInsets.only(
                    left: MediaQuery.sizeOf(context).width *
                        p.ts.difference(t0).inMilliseconds /
                        span *
                        0.85),
                color: p.isOn ? tk.accent : tk.muted.withValues(alpha: 0.35),
              ),
            ),
        ],
      ),
    );
  }
}