// IOT HERO industrial APIs (Phase 7 / 7.1) on top of the shared hub client.

import '../core/api.dart';

class HeroApi {
  HeroApi(this.api);

  final Api api;
  String _orgQuery(String path) {
    final org = api.store.get('home');
    if (org == null || org.isEmpty) return path;
    final sep = path.contains('?') ? '&' : '?';
    return '$path$sep org=${Uri.encodeQueryComponent(org)}';
  }

  Future<Map<String, dynamic>> unifiedAlarms({
    bool activeOnly = false,
    String? source,
    String? deviceId,
    int limit = 100,
    int offset = 0,
  }) async {
    final parts = <String>[
      'limit=$limit',
      'offset=$offset',
      if (activeOnly) 'active_only=true',
      if (source != null) 'source=${Uri.encodeQueryComponent(source)}',
      if (deviceId != null) 'device_id=${Uri.encodeQueryComponent(deviceId)}',
    ];
    final path = '/api/alarms/unified?${parts.join('&')}';
    return await api.call('GET', path) as Map<String, dynamic>;
  }

  Future<List<dynamic>> platformEvents({int limit = 100, String? eventType}) async {
    final q = _orgQuery('/api/platform/my/events?limit=$limit'
        '${eventType != null ? '&event_type=${Uri.encodeQueryComponent(eventType)}' : ''}');
    return await api.call('GET', q) as List<dynamic>;
  }

  Future<Map<String, dynamic>> telemetryLatest(String deviceId, {List<String>? keys}) async {
    var path = _orgQuery('/api/platform/my/devices/$deviceId/telemetry/latest');
    if (keys != null && keys.isNotEmpty) {
      path += '&${keys.map((k) => 'keys=${Uri.encodeQueryComponent(k)}').join('&')}';
    }
    return await api.call('GET', path) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> telemetryHistory(
    String deviceId,
    String parameterKey, {
    DateTime? start,
    DateTime? end,
    int limit = 2000,
  }) async {
    var path = _orgQuery(
        '/api/platform/my/devices/$deviceId/telemetry/history?parameter_key='
        '${Uri.encodeQueryComponent(parameterKey)}&limit=$limit');
    if (start != null) {
      path += '&start=${Uri.encodeQueryComponent(start.toUtc().toIso8601String())}';
    }
    if (end != null) {
      path += '&end=${Uri.encodeQueryComponent(end.toUtc().toIso8601String())}';
    }
    return await api.call('GET', path) as Map<String, dynamic>;
  }

  Future<void> acknowledgePlantAlarm(int alarmId) async {
    await api.call('POST', '/api/alarms/$alarmId/ack');
  }

  Future<void> acknowledgeTelemetryAlarm(String deviceId, int alarmId) async {
    await api.call(
        'POST', _orgQuery('/api/platform/my/devices/$deviceId/alarms/$alarmId/acknowledge'));
  }

  Future<void> resolveTelemetryAlarm(String deviceId, int alarmId) async {
    await api.call(
        'POST', _orgQuery('/api/platform/my/devices/$deviceId/alarms/$alarmId/resolve'));
  }

  Future<Map<String, dynamic>> summary() async =>
      await api.call('GET', api.store.get('home') != null
          ? '/api/platform/my/summary?org=${Uri.encodeQueryComponent(api.store.get('home')!)}'
          : '/api/platform/my/summary') as Map<String, dynamic>;
}