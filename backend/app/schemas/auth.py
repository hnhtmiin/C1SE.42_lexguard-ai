"""Schema đăng ký, đăng nhập, Google Login, token, thông tin tài khoản và đặt lại mật khẩu."""

from pydantic import BaseModel, EmailStr, Field, field_validator


# =========================================================
# ĐĂNG KÝ
# =========================================================

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(
        min_length=8,
        max_length=72,
        description=(
            "Mật khẩu tối thiểu 8 ký tự, bao gồm chữ in hoa, "
            "chữ thường, số và ký tự đặc biệt."
        ),
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not any(char.isupper() for char in value):
            raise ValueError("Mật khẩu phải có ít nhất một chữ in hoa.")

        if not any(char.islower() for char in value):
            raise ValueError("Mật khẩu phải có ít nhất một chữ thường.")

        if not any(char.isdigit() for char in value):
            raise ValueError("Mật khẩu phải có ít nhất một chữ số.")

        if not any(not char.isalnum() for char in value):
            raise ValueError("Mật khẩu phải có ít nhất một ký tự đặc biệt.")

        return value


class RegisterResponse(BaseModel):
    id: str
    email: EmailStr
    role: str
    message: str


# =========================================================
# ĐĂNG NHẬP
# =========================================================

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class GoogleLoginRequest(BaseModel):
    id_token: str = Field(
        min_length=1,
        description="Google ID token lấy từ Google Sign-In trên Flutter.",
    )


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    auth_provider: str
    role: str
    is_active: bool
    created_at: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class RefreshResponse(BaseModel):
    access_token: str
    expires_in: int


# =========================================================
# QUÊN MẬT KHẨU
# =========================================================

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class VerifyResetOtpRequest(BaseModel):
    email: EmailStr
    code: str = Field(
        min_length=6,
        max_length=6,
        description="Mã OTP gồm 6 chữ số gửi qua email.",
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        if not value.isdigit():
            raise ValueError("Mã OTP chỉ được chứa chữ số.")
        return value


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str = Field(
        min_length=6,
        max_length=6,
        description="Mã OTP gồm 6 chữ số gửi qua email.",
    )
    new_password: str = Field(
        min_length=8,
        max_length=72,
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        if not value.isdigit():
            raise ValueError("Mã OTP chỉ được chứa chữ số.")
        return value

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not any(char.isupper() for char in value):
            raise ValueError("Mật khẩu phải có ít nhất một chữ in hoa.")

        if not any(char.islower() for char in value):
            raise ValueError("Mật khẩu phải có ít nhất một chữ thường.")

        if not any(char.isdigit() for char in value):
            raise ValueError("Mật khẩu phải có ít nhất một chữ số.")

        if not any(not char.isalnum() for char in value):
            raise ValueError("Mật khẩu phải có ít nhất một ký tự đặc biệt.")

        return value


class MessageResponse(BaseModel):
    message: str


# =========================================================
# PERSONAL PROFILE
# =========================================================

class ProfileResponse(BaseModel):
    id: str
    email: EmailStr
    role: str
    name: str | None = None
    gender: str | None = None
    birth_date: str | None = None


class UpdateProfileRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    gender: str | None = Field(default=None, max_length=20)
    birth_date: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be empty.")
        return value

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, value: str | None) -> str | None:
        if value is not None and value not in ["Nam", "Nữ", "Khác"]:
            raise ValueError("Invalid gender.")
        return value

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: str | None) -> str | None:
        if value is not None:
            from datetime import date

            try:
                parsed = date.fromisoformat(value)
            except ValueError:
                raise ValueError("Birth date must use YYYY-MM-DD format.")

            if parsed > date.today():
                raise ValueError("Birth date cannot be in the future.")

        return value


# =========================================================
# CHANGE PASSWORD
# =========================================================

class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not any(char.isupper() for char in value):
            raise ValueError("Password must contain an uppercase letter.")

        if not any(char.islower() for char in value):
            raise ValueError("Password must contain a lowercase letter.")

        if not any(char.isdigit() for char in value):
            raise ValueError("Password must contain a digit.")

        if not any(not char.isalnum() for char in value):
            raise ValueError("Password must contain a special character.")

        return value
