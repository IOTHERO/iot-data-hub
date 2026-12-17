import 'dart:async';

import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../ui/kit.dart';
import '../ui/widgets.dart';
import 'api.dart';
import 'live_bus.dart';
import 'models.dart';

class HeroAlarmsScreen extends StatefulWidget {
  const HeroAlarmsScreen({super.key, required this.state});

  final AppState state;

  @override
  State<HeroAlarmsScreen> createState() => _HeroAlarmsScreenState();
}

class _HeroAlarmsScreenState extends State<HeroAlarmsScreen> {
  List<UnifiedAlarm> rows = [];
  String? error;
  bool activeOnly = true;
  StreamSubscription<HeroLiveEvent>? _liveSub;

  Future<void> _load() async {
    final s = widget.state;
    try {
      final data = await HeroApi(s.api).unifiedAlarms(activeOnly: activeOnly, limit: 200);
      rows = ((data['alarms'] as List?) ?? [])
          .cast<Map<String, dynamic>>()
          .map(UnifiedAlarm.new)
          .toList();
      error = null;
    } catch (e) {
      error = '$e';
    }
    if (mounted) setState(() {});
  }

  @override
  void initState() {
    super.initState();
    _load();
    _liveSub = HeroLiveBus.instance.stream.listen((e) {
      if (e.type == 'telemetry_alarm' || e.type == 'plant_alarm') _load();
    });
  }

  @override
  void dispose() {
    _liveSub?.cancel();
    super.dispose();
  }

  Future<void> _ack(UnifiedAlarm a) async {
    final s = widget.state;
    final hero = HeroApi(s.api);
    try {
      if (a.source == 'telemetry' && a.deviceId != null) {
        await hero.acknowledgeTelemetryAlarm(a.deviceId!, a.sourceAlarmId);
      } else if (a.source == 'plant') {
        await hero.acknowledgePlantAlarm(a.sourceAlarmId);
      } else {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(s.t('hero.plant_ack_web'))));
        return;
      }
      await _load();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('$e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    final tk = Tk.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(s.t('hero.alarms')),
        actions: [
          FilterChip(
            label: Text(s.t('hero.active_only')),
            selected: activeOnly,
            onSelected: (v) {
              activeOnly = v;
              _load();
            },
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: rows.isEmpty && error == null
            ? ListView(children: [Center(child: Padding(
                padding: const EdgeInsets.all(32), child: Text(s.t('hero.no_alarms'))))])
            : ListView.builder(
                itemCount: rows.length,
                itemBuilder: (context, i) {
                  final a = rows[i];
                  return Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                    child: WebCard(
                      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                        Row(children: [
                          WebChip(a.source, tone: ChipTone.plain),
                          const SizedBox(width: 6),
                          WebChip(a.state,
                              tone: a.isCritical ? ChipTone.warn : ChipTone.accent),
                        ]),
                        const SizedBox(height: 6),
                        Text(a.message, style: TextStyle(fontWeight: FontWeight.w700, color: tk.text)),
                        if (a.deviceId != null)
                          Text(a.deviceId!, style: TextStyle(fontSize: 12, color: tk.muted)),
                        if (a.raisedAt != null)
                          Text('${a.raisedAt}', style: TextStyle(fontSize: 11, color: tk.muted)),
                        if ((a.source == 'telemetry' || a.source == 'plant') &&
                            a.state == 'ACTIVE')
                          Align(
                            alignment: AlignmentDirectional.centerEnd,
                            child: TextButton(
                              onPressed: () => _ack(a),
                              child: Text(s.t('hero.ack')),
                            ),
                          ),
                      ]),
                    ),
                  );
                },
              ),
      ),
    );
  }
}