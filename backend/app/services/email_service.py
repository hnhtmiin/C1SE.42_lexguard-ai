"""Gửi email thật qua SMTP khi nhận yêu cầu quên mật khẩu.

Cần thêm vào file .env (xem docs/04-GIAI-THICH-ENV.md để biết quy ước đặt
biến môi trường của repo):

    SMTP_HOST=smtp.gmail.com
    SMTP_PORT=587
    SMTP_USERNAME=your_email@gmail.com
    SMTP_PASSWORD=xxxx xxxx xxxx xxxx      # App Password 16 ký tự, KHÔNG phải
                                             # mật khẩu Gmail thường — xem ghi
                                             # chú bên dưới.
    SMTP_FROM_EMAIL=your_email@gmail.com
    SMTP_FROM_NAME=LexGuard AI

Nếu dùng Gmail: phải bật xác thực 2 bước cho tài khoản Google, sau đó tạo
"Mật khẩu ứng dụng" (App Password) tại https://myaccount.google.com/apppasswords
— Google đã chặn đăng nhập SMTP bằng mật khẩu thường từ 2022, dùng mật khẩu
thường ở đây sẽ luôn báo lỗi xác thực (535, 5.7.8).

Khai báo 6 biến `SMTP_*` (viết hoa) trong `core/config.py` (xem file
`config_snippet_smtp.py` đi kèm) — không đọc `os.getenv` trực tiếp ở đây, để
mọi biến môi trường của dự án tập trung 1 chỗ theo đúng quy ước của
core/config.py.
"""
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import settings


def send_password_reset_otp(to_email: str, otp_code: str) -> None:
    if not settings.SMTP_USERNAME or not settings.SMTP_PASSWORD:
        # Chưa cấu hình SMTP thật — fallback in ra console để vẫn test được.
        print(f"[DEV - SMTP CHƯA CẤU HÌNH] Mã OTP đặt lại mật khẩu cho {to_email}: {otp_code}")
        return

    from_email = settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME

    message = MIMEMultipart("alternative")
    message["Subject"] = "Mã xác nhận đặt lại mật khẩu — LexGuard AI"
    message["From"] = f"{settings.SMTP_FROM_NAME} <{from_email}>"
    message["To"] = to_email

    text_body = (
        f"Mã xác nhận đặt lại mật khẩu của bạn là: {otp_code}\n"
        "Mã có hiệu lực trong 15 phút. Nếu bạn không yêu cầu điều này, "
        "hãy bỏ qua email này."
    )
    html_body = f"""
    <div style="font-family: Arial, sans-serif; padding: 16px;">
      <p>Mã xác nhận đặt lại mật khẩu của bạn là:</p>
      <p style="font-size: 28px; font-weight: bold; letter-spacing: 6px;">{otp_code}</p>
      <p style="color: #666; font-size: 13px;">
        Mã có hiệu lực trong 15 phút. Nếu bạn không yêu cầu điều này,
        hãy bỏ qua email này.
      </p>
    </div>
    """
    message.attach(MIMEText(text_body, "plain"))
    message.attach(MIMEText(html_body, "html"))

    # TODO (tối ưu sau, không bắt buộc): gọi hàm này qua FastAPI BackgroundTasks
    # trong router (api/auth.py) để request /forgot-password trả về ngay lập
    # tức, không phải đợi SMTP gửi xong (smtplib ở đây là lời gọi đồng bộ,
    # có thể mất 1-2 giây).
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.sendmail(from_email, to_email, message.as_string())