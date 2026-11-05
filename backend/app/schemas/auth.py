"""Schema đăng ký, đăng nhập, Google Login, token."""

from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(
        min_length=8,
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
    role: str
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse

class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=6, max_length=6, description="Mã OTP 6 số gửi qua email")
    new_password: str = Field(..., min_length=8, max_length=72)


class MessageResponse(BaseModel):
    message: str

class VerifyResetOtpRequest(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=6, max_length=6)