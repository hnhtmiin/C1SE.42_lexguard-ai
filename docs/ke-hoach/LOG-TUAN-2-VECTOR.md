# LOG TUẦN 2 — PHẦN VECTOR AI (Track B) · cập nhật 13/10

> Mục đích: đọc file này là nắm được ngay phần Vector đang ở đâu, không phải đọc lại lịch sử chat.
> Kế hoạch chi tiết: `TUAN-2-TRACK-B.md` (mục 6A = tiến độ), `TUAN-3-TRACK-B.md` (việc tiếp theo).
> Thiết kế gốc: `docs/thiet-ke/GRAPHRAG_SPEC.md`, `API_CONTRACT_LexGuardAI.md`, `DATABASE_ERD_LexGuardAI.md`.

---

## 1. Bối cảnh trong 30 giây

- **LexGuard AI:** người dùng tải hợp đồng (lao động `labor` / thuê nhà `lease`) → hệ thống tách điều
  khoản → với **mỗi** điều khoản: tìm Điều luật liên quan (GraphRAG) → **một lời gọi LLM cho mỗi điều
  khoản** → kiểm chứng trích dẫn → ghi `analysis_clauses` + `clause_citations` → app polling lấy kết quả.
  Chạy nền qua Celery + Redis.
- **Track B (GraphRAG)** có 2 người: **Người Vector** (mình) và **Người Graph** (Neo4j).
- **Phần Vector trả lời đúng 1 câu:** "Với điều khoản này, Điều luật nào gần nghĩa nhất?" → trả về
  `[(chunk_id, score), ...]`. Không trả nội dung, không gọi LLM.
- **`chunk_id` = `legal_chunks.id` (UUID)** là khoá nối chung giữa PostgreSQL (nội dung — nguồn tin cậy
  duy nhất), FAISS (vector), Neo4j (quan hệ dẫn chiếu).

## 2. Trạng thái hiện tại

| Hạng mục | Trạng thái |
|---|---|
| Dữ liệu luật | 56 Điều trong DB: 45 lao động (`labor_code_2019.json`, BLLĐ 2019, `45/2019/QH14`) + 11 dân sự (`civil_code_2015.json`, BLDS 2015 Điều 472–482 thuê tài sản, `91/2015/QH13`, bản trích) |
| Model embedding | `Qwen/Qwen3-Embedding-0.6B`, 1024 chiều (trong `backend/.env`; mặc định code/`.env.example` = `paraphrase-multilingual-MiniLM-L12-v2`, 384 chiều) |
| Chỉ mục FAISS | Lưu/nạp file + tự phát hiện đổi model/dữ liệu — xong |
| Bộ lọc loại luật | `search(query, k, law_type)` — xong |
| Test | `pytest tests/test_vector_store.py tests/test_chunker.py` → **30/30 passed** |
| Bài kiểm thử 1 (37 câu, top-3) | MiniLM **26/37 (70,3%)** → Qwen3 **35/37 (94,6%)**, top-1 34/37 |
| Git | 3 commit đã push lên **`origin/Truong`** (`56a2ccd`, `edf4afc`, `d382010`). **Chưa** tạo PR vào `main` (nhánh còn kèm 12 commit cũ chưa từng vào `main`) |

## 3. File nào làm gì, dùng kỹ thuật gì

| File | Vai trò | Kỹ thuật / ghi chú |
|---|---|---|
| `data/laws/*.json` | Luật dạng có cấu trúc, mỗi Điều 1 phần tử: `chapter`, `article_number`, `article_no`(int, file lao động chưa có), `title`, `content` (khoản cách nhau `\n\n`) | Chunk = 1 Điều. Gõ tay. `data/laws/README.md` ghi rõ dân sự là bản trích |
| `data/scripts/load_laws.py` | JSON → PostgreSQL (`legal_documents`, `legal_chunks`). Chạy: đứng ở `backend/`, `python ../data/scripts/load_laws.py <file>` (không tham số = chỉ luật lao động) | Idempotent: **xoá bộ luật cùng `version` rồi ghi lại** (CASCADE) → **`chunk_id` của bộ luật đó ĐỔI mỗi lần nạp lại**. Bỏ qua `article_no` |
| `backend/app/models/legal.py` | ORM 2 bảng. Không có cột vector | SQLAlchemy, UUID `gen_random_uuid()`, enum `law_type` = `labor`/`civil` |
| `backend/app/rag/chunker.py` | Cắt văn bản thô thành Điều (regex neo đầu dòng: Chương / Điều / Mục) | **Chưa nối vào luồng.** Lỗi đã biết, để sửa sau: Unicode NFD → 0 chunk, dòng thụt/NBSP → 0 chunk, dòng "Phần thứ…"/"Mục 3"/chân văn bản dính vào Điều trước, "CHƯƠNG" hoa, "Điều 3:", "Điều 2a", mục lục tạo Điều rỗng, nhánh "tiêu đề dòng riêng" gần như mã chết (`\s*` nuốt xuống dòng) |
| `backend/app/core/config.py` | Đọc `.env` (pydantic-settings) | Mặc định `EMBEDDING_MODEL` đã đổi sang MiniLM đa ngôn ngữ |
| `backend/app/rag/config.py` | Hằng số RAG + **`CONTRACT_TYPE_TO_LAW_TYPES = {"labor": ["labor"], "lease": ["civil"]}`** | Bên trái là loại hợp đồng (người dùng chọn), bên phải là loại luật |
| `backend/app/rag/vector_store.py` | **Lõi phần Vector** (chi tiết mục 4) | sentence-transformers + PyTorch, FAISS `IndexFlatIP`, SHA-256, pickle |
| `backend/data/faiss.index.faiss` / `.pickle` | Chỉ mục đã lưu (vector / `chunk_ids`, `law_types`, model, fingerprint, format) | `.gitignore` chặn — mỗi máy tự sinh. Hiện 229 KB (56 × 1024 float32) |
| `backend/tests/test_vector_store.py` | 20 test: lưu/nạp, đổi model, dữ liệu đổi, file hỏng, định dạng cũ, bộ lọc (gồm test tính chất "lọc trước = xếp hạng hết rồi bỏ luật khác") | Model giả + chỉ mục giả + `tmp_path`, không cần DB/model |
| `data/scripts/test_embedding.py` | Bài kiểm thử 1: 37 câu `data/evaluation/labels/rag_queries_week1.json`, đo hit@3 | Mặc định lọc `labor`; đối số `all` = không lọc. So theo số Điều (chưa nhận biết luật) |
| `backend/.env` (không lên Git) | Cấu hình máy này: Qwen3, 1024 | **`LLM_API_KEY` đang TRỐNG**, `LLM_MODEL` chưa đặt |

## 4. `vector_store.py` hoạt động thế nào

**`build_index(force=False) -> "loaded" | "built"`** (gọi khi khởi động):
1. Đọc mọi `legal_chunks` JOIN `legal_documents` → `(chunk_id, law_type, content)`.
2. **Dấu vân tay** = SHA-256 của các bộ ba đã sắp xếp — **1 dấu vân tay cho toàn bộ kho** (không theo
   từng Điều). Đổi bất kỳ chữ/Điều/`chunk_id`/loại luật nào → khác.
3. `load_index(fingerprint)`: nạp file chỉ khi đủ 2 file + đọc được + `format == 2` + **cùng
   `EMBEDDING_MODEL`** + **cùng dấu vân tay** + số vector khớp số `chunk_ids`/`law_types`. Sai bất kỳ →
   `False`, không đụng chỉ mục đang có.
4. Nếu không nạp được: encode mọi `content` (normalize) → `IndexFlatIP` → mảng song song
   `_chunk_ids`, `_law_types` → `save_index()` (ghi file tạm `_tmp_*` rồi `os.replace`).
- Nạp file ~0,07 s; dựng mới ~10 s (MiniLM) / ~190 s (Qwen3, CPU) cho 56 Điều.

**`search(query, k=3, law_type=None)`:**
- Encode câu hỏi (cùng model) → nếu có `law_type` (chuỗi hoặc danh sách): lấy vị trí vector có nhãn
  phù hợp → **lọc trước** bằng `faiss.IDSelectorBatch` + `SearchParameters` → top-k theo tích vô hướng
  (= cosine vì đã chuẩn hoá) → đổi vị trí → `chunk_id`, bỏ `-1`.
- Lọc không đổi điểm số. Luật được phép ít hơn k Điều → trả ít hơn k. Loại luật không có → `[]` + cảnh báo.

**`_get_model()`:** nạp model lần đầu dùng (không nạp lúc import). **CPU ép `float32`, GPU `float16`**
(Qwen3 mặc định `bfloat16` → treo >10 phút trên CPU). Hạ `max_seq_length` xuống tối đa 2048.

**Khi thêm/sửa luật:** sửa JSON → `load_laws.py` → chạy lại chương trình. **Không cần xoá file chỉ
mục** — dấu vân tay tự phát hiện và dựng lại. Server đang chạy phải khởi động lại. **Phải báo Người
Graph dựng lại Neo4j** (node giữ `chunk_id` cũ). `build_index(force=True)` chỉ để ép dựng lại.

## 5. Các quyết định đã chốt và lý do (có số liệu)

| Quyết định | Lý do / bằng chứng |
|---|---|
| Đổi sang Qwen3 | MiniLM chỉ đọc 128 token, 31/45 Điều lao động bị cắt. Đã thử: ghép title 24/37, 256 token 27/37, 512 token 24/37, tách mảnh theo khoản 29/37, **Qwen3 35/37** |
| Không làm tách mảnh | Qwen3 đọc hết Điều; tách mảnh chỉ +3 câu |
| Bộ lọc `law_type` (lọc trước, 1 chỉ mục chung) | 6 điều khoản thuê nhà chung chung: 14/18 vị trí top-3 là luật lao động (Qwen3 không lọc vẫn 14/18) → **0/18** khi lọc. Câu lao động không đổi |
| Kiểm cả dấu vân tay, không chỉ tên model (khác kế hoạch gốc V4) | `load_laws.py` đổi `chunk_id` mỗi lần nạp → file cũ trỏ id không tồn tại, sai âm thầm |
| Không nạp lại luật lao động khi thêm dân sự | Giữ nguyên `chunk_id` của 45 Điều |
| Chưa làm mã hoá theo lô (`search_many`) | Đo trên CPU 20 điều khoản: từng cái 9,9–13,2 s vs theo lô 10,7–11,7 s → không lợi. Xem lại khi có GPU. Thực tế ~0,5–0,65 s/điều khoản trên CPU |
| Không dùng AI chép nội dung luật | Phải đúng từng chữ, tái lập được; dùng chunker + kiểm tự động |
| Không chuyển sang vector database | Quy mô vài trăm Điều, FAISS đủ; nếu chuyển thì ưu tiên pgvector |

## 6. Việc còn lại (theo thứ tự)

1. **Thống nhất với Người Graph** hàm `graph_search.tim_lien_quan(chunk_id, gioi_han) -> list[dict]`
   (`chunk_id`, `article_number`, `loai_quan_he`).
2. `backend/app/repositories/legal_repository.py` (trống): lấy nội dung + tên luật theo danh sách `chunk_id`.
3. `backend/app/rag/hybrid_search.py` (trống): vector có `law_type` → graph trong try/except (van an
   toàn) → gộp, khử trùng, graph trước, tối đa `RAG_MAX_CONTEXT`=8 → lấy nội dung. Theo GRAPHRAG_SPEC 5.2/5.4.
4. `backend/tests/test_hybrid_search.py`: 4 ca (không graph, graph trước, chặn trần, khử trùng), graph giả.
5. `backend/app/services/rag_service.py` (trống): clause + contract_type → law_type → hybrid →
   `legal_context`; `build_index()` **1 lần khi worker/server khởi động**.
6. Dữ liệu: script chunk → JSON (`data/scripts/`) + sửa chunker + đủ 220 Điều lao động (hoặc ít nhất các
   Chương liên quan hợp đồng) + có thể thêm Điều dân sự đặt cọc/phạt vi phạm/chấm dứt. **Hẹn trước với
   Người Graph** trước khi nạp lại.
7. `backend/app/rag/build_graph.py` (trống): 1 lệnh nạp luật → FAISS → Neo4j.
8. Đánh giá: nhãn `expected_law`, `rag_queries_lease.json`, so sánh vector vs vector+graph, **ngưỡng điểm
   "không đủ căn cứ"** (đo sơ bộ Qwen3: câu khớp ~0,55–0,78, câu không có Điều phù hợp ~0,3–0,56 — chồng nhau).
9. Phụ: ghi `transformers>=4.51`, `faiss-cpu>=1.7.3` vào requirements; PyTorch CUDA trên máy server.

## 7. Rủi ro dự án (đánh giá 13/10)

- Mốc "Hybrid Search chạy CLI" (13/10) **chưa đạt**.
- **Phía Graph chưa có code** (`entity_extractor.py`, `graph_builder.py`, `graph_search.py` trống).
- **Phía LLM:** `prompts.py`, `llm_service.py`, `analysis_service.py` trống; khoá LLM chưa có trên máy này.
- **`data/evaluation/contracts/` trống** — chưa có hợp đồng có nhãn để đo recall (mục tiêu ≥ 80%).
- Ước lượng phần AI còn lại ~110–135 giờ; 1 tháng (hết Sprint 4) là đủ nếu Graph bắt đầu ngay, có khoá
  LLM sớm, và gán nhãn hợp đồng song song.

## 8. Lưu ý vận hành (hay quên)

- **Bật Docker trước** (`docker compose up -d` ở thư mục gốc) — tắt DB thì mọi script lỗi `Connection refused`.
- Dùng venv dự án: `backend\venv\Scripts\python.exe` (Python hệ thống thiếu `sqlalchemy`).
- Chạy test: đứng ở `backend/`, `python -m pytest tests/test_vector_store.py tests/test_chunker.py`.
- Chạy Bài kiểm thử 1: đứng ở `backend/`, `python ..\data\scripts\test_embedding.py` (thêm `all` để không lọc).
- Kết quả Bài kiểm thử 1 phụ thuộc model — khi báo số liệu ghi rõ model.
- Qwen3 có sẵn trong cache máy này (`~/.cache/huggingface`); máy khác lần đầu cần mạng (~1,2 GB).
- Máy này torch bản CPU (`2.14.0+cpu`), faiss 1.15.1, transformers 5.17.0, sentence-transformers 6.1.0.
