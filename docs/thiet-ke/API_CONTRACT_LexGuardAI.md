# API CONTRACT — LexGuard AI
### Bản hợp đồng giao tiếp giữa Client (Flutter app, Next.js admin) và Backend (FastAPI)
**Phiên bản:** 1.5 — **ĐÃ ĐÓNG BĂNG (FROZEN)**, sẵn sàng cho ba nhóm code song song · **Bám sát:** ERD 10 bảng (bản mới nhất) + FR01–FR08, NFR01–NFR07

> **Thay đổi chính so với v1.0:** (1) bỏ `analysis_id` — dùng `session_id` xuyên suốt; (2) `clause_id` là UUID, tách khỏi `clause_no`; (3) tách **LLM Output Schema** khỏi **API Response Schema**; (4) thêm `assessment_status` — "Không đủ căn cứ" **không còn** bị coi là `LOW`; (5) gộp upload + extract thành một request; (6) bỏ `full_name`, `full_content`, `progress`, `estimated_seconds`; (7) `contract_type` bắt buộc, không auto-detect.

> **Mới ở v1.3 (bản đóng băng):** vá 6 lỗ hổng cuối — (a) `failed` **có thể thử lại**, không còn là ngõ cụt; (b) `VALIDATION_ERROR` có `details.fields` theo từng trường; (c) enum cứng cho `fields[].type` của template; (d) khuôn danh sách `{items, page, page_size, total}` dùng chung mọi nơi; (e) chốt ranh giới trách nhiệm chống bấm hai lần; (f) chốt ngôn ngữ `code` (Anh) / `message` (Việt). Thêm **Phụ lục A — LLM Schema Registry** gom mọi schema LLM về một chỗ.

> **Mới ở v1.4:** thêm **Đăng nhập bằng Google** (`POST /auth/google`) theo góp ý của giảng viên — người dùng ngày nay ít dùng email/mật khẩu. Kèm mã lỗi `OAUTH_VERIFICATION_FAILED` và ràng buộc: `PATCH /auth/password` chỉ áp dụng cho tài khoản `local`.

> **Mới ở v1.5:** chuyển sang kiến trúc **GraphRAG** (Neo4j + FAISS) theo giải pháp `solution.md` của giảng viên. **Toàn bộ endpoint công khai giữ nguyên** — thay đổi chỉ nằm bên trong backend và ở 3 endpoint quản trị kho luật. Đây là minh chứng cho việc tách lớp đúng ngay từ đầu: đổi hẳn công nghệ truy xuất mà app và web không phải sửa một dòng nào.

> **Quy tắc sau khi đóng băng:** mọi thay đổi từ đây phải được **cả ba nhóm** (Backend, Flutter, AI) đồng ý, ghi vào phần lịch sử phiên bản, và tăng số phiên bản. Không sửa lặng lẽ.

> **Mới ở v1.2:** thêm **Nhóm 3B — Tạo hợp đồng từ template** (`/contract-templates`, `/contracts/generate`, `/contracts/{id}/export`) và **Nhóm 4B — Chat theo điều khoản** (`/clauses/{clause_id}/chat`, `/messages`). Cả hai là **tính năng sau MVP, cắt được nếu trễ tiến độ**. Chat có **giới hạn số câu hỏi mỗi phiên** và **không nằm trong phạm vi đo Precision/Recall** đã cam kết.

> **Vì sao tài liệu này quan trọng nhất trong Sprint 0:** khi bản này được chốt, nhóm Flutter biết sẽ gọi gì và nhận về gì (dựng UI bằng dữ liệu giả ngay), nhóm Backend biết phải hiện thực gì, nhóm AI biết output phải đúng cấu trúc nào. Ba nhóm code **song song** thay vì chờ nhau. Mọi thay đổi ở đây phải được cả ba nhóm đồng thuận.

---

## PHẦN 1 — QUY ƯỚC CHUNG

### 1.1 Base URL & phiên bản
```
Development:  http://localhost:8000/api
Production:   https://<domain-cloud>/api
```
Mọi endpoint đều có tiền tố `/api`. Nếu sau này phá vỡ tương thích, thêm tiền tố phiên bản `/api/v2`.

### 1.2 Định dạng dữ liệu
- Request/Response: **JSON** (trừ upload file dùng `multipart/form-data`).
- Tên trường: **snake_case** (vd `risk_level`, `created_at`).
- Thời gian: **ISO 8601 UTC** (vd `2026-09-08T10:30:00Z`).
- ID: **UUID** dạng chuỗi (khớp ERD dùng UUID làm khoá chính).

### 1.3 Xác thực (Authentication)
Dùng **JWT** với hai loại token — bám bảng `refresh_tokens` trong ERD:

| Loại | Thời hạn | Lưu ở đâu | Dùng làm gì |
|---|---|---|---|
| **Access token** | 15–30 phút | Bộ nhớ app (không lưu lâu) | Gắn vào mọi request cần đăng nhập |
| **Refresh token** | 7–30 ngày | Lưu an toàn trên máy (secure storage) | Xin access token mới khi hết hạn, không cần đăng nhập lại |

Mọi endpoint (trừ nhóm công khai) yêu cầu header:
```
Authorization: Bearer <access_token>
```

*Vì sao tách hai token:* access token ngắn hạn để nếu bị lộ thì thiệt hại hạn chế; refresh token cho phép user không phải đăng nhập lại liên tục. Refresh token được lưu dạng **hash** ở bảng `refresh_tokens` và có cột `revoked` để thu hồi khi đăng xuất.

### 1.4 Phân quyền (Authorization / RBAC) — NFR04
Dựa trên `users.role` (enum `user` | `admin`):

| Nhóm endpoint | `user` | `admin` |
|---|---|---|
| `/auth/*` | ✔ | ✔ |
| `/contracts/*`, `/analysis/*` | ✔ | ✔ |
| `/history/*` | ✔ (chỉ của chính mình) | ✔ (chỉ của chính mình) |
| `/admin/*` | ✘ (403) | ✔ |

**Nguyên tắc bắt buộc:** user chỉ truy cập được dữ liệu của **chính mình**. Backend luôn kiểm tra `user_id` trong token khớp với chủ sở hữu tài nguyên — không tin `user_id` do client gửi lên.

### 1.5 Khuôn lỗi thống nhất
Mọi lỗi trả về cùng một cấu trúc để client xử lý một chỗ:
```json
{
  "error": {
    "code": "FILE_TOO_LARGE",
    "message": "File vượt quá dung lượng cho phép (10MB).",
    "details": { "max_size_mb": 10 }
  }
}
```

**Lỗi xác thực dữ liệu theo từng trường** — khi `code = VALIDATION_ERROR`, `details.fields` là **bắt buộc** để client tô đỏ đúng ô nhập:
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Dữ liệu không hợp lệ.",
    "details": {
      "fields": {
        "salary": "Phải là số dương.",
        "employee_name": "Trường này là bắt buộc."
      }
    }
  }
}
```
Khoá trong `fields` **phải trùng tên trường** trong request (hoặc `fields[].key` của template) để client ánh xạ được. Với lỗi không gắn với trường cụ thể, để `details.fields` rỗng và diễn giải trong `message`.

**Ngôn ngữ:** `code` **luôn** tiếng Anh dạng `SCREAMING_SNAKE_CASE` (để code so sánh, không bao giờ đổi); `message` **luôn** tiếng Việt (hiển thị thẳng cho người dùng, client không cần dịch).

**Bảng mã lỗi chuẩn:**

| HTTP | `code` | Khi nào xảy ra |
|---|---|---|
| 400 | `VALIDATION_ERROR` | Thiếu/sai tham số đầu vào |
| 401 | `UNAUTHENTICATED` | Không có token hoặc token hết hạn |
| 401 | `INVALID_CREDENTIALS` | Email/mật khẩu sai khi đăng nhập |
| 403 | `FORBIDDEN` | Đã đăng nhập nhưng không đủ quyền (user gọi `/admin/*`) |
| 404 | `NOT_FOUND` | Không tìm thấy session/analysis/tài nguyên |
| 409 | `EMAIL_ALREADY_EXISTS` | Đăng ký với email đã tồn tại |
| 409 | `INVALID_STATE` | Gọi sai thứ tự (vd analyze khi chưa extract) |
| 410 | `SESSION_EXPIRED` | Phiên đã hết hạn và bị xoá (TTL — NFR03) |
| 413 | `FILE_TOO_LARGE` | File > 10MB |
| 415 | `UNSUPPORTED_FILE_TYPE` | Định dạng không phải pdf/docx/png/jpg |
| 422 | `EXTRACTION_FAILED` | Không đọc được văn bản / OCR thất bại |
| 429 | `RATE_LIMITED` | Gọi quá nhiều lần |
| 429 | `CHAT_LIMIT_EXCEEDED` | Vượt giới hạn số câu hỏi chat trong một phiên |
| 404 | `TEMPLATE_NOT_FOUND` | Không tìm thấy mẫu hợp đồng |
| 401 | `OAUTH_VERIFICATION_FAILED` | Không xác minh được `id_token` với Google (token sai, hết hạn, hoặc sai `client_id`) |
| 409 | `WRONG_AUTH_PROVIDER` | Email này đã đăng ký bằng cách khác (vd đăng ký local rồi lại đăng nhập Google, hoặc ngược lại) |
| 500 | `INTERNAL_ERROR` | Lỗi không lường trước |
| 503 | `LLM_SERVICE_UNAVAILABLE` | LLM/OCR bên ngoài không phản hồi |

### 1.6 Giới hạn đầu vào
- Dung lượng tệp chọn để tải lên: **tối đa 10 MB**. Luồng quét ảnh ở mục 3.1 có thể gửi ảnh chụp hoặc PDF ghép từ các ảnh lớn hơn 10 MB.
- Định dạng: `application/pdf`, `.docx`, `image/png`, `image/jpeg`.
- Phân trang: `?page=1&page_size=20` (mặc định 20, tối đa 100).

**Khuôn danh sách dùng chung (bắt buộc):** mọi endpoint trả về một mảng đều dùng đúng cấu trúc này, không ngoại lệ:
```json
{ "items": [ ... ], "page": 1, "page_size": 20, "total": 153 }
```
Áp dụng cho: `/history`, `/contract-templates`, `/admin/users`, `/admin/legal-documents`, `/admin/audit-logs`, và `/analysis/.../messages`. *Vì sao bắt buộc kể cả với danh sách ngắn (như template chỉ có 2 mẫu):* client viết **một** hàm parse dùng lại cho mọi danh sách; nếu có chỗ trả mảng trần, chỗ trả bọc `items` thì phải viết hai kiểu xử lý và rất dễ nhầm.

### 1.7 Trạng thái phiên (`analysis_sessions.status`)
Client dựa vào đây để biết đang ở bước nào:
```
extracted ──analyze──> analyzing ──> completed ──> (chat được)
    ↑                       │
    │                       ↓
    └──── retry ────────  failed
```
`failed` **không phải ngõ cụt** — user bấm Analyze lại là quay về `analyzing`.
**Quy tắc chuyển trạng thái (bắt buộc hiện thực):**

| Hành động | Cho phép khi `status` là | Ngược lại |
|---|---|---|
| `PUT .../text` (sửa OCR) | `extracted`, `failed` | `409 INVALID_STATE` |
| `POST .../analyze` | `extracted`, **`failed`** | `409 INVALID_STATE` |
| `DELETE` session | mọi trạng thái **trừ** `analyzing` | `409 INVALID_STATE` |
| `GET .../export` (bản nháp) | `extracted`, `failed`, `completed` | `409 INVALID_STATE` |
| `POST .../chat` | `completed` | `409 INVALID_STATE` |

- **Chặn bấm Analyze hai lần:** đang `analyzing` hoặc đã `completed` → `409`, tránh gọi LLM trùng và ghi trùng lịch sử/thống kê.
- **`failed` là trạng thái CÓ THỂ THỬ LẠI.** Khi phân tích lỗi (LLM chết, hết quota...), session quay về `failed` và user được phép **bấm Analyze lại** trên chính phiên đó — giữ nguyên văn bản đã sửa OCR, không phải tải lên từ đầu. Khi retry, backend đặt lại `status = analyzing`, xoá kết quả dở dang của lần trước (`analysis_clauses`, `clause_citations` của session đó) rồi chạy lại.
- **Không cho xoá khi đang `analyzing`:** tránh worker Celery ghi vào session đã bị xoá gây lỗi khoá ngoại. Hỗ trợ huỷ tác vụ để sau.

### 1.8 Chống thao tác lặp khi mạng chập chờn

Mạng lag khiến người dùng bấm nút hai lần là tình huống rất thường gặp. Cách xử lý ở dự án này chia làm hai nhóm:

**Nhóm đã được bảo vệ sẵn ở phía backend** — `analyze`, `PUT .../text`, `DELETE` session: nhờ **state machine** ở mục 1.7, lần gọi thứ hai sẽ nhận `409 INVALID_STATE` và không gây tác dụng phụ. Backend **không** cần thêm gì.

**Nhóm chưa được bảo vệ** — `POST /contracts/upload` và `POST /contracts/generate`: mỗi lần gọi **tạo một session mới**, nên bấm hai lần sẽ sinh hai phiên (tốn OCR/render, rác trong database). Ở quy mô đồ án, **không** áp dụng cơ chế `Idempotency-Key` (quá nặng). Thay vào đó quy ước:
- **Client (Flutter) chịu trách nhiệm:** vô hiệu hoá nút ngay khi gửi và chỉ bật lại khi có phản hồi hoặc lỗi. Đây là yêu cầu bắt buộc với nhóm Flutter.
- **Backend chịu trách nhiệm:** áp `rate limit` cho hai endpoint này để chặn trường hợp lạm dụng.

*Ghi rõ ở đây để nhóm Backend và AI không hiểu nhầm rằng phiên trùng là lỗi của họ — đây là ranh giới trách nhiệm đã thống nhất.*

### 1.9 Một session = một lượt analysis
Hệ thống **không có** `analysis_id` riêng. `analysis_sessions.id` (tức `session_id`) chính là ID của lượt phân tích và được dùng xuyên suốt:
```
POST /contracts/upload            → session_id
PUT  /contracts/{session_id}/text
POST /contracts/{session_id}/analyze
GET  /analysis/{session_id}
GET  /analysis/{session_id}/report
```
*Vì sao:* ERD chỉ có `analysis_sessions.id` và `analysis_clauses.session_id` — không có bảng `analyses`. Dùng hai ID khác nhau sẽ khiến backend không biết tra ID đó ở bảng nào. Khi nào cho phép một hợp đồng chạy nhiều lượt phân tích mới thêm bảng `analyses`.

---

## PHẦN 2 — NHÓM AUTH (Xác thực & tài khoản)
**Bảng liên quan:** `users`, `refresh_tokens`, `audit_logs` · **Phục vụ:** đăng nhập app & dashboard admin

### 2.1 `POST /api/auth/register` — Đăng ký
**Mục đích:** tạo tài khoản mới (mặc định `role = 'user'`).
**Xác thực:** không cần. **Client dùng:** Flutter.

Request:
```json
{ "email": "user@example.com", "password": "MatKhau@123" }
```
Response `201`:
```json
{ "id": "3f2a...", "email": "user@example.com", "role": "user", "created_at": "2026-09-08T10:30:00Z" }
```
**Lỗi:** `409 EMAIL_ALREADY_EXISTS`, `400 VALIDATION_ERROR` (mật khẩu yếu, email sai định dạng).
**Ghi chú backend:** mật khẩu **chỉ lưu hash** (bcrypt/argon2) vào `users.password_hash` — không bao giờ lưu bản thô. Ghi một dòng `audit_logs` với `action = "register"`.
**Không có `full_name`:** bảng `users` trong ERD không có cột này và dự án chưa có tính năng hồ sơ cá nhân, nên API không nhận field đó.

### 2.2 `POST /api/auth/login` — Đăng nhập
**Mục đích:** cấp access + refresh token. **Xác thực:** không cần. **Client:** Flutter + Next.js admin.

Request:
```json
{ "email": "user@example.com", "password": "MatKhau@123" }
```
Response `200`:
```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "d9f8a7...",
  "token_type": "Bearer",
  "expires_in": 1800,
  "user": { "id": "3f2a...", "email": "user@example.com", "role": "user" }
}
```
**Lỗi:** `401 INVALID_CREDENTIALS`, `403 FORBIDDEN` (tài khoản bị khoá — `is_active = false`).
**Ghi chú:** trả `user.role` để client biết điều hướng vào app hay dashboard admin. Lưu hash refresh token vào `refresh_tokens`.

### 2.3 `POST /api/auth/google` — Đăng nhập bằng Google
**Mục đích:** đăng nhập/đăng ký chỉ bằng một chạm, không cần nhớ mật khẩu.
**Xác thực:** không cần. **Client:** Flutter (app người dùng).

**Luồng hoạt động (3 bên):**
```
1. App Flutter gọi Google Sign-In SDK  → người dùng chọn tài khoản Google
2. SDK trả về id_token cho app         → app KHÔNG tự tin token này
3. App gửi id_token lên backend        → backend xác minh VỚI GOOGLE
4. Backend tạo/tìm user, trả JWT       → từ đây giống hệt đăng nhập thường
```

Request:
```json
{ "id_token": "eyJhbGciOiJSUzI1NiIsImtpZCI6..." }
```
Response `200` — **cùng khuôn với `/auth/login`** để client xử lý chung một chỗ:
```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "d9f8a7...",
  "token_type": "Bearer",
  "expires_in": 1800,
  "user": { "id": "3f2a...", "email": "user@gmail.com", "role": "user", "auth_provider": "google" },
  "is_new_user": false
}
```
**Lỗi:** `401 OAUTH_VERIFICATION_FAILED`, `409 WRONG_AUTH_PROVIDER`, `403 FORBIDDEN` (tài khoản bị khoá).

**Ghi chú bắt buộc khi hiện thực:**
- **Backend PHẢI tự xác minh `id_token` với Google**, không được tin dữ liệu app gửi lên. Xác minh gồm: chữ ký hợp lệ, `aud` khớp `client_id` của dự án, `iss` là Google, token chưa hết hạn. *Vì sao:* nếu chỉ đọc email trong token mà không xác minh, kẻ xấu có thể tự tạo token giả và đăng nhập bằng email của người khác.
- **Tìm user theo `provider_user_id` trước, không phải theo email.** Google cho phép đổi email, nhưng `sub` (mã định danh) không đổi — đây mới là thứ nhận diện đúng người.
- **Tự động đăng ký nếu chưa có:** chưa tồn tại thì tạo user mới với `auth_provider='google'`, `password_hash = NULL`. Trả `is_new_user: true` để app hiện màn chào mừng.
- **Chống nhầm cách đăng nhập:** nếu email đã tồn tại với `auth_provider='local'`, trả `409 WRONG_AUTH_PROVIDER` kèm message tiếng Việt gợi ý đăng nhập bằng mật khẩu (MVP chưa hỗ trợ gộp hai cách đăng nhập vào một tài khoản).
- Ghi `audit_logs` với `action = "login_google"`.

### 2.4 `POST /api/auth/refresh` — Làm mới access token
**Mục đích:** lấy access token mới khi cái cũ hết hạn, không bắt user đăng nhập lại.

Request: `{ "refresh_token": "d9f8a7..." }` → Response `200`: `{ "access_token": "...", "expires_in": 1800 }`
**Lỗi:** `401 UNAUTHENTICATED` (token sai, hết hạn, hoặc `revoked = true`).

### 2.5 `POST /api/auth/logout` — Đăng xuất
**Mục đích:** thu hồi refresh token. Request: `{ "refresh_token": "..." }` → Response `204` (không nội dung).
**Ghi chú:** đặt `refresh_tokens.revoked = true`. Client xoá token khỏi bộ nhớ.

### 2.6 `GET /api/auth/me` — Thông tin tài khoản hiện tại
**Mục đích:** app khởi động lấy lại thông tin user từ token. Response `200`:
```json
{ "id": "3f2a...", "email": "user@example.com", "role": "user",
  "auth_provider": "local", "created_at": "2026-09-08T10:30:00Z" }
```
**Ghi chú:** `auth_provider` là trường **bắt buộc** trong response — Flutter dựa vào đây để quyết định hiện hay ẩn mục "Đổi mật khẩu" ở màn Profile.

### 2.7 `PATCH /api/auth/password` — Đổi mật khẩu
Request: `{ "current_password": "...", "new_password": "..." }` → `204`.
**Lỗi:** `401 INVALID_CREDENTIALS` (mật khẩu hiện tại sai).
**Ghi chú:** sau khi đổi, thu hồi toàn bộ refresh token của user (buộc đăng nhập lại trên mọi thiết bị) — thực hành bảo mật chuẩn.

**CHỈ áp dụng cho tài khoản `auth_provider = 'local'`.** Tài khoản đăng nhập bằng Google **không có mật khẩu cục bộ** (`password_hash = NULL`) nên không có gì để đổi — mật khẩu do Google quản lý. Backend trả `409 WRONG_AUTH_PROVIDER` nếu gọi endpoint này với tài khoản Google. **Phía Flutter:** màn Profile phải **ẩn mục "Đổi mật khẩu"** khi `user.auth_provider = 'google'`, thay bằng dòng chữ *"Bạn đang đăng nhập bằng Google"*.

### 2.8 `DELETE /api/auth/me` — Xoá tài khoản
**Mục đích:** user tự xoá tài khoản. Response `204`.
**Ghi chú quan trọng:** nhờ `ON DELETE CASCADE` trong ERD, xoá `users` sẽ tự động xoá `refresh_tokens`, `analysis_sessions` và `analysis_history` của người đó. `analysis_stats` **không bị ảnh hưởng** vì vốn đã ẩn danh, không có FK. Đây là điểm mạnh về quyền riêng tư khi bảo vệ.

---

## PHẦN 3 — NHÓM CONTRACT (Tải lên & trích xuất văn bản)
**Bảng liên quan:** `analysis_sessions` · **Phục vụ:** FR01, FR02 · **Client:** Flutter

> Nhóm này thực hiện **luồng theo phiên**: upload (đã gồm trích xuất/OCR) → (user sửa text nếu cần) → analyze. Văn bản nằm tạm ở `analysis_sessions.working_text`, và bị xoá theo TTL (NFR03). **Không lưu file gốc** — file chỉ tồn tại trong bộ nhớ đúng một request.

### 3.1 `POST /api/contracts/upload` — Tải lên / chụp hợp đồng **và trích xuất văn bản**
**Mục đích (FR01 + FR02):** nhận file, **trích xuất văn bản ngay trong cùng request**, tạo phiên phân tích.
**Content-Type:** `multipart/form-data` · **Client:** Flutter

Request:
```
file: <contract.pdf | contract.docx | photo.jpg>
contract_type: "labor" | "lease"        (BẮT BUỘC)
upload_source: "file" | "photo_scan"   (tùy chọn, mặc định "file")
```
Response `201`:
```json
{
  "session_id": "9c1e...",
  "filename": "hopdong_thuviec.pdf",
  "extraction_method": "pdf",
  "contract_type": "labor",
  "text": "HỢP ĐỒNG LAO ĐỘNG\nĐiều 1. Công việc...\nĐiều 3. Thời gian thử việc là 90 ngày...",
  "ocr_confidence": null,
  "status": "extracted",
  "expires_at": "2026-09-09T10:30:00Z"
}
```
**Lỗi:** `413 FILE_TOO_LARGE`, `415 UNSUPPORTED_FILE_TYPE`, `422 EXTRACTION_FAILED`, `400 VALIDATION_ERROR`.

Flutter gửi `photo_scan` khi tải một ảnh chụp hoặc PDF do app ghép từ ảnh. Backend nhận PDF quét có từ 1 đến 12 trang ảnh. Giới hạn 10 MB áp dụng cho `file`. Flutter cũng kiểm tra từng tệp nguồn được chọn qua Choose file trước khi ghép ảnh.

**Ghi chú thiết kế — vì sao gộp upload và extract:**
- Nếu tách hai request, backend phải **giữ file gốc** ở đâu đó giữa hai lời gọi (thư mục tạm / object storage) và phải quản lý vòng đời file đó. Gộp lại thì file chỉ tồn tại trong bộ nhớ đúng một request rồi biến mất — **đơn giản hơn và sạch hơn về quyền riêng tư (NFR03)**.
- Đổi lại app chờ lâu hơn ở bước này (vì có OCR). Nếu file ảnh lớn, hiển thị vòng chờ rõ ràng.
- `extraction_method`: `"pdf"` | `"docx"` | `"ocr"`.
- `ocr_confidence`: **`number | null`** — chỉ số do `OCRService` tự chuẩn hoá; nếu OCR engine không cung cấp thì trả `null`. Client **không được** giả định luôn có giá trị.
- `contract_type` **bắt buộc** — user chọn "Hợp đồng lao động" hoặc "Hợp đồng thuê nhà" trước khi tải lên. *Vì sao không auto-detect:* tự đoán loại hợp đồng là thêm một bài toán AI nữa, tăng rủi ro không cần thiết ở MVP.

### 3.2 `GET /api/contracts/{session_id}` — Lấy lại trạng thái phiên
**Mục đích:** app bị tắt/mất state sau khi upload thì lấy lại được văn bản đang xử lý, không phải tải lên lần nữa.
Response `200`:
```json
{
  "session_id": "9c1e...",
  "contract_type": "labor",
  "status": "extracted",
  "text": "...",
  "created_at": "2026-09-08T10:30:00Z",
  "expires_at": "2026-09-09T10:30:00Z"
}
```
**Lỗi:** `404 NOT_FOUND`, `410 SESSION_EXPIRED`, `403 FORBIDDEN`.

### 3.3 `PUT /api/contracts/{session_id}/text` — User sửa lại văn bản OCR
**Mục đích (FR02):** cho user chỉnh sửa text sai do OCR trước khi phân tích — bám đúng giải pháp giảm rủi ro OCR trong proposal.

Request: `{ "text": "văn bản đã được user sửa lại..." }` → Response `200`:
```json
{ "session_id": "9c1e...", "text": "...", "status": "extracted", "updated_at": "..." }
```
**Lỗi:** `404 NOT_FOUND`, `410 SESSION_EXPIRED`, `409 INVALID_STATE` (đang `analyzing`/`completed` thì không cho sửa).
**Ghi chú:** ghi đè `working_text`. *Vì sao cần:* OCR tiếng Việt dễ sai dấu; phân tích trên text sai thì cả pipeline sai theo. Đây là "van an toàn" do con người kiểm soát.

### 3.4 `DELETE /api/contracts/{session_id}` — Huỷ phiên
**Mục đích:** user đổi ý, xoá ngay dữ liệu thay vì đợi TTL. Response `204`.
**Lỗi:** `409 INVALID_STATE` khi `status = analyzing` — **không cho xoá lúc đang phân tích**, vì worker Celery còn đang chạy và sẽ lỗi khoá ngoại khi ghi vào session đã bị xoá.
**Ghi chú:** xoá `analysis_sessions` → **cascade** xoá `analysis_clauses`, `clause_citations`. Hỗ trợ trực tiếp NFR03.

---

## PHẦN 3B — NHÓM CONTRACT GENERATION (Tạo hợp đồng từ template)
**Bảng liên quan:** `analysis_sessions` (`source_type='generated'`) · **Client:** Flutter
**Trạng thái:** tính năng **sau MVP**, cắt được nếu trễ tiến độ.

> **Ý tưởng cốt lõi:** phục vụ nhóm người dùng **chưa có hợp đồng**. User chọn mẫu → điền form → backend **render tất định** (thay chỗ trống bằng dữ liệu, **không dùng LLM**) → tạo luôn một `analysis_sessions` với `working_text`. Từ đó **dùng chung toàn bộ luồng cũ**: Review/Edit → (Export draft **hoặc** Analyze) → Report → Chat.
>
> **Điểm thiết kế quan trọng:** sau khi render, backend **không cần phân biệt** văn bản đến từ OCR hay từ template — cả hai đều chỉ là `working_text`. Nhờ vậy gần như không phải sửa gì ở nhóm Analysis.

### 3B.1 `GET /api/contract-templates` — Danh sách mẫu hợp đồng
**Mục đích:** Flutter hiển thị các mẫu có sẵn và **biết cần hiện form gì**.
Query: `?contract_type=labor` (lọc tuỳ chọn)
Response `200`:
```json
{
  "items": [
    {
      "id": "tpl_labor_basic",
      "name": "Hợp đồng lao động (cơ bản)",
      "contract_type": "labor",
      "description": "Mẫu hợp đồng lao động xác định thời hạn, dùng cho SME.",
      "fields": [
        { "key": "employer_name", "label": "Tên người sử dụng lao động", "type": "text", "required": true },
        { "key": "employee_name", "label": "Tên người lao động", "type": "text", "required": true },
        { "key": "salary", "label": "Mức lương (VNĐ/tháng)", "type": "number", "required": true },
        { "key": "probation_days", "label": "Số ngày thử việc", "type": "number", "required": false }
      ]
    }
  ]
}
```
**Enum bắt buộc cho `fields[].type`** — Flutter dựa vào đây để vẽ đúng ô nhập, **không được tự thêm loại mới** nếu chưa cập nhật tài liệu:

| `type` | Flutter hiển thị | Kiểu dữ liệu gửi lên trong `data` | Thuộc tính kèm theo |
|---|---|---|---|
| `text` | Ô nhập một dòng | string | `max_length` (tuỳ chọn) |
| `number` | Ô nhập số | number | `min`, `max` (tuỳ chọn) |
| `date` | Bộ chọn ngày | string `YYYY-MM-DD` | — |
| `select` | Danh sách chọn | string (một trong `options[].value`) | **`options` bắt buộc** |

Ví dụ trường `select`:
```json
{ "key": "contract_term", "label": "Loại thời hạn", "type": "select", "required": true,
  "options": [ { "value": "fixed", "label": "Xác định thời hạn" },
               { "value": "indefinite", "label": "Không xác định thời hạn" } ] }
```

**Ghi chú:** `fields` là **mô tả form** để Flutter dựng giao diện động — thêm mẫu mới không cần sửa app. Ở MVP, template lưu dạng **file trong mã nguồn backend** (`templates/labor_contract.txt`), chưa cần bảng `contract_templates` trong database; chỉ thêm bảng đó khi muốn admin quản lý mẫu qua dashboard.

### 3B.2 `POST /api/contracts/generate` — Tạo hợp đồng từ mẫu
**Mục đích:** render hợp đồng từ template + dữ liệu user nhập, tạo phiên để xử lý tiếp.

Request:
```json
{
  "template_id": "tpl_labor_basic",
  "contract_type": "labor",
  "data": {
    "employer_name": "Công ty TNHH ABC",
    "employee_name": "Nguyễn Văn A",
    "salary": 15000000,
    "probation_days": 60
  }
}
```
Response `201` — **cố ý trả về đúng khuôn giống `POST /contracts/upload`**:
```json
{
  "session_id": "9c1e...",
  "contract_type": "labor",
  "source_type": "generated",
  "status": "extracted",
  "text": "HỢP ĐỒNG LAO ĐỘNG\n...\nĐiều 2. Mức lương\nMức lương là 15.000.000 VNĐ/tháng.\n...",
  "expires_at": "2026-09-09T10:30:00Z"
}
```
**Lỗi:** `404 TEMPLATE_NOT_FOUND`, `400 VALIDATION_ERROR` (thiếu trường bắt buộc).

**Ghi chú thiết kế:**
- **Không dùng LLM ở bước này.** Chỉ là thay chỗ trống: `{{salary}}` → `15.000.000`. Tất định, không có rủi ro "ảo giác", không tốn chi phí API. *Vì sao quan trọng:* tính năng tạo hợp đồng vì thế **không** làm tăng rủi ro pháp lý như việc để AI tự soạn thảo.
- **Trả cùng khuôn với `upload`** để màn Review/Edit của Flutter **dùng chung**, app không cần biết văn bản đến từ đâu.
- Ghi `source_type = 'generated'` vào session để sau thống kê được tỉ lệ dùng tính năng này.

### 3B.3 `GET /api/contracts/{session_id}/export` — Xuất bản nháp (chưa cần phân tích)
**Mục đích:** cho user **tải hợp đồng về ngay** sau khi tạo/sửa, **không bắt buộc** phải chạy phân tích trước.
Query: `?format=pdf|docx` (mặc định `pdf`)
Response `200`, `Content-Type: application/pdf` hoặc `...wordprocessingml.document`.

**Ghi chú:** đây là điểm khác biệt so với `GET /analysis/{session_id}/report` (báo cáo **rủi ro**, chỉ có sau khi phân tích). Sau bước Review/Edit, Flutter hiển thị **hai nút song song**: *"Xuất hợp đồng"* (gọi endpoint này) và *"Kiểm tra rủi ro"* (gọi `analyze`). Tên file nên phân biệt rõ, ví dụ `HopDongLaoDong_Draft.pdf` và `HopDongLaoDong_DaRaSoat.pdf`.
**Lưu ý pháp lý:** **không** đặt tên hay nhãn kiểu "hợp đồng hợp pháp"/"đã được pháp luật xác nhận"; chỉ dùng "bản nháp" và "bản đã rà soát bằng LexGuard".

---

## PHẦN 4 — NHÓM ANALYSIS (Phân tích & kết quả)
**Bảng liên quan:** `analysis_sessions`, `analysis_clauses`, `clause_citations`, `legal_chunks`, `analysis_stats`, `analysis_history` · **Phục vụ:** FR03–FR07 · **Client:** Flutter

> Đây là **trái tim** của hệ thống. Endpoint `analyze` khởi động pipeline: tách điều khoản (regex → LLM) → **truy xuất luật bằng GraphRAG (FAISS tìm ngữ nghĩa + Neo4j tìm quan hệ, gộp lại ưu tiên đồ thị)** → LLM đánh giá → **kiểm chứng trích dẫn** → sinh báo cáo. Vì có thể mất >60s, xử lý qua **Celery + Redis** theo cơ chế bất đồng bộ. Toàn nhóm dùng `session_id` làm ID (không có `analysis_id` riêng).

### 4.1 `POST /api/contracts/{session_id}/analyze` — Bắt đầu phân tích
**Mục đích (FR03–FR06):** đưa việc phân tích vào hàng đợi và trả về ngay, không để app chờ treo.

Request (tuỳ chọn): `{ "label": "HĐ thuê mặt bằng quận 1" }`
Response `202 Accepted`:
```json
{ "session_id": "9c1e...", "status": "analyzing" }
```
**Lỗi:** `409 INVALID_STATE` (chỉ chấp nhận `status` = `extracted` hoặc `failed`; đang `analyzing`/đã `completed` → chặn bấm hai lần), `410 SESSION_EXPIRED`, `404 NOT_FOUND`.

**Thử lại sau khi thất bại:** nếu lần phân tích trước lỗi (`status = failed`), gọi lại chính endpoint này trên cùng `session_id` để chạy lại — văn bản đã sửa OCR vẫn giữ nguyên. Backend xoá kết quả dở dang của lần trước rồi mới chạy lại.

**Ghi chú thiết kế:**
- Trả **202** vì công việc chưa xong — đúng chuẩn REST cho tác vụ bất đồng bộ (Celery + Redis).
- **Không trả `503 LLM_SERVICE_UNAVAILABLE` ở đây.** Tại thời điểm nhận request, worker chưa gọi LLM nên backend chưa biết LLM sống hay chết. Lỗi LLM sẽ xuất hiện sau, qua `status: "failed"` ở endpoint 4.2.
- **Không trả `estimated_seconds`** — không có cơ sở dữ liệu nào để tính con số này ở MVP.
- `label` nếu có sẽ được lưu vào `analysis_history.label` khi hoàn tất.
- Ghi `analysis_started_at` vào session để sau tính `processing_time_ms`.

### 4.2 `GET /api/analysis/{session_id}` — Lấy trạng thái & kết quả
**Mục đích (FR05–FR06):** endpoint quan trọng nhất — app gọi định kỳ (polling mỗi 2–3s) đến khi `status = "completed"` hoặc `"failed"`.

**Khi đang chạy** — Response `200`:
```json
{ "session_id": "9c1e...", "status": "analyzing" }
```

**Khi thất bại** — Response `200` (không phải lỗi HTTP, vì request này thành công):
```json
{
  "session_id": "9c1e...",
  "status": "failed",
  "error": {
    "code": "LLM_SERVICE_UNAVAILABLE",
    "message": "Dịch vụ phân tích tạm thời không khả dụng. Vui lòng thử lại."
  }
}
```

**Khi hoàn tất** — Response `200` (**API Response Schema** — xem mục 4.2.1 để phân biệt với LLM schema):
```json
{
  "session_id": "9c1e...",
  "contract_type": "labor",
  "status": "completed",
  "summary": { "total_clauses": 8, "high": 2, "medium": 1, "low": 4, "insufficient": 1 },
  "processing_time_ms": 38500,
  "clauses": [
    {
      "clause_id": "f7162e5e-7c34-4dd7-91ac-3a1b2c4d5e6f",
      "clause_no": 3,
      "content": "Thời gian thử việc của người lao động là 90 ngày.",
      "assessment_status": "ASSESSED",
      "risk_level": "HIGH",
      "is_violation": true,
      "reason": "Thời gian thử việc vượt quá giới hạn pháp luật cho phép.",
      "confidence": 0.86,
      "citations": [
        {
          "legal_chunk_id": "c4d5e6f7-...",
          "law": "Bộ luật Lao động 2019",
          "article": "Điều 25",
          "article_title": "Thời gian thử việc",
          "quote": "Thời gian thử việc không quá 60 ngày đối với công việc..."
        }
      ]
    },
    {
      "clause_id": "a1b2c3d4-...",
      "clause_no": 7,
      "content": "Hai bên thoả thuận về các nội dung khác theo phụ lục.",
      "assessment_status": "INSUFFICIENT_EVIDENCE",
      "risk_level": null,
      "is_violation": null,
      "reason": "Không đủ căn cứ để đánh giá điều khoản này.",
      "confidence": null,
      "citations": []
    }
  ]
}
```
**Lỗi:** `404 NOT_FOUND`, `410 SESSION_EXPIRED`, `403 FORBIDDEN` (không phải chủ sở hữu).

**Ghi chú thiết kế — bốn điểm then chốt:**

1. **`clause_id` là UUID, `clause_no` là số điều khoản.** Hai thứ khác nhau: `clause_id` = `analysis_clauses.id` trong database (máy dùng để tham chiếu, ví dụ gọi API theo từng điều khoản sau này); `clause_no` = "Điều 3" mà user nhìn thấy. **Không được dùng lẫn.**

2. **`assessment_status` tách "không đủ căn cứ" khỏi "rủi ro thấp".** Khi `INSUFFICIENT_EVIDENCE`, các trường `risk_level`, `is_violation`, `confidence` đều là `null` và `citations` rỗng. *Vì sao quan trọng:* "AI đánh giá là an toàn" **khác hoàn toàn** "AI không biết". Gộp chung sẽ làm sai lệch cả báo cáo cho user lẫn chỉ số đánh giá của nhóm. Trong `summary` cũng có nhóm `insufficient` riêng.

3. **Không có `full_content` trong citation.** Response chỉ chứa `quote` (đoạn trích ngắn để hiển thị). Muốn xem toàn văn điều luật, client gọi riêng `GET /api/legal-chunks/{legal_chunk_id}` khi user bấm "Xem toàn văn". *Vì sao:* giữ response nhẹ, tránh gửi hàng nghìn ký tự luật cho mọi citation.

4. **Không có `progress`.** Ở MVP chỉ trả `status`. Nếu sau này muốn có, phải lưu tiến độ ở Redis (vd `processed/total` do worker cập nhật) — database không có chỗ cho nó.

**`processing_time_ms`** được tính từ `analysis_sessions.completed_at - analysis_started_at` (hai cột đã có trong ERD), nên `GET` lại nhiều lần vẫn ra cùng một giá trị.

### 4.2.1 Phân biệt **LLM Output Schema** và **API Response Schema** (rất quan trọng)

Đây là hai schema **khác nhau**, không được coi là một. LLM **không** được sinh ra ID database hay nội dung luật.

**Bước 0 — Truy xuất luật bằng GraphRAG** (nằm trong backend, LLM không thấy bước này):
```
Điều khoản hợp đồng
        │
   ┌────┴────┐
   ↓         ↓
 FAISS      Neo4j
(ngữ nghĩa) (quan hệ)
   │         │
   └────┬────┘
        ↓
Gộp + loại trùng, ưu tiên kết quả từ đồ thị
        ↓
Lấy nội dung gốc từ legal_chunks qua chunk_id
```

**Bước 1 — Backend đưa ngữ cảnh cho LLM.** Backend gửi kèm danh sách điều luật, mỗi cái có một `source_id` (chính là `legal_chunks.id`):
```json
{
  "clause": "Thời gian thử việc của người lao động là 90 ngày.",
  "legal_context": [
    { "source_id": "c4d5e6f7-...", "article": "Điều 25",
      "content": "Thời gian thử việc không quá 60 ngày...",
      "retrieval_method": "vector" },

    { "source_id": "b2c3d4e5-...", "article": "Điều 24",
      "content": "...",
      "retrieval_method": "graph", "via_relation": "REFERENCES", "expanded_from": "c4d5e6f7-..." }
  ]
}
```
> **Hai trường `retrieval_method` và `via_relation` là để ghi log và làm thí nghiệm, KHÔNG phải để LLM đọc.** Chúng giúp nhóm tách được "kết quả nhờ vector" với "kết quả nhờ đồ thị" khi so sánh hiệu quả hai cách. LLM vẫn chỉ quan tâm `source_id`, `article`, `content` như cũ.

**Bước 2 — LLM Output Schema (LLM chỉ được trả đúng thế này):**
```json
{
  "assessment_status": "ASSESSED",
  "risk_level": "HIGH",
  "is_violation": true,
  "reason": "Thời gian thử việc vượt quá giới hạn pháp luật cho phép.",
  "confidence": 0.86,
  "citations": [ { "source_id": "c4d5e6f7-..." } ]
}
```
LLM **chỉ chọn `source_id`** từ danh sách đã được cung cấp — không tự viết tên luật, số điều hay nội dung.

**Bước 3 — Backend kiểm chứng & làm giàu dữ liệu.** Backend kiểm tra mỗi `source_id` có nằm trong danh sách `legal_context` đã gửi hay không:
- **Có** → join `legal_chunks` + `legal_documents` để tự điền `law`, `article`, `article_title`, `quote` → ghi vào `clause_citations` kèm `legal_chunk_id`.
- **Không** (LLM bịa ID) → **loại bỏ citation đó**. Nếu điều khoản không còn citation hợp lệ nào → đặt `assessment_status = "INSUFFICIENT_EVIDENCE"`, `risk_level = null`.

**Vì sao thiết kế như vậy:** LLM chỉ được **chọn** trong tập hợp đóng (các `source_id` backend đã đưa) chứ không được **sáng tác** — đây là cách chống "ảo giác" mạnh hơn hẳn so với để LLM tự ghi "theo Điều 123..." rồi mới đi kiểm tra. Đồng thời tên luật và nội dung trích dẫn luôn lấy từ database, nên luôn chính xác.

### 4.3 `GET /api/analysis/{session_id}/report` — Xuất báo cáo PDF
**Mục đích (FR07):** tải/chia sẻ báo cáo. Response `200` với `Content-Type: application/pdf` (hoặc trả link tải tạm có hạn).
**Ghi chú:** PDF phải in kèm khuyến cáo *"Công cụ tham khảo, không thay thế luật sư"* (NFR06).

### 4.4 `GET /api/legal-chunks/{chunk_id}` — Xem toàn văn một điều luật
**Mục đích:** khi user bấm vào trích dẫn "Điều 25 – BLLĐ 2019" để đọc điều luật gốc — kể cả sau khi phiên phân tích đã hết hạn.
Response `200`:
```json
{
  "id": "c4d5...",
  "law": "Bộ luật Lao động 2019",
  "law_type": "labor",
  "chapter": "Chương III",
  "article_number": "Điều 25",
  "title": "Thời gian thử việc",
  "content": "Điều 25. Thời gian thử việc\n1. Thời gian thử việc do hai bên thoả thuận...",
  "effective_date": "2021-01-01",
  "source": "https://..."
}
```
**Xác thực:** **cần** access token (`Authorization: Bearer`). *Vì sao:* dù văn bản luật là dữ liệu công khai, để endpoint mở tự do sẽ bị lạm dụng làm API tra luật miễn phí và tốn tài nguyên. Đây là quyết định đã chốt — client luôn gửi token.
**Ghi chú:** đọc `legal_chunks` join `legal_documents`. Dữ liệu tồn tại lâu dài, không bị xoá theo TTL — nên user vẫn xem lại được điều luật kể cả sau khi phiên phân tích đã hết hạn.

---

## PHẦN 4B — NHÓM CHAT (Hỏi thêm về một điều khoản)
**Bảng liên quan:** `analysis_messages`, `analysis_clauses`, `legal_chunks` · **Client:** Flutter
**Trạng thái:** tính năng **sau MVP**, cắt được nếu trễ tiến độ. **Chỉ bắt tay khi RAG lõi đã đạt chỉ số mục tiêu** (khoảng cuối Sprint 4) — vì chat dựa trên chính RAG đó, retrieval sai thì chat cũng sai.

> **Đây KHÔNG phải chatbot chung chung.** Nó là *"hỏi thêm về điều khoản vừa được phân tích"*. User xem báo cáo → bấm vào một điều khoản → nút **"Hỏi thêm về điều khoản này"**. Phạm vi hẹp giúp kiểm soát được ngữ cảnh, chi phí và rủi ro. **Không** đặt nút "Chat với LexGuard" ở màn hình chính — chat toàn cục sẽ khiến user hỏi về ly hôn, thuế, hình sự... và phạm vi bung ra ngoài tầm kiểm soát.

### 4B.1 `POST /api/analysis/{session_id}/clauses/{clause_id}/chat` — Gửi câu hỏi
Request:
```json
{ "message": "Nếu thời gian thử việc đổi thành 60 ngày thì sao?" }
```
Response `200`:
```json
{
  "message_id": "m3a4...",
  "answer_status": "ANSWERED",
  "answer": "Với thời gian thử việc 60 ngày, điều khoản sẽ phù hợp với quy định...",
  "citations": [
    { "legal_chunk_id": "c4d5...", "law": "Bộ luật Lao động 2019",
      "article": "Điều 25", "quote": "Thời gian thử việc không quá 60 ngày..." }
  ],
  "remaining_questions": 17
}
```
Khi không đủ căn cứ hoặc ngoài phạm vi:
```json
{ "answer_status": "INSUFFICIENT_EVIDENCE",
  "answer": "Không đủ căn cứ trong kho luật để trả lời câu hỏi này.", "citations": [] }
```
```json
{ "answer_status": "OUT_OF_SCOPE",
  "answer": "Câu hỏi này nằm ngoài phạm vi rà soát hợp đồng của LexGuard.", "citations": [] }
```
**Lỗi:** `404 NOT_FOUND`, `410 SESSION_EXPIRED`, `403 FORBIDDEN`, `409 INVALID_STATE` (phiên chưa `completed`), **`429 CHAT_LIMIT_EXCEEDED`**.

**Cách backend xử lý một câu hỏi (5 bước):**
1. **Dựng ngữ cảnh** từ `session_id + clause_id`: lấy nội dung điều khoản và kết quả phân tích của nó. Nhờ vậy LLM không phải đoán "điều này" là gì.
2. **Lấy 3–5 tin nhắn gần nhất** trong thread (không lấy toàn bộ lịch sử — tốn token vô ích).
3. **Chạy lại RAG** với truy vấn ghép từ *nội dung điều khoản + câu hỏi mới*. *Vì sao chạy lại mỗi lần:* câu hỏi mới có thể cần điều luật khác với lần phân tích đầu; tái dùng luật cũ dễ thiếu căn cứ.
4. **Gọi LLM** với prompt có `CURRENT_CLAUSE` + `PREVIOUS_ANALYSIS` + `RECENT_CHAT` + `LEGAL_CONTEXT` (kèm `source_id`) + `USER_QUESTION`.
5. **Kiểm chứng citation** giống hệt Analysis: `source_id` không nằm trong `LEGAL_CONTEXT` → loại; hết citation hợp lệ → `INSUFFICIENT_EVIDENCE`. Sau đó mới lưu tin nhắn `assistant`.

**LLM Output Schema cho chat** (LLM chỉ được trả đúng thế này):
```json
{
  "answer_status": "ANSWERED",
  "answer": "Dựa trên các căn cứ được cung cấp...",
  "citations": [ { "source_id": "c4d5..." } ]
}
```
Enum `answer_status`: `ANSWERED` | `INSUFFICIENT_EVIDENCE` | `OUT_OF_SCOPE`. Backend lại tự điền `law`/`article`/`quote` từ database — **không dùng chữ do LLM sinh**, giống nguyên tắc ở mục 4.2.1.

**Giới hạn bắt buộc (`remaining_questions`):** mỗi phiên giới hạn **20 câu hỏi**. *Vì sao:* Analysis có số lần gọi LLM **hữu hạn** (bằng số điều khoản), nhưng chat thì **vô hạn** — một user có thể hỏi hàng trăm câu, chi phí API bị đội lên không kiểm soát. Vượt giới hạn → `429 CHAT_LIMIT_EXCEEDED`.

**Kiểm soát phạm vi (scope):** trước hoặc trong lúc gọi LLM, phân loại câu hỏi `IN_SCOPE` / `OUT_OF_SCOPE`. Phạm vi nên hiểu là *"liên quan tới hợp đồng hiện tại hoặc quyền/nghĩa vụ phát sinh trực tiếp từ nó"* — **không** cứng nhắc kiểu "phải nhắc đúng chữ trong điều khoản". Ví dụ "Nếu công ty không trả lương thì sao?" tuy không nhắc điều khoản nhưng vẫn trong phạm vi hợp đồng lao động.

### 4B.2 `GET /api/analysis/{session_id}/clauses/{clause_id}/messages` — Khôi phục hội thoại
**Mục đích:** app đóng rồi mở lại, dựng lại màn chat (miễn là phiên chưa hết hạn).
Query: `?page=1&page_size=20` (hội thoại dài sẽ được phân trang; mặc định trả trang mới nhất)
Response `200`:
```json
{
  "session_id": "9c1e...",
  "clause_id": "f716...",
  "remaining_questions": 17,
  "page": 1, "page_size": 20, "total": 6,
  "items": [
    { "id": "m1...", "role": "user", "content": "Tại sao điều này HIGH?", "created_at": "..." },
    { "id": "m2...", "role": "assistant", "content": "Vì thời gian thử việc...",
      "answer_status": "ANSWERED",
      "citations": [ { "legal_chunk_id": "c4d5...", "law": "...", "article": "Điều 25", "quote": "..." } ],
      "created_at": "..." }
  ]
}
```
**Ghi chú:** trích dẫn khôi phục được nhờ cột `citation_chunk_ids` (JSONB) trong `analysis_messages` — nếu không lưu, câu trả lời cũ sẽ mất hết căn cứ khi mở lại, gây bất nhất.

### 4B.3 Ghi chú về đánh giá
Chat **không nằm trong phạm vi đo Precision/Recall/F1** đã cam kết trong proposal. Lý do: phân loại rủi ro có đáp án đúng/sai rõ ràng nên đo được; còn "câu trả lời chat có đúng không" **không có đáp án chuẩn duy nhất**. Nếu muốn đánh giá chat, dùng chỉ số riêng: **tỉ lệ câu trả lời có citation hợp lệ** và **tỉ lệ phân loại `OUT_OF_SCOPE` chính xác**.

---

## PHẦN 5 — NHÓM HISTORY (Lịch sử phân tích của user)
**Bảng liên quan:** `analysis_history` · **Client:** Flutter

> Nhóm này phục vụ màn "Lịch sử": hiện lại các lần đã phân tích với **tên riêng do user đặt**, ngày, loại hợp đồng và số lượng theo mức rủi ro — **không hiện lại nội dung hợp đồng** (đúng NFR03).

### 5.1 `GET /api/history` — Danh sách lịch sử
**Query:** `?page=1&page_size=20&contract_type=labor` (lọc tuỳ chọn)
Response `200`:
```json
{
  "items": [
    {
      "id": "h1a2...",
      "label": "HĐ thuê mặt bằng quận 1",
      "contract_type": "lease",
      "risk_high_count": 2,
      "risk_medium_count": 1,
      "risk_low_count": 4,
      "insufficient_count": 1,
      "created_at": "2026-09-08T10:30:00Z"
    }
  ],
  "page": 1, "page_size": 20, "total": 7
}
```
**Ghi chú:** backend **chỉ trả lịch sử của user trong token**. Nếu `label` trống, client tự hiển thị mặc định dạng "08/09/2026 — Hợp đồng lao động".

### 5.2 `PATCH /api/history/{id}` — Đặt/sửa tên riêng
**Mục đích:** cho user gõ nhãn dễ nhớ.
Request: `{ "label": "HĐ thuê mặt bằng quận 1" }` → Response `200` (trả về bản ghi đã cập nhật).
**Lỗi:** `403 FORBIDDEN` (không phải của mình), `404 NOT_FOUND`, `400 VALIDATION_ERROR` (label > 255 ký tự).

### 5.3 `DELETE /api/history/{id}` — Xoá một dòng lịch sử
Response `204`. **Ghi chú:** user có quyền xoá lịch sử của mình — tôn trọng quyền kiểm soát dữ liệu cá nhân.

### 5.4 `GET /api/history/summary` — Tổng quan cá nhân
**Mục đích:** vẽ biểu đồ nhỏ "bạn đã phân tích bao nhiêu hợp đồng, bao nhiêu rủi ro cao".
Response `200`:
```json
{ "total_analyses": 7, "total_high": 12, "total_medium": 9, "total_low": 31,
  "total_insufficient": 5,
  "by_contract_type": { "labor": 4, "lease": 3 } }
```

---

## PHẦN 6 — NHÓM ADMIN (Dashboard quản trị)
**Bảng liên quan:** `users`, `legal_documents`, `legal_chunks`, `analysis_stats`, `audit_logs` · **Phục vụ:** FR08 · **Client:** Next.js
**Yêu cầu quyền:** `role = 'admin'`, ngược lại trả `403 FORBIDDEN`.

### 6.1 Quản lý người dùng

**`GET /api/admin/users`** — danh sách user, phân trang, tìm kiếm `?search=email`.
```json
{ "items": [ { "id": "...", "email": "...", "role": "user", "is_active": true,
               "created_at": "...", "analysis_count": 7 } ],
  "page": 1, "page_size": 20, "total": 153 }
```

**`PATCH /api/admin/users/{id}`** — khoá/mở tài khoản hoặc đổi vai trò.
Request: `{ "is_active": false }` hoặc `{ "role": "admin" }` → `200`.
*Vì sao dùng `is_active` thay vì xoá:* khoá tài khoản giữ được dữ liệu và nhật ký, có thể mở lại — an toàn hơn xoá vĩnh viễn.

**`DELETE /api/admin/users/{id}`** — xoá tài khoản (cascade như mục 2.7). `204`.

### 6.2 Quản lý kho luật (RAG)

**`GET /api/admin/legal-documents`** — danh sách văn bản luật đã nạp.
```json
{ "items": [ { "id": "...", "title": "Bộ luật Lao động 2019", "law_type": "labor",
               "version": "45/2019/QH14", "effective_date": "2021-01-01",
               "chunk_count": 220 } ] }
```

**`POST /api/admin/legal-documents`** — thêm văn bản luật mới.
Request:
```json
{ "title": "Bộ luật Lao động 2019", "law_type": "labor",
  "version": "45/2019/QH14", "effective_date": "2021-01-01", "source": "https://..." }
```
Response `201`. **Ghi chú:** chỉ tạo bản ghi `legal_documents`; việc nạp từng Điều làm ở endpoint dưới.

**`POST /api/admin/legal-documents/{id}/chunks`** — nạp các Điều luật và **dựng cả hai chỉ mục tìm kiếm**.
Request:
```json
{ "chunks": [
    { "chapter": "Chương III", "article_number": "Điều 25",
      "title": "Thời gian thử việc", "content": "Điều 25. Thời gian thử việc\n1. ..." }
] }
```
Response `202`:
```json
{ "job_id": "job_88f...", "status": "processing", "total_chunks": 220 }
```
**Ghi chú — endpoint này làm 3 việc, chạy nền qua Celery:**
1. **Lưu nội dung gốc** vào `legal_chunks` (PostgreSQL) — nguồn dữ liệu đáng tin cậy.
2. **Dựng chỉ mục ngữ nghĩa:** sinh embedding cho từng Điều bằng mô hình `all-MiniLM-L6-v2` (chạy tại máy, miễn phí) → ghi vào chỉ mục **FAISS** (file `.faiss` + `.pickle`), kèm `chunk_id` để tra ngược.
3. **Dựng chỉ mục quan hệ:** dùng regex bắt các dẫn chiếu trong nội dung (mẫu `Điều\s+\d+`) → **đối chiếu PostgreSQL xem Điều được nhắc có tồn tại thật không** → tạo node `(:Article {chunk_id})` và quan hệ `REFERENCES`, `PART_OF` trong **Neo4j**.

> **Vì sao trả `202` chứ không phải `200`:** nạp vài trăm Điều luật, sinh embedding và dựng đồ thị là việc nặng (có thể vài phút) — trả về ngay kèm `job_id` để admin theo dõi tiến trình, không giữ kết nối chờ.
>
> **Chạy lại được nhiều lần:** vì FAISS và Neo4j chỉ là *chỉ mục dựng từ PostgreSQL*, nếu chỉ mục hỏng hoặc cần dựng lại, gọi lại endpoint này là xong — dữ liệu gốc không bị ảnh hưởng.

**`GET /api/admin/jobs/{job_id}`** — theo dõi tiến trình nạp.
```json
{ "job_id": "job_88f...", "status": "completed", "processed": 220, "total": 220 }
```

**`DELETE /api/admin/legal-documents/{id}`** — xoá văn bản luật (cascade xoá `legal_chunks`). `204`.
**Cảnh báo:** xoá kho luật ảnh hưởng trực tiếp chất lượng RAG — endpoint này nên có xác nhận hai lần ở UI.

**`POST /api/admin/legal-search`** — công cụ test truy xuất GraphRAG (rất hữu ích khi phát triển).
Request: `{ "query": "thời gian thử việc 90 ngày", "top_k": 5 }`
Response `200`:
```json
{
  "results": [
    { "legal_chunk_id": "c4d5...", "article_number": "Điều 25", "title": "Thời gian thử việc",
      "retrieval_method": "vector", "similarity": 0.91 },

    { "legal_chunk_id": "b2c3...", "article_number": "Điều 24", "title": "Nguyên tắc thử việc",
      "retrieval_method": "graph", "via_relation": "REFERENCES", "expanded_from": "c4d5..." }
  ],
  "stats": { "from_vector": 3, "from_graph": 2, "total_after_merge": 5 }
}
```
**Ghi chú:** endpoint này cho phép nhóm AI kiểm tra **riêng từng nguồn** — `retrieval_method` cho biết kết quả đến từ FAISS (`vector`) hay Neo4j (`graph`), và `via_relation`/`expanded_from` cho biết nó được mở rộng từ Điều nào qua quan hệ gì. Nhờ vậy khi làm thí nghiệm so sánh "chỉ vector" với "vector + graph", nhóm tách được đóng góp của từng phần để đưa vào báo cáo.
*Vì sao cần:* cho phép nhóm AI kiểm chứng "retrieval có đúng không" **trước khi** gọi LLM — đúng khuyến nghị trong file hướng dẫn (test bằng CLI/Postman ở Sprint 2).

### 6.3 Thống kê (FR08)

**`GET /api/admin/statistics`** — số liệu tổng hợp **ẩn danh** từ `analysis_stats`.
Query: `?from=2026-09-01&to=2026-09-30`
```json
{
  "total_analyses": 153,
  "risk_distribution": { "high": 48, "medium": 61, "low": 44 },
  "by_contract_type": { "labor": 92, "lease": 61 },
  "top_violations": [
    { "violation_category": "trial_period", "count": 22 },
    { "violation_category": "deposit", "count": 18 },
    { "violation_category": "termination", "count": 15 }
  ]
}
```
**Ghi chú quan trọng — cách tính `total_analyses`:** dùng `COUNT(DISTINCT anonymous_analysis_id)`, **không** dùng `COUNT(*)`. Lý do: một hợp đồng có thể sinh nhiều dòng vi phạm (vd 3 vi phạm → 3 dòng trong `analysis_stats`); nếu đếm `COUNT(*)` sẽ báo 3 lượt phân tích trong khi thực tế chỉ có 1. Cột `anonymous_analysis_id` là UUID ngẫu nhiên nhóm các dòng cùng một lượt, **không** FK tới user/session — nên admin đếm đúng số lượt mà vẫn **không thể** truy ngược ra hợp đồng của ai. Đây là điểm mạnh privacy-by-design cần nhấn khi bảo vệ.

**`GET /api/admin/audit-logs`** — xem nhật ký hệ thống (NFR04), phân trang, lọc theo `user_id`/`action`.

---

## PHẦN 7 — HỆ THỐNG

### 7.1 `GET /api/health` — Kiểm tra sức khoẻ
**Mục đích:** cho cloud/monitoring biết service còn sống; cũng dùng để "đánh thức" server trên gói free trước khi demo.
```json
{ "status": "ok", "version": "1.0.0",
  "dependencies": { "database": "ok", "redis": "ok", "llm_api": "ok" } }
```
**Xác thực:** không cần.

---

## PHẦN 8 — LUỒNG SỬ DỤNG ĐẦY ĐỦ (để Flutter biết gọi theo thứ tự nào)

**Hai đường đưa hợp đồng vào hệ thống (bước 2), sau đó dùng chung:**
```
        ĐÃ CÓ HỢP ĐỒNG                    CHƯA CÓ HỢP ĐỒNG
   POST /contracts/upload            GET  /contract-templates
        (file + OCR)                 POST /contracts/generate
              └──────────┬───────────────────┘
                         ↓
              session_id + text (status=extracted)
                         ↓
                   Review / Edit
                    ┌────┴────┐
                    ↓         ↓
        GET .../export    POST .../analyze
        (xuất bản nháp)   (kiểm tra rủi ro)
```

```
1. POST /auth/login                                    → access_token
2. POST /contracts/upload   (file + contract_type)     → session_id + text (đã OCR)
   HOẶC POST /contracts/generate (template + data)     → session_id + text (đã render)
3. [User xem & sửa text nếu OCR sai]
   PUT  /contracts/{session_id}/text                   → text đã sửa
4. POST /contracts/{session_id}/analyze  (label)       → 202, status=analyzing
5. GET  /analysis/{session_id}   (lặp mỗi 2–3s)        → đến khi completed | failed
6. [Hiển thị báo cáo: tô màu rủi ro; điều khoản INSUFFICIENT_EVIDENCE hiển thị riêng]
7. GET  /legal-chunks/{legal_chunk_id}                 → khi user bấm "Xem toàn văn"
8. GET  /analysis/{session_id}/report                  → tải PDF (tuỳ chọn)
9. GET  /contracts/{session_id}/export                  → xuất bản nháp (không cần analyze)
10. POST /analysis/{session_id}/clauses/{clause_id}/chat → hỏi thêm về điều khoản (sau MVP)
    GET  /analysis/{session_id}/clauses/{clause_id}/messages → khôi phục hội thoại
11. GET  /history                                      → màn Lịch sử
    PATCH /history/{id}              (label)           → đặt tên riêng
```
**Lưu ý:** chỉ dùng **một** ID xuyên suốt là `session_id`. Nếu app khởi động lại và mất state, gọi `GET /contracts/{session_id}` để lấy lại.

**Sơ đồ trạng thái tương ứng:**
```
(upload+extract) ──> extracted ──analyze──> analyzing ──> completed
                                                 └──────> failed
```

---

## PHẦN 9 — BẢNG ĐỐI CHIẾU ENDPOINT ↔ YÊU CẦU ↔ BẢNG DATABASE

| Endpoint | FR/NFR | Bảng chính | Client |
|---|---|---|---|
| `POST /auth/register` | — | users, audit_logs | Flutter |
| `POST /auth/login` | NFR04 | users, refresh_tokens | Flutter, Next.js |
| `POST /auth/google` | NFR04 | users, refresh_tokens, audit_logs | Flutter |
| `POST /auth/refresh` | NFR04 | refresh_tokens | cả hai |
| `POST /auth/logout` | NFR04 | refresh_tokens | cả hai |
| `GET /auth/me` | — | users | cả hai |
| `PATCH /auth/password` | NFR04 | users, refresh_tokens | Flutter |
| `DELETE /auth/me` | NFR03 | users (cascade) | Flutter |
| `POST /contracts/upload` | **FR01, FR02** | analysis_sessions | Flutter |
| `GET /contracts/{session_id}` | FR02 | analysis_sessions | Flutter |
| `PUT /contracts/{id}/text` | **FR02** | analysis_sessions | Flutter |
| `DELETE /contracts/{id}` | NFR03 | analysis_sessions (cascade) | Flutter |
| `POST /contracts/{session_id}/analyze` | **FR03, FR04** | sessions, clauses, citations | Flutter |
| `GET /analysis/{session_id}` | **FR05, FR06** | sessions, clauses, citations, legal_chunks | Flutter |
| `GET /analysis/{session_id}/report` | **FR07** | clauses, citations | Flutter |
| `GET /contract-templates` | *sau MVP* | (file template trong code) | Flutter |
| `POST /contracts/generate` | *sau MVP* | analysis_sessions (`source_type='generated'`) | Flutter |
| `GET /contracts/{session_id}/export` | *sau MVP* | analysis_sessions | Flutter |
| `POST /analysis/{id}/clauses/{clause_id}/chat` | *sau MVP* | analysis_messages, legal_chunks | Flutter |
| `GET /analysis/{id}/clauses/{clause_id}/messages` | *sau MVP* | analysis_messages | Flutter |
| `GET /legal-chunks/{id}` | FR06 | legal_chunks, legal_documents | Flutter |
| `GET /history` | — | analysis_history | Flutter |
| `PATCH /history/{id}` | — | analysis_history | Flutter |
| `DELETE /history/{id}` | NFR03 | analysis_history | Flutter |
| `GET /history/summary` | — | analysis_history | Flutter |
| `GET /admin/users` | **FR08** | users **+ analysis_history** (tính `analysis_count`) | Next.js |
| `PATCH /admin/users/{id}` | FR08 | users | Next.js |
| `GET/POST /admin/legal-documents` | FR08 | legal_documents | Next.js |
| `POST /admin/legal-documents/{id}/chunks` | FR08 | legal_chunks | Next.js |
| `POST /admin/legal-search` | FR04 | legal_chunks | Next.js |
| `GET /admin/statistics` | **FR08** | analysis_stats (`COUNT(DISTINCT anonymous_analysis_id)`) | Next.js |
| `GET /admin/audit-logs` | NFR04 | audit_logs | Next.js |
| `GET /health` | NFR01 | — | monitoring |

---

## PHỤ LỤC A — LLM SCHEMA REGISTRY (dành cho nhóm AI)

Toàn bộ schema mà LLM phải tuân theo, gom về một chỗ. **Nguyên tắc chung cho mọi lời gọi LLM trong hệ thống:** LLM chỉ được **chọn** `source_id` trong tập backend cung cấp, **không bao giờ** tự viết tên luật, số điều, nội dung trích dẫn hay bất kỳ ID database nào. Backend luôn là bên điền các trường đó từ database sau khi kiểm chứng.

### A.1 Schema #1 — Phân tích điều khoản (Analysis)
**Dùng ở:** pipeline `analyze` (mục 4.2.1) · **Một lời gọi cho mỗi điều khoản**

Backend gửi vào (danh sách đã qua GraphRAG: FAISS + Neo4j gộp lại):
```json
{ "clause": "<nội dung điều khoản>",
  "legal_context": [
    { "source_id": "<uuid>", "article": "Điều 25", "content": "...",
      "retrieval_method": "vector | graph" }
  ] }
```
LLM phải trả về đúng:
```json
{
  "assessment_status": "ASSESSED | INSUFFICIENT_EVIDENCE",
  "risk_level": "HIGH | MEDIUM | LOW | null",
  "is_violation": true,
  "reason": "<giải thích ngắn, tiếng Việt>",
  "confidence": 0.86,
  "citations": [ { "source_id": "<uuid lấy từ legal_context>" } ]
}
```
**Ràng buộc:** khi `assessment_status = INSUFFICIENT_EVIDENCE` thì `risk_level`, `is_violation`, `confidence` đều `null` và `citations` rỗng.

### A.2 Schema #2 — Hỏi đáp theo điều khoản (Chat)
**Dùng ở:** endpoint chat (mục 4B.1) · **Tính năng sau MVP**

Backend gửi vào: `CURRENT_CLAUSE` + `PREVIOUS_ANALYSIS` + `RECENT_CHAT` (3–5 tin) + `LEGAL_CONTEXT` (kèm `source_id`) + `USER_QUESTION`.
LLM phải trả về đúng:
```json
{
  "answer_status": "ANSWERED | INSUFFICIENT_EVIDENCE | OUT_OF_SCOPE",
  "answer": "<câu trả lời tiếng Việt>",
  "citations": [ { "source_id": "<uuid lấy từ legal_context>" } ]
}
```
**Ràng buộc:** `INSUFFICIENT_EVIDENCE` và `OUT_OF_SCOPE` đều phải có `citations` rỗng.

### A.3 Schema #3 — Tách điều khoản (Clause Splitter, chỉ khi regex thất bại)
**Dùng ở:** bước tách điều khoản (Sprint 3) · **Chỉ gọi khi regex `Điều \s+\d+` không nhận ra cấu trúc**
```json
{ "clauses": [ { "clause_no": 1, "content": "..." }, { "clause_no": 2, "content": "..." } ] }
```
**Lưu ý:** đây là phương án dự phòng. Ưu tiên regex vì nhanh, rẻ và tất định.

### A.4 Nơi KHÔNG dùng LLM
Ghi rõ để nhóm AI không làm thừa: **tạo hợp đồng từ template** (mục 3B.2) là **render tất định** — chỉ thay chỗ trống bằng dữ liệu user nhập, tuyệt đối không gọi LLM. Điều này giữ cho tính năng tạo hợp đồng không mang rủi ro "ảo giác" và không tốn chi phí API.

### A.5 Checklist cho mọi lời gọi LLM
1. Prompt yêu cầu trả **JSON thuần**, không kèm văn bản giải thích ngoài JSON.
2. Backend **validate** response bằng Pydantic model ngay khi nhận — sai khuôn thì coi là lỗi, không để lọt ra API công khai.
3. Kiểm chứng mọi `source_id` với tập `legal_context` đã gửi; ID lạ → loại bỏ. **Quy tắc này không đổi dù nguồn là FAISS hay Neo4j** — miễn `source_id` nằm trong danh sách đã gửi là hợp lệ.
4. Nếu sau khi loại không còn citation hợp lệ → chuyển sang `INSUFFICIENT_EVIDENCE`.
5. Đặt `temperature` thấp cho tác vụ phân loại để kết quả ổn định giữa các lần chạy.

---

## PHẦN 10 — NGUYÊN TẮC BẮT BUỘC KHI HIỆN THỰC

1. **Không tin dữ liệu từ client.** `user_id` luôn lấy từ token, không lấy từ body/query. Luôn kiểm tra quyền sở hữu tài nguyên trước khi trả dữ liệu.
2. **Khoá API của LLM chỉ nằm ở backend.** App Flutter và Next.js **không bao giờ** gọi trực tiếp LLM/OCR/vector DB — mọi thứ qua FastAPI (đúng kiến trúc 3 lớp trong proposal).
3. **Tác vụ dài phải bất đồng bộ.** `analyze` và nạp kho luật (sinh embedding + dựng đồ thị) trả `202` + id để tra trạng thái, không giữ kết nối chờ (NFR01, NFR07).
4. **Mọi cảnh báo phải có căn cứ kiểm chứng được.** LLM chỉ được chọn `source_id` trong tập hợp backend đã cung cấp; backend đối chiếu, không khớp thì loại citation và đặt `assessment_status = INSUFFICIENT_EVIDENCE` (FR06). **Tên luật, số điều, nội dung trích dẫn luôn do backend lấy từ database — không dùng chữ do LLM sinh.**
5. **"Không đủ căn cứ" không phải "rủi ro thấp".** Dùng `assessment_status` để phân biệt; khi `INSUFFICIENT_EVIDENCE` thì `risk_level`/`is_violation` là `null`. Khi tính chỉ số đánh giá, một điều khoản `INSUFFICIENT_EVIDENCE` mà thực tế **có** vi phạm phải tính là **False Negative** (bỏ sót).
6. **Một session = một lượt analysis.** Chỉ dùng `session_id`; không sinh `analysis_id` riêng.
7. **Tôn trọng state machine.** `analyze` chỉ khi `extracted`; `DELETE` chặn khi `analyzing`. Cả hai vi phạm đều trả `409 INVALID_STATE`.
8. **Tôn trọng TTL.** Khi phiên hết hạn, trả `410 SESSION_EXPIRED` thay vì cố phục hồi dữ liệu đã xoá (NFR03).
9. **Dùng Swagger tự sinh của FastAPI (`/docs`).** Đây là cách cả nhóm biết endpoint nào đã sẵn sàng — mở `/docs` là thấy, không cần đi hỏi.
10. **Rate limiting** cho `login`, `register`, `analyze` để tránh lạm dụng và tốn chi phí LLM.
11. **Tạo hợp đồng là render tất định, không dùng LLM.** Bước generate chỉ thay chỗ trống trong template — không để AI tự soạn thảo điều khoản (tránh rủi ro pháp lý và chi phí).
12. **Chat phải có giới hạn và phạm vi.** Tối đa 20 câu/phiên; luôn phân loại `OUT_OF_SCOPE`; vẫn áp dụng `source_id` validation như Analysis. Chat không tính vào chỉ số Precision/Recall đã cam kết.
13. **Không log dữ liệu nhạy cảm.** `audit_logs` chỉ ghi hành động, không ghi nội dung hợp đồng hay mật khẩu.

---

## PHỤ LỤC B — CHECKLIST ĐÓNG BĂNG (đã hoàn tất)

Bảng này trả lời câu hỏi *"đã đủ để ba nhóm code song song mà không phải chờ nhau chưa?"*

| Hạng mục | Trạng thái | Ai dùng |
|---|---|---|
| Base URL, định dạng, quy ước đặt tên | ✅ Chốt | cả ba |
| Cơ chế xác thực (JWT 2 token) & phân quyền RBAC | ✅ Chốt | Backend, Flutter, Next.js |
| Đăng nhập bằng Google (OAuth) | ✅ Chốt (v1.4) | Backend, Flutter |
| Khuôn lỗi thống nhất + bảng mã lỗi đầy đủ | ✅ Chốt | cả ba |
| Lỗi theo từng trường (`details.fields`) | ✅ Chốt (v1.3) | Flutter |
| Ngôn ngữ `code` / `message` | ✅ Chốt (v1.3) | cả ba |
| State machine + quy tắc `409` | ✅ Chốt | Backend, Flutter |
| Đường lùi khi `failed` (retry) | ✅ Chốt (v1.3) | Backend, Flutter |
| Khuôn danh sách phân trang dùng chung | ✅ Chốt (v1.3) | Flutter, Next.js |
| Ranh giới trách nhiệm chống bấm hai lần | ✅ Chốt (v1.3) | Flutter, Backend |
| API Response Schema (kết quả phân tích) | ✅ Chốt | Backend, Flutter |
| LLM Output Schema (Analysis / Chat / Splitter) | ✅ Chốt — Phụ lục A | AI, Backend |
| Kiến trúc truy xuất GraphRAG (FAISS + Neo4j) | ✅ Chốt (v1.5) | AI, Backend |
| Enum `fields[].type` cho template | ✅ Chốt (v1.3) | Flutter, Backend |
| Đầy đủ endpoint cho MVP + 2 tính năng mở rộng | ✅ Chốt | cả ba |

**Ba nhóm bắt đầu code ngay được, theo cách này:**
- **Backend** hiện thực endpoint theo đúng khuôn; định nghĩa Pydantic model cho cả hai schema (API response và LLM output) để tự động kiểm tra.
- **Flutter** dùng luôn các ví dụ JSON trong tài liệu làm **dữ liệu giả** để dựng toàn bộ màn hình ngay từ Sprint 1, **không chờ** backend xong.
- **AI** làm theo Phụ lục A, kiểm thử retrieval bằng CLI/Postman trước khi ghép vào pipeline.

**Điều duy nhất còn lại không thuộc tài liệu này:** vài giá trị cấu hình sẽ chốt khi triển khai (thời hạn token cụ thể, TTL phiên, ngưỡng `top_k` của RAG, giới hạn rate limit). Chúng **không chặn** việc code vì đều nằm trong file cấu hình, đổi được mà không ảnh hưởng hợp đồng giao tiếp.
