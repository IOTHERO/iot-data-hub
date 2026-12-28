// Sign-in with the same accounts as the web app, including the two-step code; links to make an
// account, to a forgotten password and to the links the hub e-mails (account.dart).

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../core/api.dart';
import '../core/app_state.dart';
import '../ui/kit.dart';
import '../ui/logo.dart';
import '../ui/motion.dart';
import '../ui/otp_input.dart';
import 'account.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.state, required this.done, required this.changeServer});

  final AppState state;
  final VoidCallback done;
  final VoidCallback changeServer;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _user = TextEditingController();
  final _password = TextEditingController();
  String _mfaCode = '';
  String? _mfaToken;                 // set: the second step is asked
  bool _busy = false;
  bool _hide = true;                 // the password is shown as dots until the eye is touched
  String? _error;
  late bool _remember = widget.state.store.get('remember_off') == null;

  @override
  void initState() {
    super.initState();
    final kept = widget.state.rememberedUser;      // remember me: the e-mail, never the password
    if (kept != null) _user.text = kept;
  }

  Future<void> _submit() async {
    final s = widget.state;
    setState(() { _busy = true; _error = null; });
    try {
      if (_mfaToken != null) {
        await s.api.verifyMfa(_mfaToken!, _mfaCode.trim());
      } else {
        _mfaToken = await s.api.login(_user.text.trim(), _password.text);
        if (_mfaToken != null) {
          HapticFeedback.lightImpact();
          if (mounted) setState(() => _busy = false);
          return;                                       // the code field appears
        }
      }
      if (s.api.mustChangePassword) {                   // the first administrator: a password of its own
        final fresh = await _newPassword(_password.text);
        if (fresh == null) {
          if (mounted) setState(() => _busy = false);
          return;
        }
        await s.api.login(_user.text.trim(), fresh);
      }
      if (await s.load()) {
        await s.remember(_remember ? _user.text.trim() : null);
        await s.store.set('remember_off', _remember ? null : '1');
        HapticFeedback.mediumImpact();
        widget.done();
        return;
      }
    } on ApiError catch (e) {
      HapticFeedback.heavyImpact();
      _error = s.i18n.has('errors.${e.code}') ? s.t('errors.${e.code}') : e.message;
    }
    if (mounted) setState(() => _busy = false);
  }

  /// A new password is required: ask for it twice, send it, and give it back for the next sign-in.
  Future<String?> _newPassword(String current) async {
    final s = widget.state;
    final next = TextEditingController();
    final again = TextEditingController();
    String? error;
    return showDialog<String>(
      context: context,
      barrierDismissible: false,
      builder: (c) => StatefulBuilder(builder: (c, set) => AlertDialog(
        title: Text(s.t('auth.change_title')),
        content: SingleChildScrollView(child: Column(mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(s.t('auth.change_lead'), style: const TextStyle(fontSize: 13, height: 1.7)),
          const SizedBox(height: 12),
          WebField(label: s.t('auth.password_new'), child: TextField(controller: next, obscureText: true)),
          const SizedBox(height: 10),
          WebField(label: s.t('auth.repeat_password'), child: TextField(controller: again, obscureText: true)),
          const SizedBox(height: 6),
          Text(s.t('auth.password_rule'), style: const TextStyle(fontSize: 11)),
          if (error != null)
            Padding(padding: const EdgeInsets.only(top: 8), child: Text(error!, style: TextStyle(color: Tk.of(c).warn))),
        ])),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c), child: Text(s.t('common.cancel'))),
          FilledButton(
            onPressed: () async {
              if (next.text != again.text) {
                set(() => error = s.t('auth.passwords_differ'));
                return;
              }
              try {
                await s.api.call('POST', '/api/auth/change-password',
                    {'current_password': current, 'new_password': next.text});   // ends every session
                if (c.mounted) Navigator.pop(c, next.text);
              } on ApiError catch (e) {
                set(() => error = s.i18n.has('errors.${e.code}') ? s.t('errors.${e.code}') : e.message);
              }
            },
            child: Text(s.t('auth.change_submit')),
          ),
        ],
      )),
    );
  }

  void _open(Widget page) => Navigator.push(context, MaterialPageRoute(builder: (_) => page));

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    final tk = Tk.of(context);
    final loginStep = _mfaToken == null ? 0 : 1;
    final stepLabel = s.t(loginStep == 0 ? 'auth.login_step_password' : 'auth.login_step_code');
    return Scaffold(
      body: GlowPage(child: SafeArea(
        child: ListView(padding: const EdgeInsets.fromLTRB(24, 48, 24, 24), children: [
          const Align(alignment: AlignmentDirectional.centerStart, child: LogoMark(size: 120)),
          if (s.brand != null) ...[                   // a maker's link (?brand=): its name and logo
            const SizedBox(height: 14),
            Row(children: [
              if (s.brandLogo != null)
                ClipRRect(borderRadius: BorderRadius.circular(12),
                    child: Image.memory(s.brandLogo!, width: 44, height: 44, fit: BoxFit.contain,
                        errorBuilder: (_, __, ___) => const SizedBox.shrink())),
              if (s.brandLogo != null) const SizedBox(width: 12),
              Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('${s.brand!['display_name']}', style: TextStyle(fontWeight: FontWeight.w800, color: tk.text)),
                if (s.brand!['support_phone'] != null)
                  Text('${s.brand!['support_phone']}', textDirection: TextDirection.ltr,
                      style: TextStyle(fontSize: 12, color: tk.muted)),
              ])),
            ]),
          ],
          const SizedBox(height: 18),
          Text(s.t('auth.welcome'), style: TextStyle(fontSize: 26, fontWeight: FontWeight.w800, color: tk.text)),
          const SizedBox(height: 8),
          Text(s.t('auth.lead'), style: TextStyle(color: tk.muted)),
          const SizedBox(height: 28),
          DecoratedBox(
            decoration: BoxDecoration(
              color: tk.surface,
              borderRadius: BorderRadius.circular(24),
              border: Border.all(color: tk.line2),
              boxShadow: AppElev.level2(tk.dark),
            ),
            child: Padding(
              padding: const EdgeInsets.fromLTRB(18, 18, 18, 20),
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                LoginStepDots(step: loginStep),
                const SizedBox(height: 8),
                Text(stepLabel, textAlign: TextAlign.center, style: TextStyle(fontSize: 12, color: tk.muted)),
                const SizedBox(height: 16),
                AnimatedSwitcher(
                  duration: AppMotion.dur(context, AppMotion.normal),
                  switchInCurve: AppMotion.curve,
                  switchOutCurve: Curves.easeInCubic,
                  transitionBuilder: (child, animation) => FadeTransition(
                    opacity: animation,
                    child: SlideTransition(
                      position: Tween<Offset>(begin: const Offset(0, 0.04), end: Offset.zero).animate(animation),
                      child: child,
                    ),
                  ),
                  child: loginStep == 0
                      ? Column(
                          key: const ValueKey('login-cred'),
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            WebField(label: s.t('auth.email'), child: TextField(controller: _user, keyboardType: TextInputType.emailAddress, textDirection: TextDirection.ltr, autocorrect: false,
                                textCapitalization: TextCapitalization.none,
                                autofillHints: const [AutofillHints.username],
                                )),
                            const SizedBox(height: 14),
                            WebField(label: s.t('auth.password'), child: TextField(controller: _password, obscureText: _hide, autofocus: s.rememberedUser != null, autofillHints: const [AutofillHints.password],
                                onSubmitted: (_) => _submit(),
                                decoration: InputDecoration(
                                  suffixIcon: IconButton(
                                    tooltip: s.t(_hide ? 'auth.show_password' : 'auth.hide_password'),
                                    icon: Icon(_hide ? Icons.visibility_outlined : Icons.visibility_off_outlined),
                                    onPressed: () => setState(() => _hide = !_hide),
                                  ),
                                ))),
                          ],
                        )
                      : OtpInput(
                          key: const ValueKey('login-mfa'),
                          label: s.t('auth.mfa_code'),
                          autofocus: true,
                          onChanged: (v) {
                            _mfaCode = v;
                            if (v.length == 6) HapticFeedback.selectionClick();
                          },
                        ),
                ),
                CheckboxListTile(
                  value: _remember,
                  onChanged: _mfaToken == null ? (v) => setState(() => _remember = v ?? true) : null,
                  title: Text(s.t('auth.remember')),
                  controlAffinity: ListTileControlAffinity.leading,
                  contentPadding: EdgeInsets.zero,
                  dense: true,
                ),
                if (_error != null)
                  Padding(padding: const EdgeInsets.only(top: 12), child: Text(_error!, style: TextStyle(color: tk.warn))),
                const SizedBox(height: 12),
                FilledButton(onPressed: _busy ? null : _submit,
                    child: _busy ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2.4))
                        : Text(s.t('auth.sign_in'))),
              ]),
            ),
          ),
          const SizedBox(height: 12),
          Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
            Flexible(child: TextButton(onPressed: () => _open(SignupScreen(state: s)),
                child: Text(s.t('auth.create'), overflow: TextOverflow.ellipsis))),
            Flexible(child: TextButton(onPressed: () => _open(ForgotScreen(state: s)),
                child: Text(s.t('auth.forgot'), overflow: TextOverflow.ellipsis))),
          ]),
          OutlinedButton.icon(
            onPressed: () => _open(PhoneLoginScreen(state: s, done: widget.done)),
            icon: const Icon(Icons.sms_outlined),
            label: Text(s.t('auth.phone_login')),
          ),
          TextButton(onPressed: () => _open(EmailLinkScreen(state: s, signedIn: false)),
              child: Text(s.t('mobile.email_link'))),
          TextButton(onPressed: widget.changeServer, child: Text(s.t('mobile.change_server'))),
        ]),
      )),
    );
  }
}


/// Sign in or sign up with a mobile number: a one-time code arrives by SMS (the hub needs an SMS panel).
class PhoneLoginScreen extends StatefulWidget {
  const PhoneLoginScreen({super.key, required this.state, required this.done});

  final AppState state;
  final VoidCallback done;

  @override
  State<PhoneLoginScreen> createState() => _PhoneLoginScreenState();
}

class _PhoneLoginScreenState extends State<PhoneLoginScreen> {
  final _phone = TextEditingController();
  String _smsCode = '';
  bool _sent = false;
  bool _busy = false;
  String? _error;

  Future<void> _go() async {
    final s = widget.state;
    setState(() { _busy = true; _error = null; });
    try {
      if (!_sent) {
        await s.api.public('POST', '/api/account/phone/code', {'phone': _phone.text.trim()});
        _sent = true;
        HapticFeedback.lightImpact();
      } else {
        await s.api.verifyPhone(_phone.text.trim(), _smsCode.trim());
        if (await s.load()) {
          HapticFeedback.mediumImpact();
          if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
          widget.done();
          return;
        }
      }
    } on ApiError catch (e) {
      HapticFeedback.heavyImpact();
      _error = s.i18n.has('errors.${e.code}') ? s.t('errors.${e.code}') : e.message;
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.state;
    final tk = Tk.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(s.t('auth.phone_login'))),
      body: GlowPage(child: SafeArea(
        child: ListView(padding: const EdgeInsets.all(24), children: [
          Text(s.t('auth.phone_lead'), style: TextStyle(color: tk.muted, height: 1.7)),
          const SizedBox(height: 20),
          DecoratedBox(
            decoration: BoxDecoration(
              color: tk.surface,
              borderRadius: BorderRadius.circular(24),
              border: Border.all(color: tk.line2),
              boxShadow: AppElev.level2(tk.dark),
            ),
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: AnimatedSwitcher(
                duration: AppMotion.dur(context, AppMotion.normal),
                switchInCurve: AppMotion.curve,
                transitionBuilder: (child, animation) => FadeTransition(
                  opacity: animation,
                  child: SlideTransition(
                    position: Tween<Offset>(begin: const Offset(0, 0.04), end: Offset.zero).animate(animation),
                    child: child,
                  ),
                ),
                child: !_sent
                    ? WebField(
                        key: const ValueKey('phone-login'),
                        label: s.t('auth.phone'),
                        child: TextField(
                          controller: _phone,
                          keyboardType: TextInputType.phone,
                          textDirection: TextDirection.ltr,
                          autofillHints: const [AutofillHints.telephoneNumber],
                        ),
                      )
                    : OtpInput(
                        key: const ValueKey('phone-otp'),
                        label: s.t('auth.phone_code'),
                        autofocus: true,
                        onChanged: (v) {
                          _smsCode = v;
                          if (v.length == 6) HapticFeedback.selectionClick();
                        },
                      ),
              ),
            ),
          ),
          const SizedBox(height: 16),
          if (_error != null)
            Padding(padding: const EdgeInsets.only(top: 12), child: Text(_error!, style: TextStyle(color: tk.warn))),
          const SizedBox(height: 20),
          FilledButton(onPressed: _busy ? null : _go,
              child: _busy ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2.4))
                  : Text(s.t(_sent ? 'auth.sign_in' : 'auth.phone_send'))),
        ]),
      )),
    );
  }
}
