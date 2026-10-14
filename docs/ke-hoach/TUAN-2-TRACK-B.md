# KẾ HOẠCH TUẦN 2 — TRACK B (GraphRAG)
### Phân công cho 2 AI Dev · 30 giờ/người · Tuần 2 (30/9–6/10)

> Nối tiếp `docs/ke-hoach/TUAN-1-TRACK-B.md` — đọc file đó trước nếu chưa rõ Người Vector/Người
> Graph là ai, sở hữu file gì lâu dài.
>
> **Nguồn:** `thiet-ke/GRAPHRAG_SPEC.md` (mục 2–4, 6–9), `02-NHAN-TASK-LAM-SAO.md`,
> `05-KIEM-THU-SAU-TASK.md`. Mỗi task ghi thẳng mục tài liệu cần đọc ngay trong task đó.

---

## 0. BƯỚC ĐẦU TIÊN — KIỂM TRA LẠI ĐIỂM XUẤT PHÁT (làm chung, 30 phút)

Kế hoạch tuần 1 giả định Người Graph đã hoàn thành G1–G8 (Cypher, constraint Neo4j, nghiên cứu
thuật toán, LLM key + test kết nối). Trước khi code, **cả hai người cùng xác nhận lại** — đừng giả
định, tự kiểm tra bằng lệnh thật:

```bash
docker compose ps                              # db, neo4j, redis đều "running"?
# Mở Neo4j Browser (localhost:7474), chạy:
SHOW CONSTRAINTS;                              # phải thấy article_chunk_id, doc_id
SHOW INDEXES;                                  # phải thấy article_number_idx
MATCH (n) RETURN count(n);                     # phải ra 0 (chưa có node thật nào)
```

Nếu **thiếu constraint** (G2 tuần 1 chưa xong) → làm bù trước khi sang mục 6 (G-Task 1), vì
`graph_builder.py` cần constraint tồn tại sẵn để `MERGE` hoạt động đúng.

Nếu **`LLM_API_KEY` trong `.env` vẫn rỗng** (G4 chưa xong) → báo Leader xin ngay, vì Sprint 3 (2
tuần nữa) sẽ cần dùng thật.

---

## 1. TRẠNG THÁI REPO ĐẦU TUẦN 2 (kế thừa từ tuần 1)

| Đã có, dùng được ngay | Còn thiếu — việc của tuần này |
|---|---|
| `data/laws/labor_code_2019.json` — 45 Điều đã nạp DB (chưa có trường `article_no`) | Luật lao động mới có 45/220 Điều (thiếu hẳn Chương VIII…); chưa có luật cho hợp đồng thuê nhà — Người Vector bổ sung ở V1 |
| `legal_chunks` có 45 dòng dữ liệu thật trong PostgreSQL | Neo4j — cần tự kiểm tra lại constraint theo mục 0 |
| `app/rag/chunker.py`, `vector_store.py`, `config.py` — hoạt động, có test | `app/rag/entity_extractor.py`, `graph_builder.py`, `graph_search.py` — còn nguyên docstring |
| `search(query, k)` chạy được, đã chọn `paraphrase-multilingual-MiniLM-L12-v2` | FAISS chưa lưu ra file — mỗi lần chạy phải `build_index()` lại từ đầu |
| Bài kiểm thử 1: đã có số liệu (70.3% ở k=3) | `app/rag/hybrid_search.py` — chưa có gì |

---

## 2. MỐC TUẦN 2 — NHẮC LẠI TỪ KẾ HOẠCH TUẦN 1

| Hạn | Mốc | Chạy CLI nghĩa là |
|---|---|---|
| **6/10** | Neo4j graph chạy CLI | Đưa một `chunk_id` → nhận các Điều liên quan qua `REFERENCES` |

> Đã cam kết ngay trong tài liệu tuần 1 rằng `graph_search.py` cũng làm trong tuần 2 (không phải
> tuần 3 như `GRAPHRAG_SPEC.md` mục 10 gốc) — vì `vector_store.py` đã được kéo lên tuần 1, tuần 2
> dôi chỗ. Giữ đúng cam kết đó ở kế hoạch này.

---

## 3. VẤN ĐỀ CẦN CHỐT TRƯỚC KHI CODE — CỘT `article_no`

Tuần 1 đã để lại câu hỏi mở (xem `TUAN-1-TRACK-B.md` mục 7): `graph_builder.py` cần thuộc tính
`article_no` (số) cho node `:Article`, nhưng `legal_chunks` trong PostgreSQL chỉ có
`article_number` (chuỗi).

**Nếu tới đầu tuần 2 vẫn chưa có câu trả lời từ Leader:** mặc định dùng phương án đã khuyến nghị —
**tính lại bằng regex ngay trong `graph_builder.py`** (`int(re.search(r'\d+', article_number).group())`),
không chờ thêm cột DB mới. Đây là phương án không cần migration, không chặn tiến độ. Nếu Leader sau
này quyết định thêm cột `article_no INT` thật, chỉ cần đổi 1 dòng đọc dữ liệu, không phải viết lại
logic.

---

## 4. HAI TRACK TUẦN 2 — AI TRỌNG TÂM Ở ĐÂU

```
NGƯỜI GRAPH — trọng tâm tuần này, viết 3 file chính:

  B1 entity_extractor.py → B2 test → B3 graph_builder.py → B4 Bài kiểm thử 2
                                              ↓
                          B5 graph_search.py → B6 test → B7 Bài kiểm thử 3


NGƯỜI VECTOR — đã làm trong tuần 2 (chuẩn bị cho việc ghép với Graph ở tuần 3):

  V1 Luật hợp đồng thuê nhà (BLDS 2015) → V2 Soát chéo → V3 Nạp DB
  V4 Hoàn thiện vector_store.py (lưu/nạp .faiss) → V5 Bài kiểm thử 1 lại
  + Đổi model Qwen3, bộ lọc law_type cho search()

  Dời sang tuần 3 (xem TUAN-3-TRACK-B.md): hybrid_search.py + test + sync với Graph,
  script chunk → JSON, luật lao động đủ 220 Điều, phần còn lại của V5
```

**Vì sao dời `hybrid_search.py` sang tuần 3:** phần dữ liệu (luật thuê nhà) và phần `vector_store.py`
(lưu/nạp chỉ mục, bộ lọc loại luật, model mới) đã chiếm hết thời gian tuần 2. Đây chính là phần
"đầu vector" mà `hybrid_search.py` sẽ gọi tới, nên tuần 3 có thể ghép ngay. Phía Graph cũng chưa có
`graph_search.py`, nên việc ghép thử (V8/B8) chưa thể làm trong tuần này. Đánh giá chi tiết từng task
bị dời nằm trong `TUAN-3-TRACK-B.md`.

---

## 5. BẢNG PHÂN CÔNG TỔNG QUAN

| # | Task | Giờ | File chính |
|---|---|---|---|
| V1 | Luật hợp đồng thuê nhà (BLDS 2015, bản trích) | 5h | `data/laws/civil_code_2015.json` (mới) |
| V2 | Soát chéo phần luật mới thêm | 1h | (sửa trực tiếp file trên) |
| V3 | Nạp vào PostgreSQL | 1h | chạy `data/scripts/load_laws.py` (đã có sẵn) |
| V4 | Hoàn thiện `vector_store.py` — lưu/nạp FAISS ra file | 4h | `app/rag/vector_store.py` |
| V5 | Chạy lại Bài kiểm thử 1 (hồi quy trên dữ liệu mở rộng) | 2h | `data/scripts/test_embedding.py` |
| + | Ngoài kế hoạch: đổi model Qwen3, bộ lọc `law_type`, test tự động | — | `vector_store.py`, `rag/config.py`, `backend/tests/test_vector_store.py` |
| **Người Vector** | V6–V8 và phần luật lao động của V1–V3 **dời sang tuần 3** | | xem `TUAN-3-TRACK-B.md` |
| B1 | Viết `entity_extractor.py` | 6h | `app/rag/entity_extractor.py` |
| B2 | Test cho `entity_extractor.py` | 3h | `backend/tests/test_entity_extractor.py` |
| B3 | Viết `graph_builder.py` | 8h | `app/rag/graph_builder.py` |
| B4 | Chạy Bài kiểm thử 2 (đồ thị dựng đúng) | 2h | Neo4j Browser + ghi kết quả |
| B5 | Viết `graph_search.py` | 4h | `app/rag/graph_search.py` |
| B6 | Test cho `graph_search.py` | 2h | `backend/tests/test_graph_search.py` |
| B7 | Chạy Bài kiểm thử 3 (mở rộng đồ thị hoạt động) | 2h | Ghi kết quả, đối chiếu spec |
| B8 | Sync cuối tuần với Người Vector | 2h | — |
| — | Đệm / phát sinh | 1h | — |
| **Tổng Người Graph** | | **30h** | |

---

## 6A. TIẾN ĐỘ NGƯỜI VECTOR — CẬP NHẬT 13/10

| Task | Trạng thái | Kết quả / ghi chú |
|---|---|---|
| V1 Luật thuê nhà (BLDS 2015) | ✅ Xong | `civil_code_2015.json`: 11 Điều (472–482, Chương XVI). Kiểm cấu trúc 0 lỗi; đối chiếu nội dung 11/11 khớp (1 khác chữ hoa "Luật nhà ở"/"Luật Nhà ở" ở Điều 472) |
| V2 Soát chéo | ✅ Xong | Đối chiếu với nhanchinh.vn (nguồn thứ cấp — trang thuvienphapluat chặn truy cập tự động) |
| V3 Nạp DB | ✅ Xong | Nạp 11 Điều dân sự → DB có 56 chunk (45 `labor` + 11 `civil`), so từng Điều với JSON khớp 11/11. **Không** nạp lại luật lao động để giữ nguyên `chunk_id` |
| V4 Lưu/nạp FAISS | ✅ Xong (+ mở rộng) | Thêm "dấu vân tay" dữ liệu (băm `chunk_id` + loại luật + nội dung) — khác kế hoạch gốc vì nạp lại luật làm `chunk_id` đổi. Nạp từ file 0,07 giây; tự dựng lại khi đổi model hoặc dữ liệu đổi (đã thử thật với 2 model cùng 384 chiều) |
| V5 Bài kiểm thử 1 | ✅ Xong | MiniLM: 26/37 (70,3%) — giữ nguyên sau khi thêm 11 Điều dân sự. **Qwen3: 35/37 (94,6%)**. Nhãn `expected_law` và bộ câu hỏi thuê nhà chính thức dời sang tuần 3 |
| Dời sang tuần 3 | ➡️ | V6–V8 (`hybrid_search.py`, test, sync với Graph), V1-A (script chunk → JSON), V1-B (luật lao động đủ 220 Điều) + phần lao động của V2/V3, phần còn lại của V5 — xem `TUAN-3-TRACK-B.md` |

**Làm thêm ngoài kế hoạch (đã có số liệu chứng minh):**
1. **Đổi model embedding sang `Qwen/Qwen3-Embedding-0.6B`** (1024 chiều). Lý do: MiniLM chỉ đọc 128 token, 31/45 Điều lao động bị cắt. Đã thử 6 cách trên 37 câu của Bài kiểm thử 1: ghép tiêu đề (24/37), nâng 256 token (27/37), 512 token (24/37), tách mảnh theo khoản (29/37), **Qwen3 (35/37)** → chọn Qwen3; tách mảnh không cần nữa.
2. **Bộ lọc loại luật** `search(query, k, law_type=...)`: mỗi vector gắn nhãn `labor`/`civil` lúc dựng chỉ mục, lọc ngay lúc tìm (FAISS `IDSelector`). Bảng `CONTRACT_TYPE_TO_LAW_TYPES` (`labor`→`labor`, `lease`→`civil`) trong `app/rag/config.py`. Kết quả: 6 điều khoản thuê nhà chung chung có **14/18 → 0/18** vị trí top-3 là luật lao động; câu lao động không đổi kết quả.
3. **Test tự động** `backend/tests/test_vector_store.py`: 20 test (lưu/nạp, đổi model, dữ liệu đổi, file hỏng, bộ lọc — gồm test "lọc trước = xếp hạng hết rồi bỏ luật khác"). Tổng 30/30 test xanh (kể cả `test_chunker.py`).

**Lưu ý cho cả nhóm:**
- `.env` không lên Git — muốn dùng Qwen3 thì sửa `.env` theo hướng dẫn trong `.env.example` (mặc định vẫn là MiniLM nhẹ).
- Qwen3 cần `transformers >= 4.51`; bộ lọc cần `faiss-cpu >= 1.7.3`. Trên CPU phải nạp ở `float32` (code đã xử lý) — dựng chỉ mục ~3 phút cho 56 Điều; nên chạy trên máy có GPU.
- Kết quả Bài kiểm thử 1 phụ thuộc model — khi báo số liệu phải ghi rõ model.

**Đã chuẩn bị sẵn cho việc ghép với Graph (tuần 3):** `search(query, k, law_type)` là giao diện ổn
định mà `hybrid_search.py` sẽ gọi; `chunk_id` vẫn là khoá nối chung với Neo4j; chỉ mục lưu ra file nên
`hybrid_search.py` gọi lặp lại nhiều lần khi test không phải tính lại embedding.

---

## 6. NGƯỜI VECTOR — CHI TIẾT TỪNG TASK

### V1 — Luật hợp đồng thuê nhà (Bộ luật Dân sự 2015, bản trích) · 5h

**Vì sao cần:** người dùng bắt buộc chọn `contract_type` = `labor` hoặc `lease` (xem
`API_CONTRACT_LexGuardAI.md`), nhưng kho luật mới có luật lao động — thiếu luật thuê nhà thì nhánh
`lease` không có căn cứ nào để truy xuất. Phạm vi đã chốt: chỉ lấy phần **thuê tài sản** của Bộ luật
Dân sự 2015 (bản trích), file mới `civil_code_2015.json`, `law_type = civil`, **gõ tay**.

**Làm ở file:** `data/laws/civil_code_2015.json` (tạo mới, **gõ tay trước**)

**Cách làm:**
1. **Chốt phạm vi trước khi gõ:** mở mục lục BLDS 2015, ghi ra danh sách số Điều sẽ lấy (nhóm Điều
   về hợp đồng thuê tài sản; có thể kèm đặt cọc hoặc quy định chung về hợp đồng nếu cần) → nhờ
   Leader duyệt. Lưu ý: Điều có số ≤ 220 sẽ **trùng số** với luật lao động
2. Tạo file theo mẫu (các số Điều và "Chương XVI" dưới đây chỉ là **ví dụ**, thay bằng danh sách đã
   chốt ở bước 1 và đối chiếu văn bản gốc):
   ```json
   {
     "title": "Bộ luật Dân sự 2015",
     "law_type": "civil",
     "version": "91/2015/QH13",
     "effective_date": "2017-01-01",
     "source": "<<URL nguồn văn bản gốc>>",
     "articles": [
       {
         "chapter": "Chương XVI",
         "article_number": "Điều 472",
         "article_no": 472,
         "title": "<<tiêu đề Điều, chép nguyên văn>>",
         "content": "1. <<khoản 1>>\n\n2. <<khoản 2>>"
       }
     ]
   }
   ```
3. Quy tắc điền:
   - `law_type` phải là `"civil"` (enum trong database chỉ có `labor`, `civil`)
   - `version` phải **khác** `45/2019/QH14` — `load_laws.py` xoá bản cũ theo `version`, trùng sẽ xoá
     nhầm luật lao động
   - `article_no` là số nguyên; `chapter` chỉ ghi "Chương <số La Mã>", không kèm tiêu đề chương
   - `title` không chứa chữ "Điều N."; `content` không lặp lại dòng tiêu đề; các khoản cách nhau
     bằng `\n\n` (giống file luật lao động); trong chuỗi JSON, xuống dòng viết `\n`, dấu nháy kép
     viết `\"`
   - `article_number` không trùng nhau trong cùng file

**Checklist:**
- [x] Mọi Điều trong danh sách đã chốt đều có mặt, đúng số Điều, nội dung chép nguyên văn
- [x] `law_type` = `"civil"`, `version` = `"91/2015/QH13"`
- [x] `python -m json.tool data/laws/civil_code_2015.json` không lỗi
- [x] `data/laws/README.md` ghi rõ đây chỉ là **bản trích** phần thuê tài sản; thuê nhà ở còn có quy
      định riêng trong Luật Nhà ở — hiện **chưa nằm trong kho**

✅ **Xong khi:** `civil_code_2015.json` hợp lệ, đủ các Điều đã chốt.

---

---

### V2 — Soát chéo phần luật mới thêm · 1h *(sau V1)*

Đối chiếu **từng chữ, toàn bộ** các Điều thuê nhà với văn bản gốc — vì gõ tay nên dễ sót, nhầm số,
lỗi chính tả.

**Checklist:**
- [x] Luật thuê nhà: mọi Điều đã đối chiếu với văn bản gốc (11/11 khớp; 1 khác biệt chữ hoa
      "Luật nhà ở"/"Luật Nhà ở" ở Điều 472 — nguồn đối chiếu là trang thứ cấp)
- [x] Không còn lỗi phát hiện được

✅ **Xong khi:** phần mới thêm sạch, không lỗi.

---

### V3 — Nạp vào PostgreSQL · 1h *(sau V2)*

**Làm gì:** chạy script đã viết tuần 1 với file luật mới (đứng ở `backend/`):
```bash
python ../data/scripts/load_laws.py ../data/laws/civil_code_2015.json
```
**Không** nạp lại luật lao động (file không đổi): nạp lại sẽ xoá rồi tạo lại 45 Điều, làm `chunk_id`
đổi mà không có lợi gì. Hai bộ luật có `version` khác nhau nên không xoá nhầm của nhau.

**Checklist:**
- [x] `legal_documents` có 2 dòng: `labor` (45/2019/QH14) và `civil` (91/2015/QH13)
- [x] `SELECT COUNT(*) FROM legal_chunks` = 56 (45 `labor` + 11 `civil`)
- [x] So từng Điều dân sự trong DB với JSON (`chapter`, `title`, `content`) — khớp 11/11
- [x] `chunk_id` của 45 Điều lao động giữ nguyên

✅ **Xong khi:** database có đủ cả hai bộ luật.

---

### V4 — Hoàn thiện `vector_store.py`: lưu/nạp FAISS ra file · 4h

**Vì sao cần:** bản tuần 1 gọi `build_index()` (đọc lại toàn bộ PostgreSQL + tính embedding từ đầu)
**mỗi lần chương trình khởi động** — chấp nhận được khi test tay, nhưng không ổn cho việc dùng lâu
dài (chậm, và tuần 3 `hybrid_search.py` sẽ được gọi lặp lại nhiều lần khi test). Đây là phần đã ghi
rõ "để dành tuần 2" trong docstring gốc của file: *"lưu/đọc file .faiss + .pickle"*.

**Làm ở file:** `app/rag/vector_store.py` (sửa, thêm hàm mới — không đổi hàm `search()` đã có)

**Cách làm:**
1. Thêm hàm `save_index()`: dùng `faiss.write_index(_index, FAISS_INDEX_PATH + ".faiss")` lưu chỉ
   mục; lưu `_chunk_ids` (danh sách UUID) ra file riêng bằng `pickle` (`FAISS_INDEX_PATH + ".pickle"`)
   — vì FAISS chỉ lưu được vector, không lưu được list Python đi kèm
2. Thêm hàm `load_index() -> bool`: nếu cả 2 file tồn tại → `faiss.read_index(...)` + `pickle.load(...)`
   nạp lại vào `_index`/`_chunk_ids`, trả `True`; nếu thiếu file nào → trả `False`
3. Sửa `build_index()`: gọi `load_index()` trước — nếu thành công thì dùng luôn (không tính lại
   embedding); nếu thất bại mới làm lại từ đầu như cũ, xong thì gọi `save_index()`
4. `FAISS_INDEX_PATH` đã có sẵn trong `app/rag/config.py` (từ tuần 1) — dùng lại, không hardcode
   đường dẫn mới

**Checklist:**
- [x] Xoá file `.faiss`/`.pickle` (nếu có) → gọi `build_index()` → 2 file được tạo ra
- [x] Gọi `build_index()` lần hai (không xoá file) → chạy **nhanh hơn hẳn** lần đầu (không phải
      tính lại embedding), `search()` vẫn ra đúng kết quả như trước
- [x] Đổi `EMBEDDING_MODEL` trong `.env` rồi gọi `build_index()` → phải **tự nhận ra chỉ mục cũ sai
      mô hình** và tính lại từ đầu, không được nạp nhầm chỉ mục của mô hình khác (gợi ý: lưu kèm
      tên mô hình vào file `.pickle`, so sánh với `EMBEDDING_MODEL` hiện tại trước khi tin tưởng nạp)
- [x] `backend/data/*.faiss`, `*.pickle` đã bị chặn trong `.gitignore` (kiểm tra bằng `git status`
      không thấy 2 file này xuất hiện)

✅ **Xong khi:** chạy lại chương trình nhiều lần không phải tính embedding lại mỗi lần, trừ khi đổi
model.

---

### V5 — Chạy lại Bài kiểm thử 1 (hồi quy trên dữ liệu mở rộng) · 3h\* *(sau V3, V4)*

**Vì sao cần:** kho luật tăng từ 45 lên 56 Điều và có thêm một bộ luật khác (dân sự) — thay đổi
toàn bộ không gian tìm kiếm của FAISS. Tỷ lệ đạt của tuần 1 (**26/37 = 70.3%** ở k=3) **có thể đổi**
(tăng hoặc giảm), cần biết chắc chứ không giả định giữ nguyên.

**Làm gì:** lưu kết quả mốc trước khi nạp dữ liệu mới, chạy lại `test_embedding.py`, so sánh.
`test_embedding.py` được sửa nhỏ: mặc định chỉ tìm trong luật `labor` (đúng như khi chạy thật — bộ câu
hỏi toàn là điều khoản hợp đồng lao động), chạy thêm đối số `all` để không lọc.

**Checklist:**
- [x] Đã lưu kết quả mốc (26/37) **trước** khi nạp dữ liệu mới
- [x] Tỷ lệ mới đã ghi lại: MiniLM 26/37 (giữ nguyên sau khi thêm 11 Điều dân sự, cùng danh sách câu
      trượt); Qwen3 35/37 (94,6%); có lọc và không lọc cho kết quả giống hệt từng dòng
- [x] Ghi lại việc lẫn luật: 6 điều khoản thuê nhà chung chung có 14/18 vị trí top-3 là luật lao
      động → **đã sửa** bằng bộ lọc `law_type` (còn 0/18)

✅ **Xong khi:** có con số mới, đã hiểu vì sao nó tăng/giảm so với tuần 1.

---

> **V6 (`hybrid_search.py`), V7 (test), V8 (sync với Graph) đã dời sang tuần 3** — xem
> `TUAN-3-TRACK-B.md` (kèm đánh giá ảnh hưởng tới việc ghép với Graph).

---

## 7. NGƯỜI GRAPH — CHI TIẾT TỪNG TASK

> Tuần này bạn viết đúng 3 file mình sở hữu lâu dài, dựa thẳng trên phần đã chuẩn bị tuần 1 (G1
> Cypher, G2 constraint, G3 giả mã thuật toán) — không đọc lại lý thuyết, đi thẳng vào code.

### B1 — Viết `entity_extractor.py` · 6h

**Vì sao cần:** đây là bước "tìm ra Điều nào dẫn chiếu Điều nào" bằng regex — nếu tách sai (bắt
nhầm số ở giữa câu, hoặc bỏ sót), `graph_builder.py` (B3) sẽ dựng ra quan hệ sai hoặc thiếu, và Bài
kiểm thử 2/3 sẽ cho kết quả không tin cậy được.

**Đọc trước khi làm:** `thiet-ke/GRAPHRAG_SPEC.md` mục 4.1–4.2 (nguyên tắc rule-based, regex
`PATTERN_DIEU`) — đã nghiên cứu ở G3 tuần 1, giờ dịch thẳng sang code.

**Làm ở file:** `app/rag/entity_extractor.py` (tạo mới)

**Cách làm:**
1. Viết hàm `tim_dan_chieu(content: str, article_no_hien_tai: int) -> list[int]` — dùng regex
   `Điều\s+(\d+)` tìm mọi số Điều được nhắc trong `content`
2. **Bỏ qua tự trỏ về chính mình:** nếu số tìm được == `article_no_hien_tai` → không tính
3. **Không tự đối chiếu PostgreSQL trong hàm này** — hàm chỉ trả về danh sách số nghi ngờ là dẫn
   chiếu; việc đối chiếu "Điều đó có thật không" để cho `graph_builder.py` (B3) làm, giữ hàm này
   thuần để test độc lập dễ dàng (giống nguyên tắc `chunker.py` tuần 1)
4. ⚠️ **Khác với `chunker.py`:** ở đây **không** cần chặn "chỉ khớp đầu dòng" — vì mục đích ngược
   lại: `chunker.py` cần *tránh* bắt nhầm dẫn chiếu thành Điều mới, còn `entity_extractor.py` cần
   *tìm* đúng những dẫn chiếu đó, kể cả khi nằm giữa câu (`"...theo quy định tại Điều 24..."`)

**Checklist:**
- [ ] Với content thật của Điều 25 (`"...thực hiện theo quy định tại Điều 24..."`) → trả về `[24]`
- [ ] Điều tự nhắc lại chính số của mình (nếu có) → không xuất hiện trong kết quả
- [ ] Câu liệt kê nhiều Điều (`"...quy định tại khoản 1 Điều 149, khoản 2 Điều 151..."`) → bắt được
      **cả hai** số `149` và `151`, không chỉ số đầu tiên

✅ **Xong khi:** hàm chạy đúng trên ≥5 đoạn content thật lấy từ `labor_code_2019.json`.

---

### B2 — Test cho `entity_extractor.py` · 3h *(sau B1)*

**Làm gì:** viết `backend/tests/test_entity_extractor.py`, dùng chính các đoạn content thật đã kiểm
tra tay ở G3 tuần 1 (bạn đã tự tay thử quy tắc này trên ≥2 đoạn luật thật — dùng lại kết quả đó làm
test case, không phải nghĩ case mới từ đầu).

**Checklist:**
- [ ] Có test cho ca "dẫn chiếu 1 Điều", "dẫn chiếu nhiều Điều trong 1 câu", "không dẫn chiếu Điều
      nào", "tự trỏ về chính mình"
- [ ] `pytest` chạy xanh

✅ **Xong khi:** đủ test cho các ca đã biết trước, tin tưởng được để B3 dùng.

---

### B3 — Viết `graph_builder.py` · 8h *(sau B1, B2)*

**Vì sao cần:** đây là file quan trọng nhất tuần 2 — biến dữ liệu phẳng (PostgreSQL) thành mạng lưới
(Neo4j). Sai ở đây thì toàn bộ phần "graph" của GraphRAG vô nghĩa.

**Đọc kỹ trước khi làm:** `thiet-ke/GRAPHRAG_SPEC.md` mục 4.3 (giả mã đầy đủ), mục 4.4 (`MERGE` vs
`CREATE`), mục 6.1–6.2 (câu Cypher cụ thể để tạo node/quan hệ).

**Làm ở file:** `app/rag/graph_builder.py` (tạo mới)

**Cách làm — bám đúng 3 bước trong giả mã mục 4.3:**
1. **Đọc toàn bộ `legal_chunks` từ PostgreSQL** (qua `SessionLocal`, giống cách `vector_store.py`
   đã làm ở tuần 1)
2. **Bước 1 — Tạo node:** với mỗi chunk, chạy câu Cypher mục 6.1 (`MERGE (a:Article {chunk_id: ...})`)
   — nhớ dùng `article_no` tính từ regex (xem mục 3 — chưa có cột DB riêng)
3. **Bước 2 — Tạo `PART_OF`/`CONTAINS`:** nếu `chapter` không rỗng, `MERGE` node `:Chapter`, nối
   `Article -[:PART_OF]-> Chapter`, nối `LegalDocument -[:CONTAINS]-> Chapter`
4. **Bước 3 — Tạo `REFERENCES` (quan trọng nhất):** với mỗi chunk, gọi `entity_extractor.tim_dan_chieu()`
   (B1) lấy danh sách số nghi ngờ → **với mỗi số, bắt buộc `SELECT` lại PostgreSQL** xem có
   `legal_chunk` nào cùng `legal_document_id` với `article_no` đó không:
   - **Có** → `MERGE (nguon)-[:REFERENCES]->(dich)` (câu Cypher mục 6.2)
   - **Không** → chỉ ghi log cảnh báo, **không tạo quan hệ** (tránh "node ma" — lý do đã tự trả lời
     ở G3 tuần 1)
5. Toàn bộ dùng `MERGE`, không dùng `CREATE` — script này sẽ chạy lại nhiều lần khi sửa dữ liệu luật

**Checklist:**
- [ ] Sau khi chạy, `MATCH (a:Article) RETURN count(a)` = đúng số `legal_chunks` trong PostgreSQL
- [ ] Chạy script **lần thứ hai** — số node/quan hệ **không đổi** (đúng tính chất `MERGE`)
- [ ] Kiểm tay ≥5 quan hệ `REFERENCES` ngẫu nhiên trong Neo4j Browser — đối chiếu với nội dung Điều
      thật xem có đúng là Điều đó dẫn chiếu tới Điều kia không
- [ ] Cố tình có 1 Điều nhắc tới số không tồn tại trong kho (vd nhắc tới luật khác) → không bị tạo
      quan hệ tới "node ma"

✅ **Xong khi:** đồ thị Neo4j có node + quan hệ thật, đối chiếu tay thấy đúng, chạy lại nhiều lần ổn định.

---

### B4 — Chạy Bài kiểm thử 2 (đồ thị dựng đúng) · 2h *(sau B3)*

**Đọc:** `thiet-ke/GRAPHRAG_SPEC.md` mục 7, Bài 2.

**Làm gì:**
```cypher
MATCH ()-[r:REFERENCES]->() RETURN count(r) AS so_dan_chieu;
```
✅ Đạt: số quan hệ > 0 **và** kiểm tay 5 quan hệ ngẫu nhiên thấy đúng (đã làm ở B3, giờ tổng hợp
lại thành báo cáo).

**Checklist:**
- [ ] Có con số cụ thể (vd "42 quan hệ REFERENCES")
- [ ] Ghi lại 5 quan hệ đã kiểm tay + kết luận đúng/sai từng cái

✅ **Xong khi:** có bằng chứng cụ thể đồ thị dựng đúng, không chỉ "chắc là đúng".

---

### B5 — Viết `graph_search.py` · 4h *(sau B4)*

**Vì sao cần:** đây là hàm Người Vector đang chờ để ghép vào `hybrid_search.py` (xem V6, V8) — cần
đúng tên hàm/tham số đã thống nhất, tránh phải sửa lại ở V8.

**Đọc trước khi làm:** `thiet-ke/GRAPHRAG_SPEC.md` mục 6.3 (câu Cypher mở rộng 1-hop), mục 6.4
(dự phòng theo chương).

**Làm ở file:** `app/rag/graph_search.py` (tạo mới)

**Cách làm:**
1. Viết hàm `tim_lien_quan(chunk_id: str, gioi_han: int) -> list[dict]` — **đặt đúng tên và tham
   số này** để khớp với chỗ `hybrid_search.py` (V6) đã chừa sẵn, tránh phải sửa cả 2 phía ở V8
2. Chạy đúng câu Cypher mục 6.3: `MATCH (a:Article {chunk_id: $chunk_id})-[r:REFERENCES]-(lien_quan)`
   — chú ý **không mũi tên**, duyệt cả 2 chiều (đã hiểu ở G1 tuần 1)
3. Giới hạn kết quả bằng `LIMIT $gioi_han` — dùng đúng tham số `RAG_GRAPH_PER_NODE` từ
   `app/rag/config.py`, không hardcode số
4. Trả về `list[dict]`, mỗi dict có `chunk_id`, `article_number`, `loai_quan_he` (khớp đúng cấu trúc
   cột trả về ở câu Cypher mục 6.3)

**Checklist:**
- [ ] Đưa vào 1 `chunk_id` có quan hệ `REFERENCES` thật → trả về đúng các Điều liên quan
- [ ] Đưa vào 1 `chunk_id` **không có** quan hệ nào → trả về danh sách rỗng, không lỗi
- [ ] Kết quả không bao giờ vượt quá `gioi_han` truyền vào

✅ **Xong khi:** hàm chạy đúng, sẵn sàng để Người Vector ghép vào `hybrid_search.py`.

---

### B6 — Test cho `graph_search.py` · 2h *(sau B5)*

**Checklist:**
- [ ] Test ca có quan hệ, ca không có quan hệ, ca giới hạn số lượng
- [ ] `pytest` chạy xanh

✅ **Xong khi:** `graph_search.py` được test đầy đủ trước khi đưa cho Người Vector dùng.

---

### B7 — Chạy Bài kiểm thử 3 (mở rộng đồ thị hoạt động) · 2h *(sau B6)*

**Đọc:** `thiet-ke/GRAPHRAG_SPEC.md` mục 7, Bài 3.

**Làm gì:** dùng `vector_store.search()` (của Người Vector, đã có sẵn) tìm 1 câu hỏi về thử việc →
lấy `chunk_id` của Điều 25 (nếu có trong top-k) → đưa vào `graph_search.tim_lien_quan()` → kiểm tra
có ra Điều 24 không (vì Điều 25 dẫn chiếu Điều 24).

**Checklist:**
- [ ] ✅ Đạt: kết quả có cả Điều 25 (từ vector) **lẫn** Điều 24 (từ graph, nếu quan hệ tồn tại)
- [ ] Ghi lại kết quả cụ thể, không chỉ kết luận "đạt"/"không đạt" suông

✅ **Xong khi:** chứng minh được graph thực sự bổ sung thêm Điều mà vector một mình sẽ bỏ sót.

---

### B8 — Sync cuối tuần với Người Vector · 2h

Giống hệt V8 phía Người Vector — cùng ngồi thử ghép `graph_search.py` thật vào `hybrid_search.py`
bản nháp, thống nhất ngay tại chỗ nếu tên hàm/tham số lệch nhau.

**Checklist:**
- [ ] Đã thử ghép thật, không chỉ nói miệng "chắc khớp"
- [ ] Mọi lệch đã sửa xong trong tuần, không để dồn sang tuần 3

✅ **Xong khi:** cả hai tự tin tuần 3 ghép `hybrid_search.py` hoàn chỉnh không bị bất ngờ.

---

## 8. DEFINITION OF DONE — CẢ TUẦN 2

- [x] `data/laws/civil_code_2015.json` — đủ các Điều thuê nhà đã chốt, `law_type = civil`, đã soát từng chữ
- [x] Database có đủ cả hai bộ luật (56 Điều: 45 `labor` + 11 `civil`)
- [x] `app/rag/vector_store.py` — lưu/nạp được `.faiss`+`.pickle`, tự phát hiện khi đổi model hoặc dữ liệu đổi; có bộ lọc `law_type`; có test
- [x] Bài kiểm thử 1 đã chạy lại trên dữ liệu mở rộng, có con số so sánh với tuần 1
- [ ] `app/rag/entity_extractor.py` — tách đúng dẫn chiếu, có test
- [ ] `app/rag/graph_builder.py` — chạy idempotent, Neo4j có node + quan hệ thật, đã kiểm tay
- [ ] Bài kiểm thử 2 có con số cụ thể (số quan hệ `REFERENCES` > 0)
- [ ] `app/rag/graph_search.py` — mở rộng 1-hop đúng, có test
- [ ] Bài kiểm thử 3 có bằng chứng cụ thể (ví dụ thật: vector tìm Điều 25, graph bổ sung Điều 24)
- [ ] *(Dời sang tuần 3)* `hybrid_search.py` + ghép thử `graph_search.py` thật
- [ ] Toàn bộ code đã qua Pull Request có review, merge vào `main`

---

## 9. QUY TRÌNH GIT — GIỮ NGUYÊN NHƯ TUẦN 1

| Bước | Làm gì |
|---|---|
| 1 | Tạo nhánh riêng cho từng task, không code thẳng vào `main` |
| 2 | Code đúng file đã ghi ở mục 6/7 |
| 3 | Chạy checklist Tầng 1 (`05-KIEM-THU-SAU-TASK.md`) trước khi mở PR |
| 4 | Commit theo quy ước: `feat(rag): viet graph_builder dung do thi Neo4j` |
| 5 | Mở Pull Request vào `main`, nhờ review |
| 6 | Merge xong báo nhóm — đặc biệt khi có thay đổi ảnh hưởng tới cả hai người (vd đổi tên hàm) |

---

## 10. KHÔNG LÀM GÌ TRONG TUẦN NÀY

| Phần | Để dành cho | Vì sao |
|---|---|---|
| Ghép `hybrid_search.py` **hoàn chỉnh** (thay hàm giả bằng `graph_search.py` thật, dọn code) | Tuần 3 | Tuần 2 chỉ cần "chỗ cắm" chạy được, chưa cần hoàn thiện |
| Bài kiểm thử 4 (chặn trần `RAG_MAX_CONTEXT`) | Tuần 3 | Cần `hybrid_search.py` ghép xong thật mới đo được ý nghĩa |
| `build_graph.py` (script gộp cả 3 bước: load luật → FAISS → Neo4j thành 1 lệnh) | Tuần 3 hoặc khi rảnh | Tiện lợi nhưng không chặn tiến độ — từng bước lẻ đã chạy được rồi |
| `prompts.py` / `llm_service.py` thật | Sprint 3 | Vẫn cần `hybrid_search.py` hoàn chỉnh trước (lý do đã nói ở tuần 1) |
| Bộ câu hỏi test khôi phục dạng dân dã/tình huống | Đã quyết định giữ nguyên | Theo quyết định của Người Vector cuối tuần 1 |
| Sửa lỗi `chunker.py` (chuẩn hoá Unicode, bỏ dòng lạ như "Phần thứ…" / chân văn bản, kiểm hợp lệ ngay trong chunker, viết hoa "CHƯƠNG", "Điều 2a"…) | Các tuần sau | Đã quyết định để sau. Script chunk → JSON (V1-A, dời sang tuần 3) sẽ bù bằng chuẩn hoá + tự kiểm **bên ngoài** chunker |
| Ngưỡng điểm tối thiểu ("không đủ căn cứ") | Tuần 3 / Sprint 3 | Bộ lọc `law_type` **đã làm** (mục 6A); ngưỡng cần thêm dữ liệu có nhãn để chọn — điểm câu khớp đúng (~0,55–0,78) và câu không có Điều phù hợp (~0,3–0,56) còn chồng nhau |
| Nạp thêm luật ngoài BLLĐ và phần thuê tài sản của BLDS (vd Luật Nhà ở) | Chưa quyết định | Ngoài phạm vi đã chốt; enum `law_type` hiện chỉ có `labor`, `civil` |
