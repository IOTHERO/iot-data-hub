// Typed views of hub JSON for IOT HERO screens.

class UnifiedAlarm {
  UnifiedAlarm(this.raw);

  final Map<String, dynamic> raw;

  String get source => '${raw['source']}';
  int get sourceAlarmId => (raw['source_alarm_id'] as num).toInt();
  String get compositeId => '${raw['composite_id']}';
  String? get deviceId => raw['device_id'] as String?;
  String get severity => '${raw['severity']}';
  String get state => '${raw['state']}';
  String get message => '${raw['message'] ?? ''}';
  String? get parameterKey => raw['parameter_key'] as String?;
  DateTime? get raisedAt =>
      raw['raised_at'] != null ? DateTime.tryParse('${raw['raised_at']}')?.toLocal() : null;

  bool get isCritical =>
      severity.toLowerCase() == 'critical' || severity.toLowerCase() == 'major';
}

class HeroDashboardStats {
  HeroDashboardStats({required this.devices, required this.online, required this.alarmsActive});

  final int devices;
  final int online;
  final int alarmsActive;
}

HeroDashboardStats dashboardFromSummary(Map<String, dynamic>? summary, int alarmsActive) {
  final d = summary ?? const {};
  return HeroDashboardStats(
    devices: (d['devices'] as num?)?.toInt() ?? 0,
    online: (d['online'] as num?)?.toInt() ?? 0,
    alarmsActive: alarmsActive,
  );
}