// A central hub (ESP32, firmware/esp32-hub) on its device page, as the web app's hubCard
// (views.js): its link, the modules behind it, its alarms, its scenes (run one) and what they
// did; for a module behind a hub one line saying so. Nothing for any other device.
// GET /api/platform/my/devices/{id}/hub, POST .../hub/scenes/{scene}/run.

import 'package:flutter/material.dart';

import '../core/api.dart';
import '../core/app_state.dart';
import 'kit.dart';

class HubCard extends StatefulWidget {
  const HubCard({super.key, required this.state, required this.deviceId, required this.owner});

  final AppState state;
  final String deviceId;
  final bool owner;

  @override
  State<HubCard> createState() => _HubCardState();
}

class _HubCardState extends State<HubCard> {
  Map<String, dynamic>? data;

  AppState get s => widget.state;
  String get _base => '/api/platform/my/devices/${widget.deviceId}/hub';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      data = await s.api.call('GET', _base) as Map<String, dynamic>;
    } on ApiError {
      data = null;
    }
    if (mounted) setState(() {});
  }

  Future<void> _run(String sceneId) async {
    final messenger = ScaffoldMessenger.of(context);
    try {
      await s.api.call('POST', '$_base/scenes/${Uri.encodeComponent(sceneId)}/run');
      messenger.showSnackBar(SnackBar(content: Text(s.t('hub.scene_sent'))));
    } on ApiError catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(e.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final d = data;
    if (d == null) return const SizedBox.shrink();
    final tk = Tk.of(context);
    if (d['state'] == 'unknown') {
      if (d['behind_hub'] == null) return const SizedBox.shrink();
      return WebCard(tight: true, child: Row(children: [
        Icon(Icons.hub_outlined, color: tk.accent),
        const SizedBox(width: 12),
        Expanded(child: Text(s.t('hub.behind'), style: TextStyle(fontSize: 13, color: tk.text))),
      ]));
    }
    final online = d['state'] == 'online';
    final modules = (d['modules'] as List?) ?? const [];
    final alarms = ((d['alarms'] as List?) ?? const []).whereType<Map>().toList();
    final scenes = ((d['scenes'] as List?) ?? const []).whereType<Map>().toList();
    final log = ((d['scene_log'] as List?) ?? const []).whereType<Map>().toList().reversed.take(5).toList();
    Widget row(String label, String value) => Padding(
          padding: const EdgeInsets.symmetric(vertical: 4),
          child: Row(children: [
            Expanded(child: Text(label, style: TextStyle(color: tk.muted))),
            Text(value, style: TextStyle(fontWeight: FontWeight.w700, color: tk.text)),
          ]),
        );
    Widget label(String text) => Padding(
          padding: const EdgeInsets.only(top: 10, bottom: 4),
          child: Text(text, style: TextStyle(fontSize: 12, color: tk.muted)),
        );
    return WebCard(child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Row(children: [
        Icon(Icons.hub_outlined, color: tk.accent),
        const SizedBox(width: 10),
        Expanded(child: Text(s.t('hub.title'),
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: tk.text))),
        Text(s.t(s.api.offline.value && online ? 'link.local' : online ? 'link.up' : 'link.down'),
            style: TextStyle(color: online ? tk.ok : tk.warn, fontWeight: FontWeight.w700)),
      ]),
      const SizedBox(height: 6),
      Text(s.t('hub.offline_ok'), style: TextStyle(fontSize: 12, height: 1.6, color: tk.muted)),
      row(s.t('hub.modules'),
          '${s.i18n.num(d['online_count'] ?? modules.length)} / ${s.i18n.num(d['module_count'] ?? modules.length)}'),
      if (alarms.isNotEmpty) ...[
        label(s.t('hub.alarms')),
        for (final a in alarms)
          Row(children: [
            Icon(Icons.warning_amber_rounded, size: 18, color: tk.warn),
            const SizedBox(width: 6),
            Expanded(child: Text('${a['text'] ?? a['code']}', style: TextStyle(color: tk.warn))),
          ]),
      ],
      if (scenes.isNotEmpty) ...[
        label(s.t('hub.scenes')),
        Wrap(spacing: 8, runSpacing: 8, children: [
          for (final sc in scenes)
            ActionChip(
              avatar: const Icon(Icons.play_arrow_rounded, size: 18),
              label: Text('${sc['name'] ?? sc['id']}'),
              onPressed: widget.owner && online ? () => _run('${sc['id']}') : null,
            ),
        ]),
      ],
      if (log.isNotEmpty) ...[
        label(s.t('hub.scene_log')),
        for (final e in log) row('${e['scene'] ?? '—'}', s.i18n.when(e['at'])),
      ],
      if (widget.owner) ...[
        const SizedBox(height: 8),
        _SceneForm(state: s, base: _base, modules: modules.map((m) => '$m').toList(),
            scenes: scenes, onDone: _load),
        _SmsForm(state: s, deviceId: widget.deviceId, gsm: d['gsm']),
        _Rs485Form(state: s, hubId: widget.deviceId, modules: modules.map((m) => '$m').toList()),
      ],
      const SizedBox(height: 8),
      Text(s.t('hub.help'), style: TextStyle(fontSize: 12, height: 1.7, color: tk.muted)),
    ]));
  }
}

class _SceneForm extends StatefulWidget {
  const _SceneForm({required this.state, required this.base, required this.modules,
      required this.scenes, required this.onDone});

  final AppState state;
  final String base;
  final List<String> modules;
  final List<Map> scenes;
  final Future<void> Function() onDone;

  @override
  State<_SceneForm> createState() => _SceneFormState();
}

class _SceneFormState extends State<_SceneForm> {
  final _name = TextEditingController();
  final _at = TextEditingController();
  final _tag = TextEditingController(text: 'relay_1');
  final _tag2 = TextEditingController(text: 'relay_1');
  String? _module;
  String? _module2;

  @override
  void dispose() {
    _name.dispose();
    _at.dispose();
    _tag.dispose();
    _tag2.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final device = _module ?? (widget.modules.isEmpty ? null : widget.modules.first);
    if (device == null || _name.text.trim().isEmpty) return;
    final clock = RegExp(r'^\d{2}:\d{2}$').hasMatch(_at.text.trim());
    final actions = <Map<String, Object>>[
      {'type': 'write', 'device': device, 'tag': _tag.text.trim().isEmpty ? 'relay_1' : _tag.text.trim(),
        'value': true},
    ];
    final second = _module2;
    if (second != null && second.isNotEmpty && second != device) {
      actions.add({'type': 'write', 'device': second,
        'tag': _tag2.text.trim().isEmpty ? 'relay_1' : _tag2.text.trim(), 'value': true});
    }
    final scene = {
      'id': 's${DateTime.now().millisecondsSinceEpoch.toRadixString(36)}',
      'name': _name.text.trim().length > 31 ? _name.text.trim().substring(0, 31) : _name.text.trim(),
      'enabled': true,
      'trigger': clock ? {'type': 'time', 'at': _at.text.trim()} : {'type': 'manual'},
      'actions': actions,
    };
    final kept = widget.scenes.where((x) => x['actions'] is List).toList();
    try {
      await widget.state.api.call('PUT', '${widget.base}/scenes', {'scenes': [...kept, scene]});
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(widget.state.t('hub.scene_sent'))));
      }
      await widget.onDone();
    } on ApiError catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    _module ??= widget.modules.isEmpty ? null : widget.modules.first;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Text(s.t('hub.edit'), style: const TextStyle(fontWeight: FontWeight.w700)),
      TextField(controller: _name, decoration: InputDecoration(labelText: s.t('hub.scene_name'))),
      TextField(controller: _at, decoration: InputDecoration(labelText: s.t('hub.scene_time'))),
      if (widget.modules.isNotEmpty)
        DropdownButton<String>(
          value: _module,
          isExpanded: true,
          items: [for (final m in widget.modules) DropdownMenuItem(value: m, child: Text(m))],
          onChanged: (v) => setState(() => _module = v),
        ),
      TextField(controller: _tag, decoration: InputDecoration(labelText: s.t('hub.scene_tag'))),
      if (widget.modules.length > 1)
        DropdownButton<String>(
          value: _module2 ?? '',
          isExpanded: true,
          items: [
            const DropdownMenuItem(value: '', child: Text('—')),
            for (final m in widget.modules) DropdownMenuItem(value: m, child: Text(m)),
          ],
          onChanged: (v) => setState(() => _module2 = v),
        ),
      if (widget.modules.length > 1)
        TextField(controller: _tag2, decoration: InputDecoration(labelText: s.t('hub.scene_tag'))),
      TextButton(onPressed: _save, child: Text(s.t('hub.scene_save'))),
    ]);
  }
}

class _SmsForm extends StatefulWidget {
  const _SmsForm({required this.state, required this.deviceId, required this.gsm});

  final AppState state;
  final String deviceId;
  final Object? gsm;

  @override
  State<_SmsForm> createState() => _SmsFormState();
}

class _SmsFormState extends State<_SmsForm> {
  final _number = TextEditingController();
  final _name = TextEditingController();

  @override
  void dispose() {
    _number.dispose();
    _name.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final gsm = widget.gsm is Map ? widget.gsm as Map : const {};
    final contacts = [
      ...((gsm['contacts'] as List?) ?? const []),
      {'number': _number.text.trim(), 'name': _name.text.trim(), 'alarms': true, 'commands': true},
    ];
    try {
      await widget.state.api.call('PUT', '/api/platform/my/devices/${widget.deviceId}/hub/sms',
          {'enabled': true, 'contacts': contacts});
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(widget.state.t('hub.sms_saved'))));
      }
    } on ApiError catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Text(s.t('hub.sms'), style: const TextStyle(fontWeight: FontWeight.w700)),
      TextField(controller: _number, keyboardType: TextInputType.phone,
          decoration: InputDecoration(labelText: s.t('hub.sms_number'))),
      TextField(controller: _name, decoration: InputDecoration(labelText: s.t('hub.sms_name'))),
      TextButton(onPressed: _save, child: Text(s.t('hub.sms'))),
    ]);
  }
}

class _Rs485Form extends StatefulWidget {
  const _Rs485Form({required this.state, required this.hubId, required this.modules});

  final AppState state;
  final String hubId;
  final List<String> modules;

  @override
  State<_Rs485Form> createState() => _Rs485FormState();
}

class _Rs485FormState extends State<_Rs485Form> {
  final _addr = TextEditingController(text: '1');
  String? _module;
  String _kind = 'relay';

  @override
  void dispose() {
    _addr.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final module = _module ?? (widget.modules.isEmpty ? null : widget.modules.first);
    if (module == null) return;
    try {
      await widget.state.api.call('PUT',
          '/api/platform/my/devices/${widget.hubId}/modules/${Uri.encodeComponent(module)}/rs485',
          {'addr': int.tryParse(_addr.text.trim()) ?? 1, 'kind': _kind});
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(widget.state.t('hub.rs485_saved'))));
      }
    } on ApiError catch (e) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.message)));
    }
  }

  @override
  Widget build(BuildContext context) {
    if (widget.modules.isEmpty) return const SizedBox.shrink();
    final s = widget.state;
    _module ??= widget.modules.first;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Text(s.t('hub.rs485'), style: const TextStyle(fontWeight: FontWeight.w700)),
      DropdownButton<String>(
        value: _module,
        isExpanded: true,
        items: [for (final m in widget.modules) DropdownMenuItem(value: m, child: Text(m))],
        onChanged: (v) => setState(() => _module = v),
      ),
      TextField(controller: _addr, keyboardType: TextInputType.number,
          decoration: InputDecoration(labelText: s.t('hub.rs485_addr'))),
      DropdownButton<String>(
        value: _kind,
        isExpanded: true,
        items: const [
          DropdownMenuItem(value: 'relay', child: Text('relay')),
          DropdownMenuItem(value: 'input', child: Text('input')),
        ],
        onChanged: (v) => setState(() => _kind = v ?? 'relay'),
      ),
      TextButton(onPressed: _save, child: Text(s.t('hub.rs485'))),
    ]);
  }
}
