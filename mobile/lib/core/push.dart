// Remote push: register the device token with hub-api (FCM/APNs credentials stay on the server).
// [FcmPush] obtains FCM tokens when Firebase is configured; this class seals and uploads them.

import 'package:flutter/foundation.dart';

import 'api.dart';
import 'store.dart';

/// Plaintext [push_token] in SharedPreferences (pre–9.9); migrated then removed.
const _legacyPrefToken = 'push_token';
const _secureTokenKey = 'push.fcm_token';
const _secureOwnerKey = 'push.owner_user_id';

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

  /// Move a legacy SharedPreferences token into secure storage and drop the plaintext copy.
  static Future<void> migrateLegacyToken(Store store) async {
    final legacy = store.get(_legacyPrefToken);
    if (legacy == null || legacy.trim().length < 32) {
      if (legacy != null) await store.set(_legacyPrefToken, null);
      return;
    }
    final existing = await store.secret(_secureTokenKey);
    if (existing == null || existing.isEmpty) {
      await store.setSecret(_secureTokenKey, legacy.trim());
    }
    await store.set(_legacyPrefToken, null);
  }

  static Future<String?> _readStoredToken(Store store) async {
    await migrateLegacyToken(store);
    return store.secret(_secureTokenKey);
  }

  /// Drop all local push credentials (logout, account switch). Does not call the hub.
  static Future<void> clearLocal(Store store) async {
    await store.setSecret(_secureTokenKey, null);
    await store.setSecret(_secureOwnerKey, null);
    await store.set(_legacyPrefToken, null);
  }

  static Future<bool> _ownerMatches(Store store, int userId) async {
    final owner = await store.secret(_secureOwnerKey);
    if (owner == null || owner.isEmpty) return true;
    return owner == '$userId';
  }

  /// Persist in secure storage and upload a provider token (idempotent refresh).
  static Future<void> registerToken(Api api, Store store, String token,
      {required int userId, String? deviceLabel}) async {
    final platform = _platformName();
    final trimmed = token.trim();
    if (platform == null || trimmed.length < 32) return;
    await migrateLegacyToken(store);
    if (!await _ownerMatches(store, userId)) {
      await clearLocal(store);
    }
    await store.setSecret(_secureTokenKey, trimmed);
    try {
      await api.call('PUT', '/api/platform/my/push-tokens', {
        'platform': platform,
        'token': trimmed,
        if (deviceLabel != null && deviceLabel.isNotEmpty) 'device_label': deviceLabel,
      });
      await store.setSecret(_secureOwnerKey, '$userId');
    } on ApiError catch (e) {
      if (e.code == 'push_not_configured') return;
      rethrow;
    }
  }

  /// Re-upload the last token after login when it belongs to the signed-in user.
  static Future<void> syncStored(Api api, Store store, {required int? userId}) async {
    if (userId == null) return;
    await migrateLegacyToken(store);
    if (!await _ownerMatches(store, userId)) {
      await clearLocal(store);
      return;
    }
    final token = await _readStoredToken(store);
    if (token == null || token.length < 32) return;
    try {
      await registerToken(api, store, token, userId: userId);
    } on ApiError catch (e) {
      if (e.code == 'push_not_configured') return;
      rethrow;
    }
  }

  /// Called when notification permission is denied — keeps local state without registering.
  static Future<void> onPermissionDenied(Store store) async {
    await store.set('push_perm_denied', '1');
  }

  static bool permissionDenied(Store store) => store.get('push_perm_denied') == '1';

  static Future<void> revokeStored(Api api, Store store, int tokenId) async {
    await api.call('DELETE', '/api/platform/my/push-tokens/$tokenId');
    await clearLocal(store);
  }

  /// Deep-link hint from a notification data payload (no secrets).
  /// Only in-app routes the navigator understands; rejects protocol-relative URLs.
  static String? routeFromPayload(Map<String, dynamic>? data) {
    final route = data?['route'];
    if (route is! String || route.isEmpty || !route.startsWith('/') || route.startsWith('//')) {
      return null;
    }
    if (route.startsWith('/hero') ||
        route == '/push-settings' ||
        route.contains('alarm') ||
        route.contains('alert')) {
      return route;
    }
    return null;
  }
}