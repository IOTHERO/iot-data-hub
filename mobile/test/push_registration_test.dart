import 'package:flutter_test/flutter_test.dart';
import 'package:titiswitch/core/push.dart';

void main() {
  test('routeFromPayload accepts hero deep links only', () {
    expect(PushRegistration.routeFromPayload({'route': '/hero/alarms'}), '/hero/alarms');
    expect(PushRegistration.routeFromPayload({'route': 'http://evil'}), isNull);
    expect(PushRegistration.routeFromPayload(null), isNull);
  });
}