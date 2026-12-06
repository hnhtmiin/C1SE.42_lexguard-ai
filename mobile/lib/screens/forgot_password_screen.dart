import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../services/api_client.dart';
import '../services/auth_service.dart';
import '../widgets/center_toast.dart';
import 'change_password_screen.dart';

enum ForgotPasswordStep { email, otp }

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key, this.authService});

  final AuthService? authService;

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  static const _primary = Color(0xFF1B2D4E);

  final _emailController = TextEditingController();

  final List<TextEditingController> _otpControllers =
      List.generate(6, (_) => TextEditingController());

  final List<FocusNode> _otpFocusNodes = List.generate(6, (_) => FocusNode());

  late final _service = widget.authService ?? AuthService();

  ForgotPasswordStep _step = ForgotPasswordStep.email;

  bool _isSendingOtp = false;
  bool _isVerifyingOtp = false;
  Timer? _resendTimer;
  int _countdownSeconds = 0;

  bool get _canResend => _countdownSeconds <= 0 && !_isSendingOtp;
  String get _otpValue => _otpControllers.map((c) => c.text).join();

  @override
  void dispose() {
    _resendTimer?.cancel();
    _emailController.dispose();

    for (final controller in _otpControllers) {
      controller.dispose();
    }

    for (final focusNode in _otpFocusNodes) {
      focusNode.dispose();
    }

    super.dispose();
  }

  void _startResendTimer() {
    _resendTimer?.cancel();
    setState(() => _countdownSeconds = 60);
    _resendTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (!mounted) {
        timer.cancel();
        return;
      }
      if (_countdownSeconds <= 1) {
        timer.cancel();
        setState(() => _countdownSeconds = 0);
      } else {
        setState(() => _countdownSeconds--);
      }
    });
  }

  Future<void> _requestOtp() async {
    final email = _emailController.text.trim();

    if (email.isEmpty || !email.contains('@')) {
      _showMessage('Vui lòng nhập email hợp lệ');
      return;
    }

    FocusScope.of(context).unfocus();

    setState(() {
      _isSendingOtp = true;
    });

    try {
      await _service.requestPasswordResetOtp(email);

      if (!mounted) return;
      _startResendTimer();
      // Hiện thông báo nổi vài giây, đồng thời chuyển sang màn nhập OTP.
      await showCenterToast(
        context,
        title: 'Đã gửi mã OTP',
        subtitle:
            'Hãy kiểm tra hộp thư và nhập mã. Liên kết hết hạn sau 30 phút.',
        showCheckIcon: true,
      );

      if (!mounted) return;

      setState(() {
        _step = ForgotPasswordStep.otp;
      });
    } on ApiException catch (e) {
      _showMessage(e.message);
    } catch (e) {
      _showMessage(
        e.toString().replaceFirst('Exception: ', ''),
      );
    } finally {
      if (mounted) {
        setState(() {
          _isSendingOtp = false;
        });
      }
    }
  }

  Future<void> _verifyOtp() async {
    final otp = _otpValue;

    if (otp.length != 6) {
      _showMessage('Vui lòng nhập đủ 6 số của mã OTP');
      return;
    }

    setState(() {
      _isVerifyingOtp = true;
    });

    try {
      await _service.verifyPasswordResetOtp(
        email: _emailController.text.trim(),
        otp: otp,
      );

      if (!mounted) return;

      Navigator.of(context).push(
        MaterialPageRoute(
          builder: (_) => ChangePasswordScreen(
            email: _emailController.text.trim(),
            otp: otp,
          ),
        ),
      );
    } on ApiException catch (e) {
      if (!mounted) return;

      await showCenterToast(
        context,
        title: e.message,
      );
    } catch (_) {
      if (!mounted) return;

      await showCenterToast(
        context,
        title: 'Không thể kết nối máy chủ. Vui lòng thử lại.',
      );
    } finally {
      if (mounted) {
        setState(() {
          _isVerifyingOtp = false;
        });
      }
    }
  }

  void _showMessage(String message) {
    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF4F2EE),
      body: SafeArea(
        child: Align(
          alignment: Alignment.topCenter,
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 430),
            child: SingleChildScrollView(
              keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
              child: _step == ForgotPasswordStep.email
                  ? _buildEmailStep()
                  : _buildOtpStep(),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildEmailStep() {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const SizedBox(height: 34),
          Row(
            children: [
              IconButton(
                onPressed: () => Navigator.of(context).pop(),
                icon: const Icon(
                  Icons.arrow_back_ios_new_rounded,
                  color: _primary,
                ),
              ),
              const Spacer(),
              const SizedBox(width: 48),
            ],
          ),
          const SizedBox(height: 16),
          Center(
            child: Container(
              width: 54,
              height: 54,
              decoration: BoxDecoration(
                color: const Color(0xFFE6D4A6),
                borderRadius: BorderRadius.circular(30),
              ),
              child: const Icon(
                Icons.lock_outline_rounded,
                color: _primary,
                size: 28,
              ),
            ),
          ),
          const SizedBox(height: 18),
          const Center(
            child: Text(
              'Quên mật khẩu?',
              style: TextStyle(
                fontSize: 26,
                fontWeight: FontWeight.w700,
                color: _primary,
              ),
            ),
          ),
          const SizedBox(height: 10),
          const Center(
            child: Text(
              'Nhập email đã đăng ký, chúng tôi sẽ gửi\n'
              'mã OTP để đặt lại mật khẩu.',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 15,
                color: _primary,
              ),
            ),
          ),
          const SizedBox(height: 28),
          const Text(
            'EMAIL *',
            style: TextStyle(
              fontWeight: FontWeight.w700,
              color: _primary,
              fontSize: 12,
            ),
          ),
          const SizedBox(height: 8),
          TextFormField(
            controller: _emailController,
            keyboardType: TextInputType.emailAddress,
            decoration: InputDecoration(
              hintText: 'minh@company.vn',
              filled: true,
              fillColor: Colors.white,
              contentPadding: const EdgeInsets.symmetric(
                horizontal: 16,
                vertical: 16,
              ),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
              ),
              enabledBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
                borderSide: BorderSide(
                  color: _primary.withValues(alpha: 0.25),
                ),
              ),
              focusedBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
                borderSide: const BorderSide(
                  color: _primary,
                  width: 1.5,
                ),
              ),
            ),
          ),
          const SizedBox(height: 22),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              onPressed: _isSendingOtp ? null : _requestOtp,
              style: ElevatedButton.styleFrom(
                backgroundColor: _primary,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(
                  vertical: 16,
                ),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
              child: _isSendingOtp
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Text(
                      'Gửi OTP',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
            ),
          ),
          const SizedBox(height: 24),
          Center(
            child: GestureDetector(
              onTap: () => Navigator.of(context).pop(),
              child: const Text(
                'Quay lại đăng nhập',
                style: TextStyle(
                  color: _primary,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ),
          const SizedBox(height: 20),
        ],
      ),
    );
  }

  void _onOtpDigitChanged(String value, int index) {
    if (value.isNotEmpty && index < 5) {
      _otpFocusNodes[index + 1].requestFocus();
    }

    setState(() {});
  }

  void _onOtpBackspace(int index) {
    if (index == 0) return;

    _otpFocusNodes[index - 1].requestFocus();
    _otpControllers[index - 1].clear();

    setState(() {});
  }

  Widget _buildOtpStep() {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const SizedBox(height: 34),
          Row(
            children: [
              IconButton(
                onPressed: () {
                  setState(() {
                    _step = ForgotPasswordStep.email;
                  });
                },
                icon: const Icon(
                  Icons.arrow_back_ios_new_rounded,
                  color: _primary,
                ),
              ),
              const Spacer(),
              const SizedBox(width: 48),
            ],
          ),
          const SizedBox(height: 16),
          Center(
            child: Container(
              width: 54,
              height: 54,
              decoration: BoxDecoration(
                color: const Color(0xFFE6D4A6),
                borderRadius: BorderRadius.circular(30),
              ),
              child: const Icon(
                Icons.lock_outline_rounded,
                color: _primary,
                size: 28,
              ),
            ),
          ),
          const SizedBox(height: 18),
          const Center(
            child: Text(
              'Nhập mã OTP',
              style: TextStyle(
                fontSize: 26,
                fontWeight: FontWeight.w700,
                color: _primary,
              ),
            ),
          ),
          const SizedBox(height: 10),
          const Center(
            child: Text(
              'Mã xác thực đã được gửi qua email\n'
              'đăng ký của bạn.',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 15,
                color: _primary,
              ),
            ),
          ),
          const SizedBox(height: 22),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: List.generate(6, (index) {
              return Expanded(
                child: Padding(
                  padding: EdgeInsets.only(right: index == 5 ? 0 : 8),
                  child: Focus(
                    canRequestFocus: false,
                    skipTraversal: true,
                    onKeyEvent: (_, event) {
                      if (event is KeyDownEvent &&
                          event.logicalKey == LogicalKeyboardKey.backspace &&
                          _otpControllers[index].text.isEmpty) {
                        _onOtpBackspace(index);
                        return KeyEventResult.handled;
                      }
                      return KeyEventResult.ignored;
                    },
                    child: TextFormField(
                      controller: _otpControllers[index],
                      focusNode: _otpFocusNodes[index],
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                          fontSize: 22, fontWeight: FontWeight.w600),
                      keyboardType: TextInputType.number,
                      maxLength: 1,
                      inputFormatters: [
                        FilteringTextInputFormatter.digitsOnly,
                      ],
                      onChanged: (value) {
                        _onOtpDigitChanged(value, index);
                      },
                      decoration: InputDecoration(
                        isDense: true,
                        contentPadding:
                            const EdgeInsets.symmetric(vertical: 12),
                        counterText: '',
                        filled: true,
                        fillColor: Colors.white,
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(10),
                        ),
                        enabledBorder: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(10),
                          borderSide: BorderSide(
                            color: _primary.withValues(alpha: 0.25),
                          ),
                        ),
                        focusedBorder: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(10),
                          borderSide: const BorderSide(
                            color: _primary,
                            width: 1.5,
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              );
            }),
          ),
          const SizedBox(height: 26),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              onPressed: _isVerifyingOtp ? null : _verifyOtp,
              style: ElevatedButton.styleFrom(
                backgroundColor: _primary,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(
                  vertical: 16,
                ),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
              child: _isVerifyingOtp
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Text(
                      'Nhập OTP',
                      style: TextStyle(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
            ),
          ),
          const SizedBox(height: 24),
          Center(
            child: GestureDetector(
              onTap: _canResend
                  ? () {
                      for (final c in _otpControllers) {
                        c.clear();
                      }
                      setState(() {});
                      _requestOtp();
                    }
                  : null,
              child: Text(
                _canResend
                    ? 'Gửi lại mã'
                    : 'Gửi lại mã (${_countdownSeconds}s)',
                style: TextStyle(
                  color: _canResend ? _primary : Colors.grey,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ),
          const SizedBox(height: 20),
        ],
      ),
    );
  }
}
