# LexGuard AI

Công cụ AI hỗ trợ chẩn đoán và bóc tách vi phạm hợp đồng lao động / hợp đồng thuê nhà cho doanh nghiệp nhỏ.

**Nhóm C1SE.42** · Capstone Project · International School, Duy Tan University

---

## Đây là gì

Người dùng tải lên (hoặc chụp ảnh) hợp đồng → hệ thống trích xuất văn bản, tách thành từng điều khoản, đối chiếu với Bộ luật Lao động 2019 / Bộ luật Dân sự 2015 bằng kỹ thuật RAG → trả về báo cáo rủi ro kèm **trích dẫn điều luật cụ thể**.

**Nguyên tắc cốt lõi:** hệ thống **không lưu trữ hợp đồng của người dùng**. Dữ liệu phân tích tự xoá sau 24 giờ, chỉ giữ lại số liệu tổng hợp.

---

## Cấu trúc thư mục

```
lexguard-ai/
├── backend/     FastAPI — toàn bộ xử lý AI (GraphRAG) nằm ở đây
├── mobile/      Flutter (Android) — ứng dụng cho người dùng
├── admin/       Next.js — dashboard cho quản trị viên
├── data/        Dữ liệu luật và bộ hợp đồng kiểm thử
├── docs/        Tài liệu thiết kế (đọc trước khi code!)
└── docker-compose.yml
```

---

## Bắt đầu từ đâu

### 👉 Mở `docs/00-BAT-DAU-TU-DAY.md` trước tiên.

Toàn bộ tài liệu nằm trong `docs/`, đánh số theo thứ tự nên đọc:

```
docs/
├── 00-BAT-DAU-TU-DAY.md        ← đọc đầu tiên (5 phút)
├── 01-CAI-DAT-MOI-TRUONG.md    ← cài đặt máy, chia theo vai trò
├── 02-NHAN-TASK-LAM-SAO.md     ← nhận việc thì bắt đầu từ đâu
├── 03-GIAI-THICH-TUNG-FILE.md  ← tra cứu: file này để làm gì
├── 04-GIAI-THICH-ENV.md        ← tra cứu: biến cấu hình nghĩa là gì
├── 05-KIEM-THU-SAU-TASK.md     ← kiểm thử trước khi tạo Pull Request
└── thiet-ke/
    ├── API_CONTRACT_LexGuardAI.md       ← quan trọng nhất khi code
    ├── GRAPHRAG_SPEC.md                 ← bắt buộc với AI Dev (Track B)
    ├── DATABASE_ERD_LexGuardAI.md
    ├── HUONG_DAN_THUC_HIEN_LexGuardAI.md
    └── erd.png
```

**Công nghệ chính:** Flutter (app) · Next.js (web admin) · FastAPI (server) · PostgreSQL + Neo4j + FAISS (GraphRAG) · LLM API

Xem thêm `REPO_GUIDE.md` để biết quy ước làm việc với repo.

---

## Ba quy tắc không được vi phạm

1. **Không commit file `.env`** hay bất kỳ khoá API nào. Dùng `.env.example` làm mẫu.
2. **Không commit hợp đồng thật của người dùng** vào `data/evaluation/contracts/`.
3. **Không sửa API Contract một mình.** Mọi thay đổi phải được cả ba nhóm (Backend, Mobile, AI) đồng ý.

---

## Trạng thái

🚧 **Sprint 0 (16/9 – 22/9)** — khung dự án. Cả ba phần đã **chạy được ở mức tối thiểu** (backend có `/health`, app và web hiện màn hình "Cài đặt thành công"), chưa có nghiệp vụ thật.
📅 **Bảo vệ: 2/1** — còn ~15 tuần. Xem lịch nén ở `docs/thiet-ke/HUONG_DAN_THUC_HIEN_LexGuardAI.md` Phần C.
