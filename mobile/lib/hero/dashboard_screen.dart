import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../ui/kit.dart';
import '../ui/widgets.dart';
import 'alarms_screen.dart';
import 'api.dart';
import 'commands_screen.dart';
import 'events_screen.dart';
import 'models.dart';
import 'telemetry_chart_screen.dart';

/// IOT HERO overview: devices, connectivity, unified alarms.
class HeroDashboardScreen extends StatefulWidget {
  const HeroDashboardScreen({super.key, required this.state});

  final AppState state;

  @override
  State<HeroDashboardScreen> createState() => _HeroDashboardScreenState();
}

class _HeroDashboardScreenState extends State<HeroDashboardScreen> {
  HeroDashboardStats? stats;
  String? error;
  DateTime? updated;

  HeroApi get _hero => HeroApi(widget.state.api);

  Future<void> _load() async {
    final s = widget.state;
    try {
      final summary = await _hero.summary();
      final alarms = await _hero.unifiedAlarms(activeOnly: true, limit: 200);
      final list = (alarms['alarms'] as List?) ?? [];
      stats = dashboardFromSummary(summary, list.length);
      error = null;
      updated = DateTime.now();
    } catch (e) {
      error = '$e';
    }
    if (mounted) setState(() {});
  }

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    final tk = Tk.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(s.t('hero.dashboard'))),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (s.api.offline.value)
              WebCard(tight: true, child: Text(s.t('hero.offline_cached'), style: TextStyle(color: tk.warn))),
            if (error != null) WebCard(tight: true, child: Text(error!, style: TextStyle(color: tk.warn))),
            if (stats != null) ...[
              Row(children: [
                Expanded(child: _StatCard(label: s.t('hero.stat_devices'), value: '${stats!.devices}')),
                const SizedBox(width: 8),
                Expanded(child: _StatCard(label: s.t('hero.stat_online'), value: '${stats!.online}')),
              ]),
              const SizedBox(height: 8),
              _StatCard(label: s.t('hero.stat_alarms'), value: '${stats!.alarmsActive}', accent: true),
            ],
            if (updated != null)
              Padding(
                padding: const EdgeInsets.only(top: 8, bottom: 16),
                child: Text(s.t('hero.last_update', {'t': updated!.toLocal().toString().substring(0, 19)}),
                    style: TextStyle(fontSize: 12, color: tk.muted)),
              ),
            _NavTile(
              icon: Icons.notifications_active_outlined,
              label: s.t('hero.alarms'),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => HeroAlarmsScreen(state: s))),
            ),
            _NavTile(
              icon: Icons.timeline_outlined,
              label: s.t('hero.events'),
              onTap: () => Navigator.push(
                  context, MaterialPageRoute(builder: (_) => HeroEventsScreen(state: s))),
            ),
            _NavTile(
              icon: Icons.terminal_outlined,
              label: s.t('hero.commands'),
              onTap: () => Navigator.push(
                  context, MaterialPageRoute(builder: (_) => HeroCommandsScreen(state: s))),
            ),
            _NavTile(
              icon: Icons.show_chart,
              label: s.t('hero.chart_title'),
              onTap: () => Navigator.push(context,
                  MaterialPageRoute(builder: (_) => HeroTelemetryChartScreen(state: s))),
            ),
          ],
        ),
      ),
    );
  }
}

class _StatCard extends StatelessWidget {
  const _StatCard({required this.label, required this.value, this.accent = false});

  final String label;
  final String value;
  final bool accent;

  @override
  Widget build(BuildContext context) {
    final tk = Tk.of(context);
    return WebCard(
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(label, style: TextStyle(fontSize: 12, color: tk.muted)),
        const SizedBox(height: 4),
        Text(value,
            style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800,
                color: accent ? tk.warn : tk.text)),
      ]),
    );
  }
}

class _NavTile extends StatelessWidget {
  const _NavTile({required this.icon, required this.label, required this.onTap});

  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: 8),
        child: WebCard(onTap: onTap, child: Row(children: [
          Icon(icon),
          const SizedBox(width: 12),
          Expanded(child: Text(label, style: const TextStyle(fontWeight: FontWeight.w600))),
          const Icon(Icons.chevron_right),
        ])),
      );
}