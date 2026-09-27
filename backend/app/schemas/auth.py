"""Khuôn đăng ký, đăng nhập, token trả về.

TODO (người làm task đăng ký/đăng nhập): thêm RegisterRequest, LoginRequest,
TokenResponse, UserOut... theo mục 2.1–2.8 của API Contract.

Nếu file này ĐÃ có code, đừng ghi đè — chỉ thêm 3 class dưới đây vào cuối file.
"""
from pydantic import BaseModel, EmailStr, Field


# --- Quên mật khẩu — mục 2.9/2.10 (đề xuất) ---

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
