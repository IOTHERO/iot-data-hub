import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../ui/kit.dart';
import '../ui/widgets.dart';

/// Recent commands across owned devices (existing per-device log API).
class HeroCommandsScreen extends StatefulWidget {
  const HeroCommandsScreen({super.key, required this.state});

  final AppState state;

  @override
  State<HeroCommandsScreen> createState() => _HeroCommandsScreenState();
}

class _HeroCommandsScreenState extends State<HeroCommandsScreen> {
  final List<Map<String, dynamic>> rows = [];
  String? error;
  bool loading = true;

  Future<void> _load() async {
    rows.clear();
    final s = widget.state;
    try {
      final views = await s.api.call('GET', '/api/platform/my/views${s.query()}') as List;
      for (final v in views.take(20)) {
        final id = (v as Map)['device']['device_id'] as String;
        final cmds = await s.api
            .call('GET', '/api/platform/my/devices/$id/commands?limit=5')
            .catchError((_) => <dynamic>[]);
        for (final c in (cmds as List)) {
          rows.add({...c as Map<String, dynamic>, 'device_id': id});
        }
      }
      rows.sort((a, b) => '${b['created_at']}'.compareTo('${a['created_at']}'));
      error = null;
    } catch (e) {
      error = '$e';
    }
    loading = false;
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
      appBar: AppBar(title: Text(s.t('hero.commands'))),
      body: RefreshIndicator(
        onRefresh: _load,
        child: loading
            ? const Center(child: CircularProgressIndicator())
            : ListView(
                padding: const EdgeInsets.all(12),
                children: [
                  if (error != null) Text(error!, style: TextStyle(color: tk.warn)),
                  if (rows.isEmpty) Text(s.t('hero.no_commands')),
                  for (final c in rows.take(50))
                    Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: WebCard(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          Text('${c['device_id']}', style: TextStyle(fontSize: 12, color: tk.muted)),
                          Text('${c['lifecycle'] ?? c['status']}',
                              style: const TextStyle(fontWeight: FontWeight.w700)),
                          Text('${c['created_at']}', style: TextStyle(fontSize: 11, color: tk.muted)),
                        ]),
                      ),
                    ),
                ],
              ),
      ),
    );
  }
}