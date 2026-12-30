import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:titiswitch/core/api.dart';
import 'package:titiswitch/core/push.dart';
import 'package:titiswitch/core/store.dart';

final _token = 'f' * 64;

const _auth = '{"access_token":"access","refresh_token":"r","expires_in":900}';

Future<(Store, Api)> _openApi() async {
  SharedPreferences.setMockInitialValues({'server': 'http://hub.test'});
  final store = await Store.open();
  await store.setSecret('refresh', 'refresh-token-long-enough');
  return (store, Api(store));
}

MockClient _hubClient(void Function(http.Request r)? onReq) {
  return MockClient((r) async {
    onReq?.call(r);
    final key = '${r.method} ${r.url.path}';
    switch (key) {
      case 'POST /api/auth/refresh':
        return http.Response(_auth, 200, headers: {'content-type': 'application/json'});
      case 'PUT /api/platform/my/push-tokens':
        return http.Response(
            '{"token_id":3,"platform":"android","last_seen_at":"2026-01-01T00:00:00Z"}', 200,
            headers: {'content-type': 'application/json'});
      default:
        return http.Response('{}', 200, headers: {'content-type': 'application/json'});
    }
  });
}

void main() {
  test('routeFromPayload accepts hero deep links only', () {
    expect(PushRegistration.routeFromPayload({'route': '/hero/alarms'}), '/hero/alarms');
    expect(PushRegistration.routeFromPayload({'route': 'http://evil'}), isNull);
    expect(PushRegistration.routeFromPayload({'route': '//evil.example'}), isNull);
    expect(PushRegistration.routeFromPayload({'route': '/unknown-page'}), isNull);
    expect(PushRegistration.routeFromPayload({'route': '/'}), isNull);
    expect(PushRegistration.routeFromPayload(null), isNull);
  });

  test('migrateLegacyToken moves plaintext pref to secure storage', () async {
    SharedPreferences.setMockInitialValues({'push_token': _token});
    FlutterSecureStorage.setMockInitialValues({});
    final store = await Store.open();
    await PushRegistration.migrateLegacyToken(store);
    expect(store.get('push_token'), isNull);
    expect(await store.secret('push.fcm_token'), _token);
  });

  test('clearLocal removes secure and legacy values', () async {
    SharedPreferences.setMockInitialValues({'push_token': 'legacy'});
    FlutterSecureStorage.setMockInitialValues({
      'push.fcm_token': _token,
      'push.owner_user_id': '7',
    });
    final store = await Store.open();
    await PushRegistration.clearLocal(store);
    expect(store.get('push_token'), isNull);
    expect(await store.secret('push.fcm_token'), isNull);
    expect(await store.secret('push.owner_user_id'), isNull);
  });

  test('syncStored skips when owner user id differs (account switch)', () async {
    final client = MockClient((r) async {
      fail('no HTTP when owner mismatch');
    });
    SharedPreferences.setMockInitialValues({'server': 'http://hub.test'});
    FlutterSecureStorage.setMockInitialValues({
      'push.fcm_token': _token,
      'push.owner_user_id': '1',
    });
    final store = await Store.open();
    await http.runWithClient(() async {
      final api = Api(store);
      await PushRegistration.syncStored(api, store, userId: 2);
    }, () => client);
    expect(await store.secret('push.fcm_token'), isNull);
  });

  test('registerToken is idempotent and binds owner', () async {
    var puts = 0;
    final client = _hubClient((r) {
      if (r.method == 'PUT' && r.url.path == '/api/platform/my/push-tokens') puts++;
    });
    await http.runWithClient(() async {
      final (store, api) = await _openApi();
      await PushRegistration.registerToken(api, store, _token, userId: 9);
      await PushRegistration.registerToken(api, store, _token, userId: 9);
      expect(puts, 2);
      expect(await store.secret('push.owner_user_id'), '9');
      expect(store.get('push_token'), isNull);
    }, () => client);
  });

  test('registerToken ignores push_not_configured without throwing', () async {
    final client = MockClient((r) async {
      if (r.url.path == '/api/auth/refresh') {
        return http.Response(_auth, 200, headers: {'content-type': 'application/json'});
      }
      return http.Response(
          '{"error":"push_not_configured","message":"missing data key"}', 422,
          headers: {'content-type': 'application/json'});
    });
    await http.runWithClient(() async {
      final (store, api) = await _openApi();
      await PushRegistration.registerToken(api, store, _token, userId: 1);
      expect(await store.secret('push.fcm_token'), _token);
    }, () => client);
  });

  test('onPermissionDenied sets flag', () async {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    final store = await Store.open();
    await PushRegistration.onPermissionDenied(store);
    expect(PushRegistration.permissionDenied(store), isTrue);
  });
}