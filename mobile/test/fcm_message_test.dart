import 'package:flutter_test/flutter_test.dart';
import 'package:titiswitch/core/fcm_message.dart';

void main() {
  test('fcmDedupeKey prefers data fields then messageId', () {
    expect(fcmDedupeKey({'dedupe_key': 'a'}, messageId: 'm'), 'a');
    expect(fcmDedupeKey({'message_id': 'b'}), 'b');
    expect(fcmDedupeKey({}, messageId: 'm1'), 'm1');
    expect(fcmDedupeKey({}), isNull);
  });

  test('fcmTitle and fcmBody prefer data over notification', () {
    expect(fcmTitle(notificationTitle: 'N', data: {'title': 'D'}), 'D');
    expect(fcmTitle(notificationTitle: 'N', data: {}), 'N');
    expect(fcmBody(notificationBody: 'NB', data: {'body': 'DB'}), 'DB');
  });

  test('foreground local display only when no system notification payload', () {
    expect(shouldShowLocalForForeground(hasSystemNotification: true), isFalse);
    expect(shouldShowLocalForForeground(hasSystemNotification: false), isTrue);
  });
}