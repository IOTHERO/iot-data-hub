import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../ui/kit.dart';
import '../ui/widgets.dart';

class HeroOnboardingScreen extends StatelessWidget {
  const HeroOnboardingScreen({super.key, required this.state, required this.done});

  final AppState state;
  final VoidCallback done;

  @override
  Widget build(BuildContext context) {
    final s = state;
    final tk = Tk.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(s.t('hero.onboarding_title'))),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(s.t('hero.onboarding_lead'),
              style: TextStyle(fontSize: 16, height: 1.5, color: tk.text)),
          const SizedBox(height: 12),
          for (final key in [
            'hero.onboarding_monitor',
            'hero.onboarding_control',
            'hero.onboarding_alarms',
          ])
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Icon(Icons.check_circle_outline, color: tk.accent, size: 20),
                const SizedBox(width: 8),
                Expanded(child: Text(s.t(key))),
              ]),
            ),
          const Spacer(),
          WebButton(s.t('hero.onboarding_continue'), block: true, onTap: () async {
            await s.store.set('hero_onboarding_done', '1');
            done();
          }),
          TextButton(
            onPressed: () async {
              await s.store.set('hero_onboarding_done', '1');
              Navigator.pop(context);
            },
            child: Text(s.t('common.back')),
          ),
        ]),
      ),
    );
  }
}