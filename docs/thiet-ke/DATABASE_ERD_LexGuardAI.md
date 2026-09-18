# THIẾT KẾ DATABASE (ERD) — LexGuard AI
### Cơ sở dữ liệu hoàn chỉnh cho toàn dự án — kèm giải thích thiết kế
**Bám sát proposal & file "Hướng dẫn thực hiện LexGuard AI".**
**Công nghệ lưu trữ: PostgreSQL (dữ liệu nghiệp vụ) + Neo4j (đồ thị quan hệ luật) + FAISS (chỉ mục vector).**

---

## 1. Sơ đồ ERD tổng thể

![ERD LexGuard AI](erd.png)

Sơ đồ chia làm **ba nhóm bảng theo màu**, và đây chính là ý tưởng thiết kế cốt lõi:

- 🔵 **Xanh dương — Lưu lâu dài (persistent):** `users`, `refresh_tokens`, `audit_logs`, `legal_documents`, `legal_chunks`. Đây là dữ liệu hệ thống, tồn tại suốt vòng đời.
- 🟠 **Cam — Tạm thời (transient):** `analysis_sessions`, `analysis_clauses`, `clause_citations`, `analysis_messages`. Đây là dữ liệu của *một lần phân tích*, sống trong lúc người dùng đang xem kết quả, rồi **bị xoá tự động** khi phiên hết hạn.
- 🟢 **Xanh lá — Lưu lâu dài nhưng chỉ số liệu tóm tắt (persistent, summary-only):** `analysis_stats` (thống kê ẩn danh cho admin) và `analysis_history` (lịch sử cá nhân cho user — có tên riêng do user đặt + số liệu tổng hợp, **không chứa nội dung điều khoản**).

### Ba nơi lưu dữ liệu — phân vai rõ ràng

Hệ thống dùng **GraphRAG** (theo giải pháp `solution.md`), nên kho luật được lưu ở ba nơi với ba vai trò khác nhau:

| Nơi lưu | Giữ gì | Vai trò |
|---|---|---|
| **PostgreSQL** | 11 bảng trong ERD — gồm cả `legal_documents`, `legal_chunks` (nội dung gốc điều luật) | **Nguồn dữ liệu gốc đáng tin cậy** (source of truth). Mọi thứ khác dựng lại được từ đây |
| **Neo4j** | Các node `Article`, `Chapter`, `LegalDocument` và quan hệ `REFERENCES`, `PART_OF`, `AMENDS` | **Chỉ mục quan hệ** — trả lời "Điều này dẫn chiếu Điều nào" |
| **FAISS** | Hai file `faiss.index.faiss` + `faiss.index.pickle` | **Chỉ mục ngữ nghĩa** — trả lời "Điều luật nào gần nghĩa với câu này" |

> **Điểm mấu chốt:** Neo4j và FAISS chỉ là **chỉ mục tìm kiếm dựng từ dữ liệu trong PostgreSQL**. Xoá cả hai đi vẫn khôi phục được bằng cách chạy lại script nạp dữ liệu — không mất mát gì. Vì vậy PostgreSQL vẫn giữ nguyên vai trò trung tâm, và ERD dưới đây **không thay đổi về số bảng**.

> **Vì sao không lưu vector trong PostgreSQL:** giải pháp dùng FAISS — một thư viện Python lưu vector ra **file tĩnh**, không cần cài thêm phần mở rộng vào database, không cần chạy thêm dịch vụ. Nhẹ hơn và ít thứ phải cấu hình hơn cho nhóm.

> Toàn bộ thiết kế xoay quanh một yêu cầu khó của proposal — **NFR03: không lưu trữ hợp đồng gốc** — nhưng vẫn phải (a) cho app hiển thị đủ kết quả nhiều bước, và (b) cho admin xem thống kê. Ba nhóm màu chính là lời giải cho mâu thuẫn này.

---

## 2. Tại sao chia ba nhóm như vậy? (quyết định thiết kế quan trọng nhất)

Một người mới thường gộp tất cả vào vài bảng và lưu hết nội dung hợp đồng — điều đó **vi phạm NFR03** và tạo rủi ro rò rỉ dữ liệu nhạy cảm (lương, địa chỉ). Là senior, mình tách theo *vòng đời dữ liệu*:

**Vấn đề 1 — Luồng nhiều bước cần chỗ giữ dữ liệu tạm.** Người dùng thao tác qua nhiều lời gọi API tách rời: upload → extract → *sửa OCR* → analyze → xem kết quả. Giữa các bước này, văn bản và kết quả phải nằm ở đâu đó. → Giải: nhóm **cam** (`analysis_sessions` giữ `working_text`; `analysis_clauses` + `clause_citations` giữ kết quả) sống trong lúc phiên còn hiệu lực.

**Vấn đề 2 — Không được giữ hợp đồng lâu dài.** → Giải: nhóm cam có `expires_at` (TTL) và quan hệ **ON DELETE CASCADE**. Khi phiên hết hạn (hoặc user xong việc), xoá `analysis_sessions` là *tự động kéo theo* xoá clauses và citations. Nội dung hợp đồng biến mất, đúng NFR03.

**Vấn đề 3 — Admin vẫn cần thống kê "lỗi nào phổ biến nhất" (FR08).** Nếu đã xoá hết thì lấy gì thống kê? → Giải: nhóm **xanh lá** `analysis_stats` lưu lại *chỉ con số ẩn danh* (loại vi phạm, mức rủi ro, loại hợp đồng) — **không có nội dung điều khoản, không có FK tới user/session**. Nên không truy ngược được về ai, nhưng vẫn đếm được xu hướng.

**Lợi ích của cách chia này:**
- Tuân thủ tuyệt đối NFR03 và biến nó thành *điểm mạnh privacy-by-design* khi bảo vệ.
- Luồng nhiều bước của app vẫn chạy mượt.
- Admin vẫn có dữ liệu để thống kê.
- Dễ dọn dữ liệu: chỉ cần một job xoá session hết hạn, mọi thứ nhạy cảm tự sạch.

---

## 3. Chi tiết từng bảng & lý do

### Nhóm 🔵 Lưu lâu dài

**`users`** — tài khoản.
| Cột | Kiểu | Ghi chú |
|---|---|---|
| id | UUID (PK) | Dùng UUID thay vì số tăng dần để khó đoán, an toàn hơn khi lộ ra API |
| email | VARCHAR (UNIQUE) | định danh đăng nhập |
| password_hash | VARCHAR | **chỉ lưu hash** (bcrypt/argon2), không bao giờ lưu mật khẩu thô |
| role | ENUM('user','admin') | *Vì sao dùng cột enum thay vì bảng roles riêng:* hệ chỉ có 2 vai trò cố định, bảng roles là thừa (over-engineering). Khi nào có phân quyền động phức tạp mới cần bảng riêng |
| is_active | BOOLEAN | khoá/mở tài khoản mà không cần xoá |
| created_at | TIMESTAMP | |

**`refresh_tokens`** — phục vụ đăng nhập JWT bền.
*Vì sao có bảng này:* access token nên hết hạn nhanh (bảo mật); refresh token cho phép cấp lại access token mà không bắt user đăng nhập lại. Lưu `token_hash` (không lưu token thô), có `revoked` để thu hồi khi đăng xuất. → hỗ trợ RBAC/bảo mật (NFR04).

**`audit_logs`** — nhật ký thao tác (NFR04).
Ghi `action` (vd "login", "analyze", "export"), `entity`, thời điểm. *Lợi ích:* truy vết khi có sự cố bảo mật; là bằng chứng tuân thủ khi bảo vệ. *Lưu ý:* không ghi nội dung nhạy cảm vào log.

**`legal_documents`** — danh mục văn bản luật.
Mỗi bản luật (Bộ luật Lao động 2019, Dân sự 2015) là một dòng, có `version` và `effective_date`. *Vì sao tách khỏi chunks:* để **versioning** — khi luật sửa đổi, thêm bản mới mà không phá dữ liệu cũ (đáp ứng rủi ro "luật thay đổi" trong proposal).

**`legal_chunks`** — "trái tim" của RAG.
| Cột | Kiểu | Ghi chú |
|---|---|---|
| id | UUID (PK) | |
| legal_document_id | UUID (FK) | thuộc văn bản luật nào |
| chapter, article_number, title | VARCHAR | **metadata bắt buộc** — nhờ nó mới trích dẫn được "Điều 25" chính xác. Đây là lỗi kinh điển: nếu chỉ lưu mỗi nội dung thì sau này không biết trích từ Điều nào |
| content | TEXT | nội dung điều/khoản |
| *(không có cột vector)* | — | Vector ngữ nghĩa **không lưu ở đây** mà nằm trong chỉ mục FAISS (file `.faiss`), liên kết ngược về dòng này qua `id`. Xem mục "Ba nơi lưu dữ liệu" ở trên |

### Nhóm 🟠 Tạm thời (xoá theo phiên)

**`analysis_sessions`** — một lần phân tích.
Giữ `working_text` (văn bản đang xử lý giữa các bước), `status` (uploaded → extracting → extracted → analyzing → completed → failed), `expires_at` (TTL). *Đây là chỗ giải quyết "luồng nhiều bước" mà nhiều nhóm quên.*

**`analysis_clauses`** — kết quả từng điều khoản của phiên.
Giữ `content`, `risk_level`, `is_violation`, `reason`, `confidence`. Khớp đúng **canonical JSON schema** trong file hướng dẫn (Phần B1). `session_id` FK với **ON DELETE CASCADE**.

**`clause_citations`** — trích dẫn của mỗi điều khoản.
| Cột | Ghi chú |
|---|---|
| clause_id (FK) | thuộc điều khoản nào |
| legal_chunk_id (FK, nét đứt) | **trỏ về đúng chunk luật đã truy xuất** — cực kỳ quan trọng: cho phép *kiểm chứng trích dẫn* (citation validation). Nếu LLM trích một điều luật không nằm trong các chunk đã lấy, ta phát hiện và loại — đây là cơ chế chống "ảo giác" (rủi ro số 1 trong proposal) |
| law, article, quote | thông tin hiển thị cho người dùng |

### Nhóm 🟢 Thống kê ẩn danh

**`analysis_stats`** — dữ liệu cho dashboard admin.
Mỗi lần phân tích xong, hệ thống ghi vào đây các dòng *ẩn danh*: `contract_type`, `law_type`, `violation_category` (vd "trial_period", "deposit", "termination"), `risk_level`. **Cố tình KHÔNG có FK tới user hay session** — để không thể truy ngược ai đã phân tích hợp đồng gì. *Lợi ích:* admin đếm được "lỗi thử việc quá hạn xuất hiện 22 lần" mà không đụng tới quyền riêng tư của ai.

---

## 4. Giải thích chi tiết từng bảng (đầy đủ, dễ hiểu cho người mới)

Phần này đi qua **từng bảng một**, trả lời hai câu hỏi cho mỗi bảng: *nó chứa gì* và *nó nối với bảng nào*. Đọc phần này nếu mục 3 ở trên còn quá cô đọng.

### 🔵 Nhóm xanh dương — Dữ liệu hệ thống, lưu lâu dài

#### 1. `users` — tài khoản người dùng

**Chứa gì:** mỗi dòng là một tài khoản (người dùng thường hoặc admin).

| Cột | Ý nghĩa |
|---|---|
| `id` (🔑 khoá chính) | Mã định danh duy nhất, dùng UUID (chuỗi ngẫu nhiên) thay vì số 1,2,3 để không ai đoán được hay dò được tài khoản khác |
| `email` (⭑ unique) | Dùng để đăng nhập, không được trùng giữa hai người |
| `password_hash` | **Không lưu mật khẩu thật**, chỉ lưu bản đã mã hoá một chiều (hash). Kể cả bạn có đọc được database cũng không lấy lại được mật khẩu gốc. **Cho phép NULL** — tài khoản đăng nhập bằng Google không có mật khẩu cục bộ |
| `auth_provider` | Tài khoản này đăng nhập kiểu nào: **`local`** (email + mật khẩu) hay **`google`** (Đăng nhập bằng Google) |
| `provider_user_id` | Mã định danh do Google cấp cho tài khoản đó (`sub` trong token). NULL với tài khoản `local`. *Vì sao cần:* người dùng có thể đổi email trên Google, nhưng mã này không đổi — nó mới là thứ nhận diện đúng người |
| `role` | Chỉ có 2 giá trị: `user` hoặc `admin` — quyết định người này vào được app hay dashboard admin |
| `is_active` | Cho phép khoá tài khoản (vi phạm, gian lận) mà không cần xoá dữ liệu |
| `created_at` | Ngày tạo tài khoản |

> **Vì sao không cần bảng `oauth_accounts` riêng:** ở MVP chỉ hỗ trợ **một** nhà cung cấp (Google), mỗi tài khoản gắn với đúng một cách đăng nhập — nên hai cột thêm vào `users` là đủ. Chỉ khi nào cho phép một người liên kết nhiều nhà cung cấp cùng lúc (Google + Facebook + Apple) mới cần tách bảng riêng.

**Liên kết đi ra:** đây là bảng "gốc", ba bảng khác trỏ ngược về nó — `refresh_tokens`, `audit_logs`, `analysis_sessions`. Nghĩa là: một user có thể có **nhiều** token, **nhiều** dòng nhật ký, **nhiều** phiên phân tích.

#### 2. `refresh_tokens` — vé đăng nhập dài hạn

**Chứa gì:** khi user đăng nhập, hệ thống không bắt họ đăng nhập lại liên tục — nó cấp một "vé" để tự động lấy quyền truy cập mới.

| Cột | Ý nghĩa |
|---|---|
| `id` | Mã của chính cái vé này |
| `user_id` (🔗 khoá ngoại) | Vé này thuộc về user nào — trỏ về `users.id` |
| `token_hash` | Mã hoá của vé (không lưu token thật, giống nguyên tắc password_hash) |
| `expires_at` | Vé hết hạn khi nào — hết hạn thì user phải đăng nhập lại |
| `revoked` | Đánh dấu vé đã bị thu hồi (ví dụ khi user bấm "Đăng xuất") |

**Liên kết:** trỏ về `users` — một user có thể có nhiều token (đăng nhập từ nhiều thiết bị).

#### 3. `audit_logs` — nhật ký hoạt động

**Chứa gì:** ghi lại "ai đã làm gì, lúc nào" — phục vụ bảo mật (NFR04).

| Cột | Ý nghĩa |
|---|---|
| `user_id` (🔗) | Ai thực hiện hành động — trỏ về `users.id` |
| `action` | Hành động gì, ví dụ "login", "upload_contract", "export_report" |
| `entity` | Hành động đó tác động lên đối tượng gì |
| `created_at` | Thời điểm |

**Liên kết:** trỏ về `users` — một user có nhiều dòng nhật ký theo thời gian.

#### 4. `legal_documents` — danh mục văn bản luật

**Chứa gì:** mỗi dòng là **một bộ luật** (không phải từng điều), ví dụ "Bộ luật Lao động 2019".

| Cột | Ý nghĩa |
|---|---|
| `title` | Tên văn bản luật |
| `law_type` | Loại: `labor` (lao động) hay `civil` (dân sự) |
| `version` | Phiên bản — quan trọng vì luật có thể sửa đổi theo thời gian |
| `effective_date` | Ngày luật có hiệu lực |
| `source` | Nguồn lấy văn bản (link, cổng thông tin pháp luật...) |

**Liên kết:** là bảng "cha" của `legal_chunks` — một bộ luật chứa **nhiều** điều/khoản.

#### 5. `legal_chunks` — từng điều luật đã cắt nhỏ (dùng cho RAG)

**Chứa gì:** đây là "kho tri thức" thật sự mà hệ thống AI tra cứu. Mỗi dòng là **một Điều luật cụ thể** đã được cắt ra riêng.

| Cột | Ý nghĩa |
|---|---|
| `legal_document_id` (🔗) | Điều này thuộc bộ luật nào — trỏ về `legal_documents.id` |
| `chapter` | Thuộc chương nào |
| `article_number` | Số điều, ví dụ "Điều 25" — **cực kỳ quan trọng** vì đây là cái sẽ hiện ra khi trích dẫn cho người dùng |
| `title` | Tiêu đề của điều luật đó, ví dụ "Thời gian thử việc" |
| `content` | Toàn văn nội dung điều luật |
| *(vector nằm ngoài bảng)* | Bản "dịch" nội dung điều luật sang dãy số để máy so sánh *ý nghĩa* câu văn được lưu trong **chỉ mục FAISS** (file `.faiss` + `.pickle`), không nằm trong PostgreSQL. FAISS ghi kèm `id` của dòng này để tra ngược về lấy nội dung gốc |

> **Mỗi dòng trong bảng này tương ứng với ba chỗ:** (1) nội dung gốc ở đây, (2) một vector trong FAISS, (3) một node `Article` trong Neo4j. Cả ba dùng chung `id` của dòng này làm mã liên kết — nhờ vậy dù tìm bằng vector hay bằng đồ thị, hệ thống đều quay về đúng dòng này để lấy nội dung chính xác.

**Liên kết:** nhận mũi tên từ `legal_documents` (một luật → nhiều điều), và **gửi mũi tên đứt nét** sang `clause_citations` — khi hệ thống trích dẫn một điều luật cho người dùng, nó trỏ thẳng về đúng dòng này để đảm bảo trích dẫn có thật, không bịa.

### 🟠 Nhóm cam — Dữ liệu tạm thời của một lần phân tích (sẽ bị xoá)

Ba bảng này đều có ghi chú "TẠM THỜI" — đây là điểm đặc biệt nhất của thiết kế: **không lưu hợp đồng của người dùng vĩnh viễn**, chỉ giữ trong lúc xử lý rồi xoá.

#### 6. `analysis_sessions` — một lượt người dùng phân tích hợp đồng

**Chứa gì:** mỗi lần một người dùng tải hợp đồng lên để phân tích, hệ thống tạo một dòng ở đây đại diện cho "phiên làm việc" đó.

| Cột | Ý nghĩa |
|---|---|
| `user_id` (🔗) | Ai đang phân tích — trỏ về `users.id` |
| `contract_type` | Hợp đồng lao động hay hợp đồng thuê nhà |
| `source_type` | Văn bản đến từ đâu: **`uploaded`** (user tải lên/chụp) hay **`generated`** (hệ thống tạo từ template). Sau bước này backend **không cần phân biệt** nữa — cả hai đều chỉ là `working_text`; cột này chỉ để thống kê xem bao nhiêu % user dùng tính năng tạo hợp đồng |
| `status` | Đang ở bước nào: `extracted` → `analyzing` → `completed` (hoặc `failed`) |
| `working_text` | Nội dung văn bản hợp đồng **đang được xử lý** (kể cả sau khi người dùng sửa lại OCR) |
| `analysis_started_at` / `completed_at` | Mốc thời gian bắt đầu/kết thúc phân tích — dùng để tính `processing_time` phục vụ NFR01 (< 60 giây) |
| `created_at` / `expires_at` | Tạo lúc nào, và quan trọng nhất — **hết hạn lúc nào**. Ghi chú "xoá theo TTL (NFR03)" nghĩa là hệ thống tự động xoá dòng này sau một thời gian, để không lưu hợp đồng gốc mãi mãi |

**Liên kết:** nhận mũi tên từ `users`, và gửi mũi tên sang `analysis_clauses` — một phiên phân tích ra **nhiều** điều khoản kết quả.

> **Quan trọng — một session = một lượt analysis.** `analysis_sessions.id` **chính là** ID của lượt phân tích; hệ thống **không** có `analysis_id` riêng. Nhờ vậy toàn bộ luồng dùng đúng một ID xuyên suốt: `POST /contracts/{session_id}/analyze` → `GET /analysis/{session_id}`. Chỉ khi nào cho phép một hợp đồng chạy nhiều lần phân tích khác nhau mới cần tách thêm bảng `analyses`.

> **Ghi chú về file tạm:** hệ thống gộp upload + trích xuất vào **một request duy nhất**, nên không cần lưu file gốc giữa các bước — chỉ có `working_text`. Đây là lựa chọn có chủ đích: đơn giản hơn và sạch hơn về quyền riêng tư (NFR03).

#### 7. `analysis_clauses` — kết quả phân tích từng điều khoản

**Chứa gì:** mỗi dòng là **một điều khoản** trong hợp đồng đã được AI đánh giá.

| Cột | Ý nghĩa |
|---|---|
| `session_id` (🔗) | Điều khoản này thuộc phiên phân tích nào — trỏ về `analysis_sessions.id` |
| `clause_no` | Số thứ tự điều khoản (Điều 1, Điều 2...) |
| `content` | Nội dung điều khoản đó trong hợp đồng |
| `assessment_status` | **`ASSESSED`** = đã đánh giá được, hoặc **`INSUFFICIENT_EVIDENCE`** = không đủ căn cứ. Tách riêng vì "AI đánh giá là an toàn" **khác hoàn toàn** "AI không biết" |
| `risk_level` | Mức rủi ro: HIGH / MEDIUM / LOW. **NULL** khi `INSUFFICIENT_EVIDENCE` |
| `is_violation` | Có vi phạm luật hay không. **NULL** khi `INSUFFICIENT_EVIDENCE` |
| `reason` | Lời giải thích vì sao bị đánh giá như vậy |
| `confidence` | Độ tin cậy của AI (0.0 đến 1.0) |

**Liên kết:** ghi chú "ON DELETE CASCADE" — khi `analysis_sessions` (phiên) bị xoá, tất cả `analysis_clauses` thuộc phiên đó **tự động bị xoá theo**, không cần xoá tay từng dòng. Và nó gửi mũi tên tiếp sang `clause_citations`.

> **Phân biệt `id` và `clause_no`:** `id` là UUID trong database (máy dùng để tham chiếu, ví dụ khi gọi API theo từng điều khoản); `clause_no` là số điều khoản người dùng nhìn thấy ("Điều 3"). Hai thứ khác nhau, không được dùng lẫn.

> **Vì sao phải tách `INSUFFICIENT_EVIDENCE` khỏi `LOW`:** nếu gộp chung, một điều khoản mà RAG không tìm được luật liên quan sẽ bị đếm là "rủi ro thấp" — sai về mặt logic và **làm sai lệch chỉ số đánh giá**. Ví dụ 100 điều khoản: 50 thực sự LOW + 20 không đủ căn cứ, nếu gộp thì báo cáo hiện `risk_low_count = 70`, gây hiểu nhầm nghiêm trọng. Trong công thức đánh giá, một điều khoản `INSUFFICIENT_EVIDENCE` mà thực tế **có** vi phạm phải tính là **False Negative** (bỏ sót), vì hệ thống đã không cảnh báo.

#### 8. `clause_citations` — trích dẫn căn cứ pháp lý cho từng điều khoản

**Chứa gì:** mỗi dòng là **một trích dẫn luật** làm bằng chứng cho một điều khoản bị đánh giá rủi ro.

| Cột | Ý nghĩa |
|---|---|
| `clause_id` (🔗) | Trích dẫn này thuộc điều khoản nào — trỏ về `analysis_clauses.id` |
| `legal_chunk_id` (🔗) | **Trỏ về đúng điều luật thật** trong kho `legal_chunks` — đây là chỗ quan trọng nhất chống AI "bịa luật": nếu AI nói trích Điều nào đó mà không có ID thật ở đây, hệ thống biết ngay là sai |
| `law` / `article` | Tên luật và số điều (để hiển thị cho người dùng, không cần join bảng khác) |
| `quote` | Đoạn trích nguyên văn từ điều luật đó |

**Liên kết:** nhận từ `analysis_clauses` (một điều khoản có thể có nhiều trích dẫn), và có đường nối (nét đứt) tới `legal_chunks` — đây chính là "cầu nối" đảm bảo trích dẫn là thật.

#### 9. `analysis_messages` — hội thoại hỏi thêm về một điều khoản (tính năng Chat)

**Chứa gì:** mỗi dòng là **một tin nhắn** trong cuộc hội thoại giữa user và LexGuard về *một điều khoản cụ thể*.

| Cột | Ý nghĩa |
|---|---|
| `session_id` (🔗) | Thuộc phiên phân tích nào — trỏ về `analysis_sessions.id` |
| `clause_id` (🔗) | Đang hỏi về điều khoản nào — trỏ về `analysis_clauses.id` |
| `role` | `user` (câu hỏi) hoặc `assistant` (câu trả lời của hệ thống) |
| `content` | Nội dung tin nhắn |
| `answer_status` | Chỉ có ở tin nhắn `assistant`: `ANSWERED` / `INSUFFICIENT_EVIDENCE` / `OUT_OF_SCOPE` |
| `citation_chunk_ids` | JSONB chứa danh sách `legal_chunks.id` đã dùng làm căn cứ. *Vì sao cần:* nếu không lưu, khi user mở lại app thì các câu trả lời cũ **mất hết trích dẫn** trong khi lúc đầu có — bất nhất về trải nghiệm |
| `created_at` | Thời điểm, dùng để sắp xếp hội thoại |

**Liên kết:** nhận mũi tên từ cả `analysis_sessions` và `analysis_clauses`, cả hai đều **ON DELETE CASCADE**.

> **Không cần bảng `conversations` riêng.** Cặp `session_id + clause_id` **chính là** định danh của một thread chat — mọi tin nhắn có cùng cặp này thuộc cùng một cuộc hội thoại. Mỗi câu hỏi là một request và một lần gọi LLM mới, nhưng **không** tạo hội thoại mới.

> **LLM không có trí nhớ — backend là nguồn chân lý.** Mỗi lần gọi, backend tự dựng lại ngữ cảnh: điều khoản hiện tại + kết quả phân tích của nó + 3–5 tin nhắn gần nhất + luật vừa truy xuất. Nhờ vậy đổi nhà cung cấp LLM mà chat vẫn chạy, và không phụ thuộc cơ chế memory của bên thứ ba.

> **Chat biến mất cùng hợp đồng.** Khi phiên hết hạn, cascade xoá luôn toàn bộ tin nhắn — phù hợp NFR03. Cần nói rõ với người dùng trên giao diện: *"Nội dung phân tích và trao đổi chỉ được lưu tạm trong phiên."*

### 🟢 Nhóm xanh lá — Lưu lâu dài nhưng chỉ giữ số liệu tóm tắt

#### 10. `analysis_history` — lịch sử phân tích của riêng từng user (có tên riêng)

**Chứa gì:** phục vụ màn "Lịch sử" của người dùng — hiện lại các lần đã phân tích (ví dụ: *"HĐ thuê mặt bằng quận 1" — 08/09/2026 — Hợp đồng lao động — High: 2, Medium: 1, Low: 5*) **mà không hiện lại toàn bộ hợp đồng**.

| Cột | Ý nghĩa |
|---|---|
| `id` (🔑) | Khoá chính |
| `user_id` (🔗) | Lịch sử của ai — trỏ về `users.id`. **Khác với `analysis_stats`**: bảng này CÓ gắn với user, vì mục đích là để chính người dùng xem lại lịch sử của mình |
| `label` | **Tên riêng do user tự đặt** cho lần phân tích, ví dụ "HĐ thuê mặt bằng quận 1". Giúp user dễ nhận ra hợp đồng nào là hợp đồng nào thay vì chỉ thấy ngày + loại. Cho phép để trống (khi đó app hiện mặc định "ngày + loại hợp đồng") |
| `contract_type` | Loại hợp đồng của lần phân tích đó |
| `risk_high_count`, `risk_medium_count`, `risk_low_count` | Chỉ đếm **số lượng** điều khoản theo từng mức rủi ro — đủ để vẽ đúng khối tóm tắt, nhưng **không lưu nội dung** từng điều khoản |
| `insufficient_count` | Số điều khoản "Không đủ căn cứ". **Bắt buộc phải có** cột này, nếu không tổng bốn nhóm sẽ không khớp số điều khoản thật và màn Lịch sử hiện thiếu |
| `created_at` | Ngày phân tích — dùng để sắp xếp lịch sử theo thời gian |

**Liên kết:** nhận mũi tên từ `users` (một user có nhiều dòng lịch sử theo thời gian). Dòng dữ liệu này được ghi **cùng lúc** với lúc hệ thống ghi `analysis_stats` — tức ngay *trước khi* `analysis_sessions` (và các bảng cam đi kèm) hết hạn và bị xoá, hệ thống trích một bản tóm tắt bỏ vào đây để giữ lại vĩnh viễn cho riêng user đó.

**Vì sao thêm cột `label` là an toàn:** `label` chỉ là một chuỗi tên gọi do user gõ, không phải nội dung hợp đồng, không đụng gì tới pipeline RAG/LLM. Đây thuần là thêm một cột `VARCHAR` để cải thiện trải nghiệm — không ảnh hưởng luồng phân tích chính.

**Vì sao không vi phạm NFR03:** bảng này chỉ lưu tên gọi + con số đếm, không có `content`, không có trích dẫn. Giống hoá đơn ghi "3 món, tổng 150k" chứ không ghi lại cả thực đơn.

#### 11. `analysis_stats` — số liệu thống kê cho admin (ẩn danh)

**Chứa gì:** sau mỗi lần phân tích xong, trước khi xoá dữ liệu tạm ở nhóm cam, hệ thống trích ra vài con số **không định danh được** để lưu mãi mãi phục vụ thống kê.

| Cột | Ý nghĩa |
|---|---|
| `anonymous_analysis_id` | UUID **ngẫu nhiên** đại diện cho một lượt phân tích, **không** FK tới session/user. Vì một hợp đồng có thể sinh nhiều dòng vi phạm, nếu chỉ `COUNT(*)` thì đếm sai số lượt phân tích. Có cột này thì `COUNT(DISTINCT anonymous_analysis_id)` mới ra đúng `total_analyses` — mà vẫn không truy ngược được về ai |
| `contract_type` | Loại hợp đồng (lao động/thuê nhà) |
| `law_type` | Loại luật liên quan |
| `violation_category` | Loại vi phạm, ví dụ "thời gian thử việc", "tiền cọc" |
| `risk_level` | Mức rủi ro |
| `created_at` | Thời điểm |

**Liên kết:** đây là bảng **duy nhất không có mũi tên nối tới ai cả** — đúng như ghi chú "ẩn danh, không FK tới user/session, nguồn thống kê admin". Đây là chủ đích: admin xem được "tháng này có 22 hợp đồng vi phạm về thời gian thử việc" mà **không thể** biết đó là hợp đồng của người dùng nào.

### Tổng kết luồng dữ liệu chảy qua các bảng

Hình dung theo một lượt sử dụng thật: **user** đăng nhập (tạo `refresh_tokens`, ghi `audit_logs`) → tải hợp đồng lên tạo một `analysis_sessions` → hệ thống tách hợp đồng thành từng `analysis_clauses`, mỗi điều khoản tra cứu `legal_chunks` (kho luật) để tạo ra `clause_citations` → sau khi xong, trích số liệu ẩn danh vào `analysis_stats` **và** trích một dòng tóm tắt (kèm `user_id` + `label`) vào `analysis_history` cho màn Lịch sử → một thời gian sau, `analysis_sessions` hết hạn và **tự xoá cùng toàn bộ** `analysis_clauses`, `clause_citations` — chỉ còn `analysis_stats` (ẩn danh, cho admin) và `analysis_history` (gắn user, cho màn Lịch sử) ở lại vĩnh viễn dưới dạng số liệu tóm tắt.

### Hiển thị điều luật gốc kèm kết quả LLM (cầu nối `clause_citations` → `legal_chunks`)

Đây là yêu cầu: *khi LLM trả kết quả, phải bóc tách điều luật được trích, tìm lại trong kho luật RAG đã nạp, và hiển thị nội dung điều luật gốc kèm kết quả.* Thiết kế hiện tại **đã hỗ trợ sẵn** điều này, không cần thêm bảng — nhờ khoá ngoại `clause_citations.legal_chunk_id` trỏ về `legal_chunks`. Luồng cụ thể:

1. Ở bước RAG, với mỗi điều khoản hệ thống đã truy xuất được vài `legal_chunks` liên quan (mỗi chunk là một Điều luật thật, có `content`, `title`, `article_number`).
2. LLM đánh giá và trả về trích dẫn (vd "Điều 25"). Backend **bóc tách** điều luật này và **khớp** với chunk tương ứng trong số các chunk vừa truy xuất → lưu `legal_chunk_id` vào `clause_citations` (đồng thời lưu `law`, `article`, `quote` để hiển thị nhanh).
3. Khi app hiển thị kết quả: đọc `clause_citations` → theo `legal_chunk_id` **join** sang `legal_chunks` → lấy **toàn văn điều luật gốc** (`content`, `title`) hiện ra cạnh cảnh báo của LLM. User bấm vào "Điều 25 – BLLĐ 2019" là thấy đầy đủ nội dung điều luật thật.

**Lợi ích kép:** (a) người dùng đọc được căn cứ pháp lý gốc, không chỉ lời của AI; (b) đây chính là cơ chế *kiểm chứng trích dẫn* — nếu LLM trích một điều luật **không nằm trong** số chunk đã truy xuất (tức không khớp được `legal_chunk_id` nào), hệ thống phát hiện ngay và loại/đánh dấu "Không đủ căn cứ". Nhờ vậy chống được "ảo giác" (rủi ro số 1 trong proposal). *Lưu ý:* `quote` trong `clause_citations` là đoạn trích ngắn để hiển thị nhanh; muốn xem **toàn văn** điều luật thì lấy từ `legal_chunks.content` qua `legal_chunk_id`.

---

## 5. Graph Schema — cấu trúc dữ liệu trong Neo4j

> ⚠️ **Đừng nhầm ERD với Graph Schema.** ERD (phần trên) mô tả *bảng nào liên kết với bảng nào* trong PostgreSQL. Graph Schema (phần này) mô tả *thực thể nào có quan hệ gì với thực thể nào* trong Neo4j. Hai cách mô hình hoá khác nhau, phục vụ hai mục đích khác nhau.

### 5.1 Các loại node

| Node | Đại diện cho | Thuộc tính chính |
|---|---|---|
| `(:LegalDocument)` | Một bộ luật | `chunk_id` (nếu có), `title`, `law_type`, `version` |
| `(:Chapter)` | Một chương trong bộ luật | `title`, `number` |
| `(:Article)` | **Một Điều luật** — node quan trọng nhất | `chunk_id` ⭐, `article_number`, `title` |

> ⭐ **`chunk_id` là cầu nối quan trọng nhất.** Nó chính là `legal_chunks.id` bên PostgreSQL. Khi đồ thị tìm ra một Điều liên quan, backend lấy `chunk_id` này quay về PostgreSQL để đọc **nội dung gốc chính xác** — Neo4j không cần lưu toàn văn điều luật.

### 5.2 Các loại quan hệ

| Quan hệ | Ý nghĩa | Ví dụ |
|---|---|---|
| `REFERENCES` | Điều A dẫn chiếu tới Điều B | Điều 25 nói "theo quy định tại Điều 24" → `(Điều 25)-[:REFERENCES]->(Điều 24)` |
| `PART_OF` | Điều thuộc về chương nào | `(Điều 25)-[:PART_OF]->(Chương III)` |
| `CONTAINS` | Bộ luật chứa chương/điều | `(BLLĐ 2019)-[:CONTAINS]->(Chương III)` |
| `AMENDS` | Luật mới sửa đổi luật cũ | `(Luật 2024)-[:AMENDS]->(Luật 2019)` |

> **Bắt đầu chỉ với `REFERENCES` và `PART_OF`.** Đây là hai quan hệ có giá trị nhất và dễ trích xuất nhất. `AMENDS` chỉ thêm khi dữ liệu thực sự có luật sửa đổi. **Tránh lỗi phổ biến:** tạo hàng chục loại quan hệ (`MENTIONS`, `SIMILAR_TO`, `CONFLICTS_WITH`…) rồi không dùng vào truy vấn nào — đó là xây đồ thị để khoe đồ thị, không phải để giải quyết bài toán truy xuất.

### 5.3 Sơ đồ đồ thị mẫu

```
        (:LegalDocument "Bộ luật Lao động 2019")
                    │ CONTAINS
                    ↓
            (:Chapter "Chương III")
                    │ CONTAINS
                    ↓
        (:Article {chunk_id: "A25", article_number: "Điều 25"})
                    │ REFERENCES
                    ↓
        (:Article {chunk_id: "A24", article_number: "Điều 24"})
```

### 5.4 Quan hệ được tạo ra bằng cách nào

Theo `solution.md`, dùng **trích xuất bằng quy tắc (rule-based, regex)** — không dùng LLM để tạo đồ thị:

```
Đọc nội dung Điều 25: "...thực hiện theo quy định tại Điều 24..."
        ↓  regex bắt mẫu: Điều\s+(\d+)
Phát hiện: Điều 25 có nhắc tới Điều 24
        ↓  Đối chiếu PostgreSQL: Điều 24 có tồn tại thật không?
        ↓  Có
Tạo quan hệ: (Điều 25)-[:REFERENCES]->(Điều 24)
```

> **Vì sao không để LLM tự tạo đồ thị:** trích dẫn pháp luật Việt Nam có mẫu câu khá cố định ("theo quy định tại Điều…"), nên regex bắt được phần lớn mà **tất định, miễn phí, không bịa**. Nếu để LLM tự sinh quan hệ, ta lại thêm một nguồn sai mới — đồ thị dựng sai sẽ khiến hệ thống lấy nhầm căn cứ dù LLM hoàn toàn trung thực. **Luôn đối chiếu với PostgreSQL trước khi tạo quan hệ.**

### 5.5 Ví dụ truy vấn Cypher

Cypher là ngôn ngữ truy vấn của Neo4j, vai trò giống SQL với PostgreSQL:

```cypher
// Tìm các Điều mà Điều 25 dẫn chiếu tới
MATCH (a:Article {article_number: 'Điều 25'})-[:REFERENCES]->(b:Article)
RETURN b.chunk_id, b.article_number, b.title;
```

```cypher
// Mở rộng 2 bước: Điều 25 → Điều 24 → Điều mà 24 dẫn chiếu
MATCH (a:Article {article_number: 'Điều 25'})-[:REFERENCES*1..2]->(b:Article)
RETURN DISTINCT b.chunk_id, b.article_number;
```

---

## 6. Quan hệ giữa các bảng (tóm tắt)

```
users            1 ──< refresh_tokens        (một user, nhiều token)
users            1 ──< audit_logs
users            1 ──< analysis_sessions
users            1 ──< analysis_history       (lịch sử cá nhân: tên riêng + số liệu)
legal_documents  1 ──< legal_chunks
analysis_sessions 1 ──< analysis_clauses     (ON DELETE CASCADE)
analysis_clauses  1 ──< clause_citations      (ON DELETE CASCADE)
analysis_sessions 1 ──< analysis_messages    (ON DELETE CASCADE)
analysis_clauses  1 ──< analysis_messages    (thread = session_id + clause_id)
legal_chunks     1 ──< clause_citations       (để hiển thị điều luật gốc & kiểm chứng)
analysis_stats   —  (độc lập, ẩn danh, không quan hệ với user/session)
```

---

## 7. Vòng đời một lần phân tích (đi qua các bảng)

1. User đăng nhập → kiểm tra `users`, cấp token (`refresh_tokens`), ghi `audit_logs`.
2. Đưa hợp đồng vào hệ thống theo **một trong hai đường**: (a) **Upload** — tải/chụp file, đã gộp cả trích xuất/OCR trong một request (`source_type='uploaded'`); hoặc (b) **Generate** — chọn template, điền thông tin, backend render tất định (`source_type='generated'`). Cả hai đều tạo ra một `analysis_sessions` với `status='extracted'` và `working_text` đã có — từ đây mọi bước sau **dùng chung**.
3. User xem lại và sửa text nếu OCR sai → cập nhật `analysis_sessions.working_text`.
4. Analyze → tách điều khoản → mỗi điều khoản chạy **tìm kiếm lai**: FAISS tìm theo ngữ nghĩa + Neo4j tìm theo quan hệ → gộp lại (ưu tiên kết quả từ đồ thị) → lấy nội dung gốc từ `legal_chunks` qua `chunk_id` → LLM đánh giá → ghi `analysis_clauses` + `clause_citations` (mỗi trích dẫn gắn `legal_chunk_id` để vừa kiểm chứng vừa hiển thị được toàn văn điều luật gốc).
5. Ghi vài dòng ẩn danh vào `analysis_stats`, và một dòng tóm tắt (kèm `user_id` + `label`) vào `analysis_history`.
6. App hiển thị kết quả chi tiết (đọc từ `analysis_clauses`/`clause_citations`, join `legal_chunks` để hiện điều luật gốc); màn "Lịch sử" đọc từ `analysis_history` (hiện tên riêng/ngày/loại + số lượng theo mức rủi ro, không hiện nội dung).
7. (Tuỳ chọn) User hỏi thêm về một điều khoản → ghi `analysis_messages` (`role='user'` rồi `role='assistant'`), mỗi câu hỏi chạy lại RAG và gọi LLM một lần.
8. Phiên hết hạn / user xong → xoá `analysis_sessions` → **cascade** xoá clauses + citations + messages. Nội dung hợp đồng biến mất; chỉ còn `analysis_stats` (ẩn danh) và `analysis_history` (tóm tắt gắn user) ở lại.

---

## 8. Những quyết định "senior" giúp tránh rắc rối về sau

- **UUID làm khoá chính:** an toàn hơn ID tăng dần khi lộ qua API; dễ merge dữ liệu nhiều nguồn.
- **Enum cho role/status/risk_level:** ràng buộc giá trị hợp lệ ngay ở database, tránh dữ liệu rác ("HIGHH", "amin"...).
- **Chỉ lưu hash mật khẩu & token:** nguyên tắc bảo mật cơ bản.
- **Tách persistent / transient / anonymized:** vừa đáp ứng NFR03, vừa cho phép thống kê — điểm mạnh khi bảo vệ.
- **`legal_chunk_id` trong citations:** biến "trích dẫn" từ *lời nói của LLM* thành *thứ kiểm chứng được* — trực tiếp chống hallucination.
- **Metadata điều/khoản đầy đủ trong `legal_chunks`:** đảm bảo trích dẫn chính xác tới từng Điều.
- **Versioning cho `legal_documents`:** sẵn sàng khi luật sửa đổi.
- **TTL + cascade:** dọn dữ liệu nhạy cảm tự động, không cần xoá thủ công.

---

## 9. Gợi ý DDL (PostgreSQL) rút gọn để nhóm bắt đầu

```sql
CREATE TYPE user_role     AS ENUM ('user','admin');
CREATE TYPE auth_provider AS ENUM ('local','google');
CREATE TYPE contract_type AS ENUM ('labor','lease');
CREATE TYPE law_type      AS ENUM ('labor','civil');
CREATE TYPE risk_level    AS ENUM ('HIGH','MEDIUM','LOW');
CREATE TYPE session_status AS ENUM
  ('extracted','analyzing','completed','failed');
CREATE TYPE assessment_status AS ENUM ('ASSESSED','INSUFFICIENT_EVIDENCE');
CREATE TYPE source_type       AS ENUM ('uploaded','generated');
CREATE TYPE message_role      AS ENUM ('user','assistant');
CREATE TYPE answer_status     AS ENUM ('ANSWERED','INSUFFICIENT_EVIDENCE','OUT_OF_SCOPE');

CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email VARCHAR(255) UNIQUE NOT NULL,
  password_hash VARCHAR(255),              -- NULL khi auth_provider = 'google'
  auth_provider auth_provider NOT NULL DEFAULT 'local',
  provider_user_id VARCHAR(255),           -- mã Google cấp (sub); NULL với tài khoản local
  role user_role NOT NULL DEFAULT 'user',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT now()
);

-- Ràng buộc toàn vẹn: local phải có mật khẩu, google phải có provider_user_id
ALTER TABLE users ADD CONSTRAINT chk_auth_consistency CHECK (
  (auth_provider = 'local'  AND password_hash IS NOT NULL) OR
  (auth_provider = 'google' AND provider_user_id IS NOT NULL)
);
CREATE UNIQUE INDEX idx_users_provider ON users (auth_provider, provider_user_id)
  WHERE provider_user_id IS NOT NULL;

CREATE TABLE refresh_tokens (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token_hash VARCHAR(255) NOT NULL,
  expires_at TIMESTAMP NOT NULL,
  revoked BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE audit_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  action VARCHAR(100) NOT NULL,
  entity VARCHAR(100),
  created_at TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE legal_documents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  title VARCHAR(255) NOT NULL,
  law_type law_type NOT NULL,
  version VARCHAR(50),
  effective_date DATE,
  source VARCHAR(255)
);

CREATE TABLE legal_chunks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  legal_document_id UUID NOT NULL REFERENCES legal_documents(id) ON DELETE CASCADE,
  chapter VARCHAR(100),
  article_number VARCHAR(50) NOT NULL,
  title VARCHAR(255),
  content TEXT NOT NULL
  -- KHÔNG có cột vector: embedding nằm trong chỉ mục FAISS (file .faiss),
  -- liên kết ngược về dòng này qua cột id.
);
CREATE INDEX idx_chunks_article ON legal_chunks (legal_document_id, article_number);

CREATE TABLE analysis_sessions (   -- id CHÍNH LÀ id của một lượt analysis
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  contract_type contract_type NOT NULL,   -- user bắt buộc chọn, không auto-detect
  source_type source_type NOT NULL DEFAULT 'uploaded',  -- 'generated' khi tạo từ template
  status session_status NOT NULL DEFAULT 'extracted',
  working_text TEXT,
  analysis_started_at TIMESTAMP,   -- để tính processing_time
  completed_at TIMESTAMP,
  created_at TIMESTAMP NOT NULL DEFAULT now(),
  expires_at TIMESTAMP NOT NULL DEFAULT now() + INTERVAL '24 hours'
);

CREATE TABLE analysis_clauses (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL REFERENCES analysis_sessions(id) ON DELETE CASCADE,
  clause_no INT,                       -- "Điều 3" — số user nhìn thấy
  content TEXT,
  assessment_status assessment_status NOT NULL DEFAULT 'ASSESSED',
  risk_level risk_level,               -- NULL khi INSUFFICIENT_EVIDENCE
  is_violation BOOLEAN,                -- NULL khi INSUFFICIENT_EVIDENCE
  reason TEXT,
  confidence FLOAT
);

CREATE TABLE clause_citations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  clause_id UUID NOT NULL REFERENCES analysis_clauses(id) ON DELETE CASCADE,
  legal_chunk_id UUID REFERENCES legal_chunks(id) ON DELETE SET NULL,
  law VARCHAR(255),
  article VARCHAR(50),
  quote TEXT
);

CREATE TABLE analysis_messages (   -- chat theo clause; thread = session_id + clause_id
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL REFERENCES analysis_sessions(id) ON DELETE CASCADE,
  clause_id UUID NOT NULL REFERENCES analysis_clauses(id) ON DELETE CASCADE,
  role message_role NOT NULL,
  content TEXT NOT NULL,
  answer_status answer_status,          -- chỉ có ở role='assistant'
  citation_chunk_ids JSONB,             -- ["uuid", ...] để khôi phục trích dẫn
  created_at TIMESTAMP NOT NULL DEFAULT now()
);
CREATE INDEX idx_messages_thread ON analysis_messages (session_id, clause_id, created_at);

CREATE TABLE analysis_history (   -- lâu dài, gắn user, tên riêng + số liệu tóm tắt
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  label VARCHAR(255),               -- tên riêng do user đặt (có thể để trống)
  contract_type contract_type,
  risk_high_count INT DEFAULT 0,
  risk_medium_count INT DEFAULT 0,
  risk_low_count INT DEFAULT 0,
  insufficient_count INT DEFAULT 0,   -- số điều khoản "Không đủ căn cứ"
  created_at TIMESTAMP NOT NULL DEFAULT now()
);

CREATE TABLE analysis_stats (   -- ẩn danh, không FK tới user/session
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  anonymous_analysis_id UUID NOT NULL,  -- nhóm các dòng cùng một lượt phân tích
  contract_type contract_type,
  law_type law_type,
  violation_category VARCHAR(100),
  risk_level risk_level,
  created_at TIMESTAMP NOT NULL DEFAULT now()
);
```

> Ghi chú: `working_text` giữ tạm trong lúc phân tích. Nếu muốn "sạch" hơn nữa, có thể để `working_text` trong Redis (cùng hệ với Celery) thay vì PostgreSQL — nhưng để trong session row kèm TTL là đủ và đơn giản cho đồ án.

---

## 10. Tóm tắt lợi ích của thiết kế này

Thiết kế này **không phải nhiều bảng cho phức tạp**, mà mỗi bảng có lý do rõ ràng: đáp ứng đúng các FR/NFR của proposal (RAG có trích dẫn kiểm chứng được, không lưu hợp đồng, thống kê admin, RBAC, audit), dễ mở rộng (versioning luật, thêm loại hợp đồng), an toàn (hash, UUID, enum, TTL), và biến ràng buộc quyền riêng tư thành điểm mạnh khi bảo vệ. Đây là nền vững để nhóm code backend mà không phải sửa cấu trúc giữa chừng.

Hai lợi ích riêng của kiến trúc GraphRAG (PostgreSQL + Neo4j + FAISS):

| Quyết định | Lợi ích |
|---|---|
| Tách chỉ mục tìm kiếm (FAISS, Neo4j) khỏi nguồn dữ liệu gốc (PostgreSQL) | Dựng lại chỉ mục bất cứ lúc nào mà không sợ mất dữ liệu; đổi công nghệ tìm kiếm cũng không phải sửa ERD |
| Node Neo4j chỉ lưu `chunk_id`, không lưu toàn văn | Không lưu trùng nội dung ở hai nơi; nội dung điều luật luôn lấy từ một nguồn duy nhất nên không bao giờ lệch |
