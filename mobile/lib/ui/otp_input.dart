// Segmented OTP (login MFA / SMS). Matches app/js/otp.js.

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'kit.dart';
import 'motion.dart';

class LoginStepDots extends StatelessWidget {
  const LoginStepDots({super.key, required this.step});

  /// 0 = credentials, 1 = verification code.
  final int step;

  @override
  Widget build(BuildContext context) {
    final tk = Tk.of(context);
    Widget dot(int i) {
      Color bg = tk.line2;
      double scale = 1;
      if (i < step) {
        bg = tk.ok;
      } else if (i == step) {
        bg = tk.accent;
        scale = 1.15;
      }
      return AnimatedScale(
        scale: scale,
        duration: AppMotion.dur(context, AppMotion.fast),
        child: Container(
          width: 8,
          height: 8,
          decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(4)),
        ),
      );
    }

    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        dot(0),
        const SizedBox(width: 10),
        dot(1),
      ],
    );
  }
}

class OtpInput extends StatefulWidget {
  const OtpInput({
    super.key,
    required this.label,
    this.length = 6,
    this.onChanged,
    this.autofocus = false,
  });

  final String label;
  final int length;
  final ValueChanged<String>? onChanged;
  final bool autofocus;

  @override
  State<OtpInput> createState() => OtpInputState();
}

class OtpInputState extends State<OtpInput> {
  late final List<TextEditingController> _cells;
  late final List<FocusNode> _nodes;

  String get value => _cells.map((c) => c.text).join();

  @override
  void initState() {
    super.initState();
    _cells = List.generate(widget.length, (_) => TextEditingController());
    _nodes = List.generate(widget.length, (_) => FocusNode());
    for (final c in _cells) {
      c.addListener(_notify);
    }
    if (widget.autofocus) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _nodes.first.requestFocus());
    }
  }

  void _notify() => widget.onChanged?.call(value);

  void focusFirstEmpty() {
    final i = _cells.indexWhere((c) => c.text.isEmpty);
    (_nodes[i == -1 ? widget.length - 1 : i]).requestFocus();
  }

  void _applyDigits(String raw) {
    final digits = raw.replaceAll(RegExp(r'\D'), '').split('');
    for (var i = 0; i < widget.length; i++) {
      _cells[i].text = i < digits.length ? digits[i] : '';
    }
    focusFirstEmpty();
  }

  @override
  void dispose() {
    for (final c in _cells) {
      c.dispose();
    }
    for (final n in _nodes) {
      n.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final tk = Tk.of(context);
    final cellBorder = OutlineInputBorder(
      borderRadius: BorderRadius.circular(16),
      borderSide: BorderSide(color: tk.line2),
    );
    return WebField(
      label: widget.label,
      child: Directionality(
        textDirection: TextDirection.ltr,
        child: Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            for (var i = 0; i < widget.length; i++) ...[
              if (i > 0) const SizedBox(width: 8),
              SizedBox(
                width: 44,
                height: 50,
                child: TextField(
                  controller: _cells[i],
                  focusNode: _nodes[i],
                  keyboardType: TextInputType.number,
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w600),
                  autofillHints: i == 0 ? const [AutofillHints.oneTimeCode] : null,
                  inputFormatters: [
                    FilteringTextInputFormatter.digitsOnly,
                    LengthLimitingTextInputFormatter(1),
                  ],
                  decoration: InputDecoration(
                    contentPadding: EdgeInsets.zero,
                    filled: true,
                    fillColor: tk.surface,
                    border: cellBorder,
                    enabledBorder: cellBorder,
                    focusedBorder: cellBorder.copyWith(
                      borderSide: BorderSide(color: tk.accent, width: 1.4),
                    ),
                  ),
                  onChanged: (v) {
                    if (v.length > 1) {
                      _applyDigits(v);
                      return;
                    }
                    if (v.isNotEmpty && i < widget.length - 1) {
                      _nodes[i + 1].requestFocus();
                    }
                  },
                  onSubmitted: (_) {
                    if (i < widget.length - 1) _nodes[i + 1].requestFocus();
                  },
                  onTap: () => _cells[i].selection = TextSelection(baseOffset: 0, extentOffset: _cells[i].text.length),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}