"""
Alembic đọc file này mỗi khi chạy lệnh tạo/áp dụng migration.
Nhiệm vụ: lấy chuỗi kết nối database từ .env, và lấy danh sách
Model (bảng) từ app/models/ để so sánh — từ đó tự sinh ra file
công thức khi có bảng/cột mới.

TODO (Sprint 0, Backend Dev):
  1. import Base từ app.core.database (nơi khai báo lớp gốc cho Model)
  2. import toàn bộ file trong app/models/ để Alembic "nhìn thấy" hết bảng
  3. đọc DATABASE_URL từ app.core.config thay vì hardcode
  4. gán target_metadata = Base.metadata

Hướng dẫn sử dụng đầy đủ: docs/01-CAI-DAT-MOI-TRUONG.md mục B5.
"""

# from app.core.database import Base
# from app.core.config import settings
# import app.models.user
# import app.models.legal
# import app.models.analysis
# import app.models.stats
#
# target_metadata = Base.metadata
