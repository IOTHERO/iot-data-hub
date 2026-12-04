// Local control over the home Wi-Fi while the internet is down (contract: docs/platform.md,
// "Local control"; the hub side is backend/local.py, the signing hub/platform/local_sign.py).
// The phone asks the device for a one-time nonce and signs the command with the device's local
// key (HMAC-SHA256); keys come from GET /api/platform/my/local-keys whenever the hub is reachable.

import 'dart:async';
import 'dart:convert';

import 'package:crypto/crypto.dart';
import 'package:http/http.dart' as http;

import 'discover_stub.dart' if (dart.library.io) 'discover_io.dart';
import 'store.dart';

class LocalKey {
  LocalKey(this.deviceId, this.key, this.localAddr, this.port, [this.viaHub]);

  factory LocalKey.fromJson(Map<String, dynamic> j) => LocalKey(j['device_id'] as String,
      j['key'] as String, j['local_addr'] as String?, (j['port'] as int?) ?? 8080, j['via_hub'] as String?);

  final String deviceId;
  final String key;
  final String? localAddr;
  final int port;
  final String? viaHub;          // behind a central hub (ESP32): also reachable through it

  Map<String, dynamic> toJson() =>
      {'device_id': deviceId, 'key': key, 'local_addr': localAddr, 'port': port, 'via_hub': viaHub};
}

class Readiness {
  const Readiness(this.ready, this.missing, {this.guest = false, this.stale = false});

  final List<String> ready;
  final List<String> missing;
  final bool guest;
  final bool stale;

  bool get all => missing.isEmpty && ready.isNotEmpty;
}

/// base64url(HMAC-SHA256(key, lines)) exactly as hub.platform.local_sign.sign.
String localSign(String key, List<String> lines) {
  final raw = base64Url.decode(key + '=' * ((4 - key.length % 4) % 4));
  final mac = Hmac(sha256, raw).convert(utf8.encode(lines.join('\n')));
  return base64Url.encode(mac.bytes).replaceAll('=', '');
}

/// Only addresses inside the house: a device can never send the phone to the internet.
/// (Parsed here, without dart:io, so the web build compiles too.)
bool privateHost(String host) {
  final h = host.toLowerCase().replaceAll('[', '').replaceAll(']', '');
  if (h.endsWith('.local')) return true;
  final v4 = RegExp(r'^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$').firstMatch(h);
  if (v4 != null) {
    final b = [for (var i = 1; i <= 4; i++) int.parse(v4[i]!)];
    if (b.any((x) => x > 255)) return false;
    return b[0] == 10 || (b[0] == 172 && b[1] >= 16 && b[1] <= 31) || (b[0] == 192 && b[1] == 168) ||
        (b[0] == 169 && b[1] == 254);
  }
  if (!h.contains(':')) return false;                       // a name: not inside the house
  return RegExp(r'^f[cd][0-9a-f]{0,2}:').hasMatch(h) ||     // fc00::/7
      RegExp(r'^fe[89ab][0-9a-f]?:').hasMatch(h);           // fe80::/10
}

class LocalControl {
  LocalControl(this.store);

  final Store store;
  final Map<String, String> _found = {};       // device_id -> host:port (mDNS / scan, this run)
  Map<String, String>? _last;                  // device_id -> host:port that answered last (kept)
  DateTime? _searchedAt;
  DateTime? _scannedAt;
  bool guestNow = false;
  Future<void>? _searching;

  /// How the address of a device is found, in this order, each answer checked with
  /// GET /local/v1/info (the id must match) before it is used:
  /// 1. mDNS (_titiswitch / _titihub), 2. the address that answered last time,
  /// 3. the address the server reported, 4. a scan of the phone's own /24 (when multicast is blocked).
  /// A device that changes its address (DHCP) is found again by the next step; nothing is typed by hand.
  Future<Map<String, String>> _lastAddrs() async {
    final cached = _last;
    if (cached != null) return cached;
    final raw = store.get('local.addrs');
    final m = <String, String>{};
    if (raw != null) {
      try {
        for (final e in (json.decode(raw) as Map).entries) {
          if (e.value is String) m['${e.key}'] = e.value as String;
        }
      } catch (_) {/* start again */}
    }
    return _last = m;
  }

  Future<void> _remember(String id, String addr) async {
    final m = await _lastAddrs();
    if (m[id] != addr) {
      m[id] = addr;
      await store.set('local.addrs', json.encode(m));
    }
    final seen = _seen();
    seen[id] = DateTime.now().toUtc();
    await store.set(
      'local.seen',
      json.encode({for (final e in seen.entries) e.key: e.value.toIso8601String()}),
    );
  }

  Map<String, DateTime> _seen() {
    final raw = store.get('local.seen');
    final out = <String, DateTime>{};
    if (raw == null) return out;
    try {
      for (final e in (json.decode(raw) as Map).entries) {
        final at = DateTime.tryParse('${e.value}');
        if (at != null) out['${e.key}'] = at.toUtc();
      }
    } catch (_) {/* start again */}
    return out;
  }

  Future<void> _forget(String id) async {
    _found.remove(id);
    final m = await _lastAddrs();
    if (m.remove(id) != null) await store.set('local.addrs', json.encode(m));
  }

  /// True when something at [addr] says it is device [id] (no key needed for /local/v1/info).
  Future<bool> _verify(String addr, String id) async {
    if (!privateHost(addr.split(':').first)) return false;
    try {
      final r = await http.get(Uri.parse('http://$addr/local/v1/info')).timeout(const Duration(milliseconds: 1500));
      if (r.statusCode != 200) return false;
      final j = json.decode(r.body);
      return j is Map && (j['device_id'] == id || j['hub_id'] == id);
    } catch (_) {
      return false;
    }
  }

  Future<List<LocalKey>> keys() async {
    final raw = await store.secret('local.keys');
    if (raw == null) return [];
    return (json.decode(raw) as List).map((e) => LocalKey.fromJson(e as Map<String, dynamic>)).toList();
  }

  Future<void> saveKeys(List<dynamic> devices) =>
      store.setSecret('local.keys', json.encode(devices));

  Future<LocalKey?> keyOf(String deviceId) async {
    for (final k in await keys()) {
      if (k.deviceId == deviceId) return k;
    }
    return null;
  }

  /// mDNS, at most once a minute (and once at a time).
  Future<void> _discover({bool force = false}) {
    final at = _searchedAt;
    if (!force && at != null && DateTime.now().difference(at) < const Duration(minutes: 1)) {
      return _searching ?? Future.value();
    }
    _searchedAt = DateTime.now();
    return _searching = () async {
      _found.addAll(await discoverDevices(privateHost));
    }();
  }

  /// A scan of the /24, at most once every two minutes, for the devices still not found.
  Future<void> _scan(Set<String> wanted) async {
    final at = _scannedAt;
    if (at != null && DateTime.now().difference(at) < const Duration(minutes: 2)) return;
    _scannedAt = DateTime.now();
    final ports = {for (final k in await keys()) k.port}.toList();
    _found.addAll(await scanSubnet(wanted, ports.isEmpty ? [8080] : ports, privateHost));
  }

  Future<String?> _address(LocalKey k, {bool deep = false}) async {
    await _discover();
    final found = _found[k.deviceId];
    if (found != null) {
      await _remember(k.deviceId, found);
      return found;
    }
    final tried = <String>{};
    final last = (await _lastAddrs())[k.deviceId];
    final reported = k.localAddr != null && privateHost(k.localAddr!) ? '${k.localAddr}:${k.port}' : null;
    for (final a in [last, reported]) {
      if (a == null || !tried.add(a)) continue;
      if (await _verify(a, k.deviceId)) {
        await _remember(k.deviceId, a);
        return a;
      }
    }
    if (deep) {
      await _scan({k.deviceId});
      final s = _found[k.deviceId];
      if (s != null) {
        await _remember(k.deviceId, s);
        return s;
      }
    }
    return null;
  }

  /// One signed request. A device that no longer answers where it was is looked for again
  /// (mDNS, then a scan) and the request repeated once, so a changed DHCP address costs seconds.
  Future<Map<String, dynamic>?> _signed(LocalKey k, String path, Map<String, dynamic> fields,
      List<String> tail) async {
    for (var attempt = 0; attempt < 2; attempt++) {
      final addr = await _address(k, deep: attempt > 0);
      if (addr == null) {
        if (attempt == 0) {
          await _discover(force: true);
          continue;
        }
        return null;
      }
      // plain HTTP inside the house only (privateHost checked in _verify / discovery)
      final base = Uri.parse('http://$addr');
      try {
        final n = await http.get(base.replace(path: '/local/v1/nonce')).timeout(const Duration(seconds: 3));
        final nonce = (json.decode(n.body) as Map<String, dynamic>)['nonce'] as String?;
        if (n.statusCode != 200 || nonce == null) return null;
        final sig = localSign(k.key, [k.deviceId, nonce, ...tail]);
        final r = await http
            .post(base.replace(path: path),
                headers: {'Content-Type': 'application/json'},
                body: json.encode({'nonce': nonce, 'sig': sig, ...fields}))
            .timeout(const Duration(seconds: 4));
        return json.decode(r.body) as Map<String, dynamic>;
      } catch (_) {
        await _forget(k.deviceId);                   // not there any more: look again
        if (attempt == 0) await _discover(force: true);
      }
    }
    return null;
  }

  /// What the phone can promise about using the devices without the internet:
  /// [ready] have a key and an address that answered, [missing] do not (open the app at home,
  /// on the home Wi-Fi, while the internet works, and they are prepared by themselves).
  Future<Readiness> readiness(Iterable<String> deviceIds) async {
    final byId = {for (final k in await keys()) k.deviceId: k};
    final last = await _lastAddrs();
    final ready = <String>[];
    final missing = <String>[];
    for (final id in deviceIds) {
      final k = byId[id];
      // a device behind a hub is covered by the hub's key and address
      final via = k?.viaHub == null ? null : byId[k!.viaHub!];
      final ok = k != null && (last.containsKey(id) || _found.containsKey(id) ||
          (via != null && (last.containsKey(via.deviceId) || _found.containsKey(via.deviceId))));
      (ok ? ready : missing).add(id);
    }
    final weekAgo = DateTime.now().toUtc().subtract(const Duration(days: 7));
    final seen = _seen();
    final stale = deviceIds.any((id) => byId[id] == null) ||
        seen.values.any((at) => at.isBefore(weekAgo));
    final guest = guestNow || (byId.isNotEmpty &&
        byId.keys.every((id) => !last.containsKey(id) && !_found.containsKey(id)));
    return Readiness(ready, missing, guest: guest, stale: stale);
  }

  /// The phone is already on the module's setup network. The setup page stays hidden.
  Future<bool> provisionWifi(String ssid, String pass) async {
    try {
      final r = await http
          .post(
            Uri.parse('http://192.168.1.100/api/provision'),
            headers: {'Content-Type': 'application/json'},
            body: json.encode({'ssid': ssid, 'pass': pass}),
          )
          .timeout(const Duration(seconds: 4));
      if (r.statusCode != 200) return false;
      final j = json.decode(r.body);
      return j is Map && j['ok'] == true;
    } catch (_) {
      return false;
    }
  }

  /// Done whenever the server is reachable: find every keyed device now so the addresses are
  /// known before the internet goes away.
  Future<void> prepare() async {
    final all = await keys();
    await _discover();
    var reached = 0;
    for (final k in all) {
      if (await _address(k, deep: false) != null) reached++;
    }
    final lost = {for (final k in all) if (!_found.containsKey(k.deviceId) && (await _lastAddrs())[k.deviceId] == null) k.deviceId};
    if (lost.isNotEmpty) await _scan(lost);
    for (final id in lost) {
      final a = _found[id];
      if (a != null) {
        await _remember(id, a);
        reached++;
      }
    }
    guestNow = all.isNotEmpty && reached == 0;
    // the phone's clock for the devices that have none (at most every six hours each)
    for (final k in all) {
      final at = _timeSent[k.deviceId];
      if (at != null && DateTime.now().difference(at) < const Duration(hours: 6)) continue;
      _timeSent[k.deviceId] = DateTime.now();
      await syncTime(k.deviceId);
    }
  }

  final Map<String, DateTime> _timeSent = {};

  /// The phone gives a device the time (it has no clock of its own while cut off).
  /// POST /local/v1/time {"time": <ISO UTC>}; devices that do not know the call say 404 and are left alone.
  Future<bool> syncTime(String deviceId) async {
    final k = await keyOf(deviceId);
    if (k == null) return false;
    final iso = '${DateTime.now().toUtc().toIso8601String().split('.').first}Z';
    final r = await _signed(k, '/local/v1/time', {'time': iso}, ['time', iso]);
    return r != null && r['ok'] == true;
  }

  /// A write over the Wi-Fi; the answer looks like POST /api/control/write's.
  Future<Map<String, dynamic>> write(String deviceId, String tag, Object? value) async {
    final k = await keyOf(deviceId);
    if (k == null) return {'result': 'rejected_offline', 'local': true};
    final valueJson = json.encode(value);
    // behind a central hub: the hub first (it is the module's server), then the module itself
    final hub = k.viaHub == null ? null : await keyOf(k.viaHub!);
    if (hub != null) {
      final target = '$deviceId:$tag';
      final h = await _signed(hub, '/local/v1/command', {'tag': target, 'value_json': valueJson},
          ['command', target, valueJson]);
      if (h != null && h['ok'] == true) return {'result': 'applied', 'value': value, 'local': true};
    }
    final r = await _signed(k, '/local/v1/command', {'tag': tag, 'value_json': valueJson},
        ['command', tag, valueJson]);
    if (r != null && r['ok'] == true) return {'result': 'applied', 'value': r['value'], 'local': true};
    return {'result': r == null ? 'rejected_offline' : 'failed', 'local': true, 'message': r?['error']};
  }

  /// The values the devices have now, read over the Wi-Fi.
  Future<Map<String, Map<String, dynamic>>> states() async {
    final out = <String, Map<String, dynamic>>{};
    for (final k in await keys()) {
      final r = await _signed(k, '/local/v1/state', {}, ['state']);
      if (r != null && r['values'] is Map) out[k.deviceId] = Map<String, dynamic>.from(r['values'] as Map);
      if (r != null && r['modules'] is List) {           // a central hub: its modules' values
        for (final m in (r['modules'] as List).whereType<Map>()) {
          if (m['id'] is String && m['values'] is Map) {
            out.putIfAbsent(m['id'] as String, () => Map<String, dynamic>.from(m['values'] as Map));
          }
          // the hub is the home's address book: where each module is, as the hub sees it
          final addr = m['addr'];
          if (m['id'] is String && addr is String && addr.isNotEmpty && privateHost(addr)) {
            final port = (await keyOf(m['id'] as String))?.port ?? 8080;
            _found.putIfAbsent(m['id'] as String, () => '$addr:$port');
          }
        }
      }
    }
    return out;
  }
}
