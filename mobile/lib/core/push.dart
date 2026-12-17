// Remote push: register the device token with hub-api (FCM/APNs credentials stay on the server).
// When firebase_messaging is configured, call [registerToken] with the FCM token after sign-in.

import 'package:flutter/foundation.dart';

import 'api.dart';
import 'store.dart';
class PushRegistration {
  static String? _platformName() {
    if (kIsWeb) return 'web';
    switch (defaultTargetPlatform) {
      case TargetPlatform.android:
        return 'android';
      case TargetPlatform.iOS:
        return 'ios';
      default:
        return null;
    }
  }

  /// Persist and upload a provider token (idempotent refresh).
  static Future<void> registerToken(Api api, Store store, String token,
      {String? deviceLabel}) async {
    final platform = _platformName();
    if (platform == null || token.trim().length < 32) return;
    await store.set('push_token', token.trim());
    await api.call('PUT', '/api/platform/my/push-tokens', {
      'platform': platform,
      'token': token.trim(),
      if (deviceLabel != null && deviceLabel.isNotEmpty) 'device_label': deviceLabel,
    });
  }

  /// Re-upload the last token after login (silent refresh).
  static Future<void> syncStored(Api api, Store store) async {
    final token = store.get('push_token');
    if (token != null && token.length >= 32) {
      await registerToken(api, store, token);
    }
  }

  static Future<void> revokeStored(Api api, Store store, int tokenId) async {
    await api.call('DELETE', '/api/platform/my/push-tokens/$tokenId');
    await store.set('push_token', null);
  }

  /// Deep-link hint from a notification data payload (no secrets).
  static String? routeFromPayload(Map<String, dynamic>? data) {
    final route = data?['route'];
    return route is String && route.startsWith('/') ? route : null;
  }
}