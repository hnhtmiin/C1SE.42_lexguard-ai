# HƯỚNG DẪN THỰC HIỆN DỰ ÁN — LexGuard AI
### Công cụ AI hỗ trợ chẩn đoán & bóc tách vi phạm hợp đồng lao động / thuê nhà
**Dành cho nhóm C1SE.42 — bám sát proposal, giữ nguyên công nghệ proposal, đi theo đúng timeline 7 sprint.**

> Cách đọc tài liệu này: đọc **Phần A** để hiểu bức tranh tổng thể (bắt buộc, cả nhóm đọc). **Phần B** là ba thứ phải chốt trước khi code. **Phần C** là kế hoạch làm theo từng sprint. **Phần D** là cách làm việc nhóm. **Phần E** là việc làm ngay tuần này.

---

## PHẦN A — HIỂU TRƯỚC KHI LÀM

### A1. Trái tim của dự án

Dù dự án có nhiều mảnh, tất cả chỉ phục vụ **một đường chạy duy nhất**:

```
Hợp đồng (PDF/DOCX/ảnh)
   → Trích xuất văn bản (đọc file / OCR)
   → Tách thành từng điều khoản
   → Với mỗi điều khoản: tìm điều luật liên quan (RAG)
   → LLM đánh giá rủi ro dựa trên luật tìm được
   → Báo cáo: mức rủi ro + giải thích + trích dẫn điều luật
```

**Ghi nhớ:** mục tiêu trước mắt KHÔNG phải "làm app đẹp", mà là cho một hợp đồng đi **xuyên suốt** đường trên và trả về ít nhất một cảnh báo có trích dẫn đúng. Khi đường này chạy, dự án đã có "linh hồn"; mọi thứ còn lại (camera, PDF report, admin, thông báo đẩy) là lớp hoàn thiện thêm.

### A2. Năm nguyên tắc vàng (giải thích vì sao)

1. **Thiết kế trước khi code (Sprint 0).** Không ai mở máy code tính năng ngày đầu. Phải có bản thiết kế (giao diện, database, API) để mọi người làm cùng hướng. *Tác dụng:* tránh làm xong rồi đập đi vì hiểu sai nhau.

2. **Walking skeleton — dựng "bộ xương biết đi" sớm.** Làm một lát mỏng chạy xuyên đầu-cuối (app gửi file → backend trả về kết quả *giả* → app hiển thị) ngay từ sprint đầu. *Tác dụng:* khử rủi ro tích hợp — biết chắc ba mảnh (app/backend/AI) nối được với nhau *trước khi* đổ công sức vào từng mảnh.

3. **Làm phần rủi ro nhất trước (critical path).** Phần khó và bất định nhất là RAG (kho luật → truy xuất → đối chiếu). Phải làm sớm, không để cuối. *Tác dụng:* nếu RAG có vấn đề, còn thời gian xoay xở; nếu để cuối mới phát hiện thì vỡ dự án.

4. **Chia lát dọc, không chia lát ngang.** Mỗi sprint bàn giao một *năng lực người dùng hoàn chỉnh* (chạy được từ app đến kết quả), không phải "sprint này làm hết backend, sprint sau làm hết frontend". *Tác dụng:* luôn có thứ chạy được để demo và kiểm chứng; tránh thảm hoạ "ghép cuối kỳ".

5. **Đánh giá liên tục.** Dựng bộ đo (Precision/Recall/F1) và bộ dữ liệu có nhãn ngay từ đầu, chạy mỗi sprint khi RAG đã có. *Tác dụng:* biết mình đang tiến hay lùi bằng con số; khi bảo vệ trả lời được "tốt là bao nhiêu %".

**MVP bắt buộc** = app + backend + RAG + báo cáo rủi ro. **Có thể cắt nếu trễ (theo thứ tự ưu tiên giảm dần):** tạo hợp đồng từ template → web admin → chat theo điều khoản. Luôn ưu tiên MVP.

**Hai tính năng mở rộng (sau MVP):**
- **Tạo hợp đồng từ template** — phục vụ user *chưa có* hợp đồng. Render tất định, **không dùng LLM**, chi phí và rủi ro thấp; tận dụng gần hết kiến trúc sẵn có. Nếu chỉ làm được một tính năng mở rộng, chọn cái này.
- **Chat hỏi thêm về điều khoản** — **chỉ bắt tay khi RAG lõi đã đạt chỉ số mục tiêu** (khoảng cuối Sprint 4), vì chat dựa trên chính RAG đó: retrieval sai thì chat cũng sai, mà lại tốn thêm chi phí LLM. Bắt buộc kèm **giới hạn 20 câu/phiên**, và **không tính vào chỉ số Precision/Recall** đã cam kết.

### A3. Công nghệ dùng trong dự án (giữ nguyên theo proposal)

| Mảng | Công nghệ | Dùng để làm gì |
|---|---|---|
| App di động (người dùng) | **Flutter (Dart, Android)** | Giao diện: chụp/tải hợp đồng, xem báo cáo rủi ro, xuất/chia sẻ PDF |
| Dashboard web (admin) | **Next.js (React) + Tailwind/Ant Design** | Quản lý tài khoản, kho luật, xem thống kê lỗi phổ biến |
| Backend | **Python + FastAPI** | Nhận request từ app/web, điều phối pipeline, xác thực & phân quyền (RBAC) |
| Cơ sở dữ liệu | **PostgreSQL** | Lưu tài khoản, nội dung gốc điều luật, thống kê ẩn danh (không lưu hợp đồng gốc) |
| Đồ thị quan hệ luật | **Neo4j** | Lưu quan hệ giữa các điều luật (Điều nào dẫn chiếu Điều nào, thuộc chương nào) |
| Chỉ mục ngữ nghĩa | **FAISS** | Lưu vector của điều luật ra file, tìm điều luật "gần nghĩa" với câu hỏi |
| Mô hình tạo vector | **sentence-transformers** (`all-MiniLM-L6-v2`) | Biến câu văn thành dãy số để so sánh ý nghĩa — chạy tại máy, miễn phí |
| Mô hình ngôn ngữ | **LLM API (GPT-4o / Claude)** | Bóc tách điều khoản, đánh giá rủi ro, sinh giải thích |
| OCR | **VietOCR / Google Vision + OpenCV** | Trích xuất văn bản tiếng Việt từ ảnh/scan; OpenCV tiền xử lý ảnh |
| Xử lý bất đồng bộ | **Celery + Redis** | Đẩy tác vụ phân tích nặng (>60s) vào hàng đợi, chạy nền, tránh app "đơ" |
| Đóng gói & triển khai | **Docker + Cloud** | Chạy backend đồng nhất ở mọi máy; triển khai lên cloud cho app gọi tới |
| Quản lý mã | **Git / GitHub (monorepo) + CI/CD** | Một kho chung, tự động build/test |

> Vì sao dùng **RAG** chứ không hỏi thẳng LLM: LLM có thể "bịa" điều luật. RAG bắt LLM chỉ được kết luận dựa trên điều luật *thật* đã truy xuất được, và mọi trích dẫn phải kiểm chứng được. Đây là điểm cốt lõi chống "ảo giác" — cũng là điểm khác biệt của LexGuard so với chatbot phổ thông.

### A3.1 GraphRAG — giải thích kỹ phần công nghệ cốt lõi

Dự án **không dùng RAG thuần** mà dùng **GraphRAG**: kết hợp hai cách tìm kiếm khác nhau. Đây là phần công nghệ quan trọng nhất, nên giải thích kỹ.

**Cách 1 — Tìm theo ngữ nghĩa (FAISS):**

Máy tính không hiểu chữ, nên trước hết phải "dịch" mỗi điều luật thành một **dãy số** (gọi là *vector* hay *embedding*) sao cho hai câu có ý nghĩa giống nhau thì dãy số cũng gần nhau. Khi có câu hỏi, dịch câu hỏi thành dãy số rồi tìm những dãy số gần nhất.

```
"Thời gian thử việc 90 ngày"  →  [0.11, 0.80, 0.31, ...]
                                        ↓ so sánh
Điều 25 (thử việc)            →  [0.10, 0.79, 0.35, ...]  ← rất gần → chọn
Điều 90 (tiền lương)          →  [0.55, 0.20, 0.91, ...]  ← xa → bỏ
```

*Mạnh ở:* tìm được điều luật liên quan **dù dùng từ ngữ khác nhau** ("thử việc" vs "tập sự").
*Yếu ở:* không hiểu được quan hệ tường minh — nếu Điều 25 ghi "theo quy định tại Điều 24" thì FAISS **không tự biết** phải lấy thêm Điều 24.

**Cách 2 — Tìm theo quan hệ (Neo4j):**

Neo4j lưu các điều luật thành một **mạng lưới có liên kết**:

```
(Điều 25) --REFERENCES--> (Điều 24)
(Điều 25) --PART_OF----->  (Chương III)
```

*Mạnh ở:* đi theo được các liên kết tường minh — biết chính xác Điều 25 dẫn chiếu Điều 24.
*Yếu ở:* chỉ tìm được nếu quan hệ đã được dựng sẵn; không hiểu "ý nghĩa" câu văn.

**Kết hợp hai cách (theo `solution.md` của giảng viên):**

```
        Điều khoản hợp đồng
                │
        ┌───────┴────────┐
        ↓                ↓
    FAISS             Neo4j
  (ngữ nghĩa)       (quan hệ)
        │                │
        └───────┬────────┘
                ↓
   Gộp lại — ưu tiên kết quả từ đồ thị
                ↓
       Danh sách điều luật cuối
                ↓
              LLM
```

**Vì sao pháp luật đặc biệt hợp GraphRAG:** văn bản luật vốn là một mạng lưới — điều này dẫn chiếu điều kia, luật mới sửa luật cũ, điều thuộc chương. Nếu chỉ tìm theo ngữ nghĩa sẽ **bỏ sót căn cứ quan trọng** mà chính điều luật đang trỏ tới.

> **Vì sao dùng RAG chứ không hỏi thẳng LLM:** LLM có thể "bịa" điều luật. RAG bắt LLM chỉ được kết luận dựa trên điều luật *thật* đã truy xuất được, và mọi trích dẫn phải kiểm chứng được. Đây là điểm cốt lõi chống "ảo giác".

> **Cảnh báo quan trọng:** GraphRAG **không tự loại bỏ "ảo giác"** — nó chỉ chuyển một phần rủi ro từ "LLM bịa" sang "đồ thị dựng sai quan hệ". Nếu hệ thống lỡ tạo quan hệ sai (Điều 25 dẫn chiếu Điều 15 trong khi thực tế không phải), LLM dù trung thực vẫn nhận sai ngữ cảnh. **Vì vậy bước kiểm chứng trích dẫn vẫn giữ nguyên tầm quan trọng**, và khi dựng đồ thị phải luôn đối chiếu với database xem Điều được nhắc có tồn tại thật không.

### A3.2 Ba nơi lưu dữ liệu — ai giữ gì

| Nơi lưu | Giữ gì | Vai trò |
|---|---|---|
| **PostgreSQL** | 11 bảng, gồm nội dung gốc điều luật (`legal_chunks`) | **Nguồn dữ liệu đáng tin cậy** — mọi thứ khác dựng lại được từ đây |
| **FAISS** | File `.faiss` + `.pickle` chứa vector | Chỉ mục tìm theo ngữ nghĩa |
| **Neo4j** | Node `Article`/`Chapter` + quan hệ `REFERENCES`/`PART_OF` | Chỉ mục tìm theo quan hệ |

> **Cả ba nối với nhau bằng `chunk_id`** (chính là `legal_chunks.id`). Dù tìm bằng cách nào, hệ thống đều quay về PostgreSQL lấy nội dung gốc — nên nội dung không bao giờ bị lệch giữa ba nơi.

> **FAISS không phải database** — nó chỉ là thư viện Python (`pip install faiss-cpu`), lưu kết quả ra **file tĩnh** trong thư mục dự án. Không cần cài thêm dịch vụ, không cần cấu hình kết nối. Đây là lý do giải pháp này nhẹ hơn so với dùng vector database riêng.

### A4. Kiến trúc client–server tách lớp (giữ đúng proposal)

```
        Flutter App (user)          Next.js Dashboard (admin)
                \                       /
                 \                     /
                  HTTPS / REST  (chỉ giao tiếp qua đây)
                          |
                     FastAPI Backend  (đặt trên cloud)
        ┌───────────────┼────────────────┬───────────────┐
        |               |                |               |
      Auth/RBAC     Contract API     Analysis API    Admin API
                          |
                  Document Processor (đọc file / OCR)
                          |
                  Clause Splitter (tách điều khoản)
                          |
                  Hybrid Search Engine (GraphRAG)
                     /              \
              FAISS (ngữ nghĩa)   Neo4j (quan hệ)
                     \              /
                      Gộp + ưu tiên đồ thị
                              |
                   Lấy nội dung gốc từ PostgreSQL
                              |
                          LLM API

   Tác vụ nặng (analyze) → Celery + Redis (hàng đợi, chạy nền)
```

**Ba luật bất di bất dịch** (giải thích: để bảo mật và dễ bảo trì):
- App Flutter **không** gọi thẳng LLM/OCR/vector DB — mọi thứ đi qua backend.
- Dashboard Next.js **không** truy cập database trực tiếp — đi qua API backend.
- Khoá API của LLM chỉ nằm ở backend, **không** nhúng trong app (nhúng là bị lộ, ai cũng xài hết tiền của nhóm).

### A5. Phân vai 5 người (gắn với tên nhóm C1SE.42)

| Vai trò | Người | Chịu trách nhiệm |
|---|---|---|
| **Leader / Integration** | Hứa Nhật Minh | API contract, kiến trúc, Git workflow, ghép nối, triển khai |
| **Backend** | Thái Đức Thành | FastAPI, auth/RBAC, upload, các API, PostgreSQL |
| **AI / GraphRAG** | Phan Văn Hải | Kho luật, chunking, embedding (FAISS), dựng đồ thị (Neo4j + Cypher), tìm kiếm lai, prompt, LLM, evaluation |
| **Flutter (Mobile)** | Đặng Quang Trường | Login, upload, review OCR, màn kết quả, xuất/chia sẻ PDF |
| **Data / QA / Admin** | Khổng Minh Khoa | Bộ dữ liệu luật, bộ hợp đồng + ground truth, test, dashboard Next.js |

> **Rất quan trọng:** không ai làm module của mình biệt lập 5 tuần rồi cuối kỳ mới ghép. Mọi người làm theo *lát dọc* — sau 1–2 tuần đã phải có hệ thống chạy xuyên suốt (dù bằng dữ liệu giả).

---

## PHẦN B — BA "HỢP ĐỒNG NỘI BỘ" PHẢI CHỐT TRƯỚC KHI CODE

Ba thứ dưới đây là "ngôn ngữ chung" giữa các nhóm. Chốt xong ba cái này thì Backend, AI, Flutter mới code song song mà không giẫm chân nhau. Đây là việc của Sprint 0.

### B1. Hai schema khác nhau: LLM Output vs API Response

**Đây là điểm dễ sai nhất.** LLM **không** được sinh ra ID database hay nội dung luật — nó chỉ *chọn* trong những gì backend đưa cho.

**Bước 1 — Backend gửi ngữ cảnh cho LLM** (sau khi RAG truy xuất), mỗi điều luật kèm một `source_id` (chính là `legal_chunks.id`):
```json
{ "clause": "Thời gian thử việc của người lao động là 90 ngày.",
  "legal_context": [
    { "source_id": "c4d5...", "article": "Điều 25", "content": "Thời gian thử việc không quá 60 ngày..." }
  ] }
```

**Bước 2 — LLM Output Schema** (LLM chỉ được trả đúng thế này):
```json
{
  "assessment_status": "ASSESSED",          // hoặc "INSUFFICIENT_EVIDENCE"
  "risk_level": "HIGH",                     // null khi INSUFFICIENT_EVIDENCE
  "is_violation": true,                     // null khi INSUFFICIENT_EVIDENCE
  "reason": "Thời gian thử việc vượt quá giới hạn pháp luật cho phép.",
  "confidence": 0.86,
  "citations": [ { "source_id": "c4d5..." } ]   // CHỈ chọn source_id đã được cung cấp
}
```

**Bước 3 — Backend kiểm chứng rồi làm giàu dữ liệu.** Kiểm tra `source_id` có nằm trong `legal_context` không: **có** → join `legal_chunks`/`legal_documents` tự điền `law`, `article`, `article_title`, `quote`; **không** (LLM bịa) → loại citation, và nếu không còn citation hợp lệ thì đặt `assessment_status = "INSUFFICIENT_EVIDENCE"`.

**API Response Schema** (thứ Flutter nhận được):
```json
{
  "session_id": "9c1e...",
  "status": "completed",
  "summary": { "total_clauses": 8, "high": 2, "medium": 1, "low": 4, "insufficient": 1 },
  "processing_time_ms": 38500,
  "clauses": [
    {
      "clause_id": "f7162e5e-7c34-4dd7-91ac-3a1b2c4d5e6f",   // UUID trong DB
      "clause_no": 3,                                          // "Điều 3" user thấy
      "content": "Thời gian thử việc của người lao động là 90 ngày.",
      "assessment_status": "ASSESSED",
      "risk_level": "HIGH",
      "is_violation": true,
      "reason": "...",
      "confidence": 0.86,
      "citations": [
        { "legal_chunk_id": "c4d5...", "law": "Bộ luật Lao động 2019",
          "article": "Điều 25", "article_title": "Thời gian thử việc",
          "quote": "Thời gian thử việc không quá 60 ngày..." }
      ]
    }
  ]
}
```

**LLM Output Schema cho Chat** (tính năng sau MVP) — cùng nguyên tắc, LLM chỉ chọn `source_id`:
```json
{
  "answer_status": "ANSWERED",    // ANSWERED | INSUFFICIENT_EVIDENCE | OUT_OF_SCOPE
  "answer": "Dựa trên các căn cứ được cung cấp...",
  "citations": [ { "source_id": "c4d5..." } ]
}
```

**Ba quy tắc bắt buộc ghi nhớ:**
1. **`clause_id` (UUID) ≠ `clause_no` (số điều)** — không dùng lẫn.
2. **`INSUFFICIENT_EVIDENCE` ≠ `LOW`.** "AI không biết" khác "AI đánh giá là an toàn". Khi tính chỉ số đánh giá, điều khoản `INSUFFICIENT_EVIDENCE` mà thực tế **có** vi phạm tính là **False Negative** (bỏ sót).
3. **Không gửi toàn văn luật trong response.** Chỉ gửi `quote`; user bấm "Xem toàn văn" thì client gọi `GET /api/legal-chunks/{legal_chunk_id}`.

### B2. API Contract — đặt ở `docs/api-contract.md`

*Tác dụng:* Backend biết phải làm endpoint gì; Flutter biết gọi gì, nhận gì; AI biết output phải đúng cấu trúc gì. Ba nhóm code song song nhờ bản này.

**Quy ước chung:**
- Base URL: `/api`. Dữ liệu JSON, tên trường `snake_case`.
- Xác thực: **JWT**, truyền qua header `Authorization: Bearer <token>`. Có access token (hết hạn ngắn) + refresh token.
- Mọi lỗi trả cùng khuôn:
```json
{ "error": { "code": "FILE_TOO_LARGE", "message": "File vượt quá 10MB." } }
```
kèm HTTP status phù hợp (400 sai đầu vào, 401 chưa đăng nhập, 403 không đủ quyền, 413 file lớn, 415 sai định dạng, 500 lỗi server).

**Auth**
```
POST /api/auth/register     → tạo tài khoản
POST /api/auth/login        → trả access + refresh token
POST /api/auth/google       → đăng nhập Google (nhận id_token → trả JWT như login)
POST /api/auth/refresh      → làm mới token
GET  /api/auth/me           → thông tin user hiện tại
```

**Contract (theo phiên — không lưu hợp đồng gốc lâu dài)**
```
POST /api/contracts/upload        ← ĐÃ GỘP cả trích xuất/OCR trong một request
  Request: multipart/form-data, file=<...>, contract_type="labor"|"lease" (BẮT BUỘC)
  Giới hạn: <= 10MB; định dạng: pdf, docx, png, jpg
  Response: { "session_id": "...", "text": "...", "extraction_method": "pdf|docx|ocr",
              "ocr_confidence": null, "status": "extracted", "expires_at": "..." }

GET  /api/contracts/{session_id}           → lấy lại state nếu app mất/khởi động lại
PUT  /api/contracts/{session_id}/text      → user sửa lại text OCR
DELETE /api/contracts/{session_id}         → huỷ phiên (409 nếu đang analyzing)

POST /api/contracts/{session_id}/analyze   → 202 { "session_id": "...", "status": "analyzing" }
```
*Vì sao gộp upload + extract:* nếu tách hai request, backend phải giữ file gốc ở đâu đó giữa hai lời gọi và phải quản lý vòng đời file tạm. Gộp lại thì file chỉ tồn tại trong bộ nhớ đúng một request — đơn giản hơn và sạch hơn về quyền riêng tư (NFR03).

**Contract Generation (tính năng sau MVP)**
```
GET  /api/contract-templates              → danh sách mẫu + mô tả form (fields)
POST /api/contracts/generate              → render template + data → session_id + text
GET  /api/contracts/{session_id}/export   → xuất bản nháp PDF/DOCX (KHÔNG cần analyze)
```
*Điểm đẹp:* `generate` trả **đúng khuôn** như `upload` (session_id + text + status=extracted), nên màn Review/Edit của Flutter **dùng chung** — app không cần biết text đến từ OCR hay template. Render **tất định, không dùng LLM**.

**Chat theo điều khoản (tính năng sau MVP)**
```
POST /api/analysis/{session_id}/clauses/{clause_id}/chat      → hỏi 1 câu
GET  /api/analysis/{session_id}/clauses/{clause_id}/messages  → khôi phục hội thoại
```
*Thread chat = `session_id + clause_id`* — không cần bảng conversations. Giới hạn **20 câu/phiên**.

**Analysis / Report**
```
GET /api/analysis/{session_id}             → trạng thái + kết quả (polling 2–3s)
GET /api/analysis/{session_id}/report      → xuất PDF
GET /api/legal-chunks/{legal_chunk_id}     → toàn văn điều luật (cần token)
```
**Chỉ dùng một ID xuyên suốt là `session_id`** — hệ thống không có `analysis_id` riêng, vì ERD chỉ có `analysis_sessions.id`.

**History (màn Lịch sử của user)**
```
GET    /api/history                 → danh sách (label, ngày, loại, số lượng theo mức + insufficient_count)
PATCH  /api/history/{id}            → đặt/sửa tên riêng (label)
DELETE /api/history/{id}
GET    /api/history/summary
```

**Admin (bám FR08)**
```
GET    /api/admin/users                    → danh sách user (phân trang)
DELETE /api/admin/users/{id}
GET    /api/admin/legal-documents          → quản lý văn bản luật
POST   /api/admin/legal-documents          → thêm/nạp văn bản luật mới
GET    /api/admin/statistics               → số liệu thống kê ẩn danh (loại lỗi phổ biến...)
```

### B3. Database (ERD) — đặt ở `docs/database.md`

*Nguyên tắc (bám NFR03):* KHÔNG lưu hợp đồng gốc lâu dài. Chỉ giữ *bản làm việc tạm* trong lúc xử lý (có hạn `expires_at`, xoá sau khi xong) và *thống kê ẩn danh*.

```
users
  id (PK) · email (unique)
  password_hash        -- NULL khi đăng nhập bằng Google
  auth_provider        -- 'local' | 'google'
  provider_user_id     -- mã Google cấp (sub); NULL với tài khoản local
  role ('user'|'admin') · is_active · created_at
  -- KHÔNG có full_name (chưa có tính năng hồ sơ cá nhân)

legal_documents        -- văn bản luật
  id (PK) · title · law_type ('labor'|'civil') · version · effective_date · source

legal_chunks           -- từng điều/khoản đã cắt nhỏ (NỘI DUNG GỐC)
  id (PK) · legal_document_id (FK) · chapter
  article_number      -- vd "Điều 25"  (giữ metadata để trích dẫn chính xác!)
  title · content
  -- KHÔNG có cột vector: embedding nằm ở FAISS (file .faiss),
  -- node Article tương ứng nằm ở Neo4j — cả hai liên kết ngược qua id này

analysis_sessions      -- id CHÍNH LÀ id của một lượt analysis
  id (PK) · user_id (FK) · contract_type (NOT NULL)
  source_type         -- 'uploaded' (tải lên) | 'generated' (tạo từ template)
  status              -- 'extracted' | 'analyzing' | 'completed' | 'failed'
  working_text        -- văn bản đang xử lý (sau OCR / sau khi user sửa)
  analysis_started_at · completed_at   -- để tính processing_time (NFR01)
  created_at · expires_at              -- TTL: hết hạn thì tự xoá

analysis_clauses       -- kết quả từng điều khoản (TẠM THỜI, cascade)
  id (PK)             -- UUID: máy dùng
  session_id (FK) · clause_no   -- clause_no = "Điều 3": user thấy
  content
  assessment_status   -- 'ASSESSED' | 'INSUFFICIENT_EVIDENCE'
  risk_level          -- HIGH|MEDIUM|LOW, NULL khi INSUFFICIENT_EVIDENCE
  is_violation        -- NULL khi INSUFFICIENT_EVIDENCE
  reason · confidence

clause_citations       -- trích dẫn (TẠM THỜI, cascade)
  id (PK) · clause_id (FK) · legal_chunk_id (FK → legal_chunks: kiểm chứng!)
  law · article · quote

analysis_messages      -- chat theo clause (TẠM THỜI, cascade)
  id (PK) · session_id (FK) · clause_id (FK)   -- thread = session_id + clause_id
  role ('user'|'assistant') · content
  answer_status ('ANSWERED'|'INSUFFICIENT_EVIDENCE'|'OUT_OF_SCOPE')
  citation_chunk_ids JSONB   -- để khôi phục trích dẫn khi mở lại app
  created_at

analysis_history       -- LƯU LÂU DÀI, gắn user, chỉ số liệu tóm tắt
  id (PK) · user_id (FK) · label   -- tên riêng do user đặt
  contract_type
  risk_high_count · risk_medium_count · risk_low_count · insufficient_count
  created_at

analysis_stats         -- ẨN DANH cho admin (không FK tới user/session)
  id (PK)
  anonymous_analysis_id  -- nhóm các dòng cùng một lượt → COUNT(DISTINCT ...) = total_analyses
  contract_type · law_type · violation_category · risk_level · created_at

audit_logs             -- nhật ký truy cập (NFR04)
  id (PK) · user_id (FK) · action · created_at
```

**Năm điều dễ sai mà phải nhớ:**
1. `legal_chunks` phải giữ **metadata điều/khoản** (số điều, chương). Nếu không, sau này không trích dẫn được "Điều 25" là từ đâu.
1b. **PostgreSQL là nguồn gốc, FAISS và Neo4j chỉ là chỉ mục.** Nội dung điều luật chỉ lưu **một chỗ duy nhất** (PostgreSQL); FAISS lưu vector, Neo4j lưu quan hệ — cả hai đều tham chiếu về `legal_chunks.id`. Đừng lưu trùng nội dung ở ba nơi.
2. **Không có `analysis_id` riêng** — `analysis_sessions.id` chính là ID của lượt phân tích, dùng xuyên suốt.
3. **`analysis_clauses.id` (UUID) khác `clause_no` (số điều)** — đừng dùng lẫn.
4. **`INSUFFICIENT_EVIDENCE` phải tách khỏi `LOW`.** Nếu gộp, một điều khoản mà RAG không tìm ra luật sẽ bị đếm là "rủi ro thấp" — sai logic và làm sai lệch chỉ số đánh giá.
5. **`analysis_stats` cần `anonymous_analysis_id`.** Một hợp đồng có nhiều vi phạm → nhiều dòng; `COUNT(*)` sẽ đếm sai số lượt phân tích. Phải dùng `COUNT(DISTINCT anonymous_analysis_id)`.

---

## PHẦN C — KẾ HOẠCH NÉN (còn 15,4 tuần — từ 16/9 đến 2/1)

> ⚠️ **Cập nhật khẩn:** hôm nay 16/9, phần thiết kế (ERD, API Contract, kiến trúc GraphRAG) vừa chốt xong. Thời gian *code thật* còn lại ngắn hơn kế hoạch gốc giả định. Kế hoạch dưới đây **nén lại** theo đúng một nguyên tắc: **cho các việc độc lập chạy song song**, không phải "làm ẩu hơn" hay "bỏ bước". Những nguyên tắc ở Phần A (walking skeleton, làm phần rủi ro trước, đánh giá liên tục) **vẫn giữ nguyên**.

### Đòn nén quan trọng nhất: chạy song song Sprint 1 và Sprint 2

Kế hoạch cũ xếp "xương sống" (Backend + Mobile) và "GraphRAG" (AI) **nối tiếp nhau** (4 tuần). Nhưng đây là hai việc do **hai nhóm người khác nhau** làm — không có lý do phải chờ nhau. Gộp thành hai *track* chạy cùng lúc, rút từ 4 tuần xuống **3 tuần**.

### Bảng lịch nén (có ngày thật)

| Giai đoạn | Ngày | Số tuần | So với kế hoạch cũ |
|---|---|---|---|
| Sprint 0 — Khởi tạo | 16/9 – 22/9 | 1 | Rút từ 2 → 1 tuần (phần thiết kế đã chốt xong) |
| Sprint 1 + 2 (chạy song song) | 23/9 – 13/10 | 3 | Rút từ 4 → 3 tuần (chạy song song, không nối tiếp) |
| Sprint 3 — Lát phân tích lõi | 14/10 – 27/10 | 2 | Giữ nguyên (đường găng, không nén) |
| Sprint 4 — Nâng độ chính xác | 28/10 – 10/11 | 2 | Giữ nguyên (đường găng, không nén) |
| Sprint 5 — Mở rộng & Web Admin | 11/11 – 17/11 | 1 | Rút từ 2 → 1 tuần (cắt phần mở rộng nếu cần) |
| Sprint 6 — Ổn định | 18/11 – 1/12 | 2 | Rút từ 3 → 2 tuần |
| **Dự phòng + Báo cáo + Tập bảo vệ** | **2/12 – 2/1** | **≈4,3** | **MỚI THÊM** — kế hoạch cũ không có vùng đệm riêng |

> 💡 **Vì sao không nén Sprint 3–4:** đây là đường găng thật sự (RAG + LLM + đánh giá độ chính xác) — phần quyết định điểm số. Nén sai chỗ này là rủi ro lớn nhất. Chỗ nén được là Sprint 0, 1+2, 5, 6 — vì chúng có thể chạy song song hoặc cắt giảm phần không lõi.
>
> 💡 **Vì sao có 4,3 tuần dự phòng ở cuối:** kế hoạch cũ dồn viết báo cáo + demo + sửa lỗi vào đúng Sprint cuối, không có vùng đệm — đây là nguyên nhân phổ biến khiến các nhóm cháy tiến độ ngay trước ngày bảo vệ. Lần này tách riêng hẳn một vùng cho việc đó.

---

### SPRINT 0 — Khởi tạo (16/9 – 22/9, 1 tuần)
**Mục tiêu:** vào việc ngay, không lặp lại phần đã chốt.

**Đã xong, không làm lại:** SRS/phạm vi, ERD, API Contract, kiến trúc GraphRAG (Neo4j + FAISS) — đã có trong `docs/thiet-ke/`.

**Task 0.1 — Dựng khung dự án (song song mọi người, 2 ngày)**
- Tạo monorepo, khung 3 project (FastAPI/Flutter/Next.js) chạy rỗng, `docker-compose.yml` cho PostgreSQL + Neo4j + Redis.
- Kiểm tra: `http://localhost:7474` (Neo4j Browser) mở được.

**Task 0.2 — Figma tối giản (2 ngày, PM + Mobile)**
- Chỉ vẽ 5 màn hình lõi (Login → Upload → Review → Result → History). Màn mở rộng (Chat, Create Contract) vẽ **sau**, chỉ khi Sprint 3–4 xong đúng hạn.

**Task 0.3 — Bắt đầu ngay việc tốn thời gian nhất (song song từ ngày 1, không chờ Task 0.1 xong)**
- **Data/QA:** bắt đầu thu thập 15–20 hợp đồng mẫu + gán nhãn ground truth.
- **AI Dev:** bắt đầu thu thập Bộ luật Lao động 2019, chuẩn hoá thành JSON theo từng Điều.

**Definition of Done:** khung 3 project chạy được; đã có bản nháp đầu tiên của luật + hợp đồng mẫu.

---

### SPRINT 1 + 2 — CHẠY SONG SONG (23/9 – 13/10, 3 tuần)

> Hai track dưới đây làm **cùng lúc**, không phải nối tiếp. Gặp nhau ở cuối tuần 3 để ghép.

#### 🔵 TRACK A — Xương sống ứng dụng (Backend + Mobile)

**Tuần 1 (23–29/9):**
- Backend: Auth (JWT + Google), RBAC, PostgreSQL kết nối, upload+OCR gộp một request.
- Mobile: dựng Login → Upload → Result bằng **dữ liệu giả đúng khuôn API Contract** (không chờ Backend).

**Tuần 2 (30/9–6/10):**
- Backend: hoàn thiện luồng session (extract, sửa text, huỷ phiên), state machine.
- Mobile: màn Review/Edit, Analyzing, History; bắt đầu nối thử API thật.

**Tuần 3 (7–13/10):**
- Cả hai: walking skeleton hoàn chỉnh — upload thật → backend trả kết quả **giả** → app hiển thị đúng.

#### 🟢 TRACK B — GraphRAG (AI Dev, có thể có thêm 1 người hỗ trợ)

**Tuần 1 (23–29/9):**
- Học nhanh Cypher + FAISS (Task 2.0 cũ, rút gọn 1–2 ngày).
- Cắt luật thành từng Điều, lưu vào PostgreSQL (`legal_chunks`).

**Tuần 2 (30/9–6/10):**
- Dựng chỉ mục FAISS (embedding). **Thử ngay với câu tiếng Việt** — nếu `all-MiniLM-L6-v2` kém, đổi bản đa ngôn ngữ **ngay trong tuần này**, không để trễ.
- Dựng chỉ mục Neo4j (`REFERENCES`, `PART_OF`) bằng regex + đối chiếu database.

**Tuần 3 (7–13/10):**
- Ghép Hybrid Search (FAISS + Neo4j, ưu tiên đồ thị).
- Kiểm thử bằng CLI: "thử việc 90 ngày" → đúng Điều 25 (và Điều 24 nếu có dẫn chiếu).
- Dựng khung eval harness (Precision/Recall/F1).

**Definition of Done (cuối tuần 3, cả hai track):** app upload được hợp đồng thật, nhận kết quả (còn giả); GraphRAG truy xuất đúng luật khi test độc lập bằng CLI. **Hai track chưa nối với nhau** — việc đó là Sprint 3.

---

### SPRINT 3 — Lát phân tích lõi (14/10 – 27/10, 2 tuần)
**Mục tiêu:** nối Track A và Track B lại — MVP trái tim chạy đầu-cuối bằng dữ liệu thật.

**Tuần 1:** Clause Splitter (regex trước, LLM dự phòng) → ghép Hybrid Search vào Analysis Service → gọi LLM thật → Citation Validation (kiểm chứng `source_id`).

**Tuần 2:** Chạy được đầu-cuối: hợp đồng thật → điều khoản → GraphRAG → LLM → báo cáo có trích dẫn. Đánh giá baseline (chạy 2 lần: chỉ FAISS / FAISS+Neo4j) để có số liệu so sánh sớm.

**Definition of Done:** tải 1 hợp đồng thật → nhận cảnh báo đúng, có căn cứ. Đây là **cột mốc quan trọng nhất** — nếu trễ tới đây, phải họp ngay để quyết định cắt gì ở Sprint 5.

---

### SPRINT 4 — Nâng độ chính xác (28/10 – 10/11, 2 tuần)
**Mục tiêu:** đạt chỉ số mục tiêu (recall ≥ 80%, false positive ≤ 20%).

Vòng lặp: chạy eval trên bộ có nhãn → phân tích lỗi (retrieval hay reasoning, vector hay graph) → chỉnh prompt/chunk/quan hệ đồ thị → chạy lại. Hoàn thiện báo cáo PDF (tô màu, xuất file). Làm thí nghiệm so sánh GraphRAG vs vector thuần — số liệu này dùng được cả cho báo cáo cuối kỳ.

**Definition of Done:** đạt hoặc gần đạt chỉ số mục tiêu; có bảng so sánh hai cấu hình.

> ⚠️ **Mốc quyết định:** cuối Sprint 4 là lúc **phải** biết rõ có kịp làm phần mở rộng (Sprint 5) hay không. Nếu recall chưa đạt, **ưu tiên tuyệt đối** cho việc tinh chỉnh — sẵn sàng bỏ hẳn Sprint 5 mở rộng, dồn thời gian đó cho lõi.

---

### SPRINT 5 — Mở rộng có điều kiện (11/11 – 17/11, 1 tuần)
**Mục tiêu:** CHỈ làm nếu Sprint 3–4 đã xong đúng hạn và đạt chỉ số.

**Thứ tự ưu tiên khi thời gian chỉ còn 1 tuần (làm đến đâu dừng đến đó):**
1. **Web Admin tối thiểu** (Overview + Legal corpus) — cần cho việc quản lý kho luật, gần như bắt buộc.
2. **Tạo hợp đồng từ mẫu** — rẻ, không dùng LLM, nếu còn nửa tuần thì làm.
3. **Chat hỏi thêm điều khoản** — **cắt đầu tiên** nếu thời gian hẹp. Đây là tính năng tốn nhất (giới hạn 20 câu, kiểm soát phạm vi) và ít ảnh hưởng tới điểm đánh giá cốt lõi nhất.

> 💡 Nếu tới đây đã trễ hơn 3–4 ngày so với lịch, **bỏ hẳn Sprint 5**, chuyển thẳng sang Sprint 6. Không có mở rộng nào quan trọng hơn một MVP chạy ổn định.

---

### SPRINT 6 — Ổn định (18/11 – 1/12, 2 tuần)
**Mục tiêu:** sẵn sàng bàn giao, còn dư thời gian sửa lỗi.

Kiểm thử tích hợp đa thiết bị Android, UAT, sửa lỗi, build APK, triển khai backend lên cloud (Render/Railway free tier).

**Definition of Done:** APK cài được, backend chạy ổn định, không còn lỗi nghiêm trọng.

---

### VÙNG DỰ PHÒNG — Báo cáo & Tập bảo vệ (2/12 – 2/1, ≈4,3 tuần)

> ⚠️ **Đây KHÔNG phải thời gian để code thêm tính năng.** Chỉ dành cho ba việc: viết báo cáo, chuẩn bị bảo vệ, và sửa lỗi phát sinh muộn.

**Tuần 1–2 (2/12 – 15/12):** Viết báo cáo cuối kỳ (dùng lại nội dung từ proposal + số liệu đánh giá đã có). Dựng slide. Quay video demo.

**Tuần 3 (16/12 – 22/12):** Tập bảo vệ — mỗi người trình bày thử phần mình phụ trách, chuẩn bị trả lời câu hỏi (đặc biệt về GraphRAG: vì sao chọn, đánh đổi gì, số liệu so sánh ra sao). Sửa các lỗi nhỏ phát hiện khi tập.

**Tuần 4 + 2 ngày (23/12 – 2/1):** Dự phòng cho phát sinh (ốm, lỗi kỹ thuật giờ chót, chỉnh báo cáo theo góp ý). Nếu không cần dùng, dành thời gian này trau chuốt thêm phần demo.

> 💡 **Nếu Sprint 3–4 bị trễ và lấn vào vùng này:** ưu tiên vẫn là core chạy đúng hơn là báo cáo đẹp — nhưng phải giữ lại **tối thiểu 1 tuần cuối** để viết báo cáo và tập bảo vệ, tuyệt đối không để đến sát ngày 2/1 mới bắt đầu viết.

---

## PHẦN D — CÁCH LÀM VIỆC NHÓM

### D1. Cấu trúc monorepo (một kho chung)
```
lexguard-ai/
├── backend/        # FastAPI (app/api, app/services, app/rag, app/models...)
├── mobile/         # Flutter
├── admin/          # Next.js
├── data/           # laws/ (dữ liệu luật), evaluation/ (hợp đồng + nhãn)
├── docs/           # SRS.md, architecture.md, api-contract.md, database.md
├── docker-compose.yml
└── README.md
```
*Vì sao monorepo:* với nhóm sinh viên, một kho chung dễ quản lý, dễ ghép, dễ nộp/chấm hơn nhiều kho rời.

### D2. Cấu trúc backend (đừng nhồi hết vào main.py)
```
app/
  main.py
  api/         auth.py contracts.py analysis.py admin.py
  services/    auth_service.py document_service.py analysis_service.py
               rag_service.py llm_service.py ocr_service.py
  repositories/ user_repository.py legal_repository.py
  models/      user.py analysis.py legal_document.py
  schemas/     (Pydantic: auth, contract, analysis)
```
Luồng: **Router → Service → Repository → Database**. AI: **AnalysisService → RAGService → LLMService**.

### D3. Git & task board
- Nhánh: `main` (ổn định) + nhánh tính năng `feature/LEX-xxx`, merge qua Pull Request có review.
- Task board (GitHub Projects/Trello/Jira) chia theo EPIC: Setup, Auth, Ingestion, OCR, Legal RAG, AI Analysis, Result, Evaluation, Admin, Deployment.

### D4. Definition of Done cho mỗi task (không chỉ "code xong")
Một task được coi là Done khi: ✔ chạy đúng chức năng ✔ có test ✔ xử lý lỗi ✔ PR được review ✔ merge vào main.

### D5. Nhịp Scrum
Sprint 2 tuần. Mỗi tuần họp ngắn 15–30 phút: ai xong gì, ai đang kẹt gì. Cuối sprint: Review (demo) + Retrospective (rút kinh nghiệm).

---

## PHẦN E — LÀM NGAY TỪ HÔM NAY (16/9)

> Ba việc "canonical JSON schema, API Contract, ERD" **đã chốt xong** — không cần họp lại. Bắt tay code ngay.

**Hôm nay (16/9, cả nhóm):** phân 5 vai theo đúng 2 track ở Phần C; tạo GitHub monorepo; tạo task board với **10 EPIC** (Phần D); mỗi người đọc kỹ đúng phần API Contract liên quan tới việc mình sẽ làm.

**17/9:** Track A (Backend+Mobile) dựng khung FastAPI/Flutter + Docker (PostgreSQL, Neo4j, Redis). Track B (AI) bắt đầu thu thập Bộ luật Lao động 2019, chuẩn hoá 20–30 Điều đầu tiên thành JSON.

**18/9:** Backend: `/auth/login`, `/contracts/upload`. Mobile: Login + Upload UI (dữ liệu giả). AI: học nhanh Cypher (Neo4j Browser). Data/QA: bắt đầu thu 3–5 hợp đồng mẫu đầu tiên + định dạng nhãn.

**19/9:** Backend đọc DOCX/PDF. AI: cắt luật lưu vào `legal_chunks`, thử tạo embedding bằng `sentence-transformers`.

**22/9 (cuối Sprint 0, hết tuần):** AI **thử ngay chất lượng embedding tiếng Việt** — nạp 20–30 Điều vào FAISS, gõ "thử việc 90 ngày" xem có ra Điều 25 không. Nếu kém thì đổi mô hình **ngay lúc này**, đừng để phát hiện muộn ở Sprint 4.

**Đích cuối Sprint 0 (22/9):** khung 3 project chạy được; kho luật đã có dữ liệu ban đầu; sẵn sàng cho Sprint 1+2 chạy song song từ 23/9.

**Đích cuối Sprint 1+2 (13/10 — mốc quan trọng đầu tiên):** Track A có walking skeleton (upload → kết quả giả → hiển thị); Track B có Hybrid Search chạy đúng khi test độc lập bằng CLI. Hai track **chưa cần** nối với nhau — việc đó dồn vào Sprint 3.

> ⚠️ **Nếu tới 13/10 mà một trong hai track chưa xong:** họp ngay trong ngày, không để trễ kéo sang Sprint 3 mà không ai biết — Sprint 3 phụ thuộc vào cả hai track cùng hoàn thành.

---

## GHI NHỚ CUỐI CÙNG

Đích trước mắt **không phải** "hoàn thành LexGuard AI", mà là:

> Cho **một** file hợp đồng đi xuyên **toàn bộ** hệ thống và trả về **ít nhất một cảnh báo có trích dẫn đúng**.

```
contract.docx → "Thử việc 90 ngày" → RAG → Điều 25 BLLĐ 2019 → LLM → HIGH RISK → Flutter
```

Khi đường này chạy được (mục tiêu **27/10 — cuối Sprint 3**), dự án đã vượt qua giai đoạn nguy hiểm nhất. Từ đó mới mở rộng dần: nhiều điều khoản, 15–20 hợp đồng, đánh giá định lượng, PDF report, admin, và triển khai. Đó là con đường ngắn nhất và an toàn nhất để biến proposal 15 trang thành một sản phẩm chạy được thật, thay vì có nhiều module mà không module nào nối được với nhau.

---

## MỘT TRANG GHIM LÊN BẢNG — CÁC MỐC KHÔNG ĐƯỢC TRỄ

Chỉ còn 15,4 tuần tới ngày bảo vệ (2/1). Đây là 4 mốc quan trọng nhất — trễ mốc nào phải họp nhóm ngay trong ngày, không để tự trôi:

| Mốc | Ngày | Nếu trễ thì làm gì |
|---|---|---|
| **Walking skeleton chạy được** (Track A) | 13/10 | Ưu tiên tuyệt đối cho việc này trước khi làm gì khác ở Sprint 3 |
| **Hybrid Search đúng khi test CLI** (Track B) | 13/10 | Nếu embedding tiếng Việt kém, đổi mô hình ngay — đừng cố sửa tiếp cách cũ quá 1–2 ngày |
| **Một hợp đồng thật chạy đầu-cuối, có trích dẫn đúng** | 27/10 | Đây là mốc sống còn — nếu trễ quá 1 tuần, họp ngay để cắt bớt Sprint 5 (mở rộng) |
| **Đạt chỉ số mục tiêu (recall ≥ 80%)** | 10/11 | Nếu chưa đạt, dồn toàn bộ thời gian Sprint 5 (mở rộng) cho việc tinh chỉnh — bỏ hẳn Chat, cân nhắc bỏ luôn Tạo hợp đồng |

**Nguyên tắc xuyên suốt khi thời gian gấp:** thứ tự ưu tiên cắt giảm luôn là — **Chat trước, Tạo hợp đồng sau, Web Admin đầy đủ sau nữa** — còn **lõi phân tích (upload → OCR → tách điều khoản → GraphRAG → LLM → báo cáo có trích dẫn) không bao giờ được cắt**, vì đó chính là đề tài.
