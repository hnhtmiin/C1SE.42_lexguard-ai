// Đăng nhập (email/mật khẩu và Google).
import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../services/auth_service.dart';
import '../theme/app_theme.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();

  final AuthService _authService = AuthService();

  bool _obscurePassword = true;
  bool _rememberMe = false;
  bool _isLoading = false;
  String? _errorText;

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  String? _validateEmail(String? value) {
    if (value == null || value.trim().isEmpty) {
      return 'Enter your email';
    }

    final emailRegex = RegExp(
      r'^[^@\s]+@[^@\s]+\.[^@\s]+$',
    );

    if (!emailRegex.hasMatch(value.trim())) {
      return 'Enter a valid business email address';
    }

    return null;
  }

  String? _validatePassword(String? value) {
    if (value == null || value.isEmpty) {
      return 'Enter your password';
    }

    if (value.length < 8) {
      return 'Password must be at least 8 characters';
    }

    return null;
  }

  Future<void> _handleLogin() async {
    setState(() {
      _errorText = null;
    });

    if (!_formKey.currentState!.validate()) {
      return;
    }

    setState(() {
      _isLoading = true;
    });

    try {
      final result = await _authService.login(
        email: _emailController.text,
        password: _passwordController.text,
      );

      if (!mounted) {
        return;
      }

      // Login thành công.
      // Token hiện đã được Backend trả về trong result.
      // Phần lưu token lâu dài sẽ xử lý ở bước session management.
      debugPrint('Login successful: ${result.user.email}');

      Navigator.of(context).pushReplacementNamed(
        '/home',
        arguments: result.accessToken,
      );
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }

      setState(() {
        _errorText = error.message;
      });
    } catch (_) {
      if (!mounted) {
        return;
      }

      setState(() {
        _errorText = 'Đã xảy ra lỗi khi đăng nhập.';
      });
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  Future<void> _handleGoogleLogin() async {
    if (_isLoading) {
      return;
    }

    setState(() {
      _errorText = null;
      _isLoading = true;
    });

    try {
      final result = await _authService.loginWithGoogle();

      if (!mounted) {
        return;
      }

      // Người dùng đóng Google account picker.
      if (result == null) {
        return;
      }

      debugPrint(
        'Google login successful: ${result.user.email}',
      );

      Navigator.of(context).pushReplacementNamed(
        '/home',
        arguments: result.accessToken,
      );
    } on ApiException catch (error) {
      if (!mounted) {
        return;
      }

      setState(() {
        _errorText = error.message;
      });
    } catch (_) {
      if (!mounted) {
        return;
      }

      setState(() {
        _errorText =
            'Không thể đăng nhập bằng Google. Vui lòng thử lại.';
      });
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  /// Mở màn hình Register.
  Future<void> _openRegister() async {
    final registeredEmail = await Navigator.of(context).pushNamed(
      '/register',
    );

    // RegisterScreen trả email về sau khi đăng ký thành công.
    // Tự điền email để người dùng có thể đăng nhập ngay.
    if (!mounted) {
      return;
    }

    if (registeredEmail is String && registeredEmail.isNotEmpty) {
      setState(() {
        _emailController.text = registeredEmail;
        _passwordController.clear();
        _errorText = null;
      });
    }
  }

  // TODO(Sprint 1): đây là khai báo MẶC ĐỊNH để màn hình biên dịch được.
  // Người phụ trách login thay bằng UI thật khi gộp nhánh.
  static const TextStyle _labelStyle = TextStyle(
    fontSize: 12,
    fontWeight: FontWeight.w600,
    letterSpacing: 0.5,
    color: AppColors.inkMuted,
  );

  Widget _buildLogo() {
    return const Center(
      child: Icon(Icons.balance, size: 56, color: AppColors.gold),
    );
  }

  Widget _buildErrorBanner(String message) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: AppColors.riskHigh.withOpacity(0.08),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: AppColors.riskHigh.withOpacity(0.3)),
      ),
      child: Text(
        message,
        style: const TextStyle(color: AppColors.riskHigh, fontSize: 13),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(
              horizontal: 28,
              vertical: 32,
            ),
            child: ConstrainedBox(
              constraints: const BoxConstraints(
                maxWidth: 400,
              ),
              child: Form(
                key: _formKey,
                child: Column(
                  crossAxisAlignment:
                      CrossAxisAlignment.stretch,
                  children: [
                    const SizedBox(height: 24),

                    _buildLogo(),

                    const SizedBox(height: 20),

                    const Text(
                      'LexGuard AI',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontSize: 22,
                        fontWeight: FontWeight.w700,
                        color: AppColors.ink,
                      ),
                    ),

                    const SizedBox(height: 6),

                    const Text(
                      'Review your contract before you sign',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontSize: 13,
                        color: AppColors.inkMuted,
                      ),
                    ),

                    const SizedBox(height: 32),

                    if (_errorText != null) ...[
                      _buildErrorBanner(_errorText!),
                      const SizedBox(height: 16),
                    ],

                    const Text(
                      'EMAIL',
                      style: _labelStyle,
                    ),

                    const SizedBox(height: 6),

                    TextFormField(
                      controller: _emailController,
                      keyboardType:
                          TextInputType.emailAddress,
                      autofillHints: const [
                        AutofillHints.email,
                      ],
                      decoration: const InputDecoration(
                        hintText: 'you@company.vn',
                      ),
                      validator: _validateEmail,
                    ),

                    const SizedBox(height: 18),

                    const Text(
                      'PASSWORD',
                      style: _labelStyle,
                    ),

                    const SizedBox(height: 6),

                    TextFormField(
                      controller: _passwordController,
                      obscureText: _obscurePassword,
                      autofillHints: const [
                        AutofillHints.password,
                      ],
                      decoration: InputDecoration(
                        hintText: '••••••••',
                        suffixIcon: IconButton(
                          icon: Icon(
                            _obscurePassword
                                ? Icons.visibility_outlined
                                : Icons
                                    .visibility_off_outlined,
                            size: 20,
                            color: AppColors.inkMuted,
                          ),
                          onPressed: () {
                            setState(() {
                              _obscurePassword =
                                  !_obscurePassword;
                            });
                          },
                        ),
                      ),
                      validator: _validatePassword,
                    ),

                    const SizedBox(height: 4),

                    const Text(
                      'Password must be at least 8 characters',
                      style: TextStyle(
                        fontSize: 11,
                        color: AppColors.inkMuted,
                      ),
                    ),

                    const SizedBox(height: 28),

                    // TODO(Sprint 1): nút MẶC ĐỊNH để màn hình bấm được ngay.
                    // Người phụ trách login thay bằng UI thật khi gộp nhánh.
                    SizedBox(
                      width: double.infinity,
                      child: ElevatedButton(
                        onPressed: _isLoading ? null : _handleLogin,
                        child: _isLoading
                            ? const SizedBox(
                                height: 20,
                                width: 20,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                  color: Colors.white,
                                ),
                              )
                            : const Text('Sign in'),
                      ),
                    ),

                    const SizedBox(height: 12),

                    SizedBox(
                      width: double.infinity,
                      child: OutlinedButton(
                        onPressed: _isLoading ? null : _handleGoogleLogin,
                        child: const Text('Continue with Google'),
                      ),
                    ),

                    const SizedBox(height: 8),

                    Wrap(
                      alignment: WrapAlignment.center,
                      spacing: 4,
                      runSpacing: 4,
                      children: [
                        TextButton(
                          onPressed: _isLoading ? null : _openRegister,
                          child: const Text('Create an account'),
                        ),
                        const Text(
                          '·',
                          style: TextStyle(color: AppColors.inkMuted),
                        ),
                        TextButton(
                          onPressed: () => Navigator.of(context)
                              .pushNamed('/forgot-password'),
                          child: const Text('Forgot password?'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}