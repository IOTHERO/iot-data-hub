import 'dart:async';

/// Hero suite invalidation events from SSE (telemetry_alarm, platform_event, …).
class HeroLiveBus {
  HeroLiveBus._();

  static final instance = HeroLiveBus._();

  final _ctrl = StreamController<HeroLiveEvent>.broadcast();

  Stream<HeroLiveEvent> get stream => _ctrl.stream;

  void dispatch(String type, dynamic data) {
    const watch = {
      'telemetry_alarm',
      'plant_alarm',
      'platform_event',
      'command',
      'status',
    };
    if (watch.contains(type)) {
      _ctrl.add(HeroLiveEvent(type, data));
    }
  }
}

class HeroLiveEvent {
  HeroLiveEvent(this.type, this.data);

  final String type;
  final dynamic data;
}