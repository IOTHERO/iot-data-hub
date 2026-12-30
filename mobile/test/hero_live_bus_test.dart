import 'package:flutter_test/flutter_test.dart';
import 'package:titiswitch/hero/live_bus.dart';

void main() {
  test('HeroLiveBus dispatches watched SSE types', () async {
    final events = <String>[];
    final sub = HeroLiveBus.instance.stream.listen((e) => events.add(e.type));
    HeroLiveBus.instance.dispatch('telemetry_alarm', {'device_id': 'd1'});
    HeroLiveBus.instance.dispatch('samples', []);
    await Future<void>.delayed(Duration.zero);
    expect(events, ['telemetry_alarm']);
    await sub.cancel();
  });
}