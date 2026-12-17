import 'dart:async';

import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../ui/kit.dart';
import '../ui/widgets.dart';
import 'api.dart';
import 'live_bus.dart';

class HeroEventsScreen extends StatefulWidget {
  const HeroEventsScreen({super.key, required this.state});

  final AppState state;

  @override
  State<HeroEventsScreen> createState() => _HeroEventsScreenState();
}

class _HeroEventsScreenState extends State<HeroEventsScreen> {
  List<Map<String, dynamic>> rows = [];
  String? error;
  StreamSubscription<HeroLiveEvent>? _liveSub;

  Future<void> _load() async {
    try {
      final list = await HeroApi(widget.state.api).platformEvents(limit: 150);
      rows = list.cast<Map<String, dynamic>>();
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
      if (e.type == 'platform_event' || e.type == 'status') _load();
    });
  }

  @override
  void dispose() {
    _liveSub?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    final tk = Tk.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(s.t('hero.events'))),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(12),
          children: [
            if (error != null) Text(error!, style: TextStyle(color: tk.warn)),
            if (rows.isEmpty && error == null) Text(s.t('hero.no_events')),
            for (final e in rows)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: WebCard(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Row(children: [
                      WebChip('${e['event_type']}', tone: ChipTone.plain),
                      const SizedBox(width: 6),
                      WebChip('${e['severity']}', tone: ChipTone.accent),
                    ]),
                    const SizedBox(height: 4),
                    Text('${e['description']}', style: TextStyle(color: tk.text)),
                    Text('${e['ts']}', style: TextStyle(fontSize: 11, color: tk.muted)),
                  ]),
                ),
              ),
          ],
        ),
      ),
    );
  }
}