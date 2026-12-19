// Firebase Cloud Messaging: token lifecycle + message handling (Hub remains source of truth).

import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';

import 'api.dart';
import 'fcm_message.dart';
import 'notify.dart';
import 'push.dart';
import 'store.dart';

/// Background isolate entry (registered from main).
@pragma('vm:entry-point')
Future<void> fcmBackgroundHandler(RemoteMessage message) =>
    FcmPush.handleBackgroundMessage(message);

class FcmPush {
  static bool _initialized = false;
  static bool get available => _initialized;
  static String? _lastHandledKey;
  static StreamSubscription<String>? _tokenRefresh;
  static StreamSubscription<RemoteMessage>? _onMessage;
  static StreamSubscription<RemoteMessage>? _onOpen;

  static Future<void> handleBackgroundMessage(RemoteMessage message) async {
    WidgetsFlutterBinding.ensureInitialized();
    await _ensureFirebase();
    await _surfaceMessage(message, foreground: false);
  }

  static Future<bool> bootstrap() async {
    if (kIsWeb) return false;
    if (defaultTargetPlatform != TargetPlatform.android &&
        defaultTargetPlatform != TargetPlatform.iOS) {
      return false;
    }
    try {
      await _ensureFirebase();
      _initialized = true;
      FirebaseMessaging.onBackgroundMessage(fcmBackgroundHandler);
      return true;
    } catch (e, st) {
      debugPrint('FCM bootstrap skipped: $e');
      debugPrint('$st');
      _initialized = false;
      return false;
    }
  }

  static Future<void> _ensureFirebase() async {
    if (Firebase.apps.isNotEmpty) return;
    await Firebase.initializeApp();
  }

  static Future<void> wire(Api api, Store store, {required int? userId}) async {
    if (PushRegistration.permissionDenied(store)) return;
    if (!_initialized) {
      await PushRegistration.syncStored(api, store, userId: userId);
      return;
    }
    if (userId == null) return;
    final messaging = FirebaseMessaging.instance;
    if (defaultTargetPlatform == TargetPlatform.iOS) {
      await messaging.requestPermission(alert: true, badge: true, sound: true);
      await messaging.setForegroundNotificationPresentationOptions(
          alert: true, badge: true, sound: true);
    }
  }

  static Future<void> startSession(Api api, Store store, {required int? userId}) async {
    await wire(api, store, userId: userId);
    if (!_initialized || userId == null || PushRegistration.permissionDenied(store)) {
      return;
    }
    await _tokenRefresh?.cancel();
    await _onMessage?.cancel();
    await _onOpen?.cancel();
    final messaging = FirebaseMessaging.instance;
    await _registerCurrentToken(api, store, userId: userId);
    _tokenRefresh = messaging.onTokenRefresh.listen((token) async {
      final uid = _userId ?? userId;
      if (uid == null || PushRegistration.permissionDenied(store)) return;
      await PushRegistration.registerToken(api, store, token, userId: uid);
    });
    _onMessage = FirebaseMessaging.onMessage.listen((m) async {
      await _handleUserMessage(m, foreground: true);
    });
    _onOpen = FirebaseMessaging.onMessageOpenedApp.listen((m) async {
      await _handleOpen(m);
    });
    final initial = await messaging.getInitialMessage();
    if (initial != null) await _handleOpen(initial);
  }

  static Future<void> _registerCurrentToken(Api api, Store store, {required int userId}) async {
    try {
      final token = await FirebaseMessaging.instance.getToken();
      if (token == null || token.trim().length < 32) return;
      await PushRegistration.registerToken(api, store, token, userId: userId);
    } on FirebaseException catch (e) {
      debugPrint('FCM getToken failed: ${e.code}');
    }
  }

  static Future<void> onLogout() async {
    await _tokenRefresh?.cancel();
    await _onMessage?.cancel();
    await _onOpen?.cancel();
    _tokenRefresh = null;
    _onMessage = null;
    _onOpen = null;
    if (!_initialized) return;
    try {
      await FirebaseMessaging.instance.deleteToken();
    } catch (_) {}
    _lastHandledKey = null;
    _userId = null;
    _openRoute = null;
  }

  static Future<void> afterPermission(Api api, Store store,
      {required int? userId, required bool granted}) async {
    if (!granted) {
      await PushRegistration.onPermissionDenied(store);
      await onLogout();
      return;
    }
    await store.set('push_perm_denied', null);
    await startSession(api, store, userId: userId);
  }

  static Future<void> _handleUserMessage(RemoteMessage message, {required bool foreground}) async {
    final data = Map<String, String>.from(message.data);
    final key = fcmDedupeKey(data, messageId: message.messageId);
    if (key != null && key == _lastHandledKey) return;
    _lastHandledKey = key;
    await _surfaceMessage(message, foreground: foreground);
  }

  static Future<void> _handleOpen(RemoteMessage message) async {
    final route = PushRegistration.routeFromPayload(message.data);
    _openRoute?.call(route);
  }

  static int? _userId;
  static void Function(String? route)? _openRoute;

  /// Wire the signed-in user and deep-link handler (cleared on logout).
  static void bindSession({required int? userId, void Function(String? route)? openRoute}) {
    _userId = userId;
    _openRoute = openRoute;
  }

  static Future<void> _surfaceMessage(RemoteMessage message, {required bool foreground}) async {
    final data = Map<String, String>.from(message.data);
    final title = fcmTitle(
        notificationTitle: message.notification?.title, data: data);
    final body = fcmBody(notificationBody: message.notification?.body, data: data);
    if (title.isEmpty && body.isEmpty) return;

    final hasSystem = message.notification != null;
    if (foreground &&
        shouldShowLocalForForeground(hasSystemNotification: hasSystem)) {
      await Notify.hubPush(title, body);
    } else if (!foreground && !hasSystem) {
      await Notify.hubPush(title, body);
    }
  }
}