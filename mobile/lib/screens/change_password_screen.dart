import 'package:flutter/material.dart';

import '../services/api_client.dart';
import '../services/auth_service.dart';
import '../widgets/center_toast.dart';
import 'login_screen.dart';

class ChangePasswordScreen extends StatefulWidget {
  final String? role;
  final String? accessToken;
  final String? email;
  final String? otp;

  const ChangePasswordScreen({
    super.key,
    this.role,
    this.accessToken,
    this.email,
    this.otp,
  }) : assert(
          (role != null && accessToken != null) ||
              (email != null && otp != null),
          'Phải truyền (role + accessToken) khi đã đăng nhập, '
              'hoặc (email + otp) khi đến từ luồng Quên mật khẩu',
        );

  bool get isAuthenticated => role != null;

  @override
  State<ChangePasswordScreen> createState() =>
      _ChangePasswordScreenState();
}

class _ChangePasswordScreenState extends State<ChangePasswordScreen> {
  static const _primary = Color(0xFF1B2D4E);
  static const _bg = Color(0xFFF4F2EE);

  final _service = AuthService();

  final _currentController = TextEditingController();
  final _newController = TextEditingController();
  final _confirmController = TextEditingController();

  bool _showCurrent = false;
  bool _showNew = false;
  bool _showConfirm = false;
  bool _loading = false;

  String? _generalError;

  bool get _hasMinLength => _newController.text.length >= 8;

  bool get _hasDigit =>
      RegExp(r'\d').hasMatch(_newController.text);

  bool get _hasSpecialChar =>
      RegExp(r'[!@#\$%^&*(),.?":{}|<>_\-]')
          .hasMatch(_newController.text);

  bool get _passwordsMatch =>
      _confirmController.text.isNotEmpty &&
      _newController.text == _confirmController.text;

  bool get _isValid =>
      _hasMinLength &&
      _hasDigit &&
      _hasSpecialChar &&
      _passwordsMatch &&
      (!widget.isAuthenticated ||
          _currentController.text.isNotEmpty);

  @override
  void dispose() {
    _currentController.dispose();
    _newController.dispose();
    _confirmController.dispose();
    super.dispose();
  }

  Future<void> _handleUpdate() async {
    if (!_isValid || _loading) return;

    setState(() {
      _loading = true;
      _generalError = null;
    });

    try {
      if (widget.isAuthenticated) {
        await _service.changePassword(
          currentPassword: _currentController.text,
          newPassword: _newController.text,
          accessToken: widget.accessToken!,
        );
      } else {
        await _service.resetPassword(
          email: widget.email!,
          otp: widget.otp!,
          newPassword: _newController.text,
        );
      }

      if (!mounted) return;

      await showCenterToast(
        context,
        title: 'Mật khẩu đã được đổi thành công',
      );

      if (!mounted) return;

      if (widget.isAuthenticated) {
        Navigator.of(context).pop();
      } else {
        Navigator.of(context).pushAndRemoveUntil(
          MaterialPageRoute(
            builder: (_) => const LoginScreen(),
          ),
          (route) => false,
        );
      }
    } on ApiException catch (e) {
      if (!mounted) return;

      setState(() {
        _generalError = e.message;
      });
    } catch (_) {
      if (!mounted) return;

      setState(() {
        _generalError =
            'Không thể kết nối máy chủ. Vui lòng thử lại.';
      });
    } finally {
      if (mounted) {
        setState(() {
          _loading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF1F2227),
      body: Center(
        child: Container(
          width: 430,
          height: 760,
          color: _bg,
          child: SafeArea(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      IconButton(
                        onPressed: () =>
                            Navigator.of(context).pop(),
                        icon: const Icon(
                          Icons.arrow_back_ios_new_rounded,
                          color: _primary,
                        ),
                      ),
                      const Text(
                        'Đổi mật khẩu',
                        style: TextStyle(
                          fontSize: 20,
                          fontWeight: FontWeight.w700,
                          color: _primary,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Expanded(
                    child: _buildForm(),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildForm() {
    return SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (_generalError != null) ...[
            Text(
              _generalError!,
              style: const TextStyle(
                color: Colors.red,
                fontSize: 13,
              ),
            ),
            const SizedBox(height: 12),
          ],

          if (widget.isAuthenticated) ...[
            _passwordField(
              label: 'MẬT KHẨU HIỆN TẠI *',
              controller: _currentController,
              obscure: !_showCurrent,
              onToggle: () {
                setState(() {
                  _showCurrent = !_showCurrent;
                });
              },
              onChanged: (_) => setState(() {}),
            ),
            const SizedBox(height: 18),
          ],

          _passwordField(
            label: 'MẬT KHẨU MỚI *',
            controller: _newController,
            obscure: !_showNew,
            onToggle: () {
              setState(() {
                _showNew = !_showNew;
              });
            },
            onChanged: (_) => setState(() {}),
          ),

          const SizedBox(height: 18),

          _passwordField(
            label: 'XÁC NHẬN MẬT KHẨU MỚI *',
            controller: _confirmController,
            obscure: !_showConfirm,
            onToggle: () {
              setState(() {
                _showConfirm = !_showConfirm;
              });
            },
            onChanged: (_) => setState(() {}),
          ),

          const SizedBox(height: 10),

          Text(
            _confirmController.text.isEmpty
                ? 'Nhập lại mật khẩu mới'
                : (_passwordsMatch
                    ? 'Mật khẩu khớp'
                    : 'Mật khẩu không khớp'),
            style: TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w500,
              color: _confirmController.text.isEmpty
                  ? Colors.grey
                  : (_passwordsMatch
                      ? const Color(0xFF2E7D5E)
                      : Colors.red),
            ),
          ),

          const SizedBox(height: 14),

          Container(
            padding: const EdgeInsets.symmetric(
              vertical: 14,
              horizontal: 16,
            ),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(
                color: _primary.withValues(alpha: 0.12),
              ),
            ),
            child: Column(
              children: [
                _checklistItem(
                  'Tối thiểu 8 ký tự',
                  _hasMinLength,
                ),
                const SizedBox(height: 10),
                _checklistItem(
                  'Có ít nhất 1 chữ số',
                  _hasDigit,
                ),
                const SizedBox(height: 10),
                _checklistItem(
                  'Có ít nhất 1 ký tự đặc biệt',
                  _hasSpecialChar,
                ),
              ],
            ),
          ),

          const SizedBox(height: 28),

          Row(
            children: [
              Expanded(
                child: OutlinedButton(
                  onPressed: _loading
                      ? null
                      : () => Navigator.of(context).pop(),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: _primary,
                    side: BorderSide(
                      color: _primary.withValues(alpha: 0.25),
                    ),
                    padding: const EdgeInsets.symmetric(
                      vertical: 16,
                    ),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(30),
                    ),
                  ),
                  child: const Text(
                    'Hủy',
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ),

              const SizedBox(width: 14),

              Expanded(
                child: ElevatedButton(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: _primary,
                    foregroundColor: Colors.white,
                    disabledBackgroundColor: Colors.grey,
                    padding: const EdgeInsets.symmetric(
                      vertical: 16,
                    ),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(30),
                    ),
                  ),
                  onPressed:
                      (_isValid && !_loading) ? _handleUpdate : null,
                  child: _loading
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Text(
                          'Cập nhật',
                          style: TextStyle(
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                ),
              ),
            ],
          ),

          const SizedBox(height: 20),
        ],
      ),
    );
  }

  Widget _passwordField({
    required String label,
    required TextEditingController controller,
    required bool obscure,
    required VoidCallback onToggle,
    ValueChanged<String>? onChanged,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: const TextStyle(
            fontSize: 12,
            fontWeight: FontWeight.w700,
            color: _primary,
          ),
        ),

        const SizedBox(height: 8),

        TextField(
          controller: controller,
          obscureText: obscure,
          onChanged: onChanged,
          style: const TextStyle(color: _primary),
          decoration: InputDecoration(
            filled: true,
            fillColor: Colors.white,
            contentPadding: const EdgeInsets.symmetric(
              horizontal: 16,
              vertical: 14,
            ),
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
            ),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide: BorderSide(
                color: _primary.withValues(alpha: 0.2),
              ),
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide: const BorderSide(
                color: _primary,
                width: 1.5,
              ),
            ),
            suffixIcon: IconButton(
              icon: Icon(
                obscure
                    ? Icons.visibility_off_outlined
                    : Icons.visibility_outlined,
                size: 20,
                color: _primary,
              ),
              onPressed: onToggle,
            ),
          ),
        ),
      ],
    );
  }

  Widget _checklistItem(String label, bool checked) {
    return Row(
      children: [
        Icon(
          checked
              ? Icons.check_circle
              : Icons.radio_button_unchecked,
          size: 18,
          color: checked
              ? const Color(0xFF2E7D5E)
              : Colors.grey,
        ),
        const SizedBox(width: 10),
        Text(
          label,
          style: TextStyle(
            fontSize: 14,
            color: checked ? _primary : Colors.grey[600],
          ),
        ),
      ],
    );
  }
}