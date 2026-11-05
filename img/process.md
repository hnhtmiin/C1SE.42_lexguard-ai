# process.md — Bàn giao phiên làm việc LexGuard AI

> **Mục đích:** ghi lại tiến trình phiên làm việc với Qwen Code (trợ lý AI trong CLI) để **Claude Code** tiếp tục phát triển ở phiên mới mà không phải hỏi lại thông tin cơ bản.
>
> **Nguyên tắc đọc:** tài liệu này ghi lại *ý định, quyết định và các bước đã làm* — những thứ **khó khôi phục nếu không có lịch sử hội thoại**. Mọi mô tả về code cần được **đối chiếu lại với source thực tế** trước khi tin.
>
> **Ngày tổng hợp:** 2026-11-04 · **Nhánh:** `feature/chat`

---

## 1. Tổng quan dự án

**LexGuard AI** — công cụ AI rà soát rủi ro **hợp đồng lao động / hợp đồng thuê nhà** theo pháp luật Việt Nam. Người dùng tải/chụp hợp đồng → trích xuất văn bản → tách điều khoản → đối chiếu kho luật bằng **GraphRAG** → trả báo cáo rủi ro kèm **trích dẫn điều luật**.

**Nguyên tắc cốt lõi (NFR03):** hệ thống **không lưu hợp đồng gốc**; dữ liệu phân tích là tạm thời (TTL 24h, tự xoá), chỉ giữ số liệu tổng hợp ẩn danh.

### Công nghệ (đã xác minh từ repo)
- **Mobile**: Flutter **3.44.9** / Dart **3.12.2**, `pubspec.yaml` khai `sdk: ">=3.3.0 <4.0.0"`. Thư viện chính: `http ^1.2.0`, `provider ^6.1.2`, `flutter_secure_storage 11.2.0`, `google_sign_in ^6.2.1`, `image_picker`, `file_picker`, `open_filex`, `flutter_dotenv`.
- **Backend**: FastAPI + SQLAlchemy + Alembic, Python **3.12.0** (venv tại `backend/venv`). `requirements.txt` gồm fastapi, uvicorn, sqlalchemy, alembic, psycopg2-binary, neo4j, faiss-cpu, sentence-transformers, python-docx, pymupdf, pytesseract, opencv-python, python-jose, passlib/bcrypt, google-auth, celery, redis, pytest, httpx.
- **Lưu trữ**: PostgreSQL (11 bảng — nguồn dữ liệu gốc) + Neo4j (đồ thị dẫn chiếu) + FAISS (chỉ mục vector). Docker Compose ở `docker-compose.yml` (services `db`, `neo4j`, `redis`).
- **Web admin**: Next.js (thư mục `admin/`) — chưa động tới trong phiên này.

### Kiến trúc & liên kết (theo `docs/03-GIAI-THICH-TUNG-FILE.md`)
Backend chia **4 lớp**: `models` → `repositories` → `services` → `api`. Chỉ repository được nói chuyện với DB. Mobile đi theo `models → services → providers → screens`. Kho luật nằm 3 nơi: PostgreSQL (gốc), Neo4j (quan hệ), FAISS (vector) — Neo4j/FAISS dựng lại được từ PostgreSQL.

**Tài liệu gốc bắt buộc đọc:** `docs/02-NHAN-TASK-LAM-SAO.md`, `docs/03-GIAI-THICH-TUNG-FILE.md`, `docs/thiet-ke/API_CONTRACT_LexGuardAI.md` (quan trọng nhất), `docs/thiet-ke/DATABASE_ERD_LexGuardAI.md`.

---

## 2. Những công việc đã thực hiện

Phiên này tập trung vào **3 task UI quanh màn Chat** (theo `img/task.png`): **Chat → Session Expired → Analyzing**, mỗi task một mốc commit.

### 2.1. Bối cảnh quan trọng (khó khôi phục)
- Công việc chat/session/analyzing **trước đó đã có trong một `git stash`** (`refs/stash` = "WIP on feature/chat"), nhưng **xung đột** với phần auth đã merge ở HEAD. Quyết định: **khôi phục stash làm nền** rồi **hoà giải xung đột** (thay vì viết lại từ đầu).
- 3 xung đột chính đã xử lý:
  1. `backend/app/core/security.py` — bản stash đổi chữ ký `create_access_token`, làm vỡ `auth_service` → **giữ bản auth** (có `extra_claims`) và **chỉ thêm** hàm `get_current_user_id` cho chat/analysis.
  2. `backend/app/main.py` — bản stash gắn `auth.router` **thiếu prefix `/api/auth`** → sửa lại `prefix="/api/auth"`; đồng thời thêm handler `HTTPException` trả khuôn lỗi thống nhất và gắn `analysis.router`, `chat.router`.
  3. `mobile/lib/services/api_client.dart` — bản stash đổi `ApiException` sang positional, làm vỡ `auth_service` → **gộp 2 bản**: giữ `post(path)` (auth, dùng `dart:io`) **và** thêm `getJson/postJson` (analysis/chat, dùng package `http`), `ApiException` theo named-args.

### 2.2. Task 1 — Chat (`commit 5d9f303`)
- **Backend**: `app/api/chat.py` (2 endpoint), `app/services/chat_service.py`, `app/repositories/analysis_repository.py`, `app/schemas/analysis.py`, `app/core/errors.py` (`AppError`/`error_response`), `app/api/analysis.py` (2 endpoint đọc), `app/services/analysis_service.py` (chỉ phần đọc DB), `app/main.py`, `app/core/security.py`.
- **Mobile**: `models/analysis.dart`, `services/api_client.dart`, `services/analysis_service.dart`, `services/chat_service.dart`, `screens/chat_screen.dart`, `screens/legal_article_screen.dart`, `screens/result_screen.dart`, `screens/session_expired_screen.dart`, `screens/analyzing_screen.dart`, `screens/analysis_failed_screen.dart`, `widgets/citation_card.dart`, `widgets/risk_badge.dart`, `config/api_config.dart`, `main.dart`.
- **Khác**: `backend/requirements.txt` (thêm `requests`), `backend/tests/seed_chat_test.sql` (dữ liệu test).

### 2.3. Task 2 — Session Expired (`commit 8978e20`)
- Viết lại `mobile/lib/screens/session_expired_screen.dart` khớp phong cách bộ chat; nút "Bắt đầu phiên mới" quay về trang chủ (`popUntil(isFirst)`, fallback `pushNamedAndRemoveUntil('/home')`).
- Backend: nhánh `410 SESSION_EXPIRED` đã có sẵn trong `analysis_service`/`chat_service` (từ Task 1) — không thêm endpoint.

### 2.4. Task 3 — Analyzing (**code xong, CHƯA commit**)
- **Viết lại `mobile/lib/screens/analyzing_screen.dart`** — sửa **bug thật**: bản cũ khi gặp `404`/lỗi mạng chỉ xử lý `410` rồi **nuốt lỗi và poll vô hạn**. Bản mới: poll 3s → `completed`→Result, `failed`→AnalysisFailed, `410`→SessionExpired, `404`→dừng + báo lỗi; lỗi tạm thời chịu 5 lần rồi hiện nút **Thử lại**/**Về trang chủ**; guard `_finished` chống chuyển màn 2 lần.
- **`mobile/lib/screens/result_screen.dart`**: thêm trạng thái rỗng + **chip trích dẫn** dưới mỗi điều khoản, bấm mở `LegalArticleScreen`.
- **`mobile/lib/screens/home_screen.dart`**: màn Home **TẠM** để test (3 nút mở Chat / Đang phân tích / Kết quả + 1 nút mở màn Session expired).

### 2.5. Việc làm thêm trong phiên (ngoài 3 task, đều CHƯA commit)
- **Mock chat 2 nhánh** trong `backend/app/services/chat_service.py` (xem mục 3.2).
- **Fix login** (`mobile/lib/screens/login_screen.dart`): bản ở HEAD **thiếu 3 khai báo** (`_labelStyle`, `_buildLogo()`, `_buildErrorBanner()`) và **thiếu khối nút** (Sign in / Google / Register) → thêm **mặc định tối thiểu** để biên dịch + bấm được. `main.dart`: route `/forgot-password` nối vào `ForgotPasswordScreen` thật; `home:` = `LoginScreen`.
- **Sửa thông báo lỗi** `api_client.dart`: khi backend trả body không phải JSON + status lỗi → báo "Máy chủ gặp sự cố (mã). Hãy kiểm tra backend và database đang chạy." thay vì "Server trả về dữ liệu không hợp lệ".

### 2.6. File đã tạo / sửa (tổng hợp)
- **Tạo mới trong phiên:** `mobile/lib/screens/home_screen.dart` (viết lại từ stub), `backend/tests/seed_chat_test.sql` (đã commit ở 5d9f303).
- **Sửa:** các file liệt kê ở 2.2–2.5.
- **Chưa commit (working tree hiện tại):** `backend/app/services/chat_service.py`, `mobile/lib/screens/analyzing_screen.dart`, `mobile/lib/screens/home_screen.dart`, `mobile/lib/screens/result_screen.dart`. **Untracked:** `img/UIchat.png`, `img/task.png`.

### 2.7. Rà soát và sửa lỗi (2026-11-04 — phiên Claude Code)

**Lỗi CRITICAL đã sửa trong `backend/app/services/auth_service.py`:**

Luồng Quên mật khẩu (forgot/reset/verify OTP) bị hỏng hoàn toàn do 5 lỗi tích lũy:

1. **`self.repo` thay vì `self.repository`** — `verify_reset_otp`, `request_password_reset`, `reset_password` đều gọi `self.repo.*` nhưng `__init__` gán `self.repository`. Runtime `AttributeError` ngay khi gọi bất kỳ endpoint nào trong 3 endpoint này.
2. **Missing imports** — `hashlib`, `secrets`, `datetime`, `timedelta` được dùng nhưng không import. `RESET_TOKEN_TTL_MINUTES` không được định nghĩa.
3. **`_pwd_context` không tồn tại** — `reset_password` gọi `_pwd_context.hash(new_password)` nhưng biến này không được định nghĩa. Thay bằng `hash_password()` từ `app.core.security` (đã import).
4. **`write_audit_log` không tồn tại** — `UserRepository` chỉ có `create_audit_log(action, entity, user_id)`. Sửa 3 chỗ gọi.
5. **`send_password_reset_otp` không được import** — hàm nằm trong `app.services.email_service`. Thêm import.

**Lỗi HIGH đã sửa trong `mobile/lib/screens/chat_screen.dart`:**

- `_remainingQuestions` khởi tạo là `0` → `_limitReached = true` ngay từ đầu, trước khi `_loadMessages()` trả về. Kết quả: input bị disable và badge hiện "0/20 questions left" trong lúc đang load. Sửa: đổi kiểu thành `int?`, `null` = chưa load; badge hiện "..." khi null; `_limitReached` chỉ `true` khi giá trị thực sự `<= 0`.

**Không sửa (đã đúng hoặc ngoài phạm vi):**
- `chat_service.py` (backend): logic mock 2 nhánh, validation session/clause, giới hạn câu hỏi — đúng theo API Contract.
- `analysis_repository.py`: đủ methods cần thiết.
- `user_repository.py`: đủ methods; `get_valid_reset_token` đã kiểm tra `expires_at` trong query.
- `email_service.py`: SMTP fallback console khi chưa cấu hình — đúng.
- `result_screen.dart`: push `ChatScreen` với đúng tham số.
- `change_password_screen.dart`, `forgot_password_screen.dart`: luồng UI đúng.
- `api_config.dart`: endpoints đúng theo contract.

---

## 3. Các quyết định kỹ thuật

### 3.1. Bám khung repo
- **4 lớp** backbone: `api` → `service` → `repository` → `model`; api không chứa logic, service không tự truy vấn DB.
- **Khuôn lỗi thống nhất** `{ "error": { "code", "message", "details" } }` (code tiếng Anh SCREAMING_SNAKE, message tiếng Việt).
- **Khuôn danh sách** `{ items, page, page_size, total }`.
- Tên trường snake_case; ID là UUID; thời gian ISO 8601 UTC.

### 3.2. Mock chat 2 nhánh (quyết định của user, 2026-10-07)
Vì **API AI chưa có**, user yêu cầu chat phải mock:
- Hỏi **liên quan luật/điều khoản** → trả **1 câu cố định** `MOCK_LEGAL_ANSWER`, `answer_status = ANSWERED`, kèm citation lấy từ `clause_citations`.
- Hỏi **không liên quan** → `MOCK_OUT_OF_SCOPE_ANSWER` = *"Câu hỏi của bạn không liên quan đến luật."*, `answer_status = OUT_OF_SCOPE`, không citation.
- Thứ tự kiểm: **out-of-scope trước** → thiếu căn cứ (`INSUFFICIENT_EVIDENCE`) → ANSWERED.
- Từ khóa ngoài phạm vi: ly hôn, ly dị, hôn nhân, hình sự, thuế, đất đai, bất động sản, thừa kế, ma túy, đánh nhau.
- **Khi nối LLM/RAG thật: bỏ 2 hằng `MOCK_*`, thay bằng phân loại IN_SCOPE/OUT_OF_SCOPE theo prompt** (API Contract mục 4B.1).

### 3.3. Hợp nhất `ApiClient`
Một `ApiClient` phục vụ cả 2 nhóm: auth dùng `post(path)` (baseUrl `http://10.0.2.2:8000`, path kiểu `/api/auth/login`); analysis/chat dùng `getJson/postJson` với URL đầy đủ từ `ApiConfig`. `ApiException` là named-args (message bắt buộc; code/fields/statusCode tuỳ chọn), parse cả `{"error":{...}}` và `{"detail":...}`.

### 3.4. Yêu cầu & quy ước của user (đã thống nhất trong hội thoại)
- Làm **3 task theo 3 mốc commit riêng**; xong task nào thì dừng, để user **tự test và tự commit** (assistant **không tự chạy** lệnh git thay user — chỉ đưa hướng dẫn).
- **Không phá cấu trúc** thư mục/lớp do docs quy định.
- **Cần API/endpoint chưa có trong Contract → hỏi trước**, không tự thêm.
- File/màn do thành viên khác phụ trách: **chỉ thêm mặc định tối thiểu để biên dịch**, chủ module tự làm UI thật khi gộp nhánh. **Không tự ghi đè** file thành viên gửi.
- **Không xoá code** của user nếu không được yêu cầu.
- Với commit: tránh `git add .`/`-A` (kéo `img/*.png` và file auth dở); đưa `git add` theo danh sách file của đúng task. *(Riêng commit 1 user vẫn chọn "cách 1": `git add .` rồi `git reset img`.)*

### 3.5. Phương án đã cân nhắc
- **Khôi phục stash vs viết lại từ đầu** → chọn khôi phục stash (tiết kiệm ~2000 dòng; stash chứa sẵn chat/analyzing/session + UI).
- **Tiến độ giả trong màn Analyzing**: bản cũ (`origin/review_scan`) mô phỏng 4 bước bằng timer → **bỏ**, vì API Contract mục 4.2 ghi rõ **không có `progress`**; thay bằng mô tả công đoạn (không hiển thị tiến độ giả).

---

## 4. Trạng thái hiện tại

### 4.1. Git
- Nhánh `feature/chat`, HEAD = **`8978e20`** ("tạo màn hết hạn phiên (fe,be)"), đã push `origin/feature/chat`.
- Lịch sử gần: `8978e20` (task 2) ← `5d9f303` (task 1 chat) ← `1025f69` (merge nhánh minh) ← `f46d602` (login/register) ← `deee85f` (quên/đổi mật khẩu) ← `8cfab98` (11 bảng ERD + migration đầu).
- **Chưa commit:** `backend/app/services/chat_service.py`, `mobile/lib/screens/analyzing_screen.dart`, `mobile/lib/screens/result_screen.dart`, `mobile/lib/screens/home_screen.dart`. **Untracked:** `img/`.

### 4.2. Đã code (xác minh bằng đọc source)
**Backend — đã có code:**
- `app/models/{user,legal,analysis,stats}.py` — đủ **11 bảng** theo ERD.
- `app/core/{config,database,security,errors}.py`.
- `app/repositories/{user_repository,analysis_repository}.py`.
- `app/services/{auth_service,analysis_service,chat_service,email_service}.py`.
- `app/schemas/{auth,analysis}.py`; `app/api/{auth,analysis,chat}.py`; `app/main.py`.
- Migrations: `4a07ef75ee7d` (11 bảng) → `0002_password_reset_tokens` (down_revision trỏ `4a07ef75ee7d`).

**Backend — còn STUB (chỉ docstring, không có class/def):**
- `app/api/{contracts,history,admin}.py`
- `app/services/{document_service,ocr_service,clause_splitter,rag_service,llm_service,citation_service,template_service,report_service,stats_service}.py`
- `app/repositories/{legal_repository,stats_repository}.py`; `app/schemas/{contract,llm}.py`
- **Toàn bộ `app/rag/*`** (chunker, vector_store, entity_extractor, graph_builder, graph_search, hybrid_search, prompts, build_graph, config)
- `app/tasks.py`; `tests/test_api.py`, `tests/test_rag.py`

**Mobile — đã có code:**
- `main.dart`, `config/api_config.dart`, `theme/app_theme.dart`, `models/analysis.dart`
- `services/{api_client,auth_service,analysis_service,chat_service}.dart`
- `widgets/{risk_badge,citation_card}.dart`
- `screens/{login,register,forgot_password,change_password,home(TẠM),chat,session_expired,analyzing,result,analysis_failed,legal_article}_screen.dart`

**Mobile — còn STUB:**
- `screens/{upload,camera,review_edit,clause_detail,history,profile,create_contract}_screen.dart`
- `services/contract_service.dart`; `providers/{analysis_provider,auth_provider}.dart`; `models/{user,history}.dart`
- (`widgets/center_toast.dart` có hàm `showCenterToast` dùng cho auth — coi như đã có)

**Endpoint đang chạy thật** (`app/main.py` gắn `auth` prefix `/api/auth`, `analysis`, `chat`):
`POST /api/auth/register|login|google|forgot-password|reset-password|verify-reset-otp`; `GET/POST /api/analysis/{session_id}`, `GET /api/legal-chunks/{chunk_id}`, `POST|GET /api/analysis/{session_id}/clauses/{clause_id}/chat|messages`.
Chưa gắn: `contracts`, `history`, `admin`.

### 4.3. Đã kiểm tra & xác nhận
- `flutter analyze lib` → **0 error** (còn ~10 warning/info: `withOpacity` deprecated, `_rememberMe` unused, `constant_identifier_names`, vài `curly_braces...` trong `auth_service`). **Lưu ý:** `login_screen.dart` ở HEAD **từng có lỗi sẵn** (thiếu `_labelStyle`, `_buildLogo`, `_buildErrorBanner`) — đã được thêm mặc định.
- Backend: `python -m py_compile` các file đã sửa → OK; `from app.main import app` → OK; OpenAPI liệt kê đúng các path ở trên.
- Đã bổ sung suite test tự động `backend/tests/test_business_flows.py` (5 kịch bản test tích hợp với database thật Postgres: quên mật khẩu/OTP, xác thực OTP, đổi mật khẩu và đăng nhập bằng mật khẩu mới, kiểm tra hết hạn/dùng lại token, chat quota 20 câu và session expiry TTL 24h) → **5/5 tests PASS 100%**.

### 4.4. Lỗi / vấn đề đã gặp và cách xử lý

**Phiên 2026-11-04 (Claude Code) — đã sửa:**
7. **`auth_service.py` hỏng hoàn toàn luồng Quên mật khẩu** — 5 lỗi tích lũy: `self.repo` thay vì `self.repository`, thiếu imports (`hashlib`, `secrets`, `datetime`, `timedelta`), `RESET_TOKEN_TTL_MINUTES` chưa định nghĩa, `_pwd_context` không tồn tại, `write_audit_log` không tồn tại trong repo, `send_password_reset_otp` chưa import. Đã sửa toàn bộ (mục 2.7).
8. **`chat_screen.dart` input bị disable khi đang load** — `_remainingQuestions` khởi tạo `0` khiến `_limitReached = true` trước khi API trả về. Đã đổi thành `int?` (mục 2.7).
9. **Chống nghẽn SMTP I/O và spam OTP**:
   - Đưa gửi email OTP vào FastAPI `BackgroundTasks` trong `auth.py` và `auth_service.py`, giúp API trả về 200 ngay lập tức mà không block chờ socket gửi mail.
   - Thêm bộ đếm ngược 60s (`_countdownSeconds`, `_resendTimer`) trên `mobile/lib/screens/forgot_password_screen.dart` cho nút "Gửi lại mã", chống spam request từ phía client.

**Phiên trước — đã xử lý:**
1. **`git stash` xung đột auth** → hoà giải 3 file (mục 2.1).
2. **Backend không khởi động được**: `google-auth` cần `requests` nhưng `requirements.txt` thiếu → đã thêm `requests` + cài vào venv (fix có sẵn của phần auth, chặn toàn bộ backend).
3. **Login báo "Server trả về dữ liệu không hợp lệ"**: nguyên nhân là **PostgreSQL chưa chạy** → `/auth/login` ném 500 và FastAPI trả **plain text** → `jsonDecode` fail. Đã sửa thông báo trong `api_client.dart`; đồng thời xác nhận tài khoản có thể đăng nhập khi DB bật.
4. **Chat trả `404 NOT_FOUND`**: phiên trong DB thuộc tài khoản khác với tài khoản đang đăng nhập (seed gắn cho `11111111-...`/demo, user đăng nhập tài khoản riêng). Cách xử lý: gắn dữ liệu seed đúng chủ sở hữu (hoặc tạo lại dữ liệu).
5. **Vào Chat luôn ra màn "Phiên đã hết hạn"**: phiên seed có `expires_at = now() + 24h` — chạy từ hôm trước nên **đã hết hạn** (đúng cơ chế TTL, không phải bug). Cách test: chạy lại seed hoặc `UPDATE analysis_sessions SET expires_at = now() + interval '24 hours' WHERE id = '<sid>';`.
6. **Màn Analyzing treo khi 404/mất mạng** → đã viết lại (mục 2.4).

### 4.5. Chưa kiểm thử / chưa xác nhận
- Chưa chạy **đầu-cuối thật** (upload→analyze→result) vì **các endpoint đó chưa code**.
- `backend/tests/seed_chat_test.sql` hiện tạo **tài khoản demo** (`demo@gmail.com`); user cũng có **tài khoản test riêng** đã tạo tay trong DB (không ghi ở đây để tránh lộ thông tin).

---

## 5. Công việc còn lại

**Ưu tiên 1 — chốt Task 3 (đang dang dở):**
- Commit Task 3. File cần add:
  ```
  git add mobile/lib/screens/analyzing_screen.dart mobile/lib/screens/result_screen.dart mobile/lib/screens/home_screen.dart
  ```
- Quyết định nơi commit `backend/app/services/chat_service.py` (mock chat) — có thể gộp vào commit Task 3 hoặc commit riêng.
- **Đang dừng ở bước:** code Task 3 **xong, 0 error**, nhưng **chưa commit** — chính xác là chưa chạy `git add`/`git commit` cho 3 file màn hình + file mock backend.

**Ưu tiên 2 — Luồng Analysis/Tạo phiên (nhóm lớn, CHƯA làm):**
Đây là "đầu vào của Chat" trong `img/task.png` (Review Scan / Review & edit) — **không thuộc** task Analyzing:
- BE: `POST /api/contracts/upload` (tạo phiên `extracted`) → `PUT /contracts/{sid}/text` → `POST /contracts/{sid}/analyze` (202, `analyzing`).
- BE pipeline: `document_service`, `ocr_service`, `clause_splitter`, `rag_service`, `llm_service`, `citation_service`, `stats_service`, `report_service`, `app/tasks.py` (Celery), và **toàn bộ `app/rag/*`** (Track B — theo `GRAPHRAG_SPEC.md`).
- FE: `contract_service.dart`, màn `upload_screen`/`camera_screen`/`review_edit_screen`, `providers/analysis_provider.dart`.

**Ưu tiên 3 — Dọn code TẠM trước khi gộp nhánh:**
- `mobile/lib/screens/home_screen.dart`: 2 hằng `_demoSessionId`/`_demoClauseId`, hàm `_demoResult()`, và 3–4 nút test → bỏ khi có luồng thật.
- `backend/app/services/chat_service.py`: 2 hằng `MOCK_LEGAL_ANSWER`/`MOCK_OUT_OF_SCOPE_ANSWER` → thay bằng LLM/RAG thật.

**Ưu tiên 4 — Các màn còn stub của Mobile:** `clause_detail`, `history`, `profile`, `create_contract`.

---

## 6. Hướng dẫn Claude Code tiếp quản

1. **Đọc `process.md` này trước**, sau đó đọc `docs/thiet-ke/API_CONTRACT_LexGuardAI.md` và `docs/03-GIAI-THICH-TUNG-FILE.md`.
2. **Kiểm tra source thực tế** để đối chiếu (mục 4.2 chỉ là ảnh chụp tại 2026-11-04, có thể lệch). Kiểm tra `git status`, `git log`, và trạng thái stub/thật của từng file trước khi code.
3. **Giữ nguyên** kiến trúc 4 lớp, khuôn lỗi/danh sách, tên trường snake_case, và các quyết định ở mục 3 — trừ khi có lý do rõ ràng.
4. **Không viết lại** những gì đã hoàn thành (mục 2, 4.2). **Không mặc định** phần chưa kiểm thử (mục 4.5) là đã chạy.
5. **Tiếp tục việc dang dở** (mục 5, Ưu tiên 1) thay vì bắt đầu lại. Task 3 chỉ còn bước commit.
6. **Nếu tài liệu không khớp source** → ưu tiên source thực tế và ghi lại khác biệt.
7. **Tôn trọng quy ước làm việc** (mục 3.4): hỏi trước khi thêm API ngoài Contract; không tự ghi đè file của thành viên khác; chỉ thêm mặc định tối thiểu cho module người khác; **user tự chạy test và tự commit** — đưa hướng dẫn từng bước, không tự thao tác git thay.
8. **Không thêm secret** vào tài liệu/code. `backend/.env` và `mobile/.env` đã được gitignore — không commit.

---

## 7. Điểm chưa thể xác minh (để minh bạch)

- Thứ tự/định dạng ô của **`img/task.png`**: ảnh là tiếng Việt, đọc bằng OCR sẵn của Windows (gói `en-US`) nên **mất dấu**; đọc ra 8 mục: Chat, Session Expired, Analyzing, Result, Analysis Failed, Legal Article, Review Scan, Review & edit — nhưng vị trí cột (DB/BE/FE/Liên quan) **có thể chưa chính xác 100%**.
- `img/UIchat.png` đọc ra mô tả màn chat (tiêu đề "Ask about this clause", "17/20 questions left", chip "Labor Code 2019, Art. 25", nút "Export report"/"New analysis").
- Trạng thái DB lúc tổng hợp: **không truy vấn được** (Docker Desktop chưa chạy) → các quan sát về dữ liệu (mục 4.4 #4/#5) là từ thời điểm trước đó, cần chạy lại `docker compose exec -T db psql -U lexguard -d lexguard -c "..."` để xác nhận.
- Chưa xác minh `mobile/lib/widgets/error_field.dart` là stub hay đã có code (không xuất hiện trong grep `^class`).
- Sai khác nhỏ chưa làm rõ: `requirements.txt` ghi `psycopg2-binary` nhưng traceback runtime cho thấy driver `psycopg` (v3) — cần kiểm tra môi trường venv nếu gặp lỗi kết nối DB.
