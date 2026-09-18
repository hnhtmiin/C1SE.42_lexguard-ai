# HƯỚNG DẪN SỬ DỤNG REPO — LexGuard AI
### Dành cho toàn bộ thành viên nhóm C1SE.42

> Đọc file này **một lần** trước khi viết dòng code đầu tiên. Mất khoảng 10 phút, tiết kiệm cho cả nhóm nhiều ngày sửa lỗi ghép nối.

---

## 1. Vì sao dùng một repo chung (monorepo)

Ba phần của hệ thống — backend, ứng dụng di động, dashboard quản trị — nằm chung **một kho duy nhất** thay vì ba kho riêng.

**Lý do:** với nhóm 5 người làm trong một học kỳ, ba phần này thay đổi cùng nhau liên tục (sửa API là phải sửa cả app). Để chung một kho thì một thay đổi liên quan nhiều phần nằm gọn trong **một commit**, ai cũng thấy được toàn cảnh; nộp bài và chấm điểm cũng chỉ cần một đường dẫn.

---

## 2. Bản đồ thư mục — ai làm ở đâu

| Thư mục | Ai phụ trách chính | Chứa gì |
|---|---|---|
| `backend/` | Backend Dev + AI/RAG Dev | FastAPI, toàn bộ xử lý AI |
| `mobile/` | Mobile Dev (Flutter) | Ứng dụng Android cho người dùng |
| `admin/` | Data/QA/Admin | Dashboard Next.js cho quản trị viên |
| `data/` | Data/QA | Dữ liệu luật, bộ hợp đồng kiểm thử |
| `docs/` | Cả nhóm | Tài liệu thiết kế — **nguồn chân lý** |

### 2.1 Bên trong `backend/`

```
backend/app/
├── main.py           Khởi động FastAPI
├── api/              Các endpoint, chia theo 7 nhóm trong API Contract
├── core/             Cấu hình, bảo mật (JWT/RBAC), kết nối DB, khuôn lỗi
├── models/           Model ORM ánh xạ 11 bảng trong ERD
├── schemas/          Khuôn dữ liệu vào/ra (Pydantic)
├── services/         Nghiệp vụ — phần lớn công việc nằm ở đây
├── repositories/     Truy vấn database
├── rag/              GraphRAG: chunk luật, FAISS (vector), Neo4j (quan hệ), gộp kết quả, prompt
└── tasks.py          Tác vụ chạy nền (Celery)
```

**Quy tắc phân lớp — quan trọng nhất ở backend:**

```
Router (api/) → Service (services/) → Repository (repositories/) → Database
```

- `api/` **chỉ** nhận request, kiểm tra đầu vào, gọi service, trả response. Không viết logic nghiệp vụ ở đây.
- `services/` chứa logic. Không truy vấn database trực tiếp.
- `repositories/` là **nơi duy nhất** được nói chuyện với database.

*Vì sao phải tách:* khi cần sửa cách lưu dữ liệu, chỉ sửa ở `repositories/`, không phải lục tìm khắp nơi. Khi cần kiểm thử logic, thay repository bằng dữ liệu giả là xong.

Riêng phần AI có chuỗi riêng: `AnalysisService → RAGService → LLMService → CitationService`.

### 2.2 Bên trong `mobile/`

```
mobile/lib/
├── main.dart      Khởi động ứng dụng
├── config/        Địa chỉ API, màu sắc/giao diện
├── models/        Kiểu dữ liệu khớp API Response Schema
├── services/      Lớp gọi API
├── providers/     Quản lý trạng thái
├── screens/       Từng màn hình (16 màn theo Figma)
└── widgets/       Thành phần dùng lại (nhãn rủi ro, thẻ trích dẫn…)
```

### 2.3 Bên trong `data/`

```
data/
├── laws/                    Luật đã số hoá theo từng Điều (JSON)
├── evaluation/
│   ├── contracts/           15–20 hợp đồng kiểm thử
│   └── labels/              Nhãn ground truth tương ứng
└── scripts/                 Script nạp dữ liệu và đo Precision/Recall/F1
```

---

## 3. Chuẩn bị máy để chạy (Sprint 0)

**Cần cài sẵn:** Python 3.11+, Node.js 18+, Flutter SDK, Docker, Git.

**Các bước:**

1. Clone repo về máy.
2. Sao chép `.env.example` thành `.env`, điền giá trị thật (khoá API sẽ do nhóm trưởng cấp).
3. Chạy `docker compose up -d` để bật PostgreSQL và Redis.
4. Backend: tạo môi trường ảo, cài `requirements.txt`, chạy FastAPI.
5. Mobile: `flutter pub get` rồi chạy trên giả lập hoặc máy thật.
6. Admin: `npm install` rồi `npm run dev`.

> **Mỗi người chạy database riêng trên máy mình.** Không dùng chung một database khi đang phát triển — người này xoá bảng, người kia mất dữ liệu. Cấu trúc bảng được đồng bộ qua file migration trong `backend/alembic/`, ai kéo code về chạy migration là có cấu trúc giống nhau.

---

## 4. Cách làm việc với Git

### 4.1 Quy ước nhánh

```
main                    ← nhánh ổn định, luôn chạy được
  └── feature/LEX-021-upload-api    ← mỗi việc một nhánh riêng
```

**Không bao giờ commit thẳng vào `main`.** Mọi thay đổi đi qua Pull Request và cần ít nhất một người khác xem qua.

### 4.2 Quy ước đặt tên commit

```
<loại>(<phạm vi>): <mô tả ngắn>

Ví dụ:
feat(backend): thêm endpoint upload hợp đồng
fix(mobile): sửa lỗi hiển thị mức rủi ro
docs(api): cập nhật schema kết quả phân tích
```

Loại thường dùng: `feat` (tính năng mới), `fix` (sửa lỗi), `docs` (tài liệu), `refactor` (dọn code), `test` (kiểm thử).

### 4.3 Khi nào một việc được coi là xong

Không phải "code chạy được trên máy tôi". Một task chỉ Done khi:

✔ Chạy đúng chức năng · ✔ Có kiểm thử · ✔ Xử lý được trường hợp lỗi · ✔ Pull Request đã được review · ✔ Đã gộp vào `main`

---

## 5. Ba quy tắc tuyệt đối không vi phạm

**1. Không commit khoá bí mật.** File `.env` đã được chặn trong `.gitignore`. Nếu lỡ commit khoá API lên GitHub, phải **huỷ khoá đó ngay** và tạo khoá mới — đừng chỉ xoá commit, vì lịch sử Git vẫn giữ lại.

**2. Không commit hợp đồng thật của người dùng.** Cả dự án được xây trên nguyên tắc không lưu trữ dữ liệu người dùng; đưa hợp đồng thật lên GitHub là đi ngược lại chính điều nhóm đang bảo vệ. Thư mục `data/evaluation/contracts/` đã bị chặn trong `.gitignore` — chỉ dùng hợp đồng mẫu nhóm tự thu thập và được phép dùng.

**3. Không tự ý sửa API Contract.** Tài liệu này đã **đóng băng**. Nếu thật sự cần đổi, phải: nêu trong buổi họp nhóm → cả ba nhóm (Backend, Mobile, AI) đồng ý → cập nhật tài liệu và tăng số phiên bản → thông báo cho tất cả. Một người sửa lặng lẽ là nguyên nhân số một gây vỡ tích hợp.

---

## 6. Ba nhóm code song song thế nào mà không phải chờ nhau

Đây là lý do nhóm bỏ công viết API Contract trước:

**Mobile Dev** không cần chờ backend xong. Lấy thẳng các ví dụ JSON trong API Contract làm **dữ liệu giả**, dựng toàn bộ màn hình ngay từ Sprint 1. Khi backend xong, chỉ việc đổi từ dữ liệu giả sang gọi API thật.

**AI/RAG Dev** không cần chờ giao diện. Làm theo **Phụ lục A — LLM Schema Registry**, kiểm thử truy xuất luật bằng dòng lệnh hoặc Postman trước khi ghép vào hệ thống.

**Backend Dev** hiện thực endpoint đúng khuôn đã chốt. FastAPI **tự sinh** trang tài liệu tại `/docs` — cả nhóm mở đường dẫn đó là biết endpoint nào đã sẵn sàng, không cần đi hỏi nhau.

---

## 7. Thứ tự làm việc trong Sprint 0

| Thứ tự | Việc | Ai |
|---|---|---|
| 1 | Đọc `docs/00` → `docs/01` → `docs/02` | Cả nhóm |
| 2 | Cài môi trường, chạy được khung dự án | Cả nhóm |
| 3 | Thiết kế Figma, ERD chi tiết, chốt API contract | PM + cả nhóm |
| 4 | Bắt đầu thu thập luật và bộ hợp đồng kiểm thử | Data/QA + AI |
| 5 | Dựng khung FastAPI + kết nối database | Backend |
| 6 | Dựng khung Flutter, gọi thử bằng dữ liệu giả | Mobile |

**Đích của Sprint 1:** một "bộ xương biết đi" — tải hợp đồng lên → backend trả về kết quả (còn giả) → app hiển thị. Chạy được xuyên suốt rồi mới thay dần từng phần bằng đồ thật.

---

## 8. Khi gặp khó khăn

Trước khi hỏi, thử theo thứ tự: tra `docs/03-GIAI-THICH-TUNG-FILE.md` và `docs/thiet-ke/API_CONTRACT_LexGuardAI.md` (phần lớn câu hỏi đã có câu trả lời ở đó) → xem trang `/docs` của FastAPI để biết API đã có gì → hỏi trong nhóm chat.

**Nguyên tắc quan trọng:** nếu bị kẹt quá **nửa ngày** ở cùng một chỗ, hãy nói ra trong nhóm ngay. Một người ôm việc khó cả tuần mà không ai biết là cách nhanh nhất làm vỡ tiến độ sprint.
