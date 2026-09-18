# 03 — GIẢI THÍCH TỪNG FILE TRONG REPO

> Mở file này khi tự hỏi: *"File này để làm gì? Tôi phải viết gì vào đây?"*

Mỗi mục dưới đây có 3 phần: **Nhiệm vụ** (file này lo việc gì) · **Sẽ code gì** (nội dung cụ thể) · **Liên quan** (đọc tài liệu nào để làm).

---

## A. THƯ MỤC GỐC

| File | Nhiệm vụ |
|---|---|
| `README.md` | Giới thiệu dự án — người ngoài đọc đầu tiên |
| `REPO_GUIDE.md` | Quy ước làm việc với repo |
| `.gitignore` | Danh sách file **không** đẩy lên GitHub (mật khẩu, thư viện, hợp đồng thật) |
| `.env.example` | File mẫu cấu hình backend — sao chép thành `.env` rồi điền |
| `docker-compose.yml` | Khai báo PostgreSQL + Redis để chạy bằng một lệnh |
| `.github/workflows/ci.yml` | Tự động chạy kiểm thử mỗi khi có Pull Request |

---

## B. BACKEND — `backend/`

### B1. Điểm khởi động

**`app/main.py`**
- **Nhiệm vụ:** file chạy đầu tiên khi bật server.
- **Sẽ code:** tạo đối tượng FastAPI, gắn các router từ `api/`, bật CORS (cho phép app/web gọi vào), đăng ký middleware xử lý lỗi.
- **Liên quan:** API Contract mục 1 (quy ước chung).

### B2. Tầng API — `app/api/` (nhận yêu cầu)

> **Quy tắc:** file trong này **chỉ** nhận request → kiểm tra đăng nhập → gọi service → trả kết quả. **Không viết logic nghiệp vụ.**

| File | Nhiệm vụ & sẽ code gì |
|---|---|
| `auth.py` | 8 endpoint xác thực: đăng ký, đăng nhập, đăng nhập Google, làm mới token, đăng xuất, xem thông tin, đổi mật khẩu, xoá tài khoản |
| `contracts.py` | Tải lên hợp đồng (kèm OCR), lấy lại phiên, sửa văn bản, huỷ phiên; tạo hợp đồng từ mẫu, xuất bản nháp |
| `analysis.py` | Bắt đầu phân tích, hỏi trạng thái/lấy kết quả, xuất báo cáo PDF, xem toàn văn điều luật |
| `chat.py` | Gửi câu hỏi về điều khoản, khôi phục hội thoại *(tính năng mở rộng)* |
| `history.py` | Danh sách lịch sử, đặt tên riêng, xoá, xem tổng quan |
| `admin.py` | Quản lý người dùng, quản lý kho luật, công cụ kiểm thử truy xuất, thống kê |

**Liên quan:** API Contract — mỗi file ứng với một "Nhóm" trong tài liệu đó.

### B3. Tầng lõi — `app/core/` (nền tảng dùng chung)

| File | Nhiệm vụ & sẽ code gì |
|---|---|
| `config.py` | Đọc biến từ file `.env` vào chương trình. Nơi duy nhất được đọc `.env` |
| `security.py` | Tạo và kiểm tra JWT, băm mật khẩu, **xác minh id_token của Google**, middleware phân quyền user/admin |
| `database.py` | Tạo kết nối tới PostgreSQL, quản lý session |
| `errors.py` | Khuôn lỗi thống nhất `{error: {code, message, details}}` và bảng mã lỗi |

**Liên quan:** API Contract mục 1.3 (xác thực), 1.4 (phân quyền), 1.5 (khuôn lỗi).

### B4. Tầng Model — `app/models/` (bảng trong database)

> Mỗi class ở đây tương ứng **một bảng thật** trong PostgreSQL.

| File | Bảng phụ trách |
|---|---|
| `user.py` | `users`, `refresh_tokens`, `audit_logs` |
| `legal.py` | `legal_documents`, `legal_chunks` — nội dung gốc, KHÔNG có cột vector (vector ở FAISS, quan hệ ở Neo4j) |
| `analysis.py` | `analysis_sessions`, `analysis_clauses`, `clause_citations`, `analysis_messages` |
| `stats.py` | `analysis_history`, `analysis_stats` |

**Liên quan:** `DATABASE_ERD_LexGuardAI.md` — **phải khai báo đúng y hệt** tên cột và kiểu dữ liệu trong đó.

### B5. Tầng Schema — `app/schemas/` (khuôn dữ liệu vào/ra)

> Khác Model: Model là **bảng trong database**, Schema là **dữ liệu trao đổi qua API**. Hai thứ có thể khác nhau (ví dụ Model có `password_hash` nhưng Schema trả về thì không bao giờ có).

| File | Sẽ code gì |
|---|---|
| `auth.py` | Khuôn đăng ký, đăng nhập, token trả về |
| `contract.py` | Khuôn upload, sửa văn bản, tạo từ mẫu |
| `analysis.py` | Khuôn kết quả phân tích: clause, citation, summary |
| `llm.py` | **LLM Output Schema** — khuôn JSON bắt buộc mà AI phải trả về |

**Liên quan:** API Contract mục 4.2 (khuôn response) và **Phụ lục A** (khuôn cho AI).

### B6. Tầng Service — `app/services/` (nơi chứa logic chính)

> Phần lớn công việc nằm ở đây. Service **không** truy vấn database trực tiếp — phải gọi qua Repository.

| File | Nhiệm vụ & sẽ code gì |
|---|---|
| `auth_service.py` | Đăng ký/đăng nhập, cấp & thu hồi token, xử lý luồng Google |
| `document_service.py` | Đọc DOCX (`python-docx`), PDF (`PyMuPDF`), gọi OCR nếu là ảnh; tạo và quản lý phiên |
| `ocr_service.py` | Tiền xử lý ảnh (`OpenCV`: làm thẳng, tăng tương phản) rồi gọi VietOCR/Vision |
| `clause_splitter.py` | Tách hợp đồng thành từng điều khoản. **Ưu tiên regex** `Điều\s+\d+`; chỉ dùng LLM khi regex thất bại |
| `analysis_service.py` | **Nhạc trưởng** của pipeline: tách điều khoản → gọi RAG → gọi LLM → kiểm chứng trích dẫn → lưu kết quả |
| `rag_service.py` | Cầu nối giữa Analysis và GraphRAG: nhận một điều khoản → gọi `rag/hybrid_search.py` → trả về danh sách `legal_context` đúng khuôn API Contract |
| `llm_service.py` | Gọi API mô hình ngôn ngữ, kiểm tra response đúng LLM Output Schema |
| `citation_service.py` | **Chống AI bịa luật:** kiểm tra `source_id` AI trả về có nằm trong danh sách đã đưa không; nếu bịa thì loại bỏ |
| `chat_service.py` | Dựng ngữ cảnh hội thoại, kiểm soát phạm vi, đếm giới hạn 20 câu/phiên |
| `template_service.py` | Render hợp đồng từ mẫu — thay `{{ten_truong}}` bằng dữ liệu. **Không dùng LLM** |
| `report_service.py` | Sinh file PDF báo cáo rủi ro và bản nháp hợp đồng |
| `stats_service.py` | Sau mỗi lượt phân tích, ghi số liệu vào `analysis_history` và `analysis_stats` |

### B7. Tầng Repository — `app/repositories/` (truy vấn database)

> **Chỉ những file này được nói chuyện trực tiếp với database.** Service muốn lấy dữ liệu phải gọi qua đây.

| File | Sẽ code gì |
|---|---|
| `user_repository.py` | Thêm/tìm/sửa user, quản lý refresh token, ghi audit log |
| `legal_repository.py` | Đọc/ghi `legal_documents`, `legal_chunks` trong PostgreSQL — lấy nội dung gốc theo `chunk_id`. **Không** tìm kiếm theo vector ở đây; việc đó thuộc `rag/vector_store.py` (FAISS) và `rag/graph_search.py` (Neo4j) |
| `analysis_repository.py` | Tạo phiên, lưu clause và citation, lưu tin nhắn chat |
| `stats_repository.py` | Ghi và đọc lịch sử, thống kê ẩn danh |

### B8. Phần GraphRAG — `app/rag/` (trái tim AI)

> ⚠️ **Đọc `docs/thiet-ke/GRAPHRAG_SPEC.md` trước khi code phần này.** Tài liệu đó đã chốt sẵn mọi quyết định (node có gì, quan hệ nào, mở rộng mấy bước, gộp thế nào) — không phải tự quyết.
>
> Tên file đặt **khớp chính xác** với `solution.md` của giảng viên, để thầy dễ đối chiếu khi chấm.

| File | Nhiệm vụ | Sẽ code gì cụ thể |
|---|---|---|
| `config.py` | Cấu hình GraphRAG | Đọc từ `.env`: `NEO4J_URI`, `EMBEDDING_MODEL`, `RAG_VECTOR_TOP_K`, `RAG_MAX_CONTEXT`… Không hardcode số nào trong code |
| `chunker.py` | Cắt luật thành Điều | Nhận văn bản luật thô → tách theo mẫu `Điều N` → trả danh sách chunk kèm `article_no`, `chapter`, `title`. Giữ metadata đầy đủ để trích dẫn chính xác |
| `vector_store.py` | Chỉ mục FAISS | Dùng `sentence-transformers` tạo embedding → `faiss.IndexFlatIP` → lưu ra `.faiss` + `.pickle` (pickle giữ `chunk_id` tương ứng). Hàm `search(query, k)` trả về danh sách `(chunk_id, điểm)` |
| `entity_extractor.py` | Bắt dẫn chiếu | Regex `Điều\s+(\d+)` quét nội dung mỗi Điều → trả danh sách số Điều được nhắc. **Rule-based, không dùng LLM** (xem GRAPHRAG_SPEC mục 4) |
| `graph_builder.py` | Dựng đồ thị Neo4j | Tạo node `(:Article {chunk_id, article_number, title})` bằng `MERGE`; với mỗi dẫn chiếu → **đối chiếu PostgreSQL xem Điều đó có thật không** → tạo `REFERENCES`. Bắt buộc dùng `MERGE` chứ không `CREATE` |
| `graph_search.py` | Truy vấn đồ thị | Nhận `chunk_id` → chạy Cypher tìm các Điều liên quan 1-hop → trả `chunk_id` + loại quan hệ. Câu Cypher có sẵn ở GRAPHRAG_SPEC mục 6.3 |
| `hybrid_search.py` | **Gộp hai nguồn** | Chạy vector search + graph expansion → khử trùng theo `chunk_id` → xếp hạng (graph ưu tiên trước) → chặn trần `RAG_MAX_CONTEXT` → lấy nội dung gốc từ PostgreSQL. **Giả mã đầy đủ ở GRAPHRAG_SPEC mục 5.2** |
| `prompts.py` | Mẫu prompt | Ba mẫu: phân tích điều khoản, hỏi đáp theo điều khoản, tách điều khoản dự phòng. Phải ép LLM trả JSON đúng khuôn (Phụ lục A - API Contract) |
| `build_graph.py` | Script nạp kho luật | Chạy một lần: đọc file luật → `chunker` → lưu PostgreSQL → `vector_store` dựng FAISS → `graph_builder` dựng Neo4j. Đây là điểm khởi động toàn bộ pipeline dữ liệu |

**Thứ tự code (bắt buộc theo đúng thứ tự này):**
```
config.py → chunker.py → vector_store.py → entity_extractor.py
   → graph_builder.py → graph_search.py → hybrid_search.py → build_graph.py
```
*Vì sao:* mỗi file sau dùng kết quả của file trước. Code nhảy cóc sẽ không test được từng phần.

**Liên quan:** `GRAPHRAG_SPEC.md` (chi tiết kỹ thuật) + API Contract **Phụ lục A** (khuôn JSON cho LLM).

### B9. Khác

| File/Thư mục | Nhiệm vụ |
|---|---|
| `app/tasks.py` | Định nghĩa tác vụ chạy nền với Celery (phân tích hợp đồng, nạp kho luật hàng loạt vào FAISS + Neo4j) |
| `alembic.ini` | Cấu hình cho Alembic: nơi tìm file công thức, chuỗi kết nối database |
| `alembic/env.py` | Cho Alembic biết Model nào cần theo dõi để so sánh và tự sinh migration |
| `alembic/versions/` | Lịch sử thay đổi cấu trúc database. Thêm bảng/cột → chạy lệnh sinh ra file mới ở đây (xem `01-CAI-DAT-MOI-TRUONG.md` Phần 4) |
| `templates/` | File mẫu hợp đồng (`labor_contract.txt`, `lease_contract.txt`) với chỗ trống `{{ten_truong}}` |
| `tests/` | Kiểm thử. `test_rag.py` kiểm tra truy xuất luật đúng chưa, `test_api.py` kiểm tra endpoint |
| `requirements.txt` | Danh sách thư viện Python cần cài |

---

## C. APP DI ĐỘNG — `mobile/`

| File/Thư mục | Nhiệm vụ & sẽ code gì |
|---|---|
| `lib/main.dart` | Khởi động app, khai báo route (màn nào ứng với đường dẫn nào), theme |
| `lib/config/api_config.dart` | Địa chỉ server và danh sách đường dẫn endpoint |
| `lib/config/theme.dart` | Màu sắc, phông chữ, **màu theo mức rủi ro** (đỏ/vàng/xanh) |
| `lib/models/` | Kiểu dữ liệu khớp API Response Schema: `analysis.dart`, `user.dart`, `history.dart` |
| `lib/services/api_client.dart` | Lớp gọi HTTP dùng chung: tự gắn token, tự xử lý khuôn lỗi |
| `lib/services/*_service.dart` | Gọi từng nhóm API: auth, contract, analysis, chat |
| `lib/providers/` | Quản lý trạng thái (đang đăng nhập chưa, phiên phân tích đang ở bước nào) |
| `lib/widgets/` | Thành phần dùng lại: nhãn rủi ro, thẻ trích dẫn, ô báo lỗi đỏ |

### Các màn hình — `lib/screens/`

| File | Màn hình |
|---|---|
| `login_screen.dart` | Đăng nhập (email/mật khẩu + nút Google) |
| `register_screen.dart` | Đăng ký |
| `forgot_password_screen.dart` | Quên mật khẩu |
| `home_screen.dart` | Trang chủ: quét mới, tạo hợp đồng, danh sách gần đây |
| `upload_screen.dart` | Chọn loại hợp đồng và tải lên/chụp |
| `camera_screen.dart` | Khung ngắm camera, xin quyền truy cập |
| `review_edit_screen.dart` | **Xem lại và sửa văn bản OCR** trước khi phân tích |
| `analyzing_screen.dart` | Màn chờ trong lúc phân tích |
| `result_screen.dart` | Báo cáo rủi ro theo từng điều khoản, tô màu |
| `clause_detail_screen.dart` | Chi tiết một điều khoản + trích dẫn |
| `legal_article_screen.dart` | Toàn văn một điều luật |
| `chat_screen.dart` | Hỏi thêm (hiện số câu còn lại) |
| `create_contract_screen.dart` | Chọn mẫu, nhập thông tin tạo hợp đồng |
| `history_screen.dart` | Lịch sử phân tích |
| `profile_screen.dart` | Đổi mật khẩu, đăng xuất, xoá tài khoản |
| `session_expired_screen.dart` | Báo phiên hết hạn, dữ liệu đã xoá |

---

## D. WEB QUẢN TRỊ — `admin/`

| File | Nhiệm vụ & sẽ code gì |
|---|---|
| `src/app/layout.tsx` | Bố cục chung: thanh bên (sidebar) và khung trang |
| `src/app/page.tsx` | Trang Overview: thống kê ẩn danh, biểu đồ rủi ro |
| `src/app/login/page.tsx` | Đăng nhập cho quản trị viên |
| `src/app/legal-corpus/page.tsx` | **Quản lý kho luật**: danh sách văn bản, thêm mới, nạp điều luật |
| `src/app/accounts/page.tsx` | Quản lý tài khoản người dùng |
| `src/app/settings/page.tsx` | Cài đặt tài khoản admin |
| `src/lib/api.ts` | Lớp gọi API tới backend |
| `src/types/index.ts` | Kiểu dữ liệu khớp API Response Schema |

> ⚠️ **Quy ước Next.js App Router:** mỗi route phải là **một thư mục** chứa file tên đúng là `page.tsx`. Ví dụ đường dẫn `/login` ⟶ file `src/app/login/page.tsx`. Đặt phẳng thành `src/app/login.tsx` thì Next.js **không nhận là route** và truy cập sẽ ra lỗi 404.

---

## E. DỮ LIỆU — `data/`

| Thư mục | Chứa gì & ai làm |
|---|---|
| `laws/` | Luật đã số hoá thành JSON theo từng Điều. *AI Dev chuẩn bị* |
| `evaluation/contracts/` | 15–20 hợp đồng để kiểm thử. ⚠️ **Không commit hợp đồng thật của người khác** |
| `evaluation/labels/` | Nhãn "đáp án đúng" cho từng hợp đồng — dùng để chấm điểm hệ thống |
| `scripts/` | Script dựng chỉ mục GraphRAG (FAISS + Neo4j) và script đo Precision/Recall/F1 |

> 💡 `evaluation/` là phần **ăn điểm khi bảo vệ**: nhờ nó mới trả lời được câu "hệ thống chính xác bao nhiêu phần trăm?"

---

## F. TÀI LIỆU — `docs/`

| File | Nội dung |
|---|---|
| `00-BAT-DAU-TU-DAY.md` | Điểm vào cho người mới |
| `01-CAI-DAT-MOI-TRUONG.md` | Cài đặt từng bước cho 3 phần |
| `02-NHAN-TASK-LAM-SAO.md` | Quy trình 7 bước khi nhận việc |
| `03-GIAI-THICH-TUNG-FILE.md` | File này |
| `04-GIAI-THICH-ENV.md` | Từng biến môi trường nghĩa là gì |
| `05-KIEM-THU-SAU-TASK.md` | Kiểm thử trước khi tạo Pull Request |
| `thiet-ke/API_CONTRACT_LexGuardAI.md` | **Bản hợp đồng giao tiếp — quan trọng nhất** |
| `thiet-ke/GRAPHRAG_SPEC.md` | **Đặc tả GraphRAG — bắt buộc đọc trước khi code Track B** |
| `thiet-ke/DATABASE_ERD_LexGuardAI.md` | Thiết kế 11 bảng |
| `thiet-ke/HUONG_DAN_THUC_HIEN_LexGuardAI.md` | Kế hoạch sprint, phân vai |

---

## Sơ đồ nhanh: một yêu cầu đi qua những file nào

Ví dụ người dùng bấm **"Tải hợp đồng lên"**:

```
[App Flutter]
upload_screen.dart      chọn file, bấm nút
   ↓ gọi
contract_service.dart   gửi HTTP lên server
   ↓ mạng
[Server FastAPI]
api/contracts.py        nhận request, kiểm tra đăng nhập
   ↓
services/document_service.py   kiểm tra file, đọc văn bản
   ↓ nếu là ảnh
services/ocr_service.py        tiền xử lý + OCR
   ↓
repositories/analysis_repository.py   lưu phiên vào DB
   ↓
models/analysis.py             bảng analysis_sessions
   ↓ trả ngược lên
schemas/contract.py            đóng gói response đúng khuôn
   ↓ mạng
[App Flutter]
review_edit_screen.dart        hiện văn bản cho user sửa
```

Hiểu được sơ đồ này là hiểu được cách cả hệ thống vận hành.

### Sơ đồ thứ hai: một điều khoản đi qua GraphRAG

Khi người dùng bấm **"Kiểm tra rủi ro"**:

```
api/analysis.py                nhận request, đẩy vào hàng đợi Celery
   ↓
services/analysis_service.py   điều phối toàn bộ pipeline
   ↓
services/clause_splitter.py    tách hợp đồng thành từng điều khoản
   ↓ (lặp cho MỖI điều khoản)
services/rag_service.py        gọi xuống GraphRAG
   ↓
rag/hybrid_search.py           ⭐ trái tim
   ├─→ rag/vector_store.py     FAISS: tìm theo ngữ nghĩa
   └─→ rag/graph_search.py     Neo4j: mở rộng theo dẫn chiếu
   ↓ gộp, khử trùng, chặn trần
repositories/legal_repository.py   lấy nội dung gốc từ PostgreSQL
   ↓
services/llm_service.py        gửi điều khoản + luật cho LLM
   ↓
services/citation_service.py   ⭐ kiểm chứng: LLM có bịa source_id không?
   ↓
repositories/analysis_repository.py   lưu clause + citation
   ↓
api/analysis.py                app hỏi trạng thái → trả kết quả
```

Hai chỗ đánh dấu ⭐ là phần quan trọng nhất của cả dự án: `hybrid_search.py` quyết định **tìm đúng luật hay không**, `citation_service.py` quyết định **có chặn được AI bịa hay không**.
