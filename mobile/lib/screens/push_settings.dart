// Push notification preferences and registration status (same APIs as the web app).

import 'package:flutter/material.dart';

import '../core/api.dart';
import '../core/app_state.dart';
import '../core/push.dart';
import '../ui/kit.dart';

const _categories = [
  'telemetry_alarm',
  'platform_event',
  'plant_alarm',
  'command',
  'security',
];

class PushSettingsScreen extends StatefulWidget {
  const PushSettingsScreen({super.key, required this.state});

  final AppState state;

  @override
  State<PushSettingsScreen> createState() => _PushSettingsScreenState();
}

class _PushSettingsScreenState extends State<PushSettingsScreen> {
  Map<String, bool> prefs = {};
  List<Map<String, dynamic>> tokens = [];
  List<Map<String, dynamic>> deliveries = [];
  String? error;
  bool loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final s = widget.state;
    setState(() => loading = true);
    try {
      final p = await s.api.call('GET', '/api/platform/my/notification-preferences')
          as Map<String, dynamic>;
      final t = (await s.api.call('GET', '/api/platform/my/push-tokens') as List)
          .cast<Map<String, dynamic>>();
      final d = (await s.api.call('GET', '/api/platform/my/push-deliveries') as List)
          .cast<Map<String, dynamic>>();
      if (!mounted) return;
      setState(() {
        prefs = p.map((k, v) => MapEntry(k, v == true));
        tokens = t;
        deliveries = d;
        error = null;
        loading = false;
      });
    } on ApiError catch (e) {
      if (!mounted) return;
      setState(() {
        error = s.t('errors.${e.code}', const {});
        loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        error = '$e';
        loading = false;
      });
    }
  }

  Future<void> _setPref(String key, bool value) async {
    final s = widget.state;
    final next = Map<String, bool>.from(prefs)..[key] = value;
    try {
      final saved = await s.api.call('PUT', '/api/platform/my/notification-preferences', {
        'preferences': next,
      }) as Map<String, dynamic>;
      if (!mounted) return;
      setState(() => prefs = saved.map((k, v) => MapEntry(k, v == true)));
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(s.t('push_settings.saved'))));
    } on ApiError catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(s.i18n.has('errors.${e.code}') ? s.t('errors.${e.code}') : e.message)));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    final tk = Tk.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(s.t('push_settings.title'))),
      body: RefreshIndicator(
        onRefresh: _load,
        child: loading
            ? ListView(children: const [Center(child: Padding(
                padding: EdgeInsets.all(32), child: CircularProgressIndicator()))])
            : ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  if (error != null) Text(error!, style: TextStyle(color: tk.warn)),
                  Text(s.t('push_settings.lead'), style: TextStyle(color: tk.muted, height: 1.5)),
                  if (PushRegistration.permissionDenied(s.store))
                    Padding(
                      padding: const EdgeInsets.only(top: 8),
                      child: Text(s.t('push_settings.permission_denied'),
                          style: TextStyle(color: tk.warn, fontSize: 12)),
                    ),
                  const SizedBox(height: 16),
                  Text(s.t('push_settings.categories'),
                      style: TextStyle(fontWeight: FontWeight.w700, color: tk.text)),
                  const SizedBox(height: 8),
                  WebCard(
                    child: Column(
                      children: [
                        for (final key in _categories)
                          SwitchListTile(
                            title: Text(s.t('push_settings.cat_$key')),
                            value: prefs[key] ?? false,
                            onChanged: (v) => _setPref(key, v),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 16),
                  Text(s.t('push_settings.devices'),
                      style: TextStyle(fontWeight: FontWeight.w700, color: tk.text)),
                  const SizedBox(height: 4),
                  Text(s.t('push_settings.devices_lead'),
                      style: TextStyle(fontSize: 12, color: tk.muted)),
                  const SizedBox(height: 8),
                  WebCard(
                    child: tokens.isEmpty
                        ? Text(s.t('push_settings.no_devices'), style: TextStyle(color: tk.muted))
                        : Column(
                            children: [
                              for (final row in tokens)
                                ListTile(
                                  dense: true,
                                  title: Text('${row['device_label'] ?? row['platform']}'),
                                  trailing: WebChip('${row['platform']}', tone: ChipTone.plain),
                                ),
                            ],
                          ),
                  ),
                  const SizedBox(height: 16),
                  Text(s.t('push_settings.deliveries'),
                      style: TextStyle(fontWeight: FontWeight.w700, color: tk.text)),
                  const SizedBox(height: 8),
                  WebCard(
                    child: deliveries.isEmpty
                        ? Text(s.t('push_settings.no_deliveries'),
                            style: TextStyle(color: tk.muted))
                        : Column(
                            children: [
                              for (final row in deliveries.take(10))
                                ListTile(
                                  dense: true,
                                  title: Text(s.t('push_settings.cat_${row['category']}')),
                                  trailing: WebChip('${row['status']}', tone: ChipTone.accent),
                                ),
                            ],
                          ),
                  ),
                ],
              ),
      ),
    );
  }
}