# KẾ HOẠCH TUẦN 1 — TRACK B (GraphRAG)
### Phân công cho 2 AI Dev · 30 giờ/người · Tuần 1 (23–29/9)

> Mở file này khi bắt đầu tuần 1 của Track B, sau khi đã clone repo và cài xong môi trường
> theo `01-CAI-DAT-MOI-TRUONG.md` Phần 3 và Phần 4.
>
> **Nguồn:** `thiet-ke/GRAPHRAG_SPEC.md`, `thiet-ke/HUONG_DAN_THUC_HIEN_LexGuardAI.md`,
> `thiet-ke/DATABASE_ERD_LexGuardAI.md`, `thiet-ke/API_CONTRACT_LexGuardAI.md`,
> `02-NHAN-TASK-LAM-SAO.md`, `05-KIEM-THU-SAU-TASK.md`, `04-GIAI-THICH-ENV.md`.
> Mỗi task dưới đây ghi thẳng mục tài liệu cần đọc ngay trong task đó — không có task
> "đọc tài liệu" riêng, để tránh cảm giác phải đọc hết một lượt rồi mới được code.

---

## 0. THAY ĐỔI SO VỚI BẢN TRƯỚC — VÌ SAO CHIA LẠI

Bản kế hoạch trước chia đều 2 người theo 2 việc kỹ thuật (data vs. code). Bản này chia lại theo
**2 track dài hạn của cả dự án**: một người sẽ là chủ của Vector Search (FAISS) từ nay về sau,
người kia sẽ là chủ của Graph (Neo4j) — nên tuần 1 mỗi người bắt đầu tích luỹ đúng phần việc
sẽ theo suốt Track B, thay vì tuần này làm việc A, tuần sau đổi sang việc B.

| | Người Vector | Người Graph |
|---|---|---|
| Sở hữu lâu dài | `chunker.py`, `vector_store.py`, dữ liệu luật | `entity_extractor.py`, `graph_builder.py`, `graph_search.py` |
| Tuần 1 làm gì | Toàn bộ chuỗi dữ liệu → JSON → chunk → nạp DB → FAISS → chạy thử tìm kiếm | Học Cypher, chuẩn bị Neo4j, thiết lập kết nối LLM |
| Vì sao hợp lý | Người Graph chưa có gì để dựng đồ thị nếu chưa có chunk — không phải chờ không việc gì làm, chuyển sang chuẩn bị nền tảng riêng | Không giẫm chân lên việc của người Vector, và LLM dù gì cũng cần thiết lập trước Sprint 3 |

> ⚠️ **Đánh đổi cần biết:** để một mình Người Vector đi hết chuỗi trong 30h, tôi đã **giảm phạm vi
> số hoá luật từ 80–100 Điều xuống còn 50–60 Điều** tuần này (xem V2). Đây là lựa chọn có chủ đích:
> giữ được Bài kiểm thử 1 (việc rủi ro cao nhất — xem mục 2) chạy được trong tuần, còn hơn có bộ
> luật to nhưng không kịp test gì cả. Phần luật còn thiếu bổ sung tiếp ở tuần 2.

---

## 1. TRẠNG THÁI REPO HIỆN TẠI

| Đã sẵn sàng, dùng được ngay | Còn trống — việc của tuần này |
|---|---|
| PostgreSQL đủ 11 bảng theo ERD, `legal_documents`/`legal_chunks` đã chờ dữ liệu | `app/rag/*.py` — cả 9 file mới chỉ có docstring |
| Model ORM `app/models/legal.py` — insert thẳng được, không cần chờ Repository | `data/laws/` — chưa có file luật nào |
| `app/core/config.py` đã đọc `.env`: `EMBEDDING_MODEL`, `NEO4J_*`, `RAG_*`, `LLM_*` | `data/scripts/` — chưa có script nào |
| venv đã cài `sentence-transformers`, `faiss-cpu`, `neo4j`, `openai`/`anthropic` | `legal_chunks` — bảng rỗng, `COUNT(*) = 0` |
| Docker: PostgreSQL + Neo4j + Redis đang chạy | Neo4j — chưa có node, chưa có constraint |

---

## 2. BA MỐC CỦA TRACK B — TUẦN 1 NẰM Ở ĐÂU

| Tuần | Hạn | Mốc | Chạy CLI nghĩa là |
|---|---|---|---|
| **Tuần 1** ← đang ở đây | 29/9 | Vector Search chạy CLI + benchmark embedding | Gõ một câu tiếng Việt → nhận danh sách Điều luật kèm điểm; có con số Bài kiểm thử 1 |
| **Tuần 2** | 6/10 | Neo4j graph chạy CLI | Đưa một `chunk_id` → nhận các Điều liên quan qua `REFERENCES` |
| **Tuần 3** | **13/10** | Hybrid Search chạy CLI | Gõ một điều khoản → danh sách điều luật ghi rõ `vector`/`graph`, không vượt `RAG_MAX_CONTEXT` |

> Mốc 13/10 là hạn của **cả ba tuần cộng lại**, không phải riêng tuần 1 — xem chi tiết lý do tách
> mốc này ở lịch sử trao đổi trước, không nhắc lại ở đây.

**Vì sao Bài kiểm thử 1 không được lùi khỏi tuần 1:** nó trả lời *"mô hình embedding có hiểu tiếng
Việt không"* — `GRAPHRAG_SPEC.md` mục 7 gọi đây là rủi ro lớn nhất Track B, và yêu cầu *"làm SỚM
NHẤT, ngay tuần đầu"*. Phát hiện muộn (Sprint 4) thì phải dựng lại toàn bộ chỉ mục — mất vài ngày,
sát ngày bảo vệ. Đây là lý do cả kế hoạch này được thiết kế xoay quanh việc giữ mốc đó, kể cả phải
cắt bớt số Điều luật.

---

## 3. HAI TRACK CHẠY SONG SONG, KHÔNG PHỤ THUỘC NHAU

```
NGƯỜI VECTOR — một mình đi hết chuỗi:

  V1 Tìm nguồn luật → V2 Số hoá JSON → V3 Soát chéo → V4 Soạn câu hỏi test
                            ↓
  V5 config.py → V6 chunker.py → V7 load_laws.py → V8 vector_store.py → V9 Bài kiểm thử 1


NGƯỜI GRAPH — chuẩn bị nền tảng, không tạo ra file code chính tuần này:

  G1 Học Cypher → G2 Tạo Neo4j constraint → G3 Nghiên cứu thuật toán dựng đồ thị
  G4 Lấy LLM API key → G5 Test kết nối LLM → G6 Đọc structured output của LLM

                    ↓ cuối tuần ↓
              G7 / V10 — Sync chéo, xem kết quả của nhau
```

Hai track không có điểm chờ nhau ở giữa tuần — chỉ gặp nhau ở cuối tuần để đối chiếu, vì tuần 2
Người Graph sẽ cần dùng đúng output của `chunker.py` (Người Vector) để viết `graph_builder.py`.

---

## 4. BẢNG PHÂN CÔNG TỔNG QUAN

| # | Task | Giờ | File chính |
|---|---|---|---|
| V1 | Tìm & xác minh nguồn luật | 2h | `data/laws/` (chưa tạo file) |
| V2 | Số hoá luật thành JSON (50–60 Điều) | 9h | `data/laws/labor_code_2019.json` |
| V3 | Soát chéo với văn bản gốc | 1.5h | `data/laws/labor_code_2019.json` |
| V4 | Soạn bộ câu hỏi kiểm thử | 2h | `data/evaluation/labels/rag_queries_week1.json` |
| V5 | Viết `app/rag/config.py` | 1.5h | `app/rag/config.py` |
| V6 | Viết `chunker.py` (lõi + ca khó) | 5h | `app/rag/chunker.py`, `backend/tests/test_chunker.py` |
| V7 | Script nạp dữ liệu vào PostgreSQL | 2h | `data/scripts/load_laws.py` |
| V8 | Viết `vector_store.py` tối giản | 4h | `app/rag/vector_store.py` |
| V9 | Chạy Bài kiểm thử 1 + ghi kết quả | 3h | `data/scripts/test_embedding.py` (script chạy tay) |
| **Tổng Người Vector** | | **30h** | |
| G1 | Học Cypher cơ bản (kỹ, có thực hành) | 6h | Neo4j Browser — không tạo file |
| G2 | Tạo Neo4j constraint & index | 3h | `data/scripts/neo4j_constraints.cypher` |
| G3 | Nghiên cứu thuật toán dựng đồ thị + regex dẫn chiếu | 5h | Ghi chú cá nhân, chưa code |
| G4 | Lấy LLM API key, điền `.env`, test kết nối | 2h | `backend/.env` |
| G5 | Đọc tài liệu API nhà cung cấp LLM đã chọn | 3h | Không tạo file, chỉ đọc + ghi chú |
| G6 | Viết script test gọi LLM 1 lần | 4h | `data/scripts/test_llm_connection.py` |
| G7 | Tìm hiểu structured output / JSON mode của LLM | 3h | Ghi chú, đối chiếu `API_CONTRACT_LexGuardAI.md` |
| G8 | Sync cuối tuần với Người Vector | 2h | — |
| — | Đệm / phát sinh | 2h | — |
| **Tổng Người Graph** | | **30h** | |

---

## 5. NGƯỜI VECTOR — CHI TIẾT TỪNG TASK

### V1 — Tìm và xác minh nguồn luật · 2h

**Làm gì:**
1. Lấy toàn văn **Bộ luật Lao động 2019** từ nguồn chính thống — thuvienphapluat.vn hoặc cổng thông
   tin văn bản pháp luật của Chính phủ (vanban.chinhphu.vn)
2. Xác minh đúng ba thông tin: số hiệu **45/2019/QH14**, ngày hiệu lực **01/01/2021**, đủ 17 chương
3. Kiểm tra có văn bản sửa đổi/hợp nhất nào mới hơn không — nếu có, ghi lại để báo nhóm chat
4. Lưu bản gốc vào máy, ghi lại URL nguồn — URL này điền vào cột `source` ở task V2

**Đọc trước khi làm:** `thiet-ke/DATABASE_ERD_LexGuardAI.md` mục 4, phần bảng `legal_documents`
(để biết chính xác `source` sẽ dùng làm gì, tránh lưu link tạm bợ).

**Chưa cần tạo file nào** — đây là bước chuẩn bị nguồn cho V2.

**Checklist:**
- [ ] Đúng số hiệu 45/2019/QH14, không nhầm sang Bộ luật Lao động 2012
- [ ] Đã lưu URL nguồn
- [ ] Mở thử Điều 24–27 (thử việc) xem nội dung đầy đủ, không bị cắt

✅ **Xong khi:** có bản toàn văn tin cậy trên máy + URL nguồn đã ghi lại.

---

### V2 — Số hoá luật thành JSON (50–60 Điều) · 9h

**Vì sao cần:** đây là đầu vào của toàn bộ chuỗi còn lại (V6 → V9). Không có file này thì mọi task
sau đều đứng.

**Làm ở file:** `data/laws/labor_code_2019.json` (tạo mới)

**Định dạng bắt buộc** — khớp 1–1 với `legal_documents`/`legal_chunks` để V7 nạp thẳng không cần
chuyển đổi:

```json
{
  "title": "Bộ luật Lao động 2019",
  "law_type": "labor",
  "version": "45/2019/QH14",
  "effective_date": "2021-01-01",
  "source": "https://... (điền URL từ V1)",
  "articles": [
    {
      "chapter": "Chương III",
      "article_number": "Điều 25",
      "article_no": 25,
      "title": "Thời gian thử việc",
      "content": "Thời gian thử việc do hai bên thỏa thuận..."
    }
  ]
}
```

**Cách làm cụ thể, từng bước:**
1. Tạo file JSON với 5 trường đầu (`title`, `law_type`, `version`, `effective_date`, `source`) — điền
   sẵn từ kết quả V1
2. Mở văn bản gốc, đọc theo thứ tự chương — với mỗi Điều, tạo một object trong mảng `articles` gồm
   đủ 5 trường: `chapter`, `article_number` (dạng chuỗi `"Điều 25"`), `article_no` (dạng số `25`,
   để dành cho việc đối chiếu Neo4j sau này — xem mục 9), `title`, `content`
3. Gõ **nguyên văn** — không tóm tắt, giữ đánh số khoản con (`1.`, `2.`, `a)`, `b)`…) trong `content`
4. Khi copy từ web: dùng *paste as plain text* (Ctrl+Shift+V trên hầu hết trình soạn thảo) — copy
   trực tiếp hay dính ký tự ẩn (non-breaking space, soft hyphen) khiến regex tách Điều ở V6 chạy sai
   mà mắt thường không phát hiện được

**Phạm vi ưu tiên (mục tiêu 50–60 Điều, không phải toàn bộ ~220 Điều):**
1. **Chương III — Hợp đồng lao động** (Điều 13–33, gồm Điều 24–27 thử việc) — làm trước tiên, đây
   là chương dùng cho mọi ví dụ trong `GRAPHRAG_SPEC.md`
2. Các Điều về **chấm dứt hợp đồng** (Điều 34–48)
3. **Chương VI — Tiền lương** (chọn các Điều chính, không cần hết cả chương)
4. **Chương VIII — Kỷ luật lao động** (chọn các Điều chính)

**Checklist:**
- [ ] Chạy `python -m json.tool data/laws/labor_code_2019.json` không báo lỗi
- [ ] Không Điều nào có `content` rỗng hoặc chỉ có tiêu đề
- [ ] Không có `article_number` trùng nhau
- [ ] Mở bằng editor thấy tiếng Việt đúng dấu, không ra `???` hay `Ã¡`
- [ ] Mỗi Điều đều có `chapter`
- [ ] Đạt tối thiểu 50 Điều, ưu tiên đủ trọn Chương III

✅ **Xong khi:** file JSON hợp lệ, ≥50 Điều, sẵn sàng cho V6.

---

### V3 — Soát chéo với văn bản gốc · 1.5h *(sau V2)*

**Vì sao cần:** một Điều chép sai số hoặc thiếu khoản sẽ khiến hệ thống trích dẫn sai luật — đúng
loại lỗi mà cả đề tài sinh ra để chống. Lỗi này không có test tự động nào bắt được, chỉ có mắt người.

**Làm ở file:** soát trực tiếp trên `data/laws/labor_code_2019.json`, không tạo file mới.

**Làm gì:**
1. Chọn ngẫu nhiên 8–10 Điều, mở song song với văn bản gốc, đối chiếu từng chữ
2. Bắt buộc soát riêng **Điều 25** — vì đây là Điều dùng làm mốc trong mọi ví dụ của `GRAPHRAG_SPEC.md`
3. Sửa lỗi tìm được ngay trong file, soát lại lượt hai với các Điều vừa sửa

**Checklist:**
- [ ] Đã soát ≥8 Điều, có ghi lại (tạm ghi vào note riêng, không cần commit) danh sách đã soát
- [ ] Điều 25 đã soát kỹ, đúng 100%
- [ ] Mọi lỗi tìm được đã sửa và soát lại lần hai

✅ **Xong khi:** soát ≥8 Điều, không còn lỗi tồn đọng.

---

### V4 — Soạn bộ câu hỏi kiểm thử · 2h *(sau V2)*

**Vì sao cần:** đây là thước đo khách quan cho quyết định lớn nhất tuần này — giữ hay đổi mô hình
embedding ở V9. Không có bộ này thì chỉ thử một hai câu rồi kết luận cảm tính.

**Làm ở file:** `data/evaluation/labels/rag_queries_week1.json` (tạo mới)

**Cách làm:**
1. Viết **≥10 câu hỏi tiếng Việt tự nhiên**, đúng kiểu câu chữ xuất hiện trong hợp đồng thật, kèm
   đáp án là Điều nào. Ví dụ:
   ```json
   [
     { "query": "thời gian thử việc của người lao động", "expected_article": "Điều 25" },
     { "query": "tiền lương trong thời gian thử việc", "expected_article": "Điều 26" },
     { "query": "các trường hợp chấm dứt hợp đồng lao động", "expected_article": "Điều 34" }
   ]
   ```
2. ⚠️ **Bắt buộc:** câu hỏi dùng *từ ngữ khác* với tiêu đề Điều. Copy nguyên tiêu đề thì test vô
   nghĩa — mô hình nào cũng đúng, kết luận sai rằng embedding tốt
3. Trộn 3 mức khó: hỏi thẳng ý chính · hỏi bằng từ dân dã ("thử việc bao lâu thì ký hợp đồng chính
   thức") · hỏi tình huống ("công ty bắt thử việc 3 tháng có đúng không")

**Checklist:**
- [ ] Đủ ≥10 câu, mỗi câu có đúng một Điều đáp án
- [ ] Không câu nào copy nguyên tiêu đề Điều
- [ ] Mọi Điều đáp án đều có thật trong JSON ở V2 (nếu không thì test trượt oan)
- [ ] Có ít nhất 3 câu dạng tình huống/dân dã

✅ **Xong khi:** file câu hỏi sẵn sàng dùng cho V9.

---

### V5 — Viết `app/rag/config.py` · 1.5h

**Vì sao cần:** `GRAPHRAG_SPEC.md` mục 5.1 yêu cầu *"tất cả đọc từ .env, không hardcode"* — vì Sprint
4 phải chỉnh các tham số này để làm thí nghiệm so sánh. Hardcode bây giờ thì Sprint 4 phải sửa số
rải khắp code.

**Làm ở file:** `app/rag/config.py` (tạo mới)

**Cách làm:**
1. Mở `app/core/config.py` — `settings` đã đọc sẵn toàn bộ `.env`, **không viết lại phần đọc .env**
2. Trong `app/rag/config.py`, chỉ import và expose lại đúng các biến GraphRAG cần dùng:
   `EMBEDDING_MODEL`, `EMBEDDING_DIMENSION`, `FAISS_INDEX_PATH`, `NEO4J_URI`, `NEO4J_USER`,
   `NEO4J_PASSWORD`, `RAG_VECTOR_TOP_K`, `RAG_GRAPH_MAX_HOP`, `RAG_GRAPH_PER_NODE`, `RAG_MAX_CONTEXT`
3. ⚠️ Không gọi `os.getenv()` trực tiếp — `app/core/config.py` là nơi **duy nhất** được đọc `.env`
   (quy ước `03-GIAI-THICH-TUNG-FILE.md` mục B3)

**Checklist:**
- [ ] `from app.rag.config import ...` chạy không lỗi
- [ ] Đổi `RAG_VECTOR_TOP_K` trong `.env` → giá trị trong code đổi theo, không sửa code
- [ ] Không còn số "ma" viết cứng (3, 8, 384…) trong file
- [ ] Không có `os.getenv` trong file

✅ **Xong khi:** mọi tham số GraphRAG lấy qua một chỗ duy nhất, đổi được bằng `.env`.

---

### V6 — Viết `chunker.py` (lõi + ca khó) · 5h

**Vì sao cần:** cửa vào của toàn bộ kho tri thức. Tách sai Điều thì trích dẫn sai Điều, mọi tầng
sau (FAISS, Neo4j, LLM) kế thừa cái sai đó.

**Làm ở file:** `app/rag/chunker.py` (tạo mới) + `backend/tests/test_chunker.py` (tạo mới)

**Cách làm:**
1. Viết hàm chính nhận văn bản luật thô (chuỗi), trả về `list[dict]`, mỗi dict gồm:
   `chapter`, `article_number`, `article_no`, `title`, `content`
2. Thuật toán quét theo dòng:
   - Gặp dòng khớp `Chương [IVXLC]+` → cập nhật chương hiện tại
   - Gặp dòng khớp `^Điều\s+(\d+)` (dùng `re.MULTILINE`, **chỉ khớp đầu dòng**) → chốt Điều đang
     mở, bắt đầu Điều mới, tách tiêu đề
   - Dòng còn lại → nối vào `content` của Điều đang mở
3. ⚠️ **Bẫy phải tránh:** nội dung Điều 25 có câu *"…theo quy định tại Điều 24…"*. Nếu dùng
   `re.search` giữa câu thay vì bắt đầu dòng, chương trình sẽ tưởng đây là Điều mới và cắt đôi
   Điều 25 ra. Dùng `^` + `re.MULTILINE` để chặn
4. Xử lý thêm các ca: Điều có nhiều khoản con (giữ nguyên trong 1 chunk) · tiêu đề xuống dòng ·
   chương không có tiêu đề rõ (phần mở đầu trước Chương I)
5. **Giữ hàm thuần:** không đụng database, không đọc/ghi file bên trong hàm tách — chỉ nhận chuỗi,
   trả list. Vậy mới test nhanh được và V7 mới tái dùng được
6. Viết test trong `backend/tests/test_chunker.py`: dùng `pytest`, viết 5–10 Điều mẫu tự gõ tay
   (bao gồm cả ca có câu "theo quy định tại Điều N" ở giữa) làm input, assert kết quả tách đúng

**Checklist:**
- [ ] 10 Điều mẫu tự gõ → ra đúng 10 chunk, không thừa không thiếu
- [ ] Test bẫy: câu "theo quy định tại Điều 24" trong content Điều 25 → vẫn ra 1 chunk
- [ ] `title` tách sạch khỏi "Điều 25." — không dính số vào tiêu đề
- [ ] `content` không mất dòng đầu tiên
- [ ] Chạy `chunker.py` trên `data/laws/labor_code_2019.json` (kết quả V2) → số chunk khớp đúng
      số phần tử trong mảng `articles`
- [ ] `pytest backend/tests/test_chunker.py` chạy xanh

✅ **Xong khi:** chunker chạy đúng cả trên mẫu tự gõ lẫn trên file luật thật của V2.

---

### V7 — Script nạp dữ liệu vào PostgreSQL · 2h *(sau V6)*

**Vì sao cần:** PostgreSQL là nguồn chân lý — FAISS chỉ là chỉ mục dựng lại được từ đây. Bảng đã
tạo sẵn (`app/models/legal.py`), không phải chờ Backend Dev.

**Làm ở file:** `data/scripts/load_laws.py` (tạo mới)

**Cách làm:**
1. Import `SessionLocal` từ `app.core.database`, `LegalDocument`/`LegalChunk` từ `app.models.legal`
2. Đọc `data/laws/labor_code_2019.json`, gọi `chunker.py` nếu JSON còn ở dạng text thô — vì JSON
   ở V2 đã có sẵn cấu trúc `articles`, bước này thực chất là **map thẳng** từng phần tử trong
   `articles` sang một row `LegalChunk`, không cần chạy lại chunker
3. Luồng: tạo 1 row `LegalDocument` (từ 5 trường đầu của JSON) → tạo N row `LegalChunk` trỏ
   `legal_document_id` về row vừa tạo → `db.commit()`
4. ⚠️ **Bắt buộc idempotent:** trước khi nạp, xoá `LegalDocument` cũ cùng `version` (cascade tự xoá
   `LegalChunk` theo, vì FK có `ondelete="CASCADE")`. Bạn sẽ chạy script này nhiều lần khi sửa JSON —
   không idempotent là dữ liệu rác chồng chất

**Checklist:**
- [ ] `SELECT COUNT(*) FROM legal_chunks` khớp đúng số Điều trong JSON
- [ ] Chạy script hai lần liên tiếp → `COUNT` không đổi
- [ ] `SELECT content FROM legal_chunks WHERE article_number = 'Điều 25'` ra đúng nội dung, tiếng
      Việt hiển thị đúng dấu
- [ ] Row `legal_documents` có đủ `title`, `law_type='labor'`, `version`, `source`

✅ **Xong khi:** database có dữ liệu luật thật, chạy lại script nhiều lần vẫn cho kết quả như một lần.

---

### V8 — Viết `vector_store.py` tối giản · 4h *(sau V7)*

**Vì sao cần:** không có nó thì không chạy được V9 (Bài kiểm thử 1) — việc quan trọng nhất tuần
này. Bản tuần này chỉ cần đủ để test; phần hoàn thiện (lưu ra file `.faiss`, nạp lại từ file) dời
sang tuần 2.

**Làm ở file:** `app/rag/vector_store.py` (tạo mới)

**Cách làm:**
1. Đọc toàn bộ `legal_chunks` từ PostgreSQL (`id`, `article_number`, `title`, `content`) qua
   `SessionLocal`
2. Tạo embedding bằng `sentence_transformers.SentenceTransformer`, tên mô hình lấy từ
   `app/rag/config.py` (V5) — **không viết cứng tên mô hình**, vì V9 cần đổi mô hình chỉ bằng `.env`
3. Dựng `faiss.IndexFlatIP`, giữ một `list` ánh xạ vị trí trong index → `chunk_id` (UUID)
4. Viết hàm `search(query: str, k: int) -> list[tuple[str, float]]` → encode câu hỏi, `index.search()`,
   trả về `(chunk_id, score)`

> ⚠️ **Bẫy kỹ thuật:** `IndexFlatIP` chỉ cho cosine similarity đúng khi vector đã chuẩn hoá. Bật
> `normalize_embeddings=True` khi gọi `model.encode()`. Quên bước này thì điểm số sai lệch, và V9
> sẽ kết luận oan rằng mô hình kém tiếng Việt trong khi lỗi nằm ở đây.

**Checklist:**
- [ ] `index.ntotal` bằng đúng số chunk trong database
- [ ] `search(query, 3)` trả đúng 3 kết quả
- [ ] Điểm số nằm trong [-1, 1] — nếu lớn hơn 1 là quên chuẩn hoá vector
- [ ] `chunk_id` trả về tra ngược sang PostgreSQL ra đúng Điều
- [ ] Đổi `EMBEDDING_MODEL` trong `.env` → chạy với mô hình mới, không sửa code

✅ **Xong khi:** gõ một câu tiếng Việt vào `search()` → nhận danh sách Điều luật kèm điểm.

---

### V9 — Chạy Bài kiểm thử 1 và ghi kết quả · 3h *(sau V8, cần V4)*

**Vì sao cần:** quyết định kỹ thuật lớn nhất tuần này. `all-MiniLM-L6-v2` huấn luyện chủ yếu trên
tiếng Anh — phải biết chắc mức hiểu tiếng Việt trước khi cả nhóm xây tiếp lên trên nó.

**Đọc trước khi làm:** `thiet-ke/GRAPHRAG_SPEC.md` mục 7, Bài 1 — tiêu chí ĐẠT/KHÔNG ĐẠT đã ghi rõ
ở đó.

**Làm ở file:** `data/scripts/test_embedding.py` (tạo mới — script chạy tay, không phải test tự động)

**Cách làm:**
1. Import `search()` từ `vector_store.py` (V8), đọc bộ câu hỏi từ `rag_queries_week1.json` (V4)
2. Với mỗi câu, gọi `search(query, k=3)`, kiểm tra `expected_article` có nằm trong 3 kết quả không
   (tra `chunk_id` → `article_number` qua PostgreSQL)
3. In ra bảng: câu hỏi / đáp án đúng / có trong top-3 không / vị trí thứ mấy
4. Tính tỷ lệ đạt (vd 8/10)
5. **Nếu tỷ lệ thấp** (dưới ~70%): sửa `EMBEDDING_MODEL` trong `.env` thành
   `paraphrase-multilingual-MiniLM-L12-v2`, chạy lại toàn bộ script, so sánh hai tỷ lệ. *Không sửa
   code* — nếu phải sửa code mới đổi được mô hình thì V8 làm sai, quay lại sửa V8
6. Ghi kết quả (mô hình nào, tỷ lệ bao nhiêu, quyết định cuối) vào 5–10 dòng, gửi vào nhóm chat
   — vì Người Graph tuần 2 cần biết chunk/mô hình cuối cùng đang dùng

**Checklist:**
- [ ] Chạy đủ ≥10 câu trong bộ V4, có bảng kết quả từng câu
- [ ] Đã thử câu mốc trong spec: "thời gian thử việc 90 ngày" → Điều 25 phải trong top-3
- [ ] Nếu đổi mô hình: đã chạy lại *toàn bộ* bộ câu hỏi với mô hình mới để so sánh công bằng
- [ ] Việc đổi mô hình chỉ động `.env`, không động code
- [ ] Kết quả đã gửi vào nhóm chat, có con số cụ thể

✅ **Xong khi:** biết chắc mô hình embedding nào dùng cho phần còn lại của dự án, dựa trên số liệu.

---

## 6. NGƯỜI GRAPH — CHI TIẾT TỪNG TASK

> Track này **không tạo ra file code chính** của tuần 1 — mục tiêu là tích luỹ đủ hiểu biết và hạ
> tầng để tuần 2 viết thẳng `entity_extractor.py`/`graph_builder.py` mà không vừa học vừa code, và
> để LLM sẵn sàng dùng khi Sprint 3 tới.

### G1 — Học Cypher cơ bản, có thực hành · 6h

**Đọc + làm theo:** `thiet-ke/GRAPHRAG_SPEC.md` mục 2 (node schema), mục 3 (relationship schema),
mục 6 (các câu Cypher cụ thể).

**Cách làm:**
1. Mở `http://localhost:7474`, đăng nhập `neo4j / lexguard123`
2. Tự tay gõ (không copy-paste) tạo 3 node `:Article` giả và 2 quan hệ `REFERENCES` giữa chúng
3. Chạy lại từng câu ở mục 6.1, 6.2, 6.3, 6.4, 6.5 của spec — đọc kỹ Neo4j vẽ đồ thị ra hình thế nào
4. Thử chạy cùng một câu `MERGE` hai lần, rồi cùng một câu `CREATE` hai lần — quan sát khác biệt
   (bao nhiêu node được tạo ra sau mỗi lần)
5. Thử câu ở mục 6.3 (truy vấn mở rộng 1-hop, không mũi tên `-[r:REFERENCES]-`) — xác nhận nó tìm
   được quan hệ theo cả hai chiều

**Chưa tạo file nào** — làm hoàn toàn trong Neo4j Browser.

**Checklist:**
- [ ] Tự viết được câu tìm "Điều 25 dẫn chiếu tới những Điều nào"
- [ ] Giải thích được vì sao spec bắt dùng `MERGE` chứ không `CREATE`
- [ ] Hiểu `-[r:REFERENCES]-` (không mũi tên) nghĩa là duyệt cả hai chiều
- [ ] **Đã xoá sạch node test:** `MATCH (n) DETACH DELETE n` trước khi sang G2

✅ **Xong khi:** đọc hiểu được mọi câu Cypher trong mục 6 của spec mà không cần tra lại cú pháp cơ bản.

---

### G2 — Tạo Neo4j constraint & index · 3h *(sau G1)*

**Vì sao cần:** `GRAPHRAG_SPEC.md` mục 2.3 yêu cầu tạo constraint **trước khi nạp dữ liệu** — làm
tuần 1 để tuần 2 viết `graph_builder.py` không phải dừng lại làm việc này giữa chừng.

**Đọc trước:** `thiet-ke/GRAPHRAG_SPEC.md` mục 2.3.

**Làm ở file:** `data/scripts/neo4j_constraints.cypher` (tạo mới — lưu lại các câu đã chạy để tái
dùng, vì Neo4j Browser không tự lưu lịch sử lệnh lâu dài)

**Cách làm:**
1. Trong Neo4j Browser, chạy đúng 3 câu ở mục 2.3:
   ```cypher
   CREATE CONSTRAINT article_chunk_id IF NOT EXISTS
   FOR (a:Article) REQUIRE a.chunk_id IS UNIQUE;

   CREATE CONSTRAINT doc_id IF NOT EXISTS
   FOR (d:LegalDocument) REQUIRE d.doc_id IS UNIQUE;

   CREATE INDEX article_number_idx IF NOT EXISTS
   FOR (a:Article) ON (a.doc_id, a.article_no);
   ```
2. Xác nhận bằng lệnh `SHOW CONSTRAINTS` và `SHOW INDEXES` — phải thấy đủ 2 constraint + 1 index
3. Copy nguyên 3 câu trên vào file `data/scripts/neo4j_constraints.cypher`, kèm comment ngắn giải
   thích từng câu dùng để làm gì (dựa theo giải thích ở mục 2.3 của spec)

**Checklist:**
- [ ] `SHOW CONSTRAINTS` liệt kê đủ `article_chunk_id` và `doc_id`
- [ ] `SHOW INDEXES` liệt kê `article_number_idx`
- [ ] File `.cypher` đã lưu, có comment giải thích
- [ ] Chạy lại 3 câu lần hai (test `IF NOT EXISTS`) không báo lỗi

✅ **Xong khi:** constraint/index tồn tại thật trong Neo4j, và có file lưu lại để tuần 2 chạy trên
máy khác (hoặc sau khi `docker compose down` mất dữ liệu) không phải nhớ lại cú pháp.

---

### G3 — Nghiên cứu thuật toán dựng đồ thị + regex dẫn chiếu · 5h

**Vì sao cần:** tuần 2 bạn viết `entity_extractor.py` và `graph_builder.py` trực tiếp từ giả mã có
sẵn trong spec — hiểu kỹ giả mã tuần này thì tuần sau chỉ còn việc dịch sang Python, không phải vừa
đọc vừa hiểu vừa code.

**Đọc kỹ:** `thiet-ke/GRAPHRAG_SPEC.md` mục 4 (toàn bộ — nguyên tắc rule-based, regex, giả mã thuật
toán mục 4.3, `MERGE` vs `CREATE` mục 4.4).

**Cách làm (không code, chỉ nghiên cứu + ghi chú tay):**
1. Đọc giả mã `dung_do_thi()` ở mục 4.3, tự vẽ lại thành sơ đồ luồng trên giấy/note — ba bước: tạo
   node → tạo `PART_OF`/`CONTAINS` → tạo `REFERENCES`
2. Tự trả lời: tại sao bước "đối chiếu PostgreSQL" ở giữa giả mã là **bắt buộc**, không được bỏ?
   (gợi ý: đọc lại đoạn cảnh báo ngay dưới giả mã trong spec)
3. Tự viết thử (bằng tay, trên giấy hoặc note, chưa cần chạy) regex `Điều\s+(\d+)` áp lên 2–3 đoạn
   văn luật thật lấy từ `data/laws/labor_code_2019.json` mà Người Vector đang làm — xác định bằng
   mắt xem regex này có bắt nhầm số ở đâu không (ví dụ số trong "khoản 1 Điều 24" bị bắt nhầm thành
   dẫn chiếu)
4. Đọc mục 8 (rủi ro) và mục 9 (van an toàn) — ghi chú lại "van an toàn" nghĩa là gì để nhớ áp dụng
   khi viết `hybrid_search.py` ở tuần 3

**Chưa tạo file nào** — đây là task nghiên cứu, sản phẩm là hiểu biết chứ không phải code.

**Checklist:**
- [ ] Vẽ được sơ đồ 3 bước của `dung_do_thi()` mà không cần mở lại spec
- [ ] Giải thích được vì sao thiếu bước đối chiếu PostgreSQL sẽ tạo ra "node ma"
- [ ] Đã thử tay regex `Điều\s+(\d+)` trên ≥2 đoạn luật thật, tìm được ít nhất một trường hợp dễ
      bắt nhầm (nếu có)
- [ ] Giải thích được "van an toàn" là gì bằng lời của mình

✅ **Xong khi:** có thể ngồi xuống viết `entity_extractor.py` ngay tuần 2 mà không cần đọc lại mục 4
      của spec.

---

### G4 — Lấy LLM API key, điền `.env`, test kết nối · 2h

**Vì sao cần:** khoá API do Leader cấp (theo `HUONG_DAN_THUC_HIEN_LexGuardAI.md` mục A5: *"Khoá API
do NHÓM TRƯỞNG cấp. Không tự đăng ký, không chia sẻ ra ngoài"*) — xin sớm để không bị chặn khi
Sprint 3 cần dùng thật.

**Đọc trước:** `04-GIAI-THICH-ENV.md` — phần giải thích `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`.

**Làm ở file:** `backend/.env` (sửa, không tạo mới — file này đã có sẵn, chỉ điền thêm)

**Cách làm:**
1. Nhắn Leader xin `LLM_API_KEY`, xác nhận `LLM_PROVIDER` nhóm đã chốt (`anthropic` hay `openai` —
   xem `.env.example` dòng `LLM_PROVIDER=anthropic` là giá trị mặc định, nhưng phải hỏi lại vì đây
   là quyết định của cả nhóm không phải mặc định tự nhiên đúng)
2. Điền `LLM_API_KEY` và `LLM_MODEL` (tên model cụ thể, ví dụ `claude-sonnet-5` hoặc `gpt-4o`) vào
   `backend/.env`
3. **Tuyệt đối không commit file `.env`** — đã có `.gitignore` chặn sẵn (`*.env`), nhưng vẫn tự kiểm
   tra bằng `git status` trước khi commit bất kỳ gì trong tuần

**Checklist:**
- [ ] Đã có `LLM_API_KEY` thật trong `backend/.env`, không phải chuỗi rỗng
- [ ] `git status` xác nhận `backend/.env` không xuất hiện trong danh sách file sẽ commit
- [ ] Đã xác nhận với Leader đúng `LLM_PROVIDER` và `LLM_MODEL` nhóm dùng, không tự đoán

✅ **Xong khi:** `.env` có đủ 3 biến LLM, sẵn sàng cho G6 test kết nối.

---

### G5 — Đọc tài liệu API của nhà cung cấp LLM đã chọn · 3h *(sau G4)*

**Vì sao cần:** biết trước cách gọi API, giới hạn rate limit, cách nhận response — để G6 viết script
test không phải vừa đọc doc vừa code, và để Sprint 3 viết `llm_service.py` thật không bị bất ngờ.

**Đọc gì (tuỳ `LLM_PROVIDER` đã xác nhận ở G4):**
- Nếu Anthropic: docs.anthropic.com — phần Messages API, cách truyền `system` prompt, cách giới hạn
  `max_tokens`
- Nếu OpenAI: platform.openai.com/docs — phần Chat Completions hoặc Responses API

**Cách làm:**
1. Đọc phần "Quickstart"/"Get started" của nhà cung cấp đã chọn
2. Ghi chú lại (trên giấy/note riêng, chưa cần file): cấu trúc request cơ bản (endpoint, header
   `Authorization`, body JSON có gì), cấu trúc response (chỗ nào chứa text trả lời)
3. Đọc riêng phần **rate limit** và **lỗi thường gặp** (401 sai key, 429 vượt giới hạn, 500 lỗi
   server) — vì `llm_service.py` ở Sprint 3 phải xử lý các lỗi này
4. Đối chiếu với `thiet-ke/API_CONTRACT_LexGuardAI.md` mục B1 — LLM Output Schema mà hệ thống yêu
   cầu LLM phải trả về (`assessment_status`, `risk_level`, `citations`...) — ghi chú xem provider đã
   chọn có cơ chế ép output đúng JSON không (xem thêm G7)

**Chưa tạo file nào.**

**Checklist:**
- [ ] Biết chính xác endpoint và cấu trúc request tối thiểu để gọi được 1 lần
- [ ] Biết chỗ nào trong response chứa nội dung text trả lời
- [ ] Đã đọc phần rate limit, biết giới hạn số request/phút của gói đang dùng
- [ ] Đã đối chiếu LLM Output Schema trong API Contract với khả năng ép JSON của provider

✅ **Xong khi:** tự tin viết được một request gọi LLM mà không cần mở lại doc để tra cú pháp cơ bản.

---

### G6 — Viết script test gọi LLM 1 lần · 4h *(sau G5)*

**Vì sao cần:** xác nhận API key hoạt động thật, không chỉ dừng ở lý thuyết. Đây là bước kiểm tra
kỹ thuật thấp rủi ro nhưng bắt buộc phải làm trước khi ai đó viết `llm_service.py` thật ở Sprint 3
và phát hiện key sai/hết hạn giữa chừng.

**Làm ở file:** `data/scripts/test_llm_connection.py` (tạo mới)

**Cách làm:**
1. Import `settings` từ `app.core.config` (đã có sẵn `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`)
2. Dùng đúng SDK chính thức của provider (`anthropic` hoặc `openai`, cả hai đều đã có trong
   `requirements.txt`) — **không tự viết HTTP request tay**, dùng SDK cho đúng chuẩn và dễ bảo trì
3. Gửi một prompt đơn giản, ví dụ: *"Trả lời đúng một câu: 1 + 1 bằng mấy?"*
4. In ra: response đầy đủ, số token đã dùng (nếu SDK trả về), thời gian phản hồi
5. ⚠️ **Đây là script test tay, không phải service thật** — không viết logic xử lý lỗi phức tạp,
   không viết logic ép JSON schema ở đây (việc đó dành cho `llm_service.py` + `prompts.py` ở Sprint 3,
   cần có RAG context thật mới làm có ý nghĩa — xem ghi chú ở mục 7)

**Checklist:**
- [ ] Script chạy được, in ra response thật từ LLM (không phải lỗi 401/403)
- [ ] Đã thử cố tình gõ sai `LLM_API_KEY` một lần để xem thông báo lỗi trông như thế nào (giúp nhận
      diện lỗi này nhanh sau này)
- [ ] Đã ghi lại thời gian phản hồi trung bình (để Sprint 3 ước lượng `LLM_TIMEOUT_SECONDS` hợp lý)

✅ **Xong khi:** gọi được LLM thật từ code, có bằng chứng cụ thể (log response) rằng key và cấu hình
      hoạt động đúng.

---

### G7 — Tìm hiểu structured output / JSON mode của LLM · 3h *(sau G6)*

**Vì sao cần:** hệ thống bắt buộc LLM trả đúng khuôn JSON (LLM Output Schema) để backend kiểm chứng
`source_id` chống bịa trích dẫn — nếu LLM trả JSON không đúng cấu trúc, toàn bộ cơ chế kiểm chứng ở
`citation_service.py` (Sprint 3) sẽ gãy.

**Đọc:** `thiet-ke/API_CONTRACT_LexGuardAI.md` mục B1 (LLM Output Schema — bước 2), và phần "structured
output"/"JSON mode"/"tool use" trong tài liệu provider đã đọc ở G5.

**Cách làm:**
1. Tìm cơ chế ép JSON output của provider đã chọn (Anthropic: `tool_use` hoặc yêu cầu JSON trong
   system prompt; OpenAI: `response_format={"type": "json_object"}` hoặc "Structured Outputs")
2. Mở rộng script ở G6 (`data/scripts/test_llm_connection.py`): thêm một lần gọi thứ hai, yêu cầu
   LLM trả về đúng khuôn tối giản giống `LLM Output Schema`, ví dụ chỉ yêu cầu trả:
   ```json
   { "risk_level": "HIGH", "reason": "..." }
   ```
   (chưa cần đúng 100% schema thật — chỉ để xác nhận cơ chế ép JSON có hoạt động, vì schema thật cần
   `legal_context` thật mà tuần này chưa có)
3. Parse thử response bằng `json.loads()` — xác nhận không lỗi cú pháp

> 💡 **Vì sao chưa viết prompt thật cho hệ thống ở đây:** LLM phải nhận `legal_context` thật (điều
> luật đã truy xuất được) mới đánh giá có ý nghĩa. Tuần này chưa có RAG chạy xong, nên viết prompt
> thật bây giờ là tối ưu trên dữ liệu bịa — dễ phải viết lại khi RAG thật ra kết quả. Việc đó để
> Sprint 3, sau khi Người Vector có `hybrid_search.py` chạy được (tuần 3).

**Checklist:**
- [ ] Đã tìm ra cơ chế ép JSON của provider, ghi chú lại cách dùng
- [ ] Đã thử gọi thành công, `json.loads()` parse được response không lỗi
- [ ] Hiểu rõ vì sao chưa viết `prompts.py`/`llm_service.py` thật tuần này

✅ **Xong khi:** biết chắc cách bắt LLM trả đúng JSON, sẵn sàng áp dụng khi Sprint 3 tới với dữ liệu
      RAG thật.

---

### G8 — Sync cuối tuần với Người Vector · 2h

**Vì sao cần:** tuần 2 bạn viết `graph_builder.py` cần dùng đúng output của `chunker.py`
(Người Vector) — biết trước format dữ liệu tránh đoán sai.

**Làm gì:**
1. Xem Người Vector chạy thử `search()` trong `vector_store.py`, xem qua kết quả Bài kiểm thử 1 (V9)
2. Hỏi rõ cấu trúc `article_no` (dạng số) mà `chunker.py` xuất ra — đây chính là trường bạn sẽ dùng
   làm thuộc tính `article_no` cho node `:Article` tuần 2 (xem mục 7, vấn đề `article_no` chưa chốt)
3. Xem nhanh 5–10 dòng trong `data/laws/labor_code_2019.json` — quen mặt dữ liệu thật trước khi
   tuần 2 viết regex dẫn chiếu chạy trên nó
4. Cùng thống nhất: có cần báo Leader về vấn đề lệch `article_no` giữa spec và ERD (mục 7) trước khi
   bắt đầu tuần 2 không

**Checklist:**
- [ ] Đã xem output thật của `chunker.py` và `vector_store.py`
- [ ] Đã đọc qua ≥10 dòng dữ liệu luật thật
- [ ] Đã thống nhất ai báo Leader vấn đề `article_no`, báo lúc nào

✅ **Xong khi:** hiểu rõ dữ liệu mình sẽ dùng ở tuần 2 trông như thế nào, không phải đoán.

---

## 7. VẤN ĐỀ CẦN CHỐT VỚI NHÓM — CỘT `article_no`

`GRAPHRAG_SPEC.md` mục 4.3 dùng câu truy vấn
`SELECT id FROM legal_chunks WHERE legal_document_id = ? AND article_no = ?`, nhưng bảng
`legal_chunks` trong ERD (và database thật) **chỉ có** `article_number VARCHAR` dạng `"Điều 25"`,
*không có* cột `article_no` số. Node Neo4j ở mục 2.2 lại cần **cả hai**.

**Xử lý trong tuần 1:** `chunker.py` (V6) đã xuất kèm `article_no` dạng số trong dict kết quả, dùng
được ngay khi nạp Neo4j ở tuần 2 dù chưa có cột riêng trong PostgreSQL. **Quyết định cuối** (có thêm
cột `article_no INT` vào `legal_chunks` bằng migration Alembic hay không) cần hỏi **Leader** trước
khi bắt đầu `graph_builder.py` tuần 2 — xem G8.

---

## 8. DEFINITION OF DONE — CẢ TUẦN

- [ ] `data/laws/labor_code_2019.json` — ≥50 Điều, JSON hợp lệ, đã soát chéo ≥8 Điều
- [ ] `app/rag/config.py` — mọi tham số đọc từ `.env`, không hardcode
- [ ] `app/rag/chunker.py` — tách đúng, qua test bẫy "Điều N nằm giữa câu", có test trong `backend/tests/`
- [ ] `data/scripts/load_laws.py` — chạy hai lần không nhân đôi dữ liệu
- [ ] `SELECT COUNT(*) FROM legal_chunks` > 0 với dữ liệu luật thật
- [ ] `app/rag/vector_store.py` — `search(query, k)` chạy được trên dữ liệu thật
- [ ] **Bài kiểm thử 1 có con số cụ thể**, quyết định giữ/đổi mô hình đã báo nhóm
- [ ] `data/scripts/neo4j_constraints.cypher` — constraint/index đã tạo thật trong Neo4j
- [ ] `LLM_API_KEY` đã điền vào `.env`, đã test gọi được LLM thật ít nhất 1 lần
- [ ] Đã xác nhận cơ chế ép JSON output của LLM hoạt động
- [ ] Toàn bộ code (trừ `.env`) đã qua Pull Request có review, merge vào `main`

---

## 9. QUY TRÌNH GIT CHO MỖI TASK

Theo đúng 7 bước trong `02-NHAN-TASK-LAM-SAO.md` — áp dụng cho **từng task**, không gom cả tuần vào
một PR.

| Bước | Làm gì |
|---|---|
| 1 | Tạo nhánh riêng: `feature/LEX-xxx-viet-chunker` — không code thẳng vào `main` |
| 2 | Code đúng file đã ghi trong từng task ở mục 5/6 |
| 3 | Chạy checklist Tầng 1 trong `05-KIEM-THU-SAU-TASK.md` — test trước, chưa vội tích hợp |
| 4 | Commit theo quy ước: `feat(rag): viet chunker tach dieu luat` |
| 5 | Mở Pull Request vào `main`, nhờ ít nhất một người review |
| 6 | Merge xong báo nhóm — nhất là khi có file mới trong `data/` hoặc đổi `.env` |

---

## 10. KHÔNG LÀM GÌ TRONG TUẦN NÀY

| Phần | Để dành cho | Vì sao |
|---|---|---|
| `entity_extractor.py` thật (code) | Tuần 2 | Cần `chunker.py` ổn định + G3 nghiên cứu xong |
| `graph_builder.py` thật (code) | Tuần 2 | Cần G2 (constraint) + G3 (thuật toán) làm nền |
| `graph_search.py` | Tuần 2 | Phụ thuộc `graph_builder.py` |
| Lưu file `.faiss` (hoàn thiện `vector_store.py`) | Tuần 2 | Bản tuần 1 chỉ cần đủ chạy test |
| `hybrid_search.py` | Tuần 3 | Phụ thuộc cả hai track xong |
| `prompts.py` / `llm_service.py` thật | Sprint 3 | Cần `legal_context` thật từ RAG — xem lý do ở G7 |
