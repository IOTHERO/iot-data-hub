import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../ui/kit.dart';
import 'dashboard_screen.dart';
import 'onboarding_screen.dart';

/// Entry to the IOT HERO industrial suite from Me.
class HeroHubScreen extends StatelessWidget {
  const HeroHubScreen({super.key, required this.state});

  final AppState state;

  @override
  Widget build(BuildContext context) {
    final done = state.store.get('hero_onboarding_done') == '1';
    if (!done) {
      return HeroOnboardingScreen(
        state: state,
        done: () => Navigator.pushReplacement(
            context, MaterialPageRoute(builder: (_) => HeroDashboardScreen(state: state))),
      );
    }
    return HeroDashboardScreen(state: state);
  }
}