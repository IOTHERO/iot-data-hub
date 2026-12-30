// Deep links from push notification data payloads.

import 'package:flutter/material.dart';

import 'app_state.dart';
import '../hero/hub_screen.dart';
import '../screens/alerts.dart';
import '../screens/push_settings.dart';

final rootNavKey = GlobalKey<NavigatorState>();

void openPushRoute(AppState state, String? route) {
  if (route == null || !route.startsWith('/')) return;
  final nav = rootNavKey.currentState;
  if (nav == null) return;
  if (route.startsWith('/hero')) {
    nav.push(MaterialPageRoute(builder: (_) => HeroHubScreen(state: state)));
    return;
  }
  if (route.contains('push') || route == '/push-settings') {
    nav.push(MaterialPageRoute(builder: (_) => PushSettingsScreen(state: state)));
    return;
  }
  if (route.contains('alarm') || route.contains('alert')) {
    nav.push(MaterialPageRoute(builder: (_) => AlertsScreen(state: state)));
  }
}