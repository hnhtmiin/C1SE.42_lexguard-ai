# KẾ HOẠCH TUẦN 3 — TRACK B (GraphRAG) · PHẦN NGƯỜI VECTOR
### Các task Vector dời từ tuần 2 + đánh giá ảnh hưởng tới việc ghép với Người Graph

> Nối tiếp `TUAN-2-TRACK-B.md` (xem mục 6A — tiến độ tuần 2). Tuần 2 Người Vector đã làm xong phần
> "đầu vector": luật thuê nhà trong DB, `vector_store.py` lưu/nạp chỉ mục, bộ lọc `law_type`, model
> Qwen3. File này chỉ chứa các task Vector **chưa làm** ở tuần 2. Task của Người Graph giữ nguyên
> trong `TUAN-2-TRACK-B.md` mục 7.
>
> ⚠️ Mốc Track B "Hybrid Search chạy được bằng CLI" (13/10 trong `HUONG_DAN_THUC_HIEN_LexGuardAI.md`)
> **chưa đạt** — cần báo Leader và làm V6–V8 trước tiên.

---

## 1. ĐÁNH GIÁ ẢNH HƯỞNG TỚI VIỆC GHÉP VỚI NGƯỜI GRAPH

| Task dời sang | Ảnh hưởng tới việc ghép Vector + Graph | Ưu tiên |
|---|---|---|
| **V6** `hybrid_search.py` | **Trực tiếp** — đây chính là nơi ghép hai phần. Chưa có thì `graph_search.py` không có chỗ cắm, không có luồng tìm kiếm lai để test | **1** |
| **V7** Test `hybrid_search.py` | **Trực tiếp** — bảo đảm van an toàn (Neo4j lỗi vẫn chạy bằng vector), khử trùng, chặn trần, graph ưu tiên trước vector **trước khi** cắm graph thật | **1** (cùng V6) |
| **V8** Sync với Người Graph | **Trực tiếp** — thống nhất giao diện `graph_search.tim_lien_quan(chunk_id, gioi_han) -> list[dict]` (`chunk_id`, `article_number`, `loai_quan_he`). Phía Graph chưa có code nên tuần 2 chưa sync được | **1** — thống nhất tên hàm ngay đầu tuần, ghép thử khi Graph xong B5 |
| **V1-A** Script chunk → JSON, **V1-B** luật lao động đủ 220 Điều (+ phần lao động của V2/V3) | **Gián tiếp nhưng phải phối hợp thứ tự:** nạp lại luật lao động làm `chunk_id` của cả 45 Điều cũ **đổi** → Neo4j phải dựng lại, FAISS tự dựng lại. Nhiều Điều hơn giúp Bài kiểm thử 2/3 của Graph có nhiều quan hệ `REFERENCES` hơn. **Không chặn** việc ghép: ghép thử được ngay với 56 Điều hiện có | **2** — làm sau khi ghép xong; **hẹn trước với Người Graph** thời điểm nạp lại để họ chạy lại `graph_builder.py` ngay sau đó |
| **V5 (phần còn lại):** nhãn `expected_law`, bộ câu hỏi thuê nhà | **Không ảnh hưởng** việc ghép — phục vụ đánh giá độ chính xác | **3** — gộp vào khung eval harness (so sánh vector / vector + graph) |

**Tuần 2 đã chuẩn bị gì cho việc ghép:**
- `search(query, k, law_type)` — giao diện ổn định mà `hybrid_search.py` gọi ở giai đoạn 1; bảng
  `CONTRACT_TYPE_TO_LAW_TYPES` trong `app/rag/config.py` đổi loại hợp đồng → loại luật.
- `chunk_id` (= `legal_chunks.id`) vẫn là khoá nối chung giữa FAISS, Neo4j và PostgreSQL.
- Chỉ mục lưu ra file → `hybrid_search.py` gọi lặp nhiều lần khi test không phải tính lại embedding.
- Quan hệ `REFERENCES` nằm trong cùng một bộ luật, nên kết quả graph mở rộng từ kết quả vector đã lọc
  luật cũng tự cùng luật — **Người Graph không cần làm thêm bộ lọc**.

## 2. THỨ TỰ ĐỀ XUẤT

```
Đầu tuần:  V8 (thống nhất tên hàm với Người Graph) → V6 (legal_repository + hybrid_search, graph giả)
                                                   → V7 (4 ca test)
Khi Graph xong B5:  V8 ghép thử graph_search.py thật
Sau khi ghép:  V1-A → V1-B → soát chéo + nạp lại (hẹn trước với Người Graph) → chạy lại Bài kiểm thử 1
Nếu còn giờ:  nhãn expected_law + câu hỏi thuê nhà (eval)
```

---

## 3. CHI TIẾT TỪNG TASK (chuyển nguyên từ tuần 2, đã cập nhật theo phần làm xong)

### V6 — Viết `hybrid_search.py` bản nháp · 9h

**Vì sao cần:** đây là file duy nhất **không thuộc sở hữu riêng của ai** (khác `chunker.py`/`vector_store.py`
của Vector, `graph_builder.py`/`graph_search.py` của Graph) — nó ghép cả hai. Viết trước phần vector
thật + một "chỗ cắm" rõ ràng cho graph, để tuần 3 không phải viết từ đầu dưới áp lực deadline 13/10.

**Đọc kỹ trước khi làm:** `thiet-ke/GRAPHRAG_SPEC.md` mục 5.2 (giả mã thuật toán đầy đủ — bám sát
từng bước, không tự sáng tác cách gộp khác), mục 9 (van an toàn — bắt buộc phải có).

**Làm ở file:** `app/rag/hybrid_search.py` (tạo mới)

**Cách làm — bám đúng 4 giai đoạn trong mục 5.2:**
1. **Giai đoạn 1 (thật, dùng ngay được):** gọi `vector_store.search(query, k=RAG_VECTOR_TOP_K,
   law_type=CONTRACT_TYPE_TO_LAW_TYPES[contract_type])` — đã có sẵn từ tuần 2 (có bộ lọc loại luật)
2. **Giai đoạn 2 (tạm — đây là "chỗ cắm" cho Graph):**
   ```python
   try:
       from app.rag import graph_search
       lien_quan = graph_search.tim_lien_quan(chunk_id, gioi_han=RAG_GRAPH_PER_NODE)
   except (ImportError, Exception) as loi:
       logging.warning(f"Graph search khong dung duoc, chi dung vector: {loi}")
       lien_quan = []
   ```
   Đây **chính là "van an toàn"** mục 9 yêu cầu — không phải mẹo tạm bợ, mà là hành vi **bắt buộc
   phải có trong bản thật** (Neo4j lỗi giữa demo vẫn phải chạy được bằng vector). Viết đúng ngay từ
   đầu nghĩa là tuần 3 không phải thêm lại.
3. **Giai đoạn 3:** gộp 2 danh sách, khử trùng theo `chunk_id`, sắp theo `(rank_group tăng dần, score
   giảm dần)` — **graph luôn ưu tiên hơn vector** (rank_group graph = 1, vector = 2, xem mục 5.3 giải
   thích vì sao), cắt còn tối đa `RAG_MAX_CONTEXT`
4. **Giai đoạn 4:** tra `content`/`article_number` (kèm tên luật — giờ đã có 2 bộ luật) qua hàm mới
   trong `app/repositories/legal_repository.py` (lấy theo danh sách `chunk_id`) từ PostgreSQL cho danh sách cuối cùng, trả về đúng
   định dạng mục 5.4 (`source_id`, `article`, `content`, `retrieval_method`, `via_relation` nếu có)

**Checklist:**
- [ ] Khi `graph_search` chưa tồn tại (chưa có module) → hàm vẫn chạy được, trả kết quả **chỉ từ
      vector**, không crash
- [ ] Số kết quả trả về **không bao giờ vượt** `RAG_MAX_CONTEXT`
- [ ] Định dạng đầu ra đúng khớp mục 5.4 của spec — kiểm tra từng tên trường
- [ ] Đã tự viết một hàm giả (`fake graph_search.tim_lien_quan`) trả về 1–2 kết quả giả để test
      luồng "có graph" hoạt động đúng, không chỉ test luồng "không có graph"

✅ **Xong khi:** `hybrid_search.py` chạy được ngay bây giờ (chỉ dùng vector), và đã chừa đúng chỗ để
tuần 3 chỉ cần thay hàm giả bằng `graph_search.py` thật.

---

### V7 — Test cho `hybrid_search.py` · 3h *(sau V6)*

**Làm gì:** viết `backend/tests/test_hybrid_search.py`, gồm:
1. Test khi `graph_search` không có/lỗi → chỉ trả kết quả vector, không crash
2. Test khi có kết quả graph giả → graph phải đứng **trước** vector trong danh sách trả về (đúng
   ưu tiên rank_group)
3. Test chặn trần: giả lập vector + graph trả về nhiều hơn `RAG_MAX_CONTEXT` → kết quả cuối không
   vượt quá con số đó
4. Test khử trùng: nếu graph mở rộng ra đúng `chunk_id` mà vector cũng đã tìm thấy → không xuất hiện
   2 lần trong kết quả cuối

**Checklist:**
- [ ] Cả 4 ca trên đều có test, `pytest` chạy xanh

✅ **Xong khi:** `hybrid_search.py` được test đầy đủ mà chưa cần graph thật tồn tại.

---

### V8 — Sync cuối tuần với Người Graph · 2h

**Làm gì:**
1. Xem `graph_search.py` thật của Người Graph — hàm tên gì, tham số gì, trả về cấu trúc gì
2. Thử thay hàm giả trong `hybrid_search.py` (V6) bằng lệnh gọi `graph_search.py` thật — xem có khớp
   ngay không hay phải chỉnh tên hàm/tham số
3. Nếu lệch — thống nhất **ngay tại chỗ**, sửa cho khớp (đừng để lệch kéo sang tuần 3 mới phát hiện)
4. Xem kết quả Bài kiểm thử 2, 3 của Người Graph — hiểu được đồ thị hiện có bao nhiêu quan hệ thật

**Checklist:**
- [ ] Đã thử ghép `graph_search.py` thật vào `hybrid_search.py`, dù chỉ ghép thử chưa hoàn chỉnh
- [ ] Mọi lệch tên hàm/tham số đã phát hiện và ghi lại (sửa hẳn để tuần 3 làm tiếp)

✅ **Xong khi:** biết chắc tuần 3 ghép nối thật sẽ không bị bất ngờ về giao diện hàm.

---

---

### V1-A — Script chuyển văn bản thô → JSON · 4h

**Làm ở file:** script mới trong `data/scripts/` (cạnh `load_laws.py`, tên đề xuất
`chunk_to_json.py`) + test cho các hàm kiểm trong `backend/tests/`

**Cách làm:**
1. Đọc file văn bản thô `.txt` (UTF-8) → gọi `chunk_law_text()` trong `app/rag/chunker.py` (**không
   sửa chunker**) → ghi JSON đúng định dạng của `labor_code_2019.json`: metadata ở ngoài cùng
   (`title`, `law_type`, `version`, `effective_date`, `source` — truyền qua tham số dòng lệnh) + mảng
   `articles` đủ 5 trường (`chapter`, `article_number`, `article_no`, `title`, `content`). Ghi bằng
   `json.dump(..., ensure_ascii=False, indent=2)` để tiếng Việt không bị đổi thành `\uXXXX`
2. **Chuẩn hoá đầu vào ngay trong script** (tạm thời, vì `chunker.py` chưa sửa): đổi sang Unicode
   NFC, đổi NBSP (`\xa0`) thành khoảng trắng, bỏ khoảng trắng đầu/cuối mỗi dòng — để tránh các lỗi
   làm chunker trả 0 chunk mà không báo
3. **Chuẩn hoá `chapter`** thành dạng "Chương <số La Mã>" (khớp 45 Điều cũ và `Chapter.number` trong
   `GRAPHRAG_SPEC.md`), bỏ phần tiêu đề chương nếu nó nằm chung dòng
4. **Tự kiểm và in báo cáo**, thoát với mã lỗi khác 0 nếu gặp: 0 chunk; `content` rỗng;
   `article_number` trùng; số Điều không tăng dần hoặc nhảy số; tổng số Điều khác giá trị kỳ vọng
   (tham số `--expect-count`)
5. **Cảnh báo** (không dừng) khi `content` có dòng bắt đầu bằng `Phần`, `Mục`, `Chương` hoặc câu
   "được Quốc hội … thông qua" — dấu hiệu dòng tiêu đề / chân văn bản bị dính vào Điều đứng trước

**Checklist:**
- [ ] Chạy trên văn bản thô của các Chương chứa 45 Điều cũ → mỗi Điều khớp với bản đã soát chéo ở
      tuần 1 (so cả `content` sau khi chuẩn hoá khoảng trắng; mọi khác biệt đều được giải thích)
- [ ] Cố tình đưa văn bản lỗi (dạng NFD, dòng thụt đầu dòng, có mục lục ở đầu) → script báo lỗi rõ
      ràng, không âm thầm ghi ra file rỗng hoặc thiếu
- [ ] Có test cho các hàm kiểm (0 chunk, `content` rỗng, trùng số, nhảy số)
- [ ] File JSON sinh ra qua được `python -m json.tool` và nạp được bằng `load_laws.py`

✅ **Xong khi:** script chạy được và đã nghiệm thu bằng 45 Điều cũ.

---

### V1-B — Luật lao động: bổ sung cho đủ 220 Điều · 5h *(sau V1-A)*

**Làm ở file:** `data/laws/labor_code_2019.json` (sinh lại bằng script)

**Cách làm:**
1. Lấy **văn bản thô sạch** của Bộ luật Lao động 2019 (không lẫn quảng cáo, ghi chú chèn, số trang),
   cùng nguồn đã ghi ở `source` của file hiện có; lưu vào `data/laws/raw/` (xem "Điểm cần chốt")
2. Chạy script V1-A với `--expect-count 220`; **sinh lại toàn bộ file** (không chỉ thêm Điều mới) để
   cả 45 Điều cũ cũng có `article_no`
3. **So 45 Điều cũ (bản gõ tay đã soát chéo tuần 1) với bản script vừa sinh:** chỗ nào khác thì đối
   chiếu văn bản gốc để quyết định bên nào đúng — **không ghi đè mù quáng** lên bản đã soát
4. Với lỗi script báo (dòng tiêu đề dính vào Điều, chân văn bản…): sửa văn bản thô hoặc sửa tay
   trong JSON, và **ghi lại** để tuần sau sửa `chunker.py`
5. Kiểm kỹ **Chương VIII — Kỷ luật lao động** (nội dung nhạy: sai sót ở đây ảnh hưởng trực tiếp tới
   đánh giá rủi ro pháp lý thật)

**Checklist:**
- [ ] Tổng số Điều = **220**, khớp văn bản gốc
- [ ] Mọi Điều có `article_no` (số nguyên) và `chapter` dạng "Chương <số La Mã>"
- [ ] Không có Điều `content` rỗng, không trùng `article_number`
- [ ] 45 Điều cũ: mọi khác biệt với bản gõ tay đã được giải quyết
- [ ] Chương VIII có đủ Điều, không thiếu
- [ ] `python -m json.tool data/laws/labor_code_2019.json` không lỗi

✅ **Xong khi:** file có đủ 220 Điều, hợp lệ, `article_no` đầy đủ.

---

### V5 (phần còn lại) — Bài kiểm thử 1 nhận biết luật + câu hỏi thuê nhà

**Làm gì:**
1. Nhãn trong `data/evaluation/labels/` thêm `expected_law`; `test_embedding.py` ánh xạ `chunk_id` →
   (luật, số Điều) khi chấm — để kết quả trúng Điều trùng số của luật khác không bị tính là đạt.
2. Thêm file nhãn `rag_queries_lease.json`: câu hỏi thuê nhà có đáp án nằm trong phần đã nạp.
3. Chạy và ghi riêng tỷ lệ cho câu lao động / câu thuê nhà, ghi rõ model đang dùng.

**Checklist:**
- [ ] `test_embedding.py` nhận biết luật
- [ ] Có bộ câu hỏi thuê nhà có nhãn
- [ ] Có số liệu riêng cho từng loại hợp đồng, ghi rõ model
