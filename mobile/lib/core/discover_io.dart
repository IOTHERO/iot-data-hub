// Finding devices on the home Wi-Fi by mDNS (_titiswitch._tcp, TXT id=<device_id>): phones only.

import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:multicast_dns/multicast_dns.dart';

/// device_id -> "host:port" of every device answering within a few seconds.
Future<Map<String, String>> discoverDevices(bool Function(String host) allowed) async {
  final found = <String, String>{};
  final client = MDnsClient();
  try {
    await client.start();
    const wait = Duration(seconds: 2);
    // devices (_titiswitch) and central hubs (_titihub, TXT id=<hub_id>)
    for (final service in const ['_titiswitch._tcp.local', '_titihub._tcp.local']) {
      await for (final ptr in client.lookup<PtrResourceRecord>(
          ResourceRecordQuery.serverPointer(service), timeout: wait)) {
        String? id;
        await for (final txt in client.lookup<TxtResourceRecord>(
            ResourceRecordQuery.text(ptr.domainName), timeout: wait)) {
          for (final line in txt.text.split('\n')) {
            if (line.startsWith('id=')) id = line.substring(3);
          }
        }
        await for (final srv in client.lookup<SrvResourceRecord>(
            ResourceRecordQuery.service(ptr.domainName), timeout: wait)) {
          await for (final a in client.lookup<IPAddressResourceRecord>(
              ResourceRecordQuery.addressIPv4(srv.target), timeout: wait)) {
            if (id != null && allowed(a.address.address)) found[id] = '${a.address.address}:${srv.port}';
          }
        }
      }
    }
  } catch (_) {
    // no multicast on this network: the address the hub told us is used
  } finally {
    client.stop();
  }
  return found;
}

/// Last resort when mDNS is blocked (many routers drop multicast): ask every address of the
/// phone's own /24 for GET /local/v1/info and keep the ones whose id is wanted.
/// Returns device_id -> "host:port". Only private IPv4 networks are scanned.
Future<Map<String, String>> scanSubnet(Set<String> wanted, List<int> ports,
    bool Function(String host) allowed) async {
  final found = <String, String>{};
  if (wanted.isEmpty) return found;
  final prefixes = <String>{};
  try {
    for (final ni in await NetworkInterface.list(type: InternetAddressType.IPv4)) {
      for (final a in ni.addresses) {
        final p = a.address.split('.');
        if (p.length == 4 && allowed(a.address)) prefixes.add('${p[0]}.${p[1]}.${p[2]}');
      }
    }
  } catch (_) {
    return found;
  }
  final client = HttpClient()..connectionTimeout = const Duration(milliseconds: 350);
  Future<void> probe(String host, int port) async {
    try {
      final req = await client.getUrl(Uri.parse('http://$host:$port/local/v1/info'))
          .timeout(const Duration(milliseconds: 600));
      final res = await req.close().timeout(const Duration(milliseconds: 900));
      if (res.statusCode != 200) {
        await res.drain<void>();
        return;
      }
      final body = await res.transform(utf8.decoder).join().timeout(const Duration(milliseconds: 900));
      final j = json.decode(body);
      final id = j is Map ? (j['device_id'] ?? j['hub_id']) : null;
      if (id is String && wanted.contains(id)) found[id] = '$host:$port';
    } catch (_) {
      // nobody there
    }
  }
  try {
    for (final prefix in prefixes) {
      final jobs = <Future<void> Function()>[
        for (var i = 1; i < 255; i++)
          for (final port in ports) () => probe('$prefix.$i', port),
      ];
      var next = 0;
      Future<void> worker() async {
        while (next < jobs.length && found.length < wanted.length) {
          await jobs[next++]();
        }
      }
      await Future.wait([for (var w = 0; w < 48; w++) worker()]);
      if (found.length >= wanted.length) break;
    }
  } finally {
    client.close(force: true);
  }
  return found;
}
