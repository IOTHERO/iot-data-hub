// UI ver2 motion tokens (web: --motion-* in app/css/app.css).

import 'package:flutter/material.dart';

class AppMotion {
  AppMotion._();

  static const fast = Duration(milliseconds: 150);
  static const normal = Duration(milliseconds: 250);
  static const slow = Duration(milliseconds: 400);
  static const curve = Curves.easeOutCubic;

  static bool reduce(BuildContext context) => MediaQuery.disableAnimationsOf(context);

  static Duration dur(BuildContext context, Duration normal) =>
      reduce(context) ? Duration.zero : normal;
}

/// Web --elev-* shadows for cards (dark theme defaults).
class AppElev {
  AppElev._();

  static List<BoxShadow> level1(bool dark) => [
        BoxShadow(
          color: (dark ? Colors.black : const Color(0xFF14161B)).withValues(alpha: dark ? 0.24 : 0.06),
          blurRadius: 10,
          offset: const Offset(0, 2),
        ),
      ];

  static List<BoxShadow> level2(bool dark) => [
        BoxShadow(
          color: (dark ? Colors.black : const Color(0xFF14161B)).withValues(alpha: dark ? 0.35 : 0.08),
          blurRadius: dark ? 30 : 24,
          offset: Offset(0, dark ? 10 : 8),
        ),
      ];
}