# KẾ HOẠCH HOÀN THIỆN PHẦN AI — TRACK B (GraphRAG + LLM)
### Phân công cho 2 AI Dev (Người RAG/Vector · Người Graph) · 4 tuần (16/10 – 13/11, trùng Sprint 3–4)

> Nối tiếp `TUAN-2-TRACK-B.md` (tiến độ tuần 2, mục 6A) và `LOG-TUAN-2-VECTOR.md` (hiện trạng Vector).
> File này **thay thế** `TUAN-3-TRACK-B.md` — mọi task Vector dời từ tuần 2 đã được gộp vào đây.
> Phân tích lỗi đồng bộ Vector ↔ Graph và lý do của từng quyết định: `KE-HOACH-HOAN-THIEN-AI.md` mục 1.
>
> **Nguồn:** `thiet-ke/GRAPHRAG_SPEC.md` (mục 4–9), `thiet-ke/API_CONTRACT_LexGuardAI.md` (mục 4,
> Phụ lục A), `thiet-ke/DATABASE_ERD_LexGuardAI.md`, `05-KIEM-THU-SAU-TASK.md`. Mỗi task ghi thẳng mục
> tài liệu cần đọc.
>
> **"Hoàn thiện phần AI" nghĩa là:** backend chỉ cần gọi 2 hàm — `tach_dieu_khoan(text)` và
> `phan_tich_dieu_khoan(clause, contract_type)` — và nhận về kết quả **đã kiểm chứng trích dẫn**, đúng
> khuôn bảng `analysis_clauses` + `clause_citations`; đồng thời có **số liệu đánh giá** (recall) để bảo
> vệ. Endpoint, Celery task, ghi bảng phân tích là việc của người làm backend (mục 10).

---

## ĐỌC KẾ HOẠCH NÀY THẾ NÀO (5 phút)

**Mục tiêu cuối cùng** — backend chỉ cần gọi **2 hàm** là có kết quả phân tích hợp đồng:
- `tach_dieu_khoan(văn_bản)` → danh sách điều khoản
- `phan_tich_dieu_khoan(điều_khoản, loại_hợp_đồng)` → mức rủi ro + Điều luật đã kiểm chứng

**Để có 2 hàm đó, đi qua 4 giai đoạn**, mỗi giai đoạn kết thúc bằng một mốc phải merge vào `main`:

| Giai đoạn | Làm gì | Mốc |
|---|---|---|
| 1. Nền móng | Chốt kiểu dữ liệu chung; `chunk_id` không đổi; 1 lệnh dựng dữ liệu cho cả 3 kho | M0, M1 |
| 2. Ghép Vector + Graph | `hybrid_search` + ghép `graph_search` thật | M2 |
| 3. LLM + API | Gọi LLM, kiểm chứng trích dẫn, tách điều khoản, gói thành 2 hàm cho backend | M3 |
| 4. Đo độ chính xác | Đủ dữ liệu luật, gán nhãn hợp đồng, đo recall, chọn ngưỡng | M4 |

**Thứ tự đọc file:** mục 0 (làm ngày đầu) → **0A** (hôm nay làm task nào, xong merge chưa) → **0B**
(task đó để làm gì) → mục 6–8 (cách làm chi tiết từng task khi bắt tay vào làm).

**3 quy tắc nhớ thuộc lòng:**
1. **🔀 Merge sau mỗi task**, không dồn cuối tuần — mỗi task 1 nhánh từ `main`, PR nhỏ, người kia review.
2. **Task người kia đang chờ thì merge ngay** (cột "Cần chờ trước" ở 0A). Đang chờ thì làm việc ở dòng
   "Trong lúc chờ" — không ai ngồi không.
3. **★ Ngồi chung trên 1 máy** ở 4 lúc: M1 (cả hai dựng dữ liệu, 0 lệch), M2 (ghép graph thật), M3 (bàn
   giao backend), M4 (cùng đọc kết quả đo).

**Việc đầu tiên của Người RAG/Vector:** tạo nhánh `c0-giao-dien` từ `main`, làm task C0, nhờ Người Graph
review, merge. **Việc đầu tiên của Người Graph:** task C3 (sửa `test_rag.py`), rồi G3.

---

## TIẾN ĐỘ — CẬP NHẬT 29/10

**Người RAG/Vector: xong toàn bộ phần code của mình** (nhánh `vector-hoan-thien`, tách từ `AI_brach` —
nhóm đang gom code AI ở `AI_brach`, không merge thẳng `main`). Chỗ cần code phía Graph đang dùng dữ liệu
giả / bản tạm — xem **`GHI-CHU-CHO-NGUOI-GRAPH.md`**.

| Task | Trạng thái | Kết quả |
|---|---|---|
| C0, C3 | ✅ đã merge vào `AI_brach` (PR #7) | 19 test hợp đồng giao diện; `pytest -m "not integration"` chạy khi tắt Docker |
| C1 | ✅ | `chunk_id` cố định; nạp 2 lần không đổi; 56/56 mã khớp |
| V1 | ✅ | `lay_dieu_theo_ids` 1 truy vấn, có tên luật |
| V2 | ✅ | `hybrid_search` + CLI; chạy thật với graph: "thử việc 90 ngày" → Điều 25/24/27 (vector) + Điều 21 (graph) |
| V3, V4, V5 | ✅ (LLM thử bằng LLM giả — **chưa có khoá LLM**) | Facade `phan_tich_dieu_khoan()`; kiểm chứng trích dẫn đang dùng **bản tạm** chờ G4 |
| V6 | ✅ công cụ | Chunker hết lỗi đã biết + `chunk_to_json.py`; **chưa bổ sung Điều mới** (cần văn bản gốc) |
| V7 | ✅ công cụ | Số liệu dưới đây — nhãn thuê nhà / ngoài kho là **nhãn MẪU**, chờ G6 |
| C2, C4, C5 | ⏳ | C2 thuộc Người Graph; C4 chờ Leader cấp khoá LLM |
| G1–G7 | ⏳ Người Graph | — |

**Đánh giá truy xuất (V7, Qwen3-Embedding-0.6B, 29/10):**

| Loại hợp đồng | Câu có đáp án | vector@3 | MRR | hybrid (≤ 8 Điều) | graph cứu thêm | TB số Điều đưa LLM |
|---|---|---|---|---|---|---|
| labor (37 câu thật) | 37 | 35/37 (94,6%) | 0,932 | 35/37 (94,6%) | 0 | 4,3 |
| lease (10 câu mẫu) | 10 | 10/10 | 0,900 | 10/10 | 0 | 3,0 |

Ngưỡng gợi ý `RAG_MIN_SCORE ≈ 0,51`: giữ 45/47 câu có căn cứ, chặn 6/8 câu ngoài kho (đúng 92,7%) — **chưa
đặt vào `.env`** (8 câu ngoài kho là nhãn mẫu, quá ít). "Graph cứu thêm = 0" nghĩa là trên bộ câu hiện tại
vector đã tìm được hầu hết; muốn chứng minh graph có ích cần nhãn thật nhiều câu hơn (G6).

---

## 0. BƯỚC ĐẦU TIÊN — ĐỒNG BỘ ĐIỂM XUẤT PHÁT (làm chung, 1 giờ)

Cả hai người **cùng làm trên máy mình**, không giả định — tự kiểm bằng lệnh thật:

```bash
git checkout main && git pull                 # code mới nhất (đã có PR #3 Vector, PR #6 Graph)
docker compose up -d && docker compose ps     # db, neo4j, redis đều "running"
cd backend
python -m pytest tests/test_vector_store.py tests/test_chunker.py tests/test_entity_extractor.py -q
python ../data/scripts/test_llm_connection.py # chỉ chạy được khi đã có khoá LLM (task C4)
```

Ghi lại và gửi nhau: model embedding trong `.env` (`EMBEDDING_MODEL`), số node trong Neo4j
(`MATCH (n) RETURN count(n)`), số dòng `legal_chunks`. **Nếu hai máy khác nhau → đó chính là lỗi L2,
sửa ở task C2 trước khi ghép.**

Thống nhất ngay 3 việc (báo Leader nếu cần quyết):
1. **Model embedding chung khi đo số liệu:** đề xuất `Qwen/Qwen3-Embedding-0.6B` (35/37 ở Bài kiểm thử 1).
   Máy yếu được dùng MiniLM khi code, nhưng **mọi số liệu báo cáo phải chạy bằng model chung**.
2. **Khoá LLM + tên model LLM + giới hạn chi phí** (task C4) — Leader cấp.
3. **Bảng sở hữu file** ở mục 5 — ai sửa file nào.

---

## 0A. BẮT ĐẦU TỪ ĐÂU — LỘ TRÌNH TỪNG BƯỚC CHO TỪNG NGƯỜI

> Đọc mục này là biết **hôm nay làm gì, xong rồi làm gì, lúc nào phải merge**. Chi tiết cách làm từng
> task ở mục 6–8. Ký hiệu: 🔀 = mở PR và **merge vào `main` ngay khi xong** (người kia review);
> ⏸ = phải chờ task của người kia merge trước; ★ = mốc, hai người cùng làm.

### Ngày đầu tiên — cả hai người

1. Làm mục 0 (kéo `main`, bật Docker, chạy test, so trạng thái hai máy).
2. Gửi Leader yêu cầu **khoá LLM** (task C4) — xin ngay hôm nay, vì V4 và G5 sẽ bị chặn nếu chưa có.
3. Đọc chung bảng sở hữu file (mục 5) — thống nhất ai sửa file nào.

### Người RAG/Vector — làm theo đúng thứ tự

| Bước | Task | Cần chờ trước | Xong thì |
|---|---|---|---|
| 1 | **C0** hợp đồng giao diện (`rag/types.py`, `schemas/llm.py`) | — | 🔀 **Merge #1** (Người Graph review) — task đầu tiên phải merge, mọi task sau dùng nó |
| 2 | **C1** `chunk_id` tất định trong `load_laws.py` | C0 đã merge | 🔀 **Merge #2** → nhắn Người Graph "C1 đã merge, làm G1 được rồi" |
| 3 | **V1** `legal_repository.lay_dieu_theo_ids()` | C0 | 🔀 Merge |
| 4 | **V2** `hybrid_search.py` (dùng graph **giả** trong test) | V1; ⏸ G3 đã merge | 🔀 Merge |
| 5 | ★ **M2** ngồi chung ghép graph thật | ⏸ G2, C2 đã merge | Báo Leader: Hybrid Search CLI đạt |
| 6 | **V3** `rag_service` | V2 | 🔀 Merge |
| 7 | **V4** `prompts.py` + `llm_service.py` | ⏸ C4 (có khoá LLM) | 🔀 Merge |
| 8 | **V5** facade `ai_analysis.py` | V3, V4; ⏸ G4 đã merge | 🔀 Merge → ★ **M3** bàn giao cho backend |
| 9 | **V6** dữ liệu luật đủ (sửa chunker, script chunk → JSON) | C1, C2 | 🔀 Merge → nhắn Người Graph chạy lại `build_graph` |
| 10 | **V7** đánh giá truy xuất + ngưỡng | ⏸ G6 có ≥ 10 hợp đồng nhãn | 🔀 Merge |
| 11 | **C5** cập nhật tài liệu thiết kế | M3 | 🔀 Merge |

**Trong lúc chờ:** chờ review C0 → bắt đầu V1 trên nhánh riêng; chờ G3 → viết test V2 trước; chờ khoá
LLM → viết prompt + test với LLM giả cho V4; chờ G6 → làm V6; bất cứ lúc nào rảnh → soát chéo nhãn G6.

### Người Graph — làm theo đúng thứ tự

| Bước | Task | Cần chờ trước | Xong thì |
|---|---|---|---|
| 1 | **C3** sửa `test_rag.py` (bỏ `input()`), marker `integration` | — | 🔀 **Merge #1** (Người RAG/Vector review) |
| 2 | **G3** driver Neo4j khởi tạo khi cần | — | 🔀 Merge → nhắn Người RAG/Vector "làm V2 được rồi" |
| 3 | **G1** `graph_builder` đồng bộ với PostgreSQL | ⏸ C1 đã merge | 🔀 Merge |
| 4 | **C2** `build_graph.py` + `kiem_dong_bo.py` + ghim phiên bản | G1, C1 | 🔀 Merge → ★ **M1**: **cả hai** chạy `build_graph` trên máy mình, kiểm đồng bộ = 0 lệch |
| 5 | **G2** `entity_extractor` (dẫn chiếu chéo luật, gỡ xfail) | — | 🔀 Merge **trước** M2 |
| 6 | ★ **M2** ngồi chung ghép graph thật | V2 đã merge | — |
| 7 | **G4** `citation_service` | C0; ⏸ V1 đã merge | 🔀 Merge → nhắn Người RAG/Vector "làm V5 được rồi" |
| 8 | **G5** `clause_splitter` | ⏸ C4 (cho nhánh LLM) | 🔀 Merge → ★ **M3** |
| 9 | **G7** đánh giá đầu-cuối có LLM | ⏸ V5 đã merge; G6 | 🔀 Merge |

**G6 gán nhãn hợp đồng: bắt đầu từ ngày đầu, làm xen kẽ giữa các bước trên** (mỗi ngày 1–2 giờ).
🔀 Merge dần mỗi khi xong 5 hợp đồng — để V7 có dữ liệu đo sớm.
**Trong lúc chờ C1:** làm G3, G2, G6 (không phụ thuộc ai).

### Các lần phải ngồi chung

| Khi nào | Làm gì |
|---|---|
| Sau khi C2 merge (M1) | Mỗi người chạy `python -m app.rag.build_graph` → `kiem_dong_bo.py` báo 0 lệch, so số node/số Điều hai máy |
| Sau khi V2, G2, C2 merge (M2) | Ghép graph thật trên **một máy**, chạy Bài kiểm thử 3–4, thử tắt Neo4j |
| Sau khi V5, G5 merge (M3) | Bàn giao cho người làm backend |
| Cuối tuần 4 (M4) | Đọc kết quả V7 + G7, chia nhau sửa lỗi |

### Tóm tắt theo tuần

```
Tuần 1:  Vector: C0 🔀 → C1 🔀 → V1 🔀 → bắt đầu V2      Graph: C3 🔀 → G3 🔀 → G1 🔀 → C2 🔀 · G6 xen kẽ
         ★ M1 cuối tuần (cả hai build_graph, 0 lệch)
Tuần 2:  Vector: V2 🔀 → ★M2 → V3 🔀 → V4 🔀              Graph: G2 🔀 → ★M2 → G4 🔀 · G6
Tuần 3:  Vector: V5 🔀 → ★M3 → bắt đầu V6                 Graph: G5 🔀 → ★M3 · G6
Tuần 4:  Vector: V6 🔀 → V7 🔀 → C5 🔀 → sửa lỗi           Graph: G6 xong → G7 🔀 → sửa lỗi   ★ M4
```

---

## 0B. VAI TRÒ TỪNG FILE VÀ TỪNG TASK — LÀM ĐỂ ĐƯỢC GÌ

> Mỗi task: **file nào + file đó có vai trò gì** · **làm task được gì cho dự án** · **không làm thì hỏng gì**.

### Giai đoạn 1 — Nền móng: hai người nói chung một "ngôn ngữ", dữ liệu mọi máy giống nhau

| Task | File và vai trò của file | Làm task được gì | Không làm thì |
|---|---|---|---|
| **C0** Hợp đồng giao diện | `rag/types.py`: hình dạng dữ liệu truyền giữa Vector, Graph, Hybrid (vd "Điều luật kèm ngữ cảnh" gồm `source_id`, tên luật, số Điều, nội dung, lấy từ vector hay graph). `schemas/llm.py`: khuôn JSON LLM phải trả + khuôn kết quả giao backend | Hai người viết riêng mà ghép vào là khớp; sai tên trường → test báo ngay | Mỗi người hiểu một kiểu (đã xảy ra: kế hoạch ghi `tim_dan_chieu`, code là `extract_entities`) |
| **C3** Sửa test | `tests/test_rag.py`: test ghép vector + graph. `pyproject.toml`: cấu hình pytest | `pytest` chạy được trên mọi máy, kể cả không bật Docker; test cần Neo4j tách riêng (`integration`) | `pytest tests` đang **dừng ngay** vì `input()` → không ai chạy được bộ test trước khi merge |
| **C1** `chunk_id` cố định | `data/scripts/load_laws.py`: nạp luật từ JSON vào PostgreSQL | Cùng một Điều luôn cùng một mã, ở mọi máy, mọi lần nạp → FAISS, Neo4j, nhãn đánh giá không trỏ vào mã chết | Thêm/sửa luật là Neo4j giữ node cũ, graph trả mã không tồn tại — **lỗi gốc** làm Vector và Graph lệch nhau |
| **G1** Graph đồng bộ | `rag/graph_builder.py`: dựng đồ thị Neo4j (node Điều/Chương/Bộ luật + quan hệ dẫn chiếu) từ PostgreSQL | Neo4j luôn đúng với database: xoá Điều cũ, cập nhật tiêu đề, xoá dẫn chiếu cũ | Đồ thị tích tụ node "mồ côi", mở rộng ra Điều không còn tồn tại |
| **G3** Kết nối Neo4j khi cần | `rag/graph_search.py`: tìm Điều liên quan qua quan hệ dẫn chiếu. `graph_builder.py` | Import không tự mở kết nối → test dùng được hàm giả, đóng kết nối gọn khi tắt server | `hybrid_search` và mọi test import nó bị gắn chặt vào Neo4j thật |
| **C2** 1 lệnh dựng + kiểm đồng bộ | `rag/build_graph.py`: 1 lệnh nạp luật → dựng FAISS → dựng Neo4j, đúng thứ tự. `data/scripts/kiem_dong_bo.py`: so `chunk_id` ở 3 kho, in số lệch + môi trường. `requirements.txt`: ghim phiên bản | Cài máy mới/server/demo chỉ 1 lệnh; lỗi "máy tôi chạy được, máy bạn không" bị phát hiện ngay | Như hiện tại: Neo4j máy Người Vector 0 node mà không ai biết |

### Giai đoạn 2 — Ghép Vector + Graph: gõ 1 điều khoản → danh sách Điều từ cả vector lẫn graph

| Task | File và vai trò của file | Làm task được gì | Không làm thì |
|---|---|---|---|
| **V1** Lấy Điều theo mã | `repositories/legal_repository.py`: chỗ duy nhất đọc nội dung luật từ PostgreSQL | Biến **mã** (thứ FAISS/Neo4j trả) thành **nội dung + tên luật** để đưa LLM và hiển thị | Có mã mà không có chữ → LLM không có gì để đọc |
| **G2** Sửa trích dẫn chéo | `rag/entity_extractor.py`: regex tìm "theo Điều N" trong nội dung để tạo quan hệ dẫn chiếu | Đồ thị chỉ nối dẫn chiếu đúng trong cùng bộ luật; bắt được "các Điều 24, 25 và 26" | "Điều 328 của Bộ luật Tố tụng hình sự" có thể bị nối nhầm sang Điều 328 của bộ luật đang xét |
| **V2** Hybrid search | `rag/hybrid_search.py`: **trái tim GraphRAG** — gộp vector + graph, ưu tiên graph, bỏ trùng, tối đa 8 Điều; Neo4j lỗi vẫn chạy bằng vector (van an toàn) | LLM nhận đủ căn cứ: Điều gần nghĩa + Điều được dẫn chiếu — **điểm khác biệt của đề tài** so với chatbot thường | Vector và Graph là hai thứ rời nhau, không ai dùng được |
| **M2** Ghép chung | — | Chứng minh chạy thật: Bài 3 (vector ra Điều 25, graph bổ sung Điều 24), Bài 4 (không vượt 8 Điều). Đây là **mốc đang trễ** với Leader | — |

### Giai đoạn 3 — LLM + API cho backend: backend gọi 2 hàm là có kết quả hoàn chỉnh

| Task | File và vai trò của file | Làm task được gì | Không làm thì |
|---|---|---|---|
| **C4** Chốt LLM | `.env` mỗi máy (không lên Git) | Có khoá + model để thử thật, đo thời gian và chi phí | V4, G5 không chạy được |
| **V3** `rag_service` | `services/rag_service.py`: cầu nối Phân tích → Tìm luật; đổi loại hợp đồng → loại luật; nạp chỉ mục + model **1 lần** khi khởi động | Mỗi điều khoản không phải nạp lại model (~10 giây) → hợp đồng 20 điều khoản không chậm vô lý | Mỗi điều khoản chờ nạp model |
| **V4** Prompt + gọi LLM | `rag/prompts.py`: câu lệnh gửi LLM ("chỉ dùng Điều được đưa, chỉ chọn mã, trả JSON"). `services/llm_service.py`: gọi LLM, kiểm khuôn JSON, thử lại, xử lý lỗi mạng/hết hạn | LLM đánh giá rủi ro dựa trên luật thật; lỗi LLM báo đúng cách để app hiện "thử lại" | Không có "luật sư" → không có kết luận rủi ro |
| **G4** Kiểm chứng trích dẫn | `services/citation_service.py`: bỏ mã luật LLM tự bịa; tên luật, số Điều, nội dung luôn lấy từ database | **Lớp chống bịa quan trọng nhất** (spec mục 9) — người dùng không bao giờ thấy Điều luật không có thật | Sản phẩm pháp lý trích dẫn sai — rủi ro lớn nhất của đề tài |
| **G5** Tách điều khoản | `services/clause_splitter.py`: cắt hợp đồng thành điều khoản bằng regex; không nhận ra cấu trúc thì nhờ LLM | Bước đầu tiên của phân tích chạy đúng | Tách sai thì mọi bước sau đều sai |
| **V5** Facade | `services/ai_analysis.py`: **cửa duy nhất** backend cần biết — ghép tìm luật → (ngưỡng) → LLM → kiểm chứng | Backend không cần hiểu FAISS/Neo4j/prompt, chỉ gọi 1 hàm; phần AI sửa bên trong thoải mái mà backend không phải đổi | Backend tự ghép 5 module → dễ sai, hai bên phụ thuộc chằng chịt |

### Giai đoạn 4 — Dữ liệu đủ + đo độ chính xác: có con số để bảo vệ

| Task | File và vai trò của file | Làm task được gì | Không làm thì |
|---|---|---|---|
| **G6** Gán nhãn hợp đồng | `data/evaluation/contracts/` (hợp đồng mẫu), `data/evaluation/labels/` (đáp án: điều khoản nào ứng Điều nào, rủi ro gì) | Là **thước đo** của cả hệ thống | Hội đồng hỏi "đúng bao nhiêu %" mà không trả lời được |
| **V6** Dữ liệu luật đủ | `rag/chunker.py`: cắt văn bản luật thô thành Điều. `data/scripts/chunk_to_json.py`: văn bản thô → JSON, tự kiểm lỗi. `data/laws/*.json`: kho luật | Thêm Điều về kỷ luật, làm thêm giờ, đặt cọc, phạt vi phạm… → nhiều loại điều khoản có căn cứ; nạp nhanh, không gõ tay | Thư viện thiếu sách — hệ thống chạy đúng mà vẫn không có căn cứ |
| **V7** Đánh giá tìm luật + ngưỡng | `data/scripts/danh_gia_truy_xuat.py`: đo recall "chỉ vector" vs "vector + graph". `RAG_MIN_SCORE` trong config | **Chứng minh graph có ích bằng số** (luận điểm chính của đề tài); hệ thống biết nói "không đủ căn cứ" thay vì đưa Điều không liên quan, không tốn tiền gọi LLM vô ích | Không có bằng chứng graph giúp gì |
| **G7** Đánh giá đầu-cuối | `data/scripts/danh_gia_dau_cuoi.py` | Đo **kết quả người dùng thấy thật** (recall, cảnh báo sai, thời gian, chi phí); phân loại lỗi do tìm luật hay do LLM → sửa đúng chỗ, đúng người | Sửa mò, không biết lỗi nằm ở đâu |
| **C5** Cập nhật tài liệu | `GRAPHRAG_SPEC.md`, `DATABASE_ERD_LexGuardAI.md`, `backend/data/README.md` | Tài liệu khớp code; viết báo cáo cuối kỳ dễ; người chấm và người mới hiểu đúng | Tài liệu nói một đằng, code chạy một nẻo |

### Tóm tắt một dòng cho mỗi nhóm

| Nhóm task | Lợi ích cho dự án |
|---|---|
| C0, C3, C1, G1, G3, C2 | Hai người **ghép được** và **dữ liệu không lệch** |
| V1, G2, V2, M2 | Có **GraphRAG thật**: tìm luật theo nghĩa + theo dẫn chiếu |
| C4, V3, V4, G4, G5, V5 | Có **sản phẩm**: backend gọi 2 hàm, kết quả có trích dẫn đã kiểm chứng |
| G6, V6, V7, G7, C5 | Có **bằng chứng**: con số recall, so sánh vector vs graph, tài liệu khớp code |

Ba nhóm đầu làm hệ thống **chạy được**; nhóm cuối làm hệ thống **chứng minh được là tốt** — phần quyết định
điểm khi bảo vệ.

---

## 1. TRẠNG THÁI REPO ĐẦU KẾ HOẠCH (kiểm thật 16/10)

| Đã có, dùng được ngay | Còn thiếu — việc của kế hoạch này |
|---|---|
| 56 Điều trong PostgreSQL (45 lao động + 11 dân sự thuê tài sản) | Điều lao động còn thiếu; Điều dân sự chung (đặt cọc, phạt vi phạm, chấm dứt) |
| `vector_store.py`: lưu/nạp chỉ mục + dấu vân tay, `search(query, k, law_type)`, Qwen3; 20 test | — |
| `entity_extractor.extract_entities()`, `graph_builder.build_graph()`, `graph_search.tim_lien_quan()` + test | `chunk_id` đổi mỗi lần nạp lại → Neo4j giữ node cũ; dẫn chiếu chéo luật; 3 test `xfail` |
| `rag/config.py`: `CONTRACT_TYPE_TO_LAW_TYPES` | `rag/types.py`, `schemas/llm.py` (hợp đồng giao diện) — **trống** |
| `tests/test_rag.py` (thử tay) | Gọi `input()` lúc import → `pytest tests` hỏng |
| `data/scripts/test_llm_connection.py` | `prompts.py`, `llm_service.py`, `citation_service.py`, `clause_splitter.py` — **trống** |
| — | `hybrid_search.py`, `legal_repository.py`, `rag_service.py`, `build_graph.py` — **trống** |
| 37 câu hỏi lao động (`rag_queries_week1.json`) | `data/evaluation/contracts/` **trống** — chưa có hợp đồng gán nhãn |

---

## 2. MỐC — MERGE THEO MỐC, KHÔNG MERGE DỒN CUỐI KỲ

| Hạn | Mốc | Gồm task | Chạy được nghĩa là |
|---|---|---|---|
| **18/10** | **M0** — Hợp đồng giao diện | C0, C3 | Cả hai import cùng kiểu dữ liệu; `pytest -m "not integration"` xanh trên mọi máy, không cần Docker |
| **23/10** | **M1** — Dữ liệu ổn định | C1, G1, G3, C2 | 1 lệnh dựng PostgreSQL → FAISS → Neo4j; kiểm đồng bộ 3 kho = 0 lệch trên **cả hai máy** |
| **28/10** | **M2** — Hybrid Search CLI | V1, V2, G2 + ghép chung | Gõ 1 điều khoản → danh sách Điều, mỗi dòng ghi `vector`/`graph`, ≤ 8 Điều |
| **06/11** | **M3** — API AI cho backend | C4, V3, V4, G4, G5, V5 | `phan_tich_dieu_khoan()` chạy đầu-cuối với LLM thật; bàn giao cho backend |
| **13/11** | **M4** — Số liệu bảo vệ | G6, V6, V7, G7, C5 | Bảng recall vector / vector+graph; ngưỡng "không đủ căn cứ"; đạt hoặc gần recall ≥ 80% |

> ⚠️ Mốc Hybrid Search CLI gốc là 13/10 (`HUONG_DAN_THUC_HIEN_LexGuardAI.md`) — **đã trễ**. M2 = 28/10 là
> hạn mới, cần báo Leader.

---

## 3. VẤN ĐỀ CẦN CHỐT TRƯỚC KHI CODE — `chunk_id` TẤT ĐỊNH

Đây là quyết định quan trọng nhất của kế hoạch (lỗi L1). Hiện `load_laws.py` **xoá rồi tạo lại** Điều,
UUID do database sinh ngẫu nhiên → **mỗi lần nạp lại, `chunk_id` đổi hết** → FAISS tự sửa được (dấu vân
tay), nhưng Neo4j giữ node cũ, nhãn đánh giá và log trỏ vào mã chết.

**Quyết định:** `chunk_id = uuid5(NAMESPACE_LEXGUARD, f"{version}|{article_number}")` — cùng một Điều luôn
có cùng một mã, ở mọi máy, mọi lần nạp. `legal_documents.id = uuid5(NAMESPACE_LEXGUARD, version)`.
Không cần migration (cột `id` vẫn là UUID, chỉ là ta tự đưa giá trị thay vì để DB sinh).

**Phải kiểm trước khi làm C1:** khoá ngoại `clause_citations.legal_chunk_id → legal_chunks.id` có
`ON DELETE` gì (xem migration `alembic/versions/4a07ef75ee7d_*.py`). Nếu là `CASCADE`, xoá một Điều sẽ
xoá cả trích dẫn trong các phiên phân tích — với upsert thì chỉ Điều **bị bỏ khỏi JSON** mới bị xoá, nên
chấp nhận được; nếu là `RESTRICT` thì phải xử lý (báo Leader).

**Lần nạp đầu tiên sau C1** sẽ đổi mã một lần cuối (từ ngẫu nhiên sang tất định) — báo nhau, chạy C2.

---

## 4. HAI TRACK — AI TRỌNG TÂM Ở ĐÂU

```
                        C0 hợp đồng giao diện ── C3 sửa test_rag      (M0)
                                   │
NGƯỜI RAG/VECTOR                   │                    NGƯỜI GRAPH
  C1 chunk_id tất định ────────────┼─────────────▶ G1 graph_builder đồng bộ
                                   │                G3 driver Neo4j lười
                                   │                C2 build_graph 1 lệnh + kiểm đồng bộ   (M1)
  V1 legal_repository              │                G2 dẫn chiếu chéo luật
  V2 hybrid_search ◀──── ghép chung trên 1 máy ────▶ (tim_lien_quan thật)                  (M2)
  V3 rag_service                   │                G4 citation_service (kiểm chứng)
  V4 prompts + llm_service ◀─── C4 khoá LLM ───────▶ G5 clause_splitter
  V5 facade ai_analysis ──── bàn giao backend ─────                                        (M3)
  V6 dữ liệu luật đủ               │                G6 gán nhãn hợp đồng (BẮT ĐẦU TỪ TUẦN 1)
  V7 đánh giá truy xuất + ngưỡng   │                G7 đánh giá đầu-cuối có LLM
                    C5 cập nhật tài liệu thiết kế                                           (M4)
```

**Vì sao chia như vậy:** Người RAG/Vector giữ toàn bộ đường đi **điều khoản → luật → LLM** (vì
`vector_store`, `hybrid_search`, prompt dùng chung một ngữ cảnh). Người Graph giữ phần **dữ liệu đồ thị,
kiểm chứng, tách điều khoản và nhãn** — các việc có đầu vào/đầu ra rõ, làm độc lập được. Gán nhãn (G6) là
việc nặng nhất và hay bị dồn cuối — **bắt đầu ngay tuần 1**, xen giữa các task khác.

---

## 5. BẢNG PHÂN CÔNG TỔNG QUAN

**Sở hữu file** — chỉ chủ sở hữu sửa; người kia muốn sửa → nhắn trước hoặc góp ý trong PR:

| Người RAG/Vector | Người Graph | Chung (1 người viết, người kia **bắt buộc** review) |
|---|---|---|
| `rag/vector_store.py`, `rag/chunker.py`, `rag/hybrid_search.py`, `rag/prompts.py`, `repositories/legal_repository.py`, `services/rag_service.py`, `services/llm_service.py`, `services/ai_analysis.py`, `data/scripts/load_laws.py`, `data/scripts/test_embedding.py`, `data/laws/*` | `rag/entity_extractor.py`, `rag/graph_builder.py`, `rag/graph_search.py`, `rag/build_graph.py`, `services/citation_service.py`, `services/clause_splitter.py`, `data/scripts/kiem_dong_bo.py`, `data/evaluation/*` | `rag/types.py`, `rag/config.py`, `schemas/llm.py`, `tests/test_rag.py`, `pyproject.toml`, `requirements.txt` |

| # | Task | Giờ | Ai | Chặn bởi |
|---|---|---|---|---|
| C0 | Hợp đồng giao diện (`types.py`, `schemas/llm.py`) | 2h | V viết, G review | — |
| C3 | Sửa `test_rag.py`, marker `integration` | 2h | G viết, V review | — |
| C1 | `chunk_id` tất định + upsert trong `load_laws.py` | 4h | V | C0 |
| G1 | `graph_builder` đồng bộ với PostgreSQL | 3h | G | C1 |
| G3 | Driver Neo4j khởi tạo khi cần | 1h | G | — |
| C2 | `build_graph.py` 1 lệnh + `kiem_dong_bo.py` + ghim phiên bản | 4h | G viết, V review | C1, G1 |
| V1 | `legal_repository`: lấy Điều theo `chunk_id` | 2h | V | C0 |
| G2 | `entity_extractor`: dẫn chiếu chéo luật, danh sách Điều, gỡ xfail | 3h | G | — |
| V2 | `hybrid_search.py` + 4 ca test | 6h | V | C0, V1, G3 |
| M2 | Ghép chung, Bài kiểm thử 3–4, CLI | 2h | Cả hai | V2, G2, C2 |
| C4 | Chốt LLM (khoá, model, chi phí) | 1h | Cả hai + Leader | — |
| V3 | `rag_service`: `khoi_dong()`, `lay_legal_context()` | 2h | V | V2 |
| V4 | `prompts.py` + `llm_service.py` | 6h | V | C0, C4 |
| G4 | `citation_service`: kiểm chứng trích dẫn | 4h | G | C0, V1 |
| G5 | `clause_splitter`: regex + LLM dự phòng | 5h | G | C4 |
| V5 | Facade `ai_analysis.py` + bàn giao backend | 3h | V | V3, V4, G4 |
| G6 | Gán nhãn 15–20 hợp đồng | 15–20h | G (+ V soát chéo 2h) | — |
| V6 | Dữ liệu luật đủ (script chunk → JSON, sửa chunker) | 12–15h | V | C1, C2 |
| V7 | Đánh giá truy xuất + ngưỡng điểm | 6h | V | V2, G6 |
| G7 | Đánh giá đầu-cuối có LLM + phân tích lỗi | 5h | G | V5, G6 |
| C5 | Cập nhật tài liệu thiết kế | 2h | V viết, G review | M3 |
| — | Đệm / vòng sửa M4 | còn lại | Cả hai | — |
| **Tổng Người RAG/Vector** | | **~48–52h** | | |
| **Tổng Người Graph** | | **~44–50h** | | |

> Giờ là **ước lượng**, chưa kiểm chứng. Vượt quá 20% ở task nào → báo nhau ngay, đừng để tới mốc.

---

## 6. CHUNG — CHI TIẾT TỪNG TASK

### C0 — Hợp đồng giao diện · 2h *(làm đầu tiên, merge trước mọi thứ)*

**Vì sao cần:** lỗi L3 — tên hàm và định dạng trả về giữa hai bên đang chỉ thống nhất bằng lời
(kế hoạch ghi `tim_dan_chieu`, code là `extract_entities`; spec 5.4 thiếu tên luật dù đã có 2 bộ luật).
Đóng băng giao diện bằng code thì sai lệch bị phát hiện ngay khi chạy test, không phải lúc ghép.

**Đọc trước:** `GRAPHRAG_SPEC.md` mục 5.2, 5.4; `API_CONTRACT_LexGuardAI.md` Phụ lục A.1, A.5.

**Làm ở file:** `backend/app/rag/types.py` (mới), `backend/app/schemas/llm.py` (đang trống)

**Cách làm:**
1. `rag/types.py`:
   - `VectorHit(TypedDict)`: `chunk_id: str`, `score: float`
   - `GraphHit(TypedDict)`: `chunk_id`, `article_number`, `loai_quan_he` — **đúng khoá** mà
     `graph_search.tim_lien_quan()` đang trả
   - `LegalContextItem(BaseModel)`: `source_id`, `law` (tên bộ luật), `law_type`, `article`, `title`,
     `content`, `retrieval_method: Literal["vector", "graph"]`, `via_relation: str | None`,
     `expanded_from: str | None`, `score: float`
2. `schemas/llm.py`:
   - `LLMClauseOutput`: **đúng** Phụ lục A.1 (`assessment_status`, `risk_level`, `is_violation`,
     `reason`, `confidence`, `citations: [{source_id}]`), có validator ràng buộc
     "INSUFFICIENT_EVIDENCE ⇒ risk/violation/confidence = null, citations rỗng"
   - `TrichDanDaKiemChung`: `legal_chunk_id`, `law`, `article`, `quote`
   - `KetQuaDieuKhoan`: các cột của `analysis_clauses` + `citations: list[TrichDanDaKiemChung]` +
     `retrieval_debug: list[dict]` (chỉ để log/đánh giá)
   - `DieuKhoan`: `clause_no: int | None`, `content: str`
3. Test nhỏ: `vector_store.search` trả đúng kiểu `VectorHit`; `tim_lien_quan` (với Neo4j giả) trả đủ khoá
   `GraphHit`; `LLMClauseOutput` từ chối JSON vi phạm ràng buộc.

**Checklist:**
- [ ] Cả hai người đã đọc và đồng ý từng tên trường
- [ ] Test kiểu dữ liệu xanh
- [ ] Merge vào `main` **trước** khi bắt đầu V1, V2, G4

✅ **Xong khi:** mọi task sau import kiểu từ đây, không tự định nghĩa lại.

---

### C3 — Sửa `test_rag.py`, phân loại test `integration` · 2h

**Vì sao cần:** lỗi L7 — `test_rag.py` gọi `input()` ngay khi import → `pytest tests` dừng với
`OSError: reading from stdin while output is captured`, không test nào chạy được. Máy không bật Docker
cũng không chạy được test cần Neo4j.

**Làm ở file:** `backend/tests/test_rag.py`, `backend/tests/test_graph_search.py`, `backend/pyproject.toml`

**Cách làm:**
1. Bỏ `input()`; đọc câu hỏi từ biến môi trường (`RAG_TEST_QUERY`, `RAG_TEST_VECTOR`,
   `RAG_TEST_GRAPH`) với giá trị mặc định như hiện tại.
2. Gọi `vector_store.search(QUERY, k=3, law_type="labor")` — đúng như khi chạy thật.
3. Khai báo marker trong `pyproject.toml` (`[tool.pytest.ini_options] markers = ["integration: cần
   Docker/Neo4j/model thật"]`); đánh dấu `test_rag.py`, `test_graph_search.py` là `integration`.

**Checklist:**
- [ ] `pytest -m "not integration"` xanh trên máy **tắt Docker**
- [ ] `pytest -m integration -s` vẫn chạy được như cũ khi Docker bật

✅ **Xong khi:** `pytest tests` không còn dừng ở bước nạp test.

---

### C2 — `build_graph.py` một lệnh + kiểm đồng bộ 3 kho + ghim phiên bản · 4h *(sau C1, G1)*

**Vì sao cần:** lỗi L2 — Neo4j trên máy Người Vector đang **0 node**, mỗi máy một model, không có cách
biết PostgreSQL / FAISS / Neo4j có khớp nhau không. Lỗi L9 — Qwen3 cần `transformers>=4.51`, bộ lọc cần
`faiss>=1.7.3` nhưng `requirements.txt` chưa ghim.

**Làm ở file:** `backend/app/rag/build_graph.py`, `data/scripts/kiem_dong_bo.py` (mới), `backend/requirements.txt`

**Cách làm:**
1. `build_graph.py` — `main()` chạy **đúng thứ tự**: `load_laws()` cho **mọi** `data/laws/*.json` →
   `vector_store.build_index()` → `graph_builder.build_graph()` → gọi kiểm đồng bộ. Chạy:
   `python -m app.rag.build_graph`.
2. `kiem_dong_bo.py` in:
   - tập `chunk_id` ở PostgreSQL, ở chỉ mục FAISS (`vector_store._chunk_ids` sau `build_index()`), ở Neo4j
     (`MATCH (a:Article) RETURN a.chunk_id`) → số **thiếu/thừa** ở từng nơi
   - môi trường: `EMBEDDING_MODEL`, phiên bản `torch`/`faiss`/`transformers`/`sentence-transformers`,
     có CUDA không, Docker/PostgreSQL/Neo4j có kết nối được không
   - thoát mã khác 0 nếu có lệch
3. Ghim `transformers>=4.51`, `sentence-transformers>=3`, `faiss-cpu>=1.7.3` trong `requirements.txt`.

**Checklist:**
- [ ] Máy trống (xoá Neo4j, xoá `backend/data/faiss.index.*`) → 1 lệnh → kiểm đồng bộ 0 lệch
- [ ] Chạy lần 2 → vẫn 0 lệch, FAISS "loaded", Neo4j không đổi số node
- [ ] **Cả hai máy** chạy được và cùng ra số node/số Điều

✅ **Xong khi:** "máy tôi chạy được, máy bạn không" bị phát hiện bằng 1 lệnh.

---

### M2 — Ghép Vector + Graph trên cùng một máy · 2h *(cả hai ngồi chung, sau V2, G2, C2)*

**Đọc:** `GRAPHRAG_SPEC.md` mục 7, Bài 3 và Bài 4.

**Làm gì:**
1. Trên **một máy**: `python -m app.rag.build_graph` → kiểm đồng bộ 0 lệch.
2. CLI: `python -m app.rag.hybrid_search "Thời gian thử việc 90 ngày" --contract-type labor` → in bảng
   `Điều | luật | retrieval_method | via_relation | score`.
3. Bài kiểm thử 3: có Điều 25 (`vector`) **và** Điều 24 (`graph`, qua `REFERENCES`).
4. Bài kiểm thử 4: điều khoản chung chung → số kết quả ≤ `RAG_MAX_CONTEXT` (8).
5. Tắt Neo4j (`docker compose stop neo4j`) → chạy lại → vẫn ra kết quả **chỉ từ vector**, có log cảnh báo.

**Checklist:**
- [ ] Bài 3 đạt, ghi lại kết quả cụ thể (không chỉ "đạt")
- [ ] Bài 4 đạt
- [ ] Van an toàn hoạt động khi tắt Neo4j
- [ ] `test_rag.py` (integration) xanh

✅ **Xong khi:** mốc Hybrid Search CLI đạt — báo Leader.

---

### C4 — Chốt cấu hình LLM · 1h *(cả hai + Leader, càng sớm càng tốt)*

**Vì sao cần:** `LLM_API_KEY` trong `.env` đang trống, `LLM_MODEL` chưa đặt → không thử được prompt, không
đo được thời gian/chi phí. V4, G5 bị chặn bởi task này.

**Làm gì:** Leader cấp khoá + chốt `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL` (nếu dùng cổng trung gian),
mức chi phí tối đa; mỗi người điền `.env` (không commit) và chạy `test_llm_connection.py` thành công.

**Checklist:**
- [ ] `test_llm_connection.py` trả OK trên cả hai máy
- [ ] Ghi tên model LLM vào `LOG`/mô tả PR (không ghi khoá)

---

### C5 — Cập nhật tài liệu thiết kế · 2h *(sau M3)*

**Làm ở file:** `docs/thiet-ke/GRAPHRAG_SPEC.md`, `DATABASE_ERD_LexGuardAI.md`, `backend/data/README.md`

**Nội dung:** bộ lọc `law_type`; `chunk_id` tất định; model Qwen3 + lý do (số liệu); `LegalContextItem` có
tên luật (spec 5.4); ngưỡng "không đủ căn cứ"; lệnh `build_graph.py` + kiểm đồng bộ.

✅ **Xong khi:** người mới đọc tài liệu thiết kế khớp với code đang chạy.

---

## 7. NGƯỜI RAG/VECTOR — CHI TIẾT TỪNG TASK

### C1 — `chunk_id` tất định + upsert · 4h *(sau C0)*

**Vì sao cần:** lỗi L1 (mục 3). Sửa tận gốc nguyên nhân khiến Neo4j và FAISS lệch nhau.

**Làm ở file:** `data/scripts/load_laws.py`

**Cách làm:**
1. Khai báo `NAMESPACE_LEXGUARD = uuid.UUID("<một UUID cố định, sinh 1 lần rồi ghi cứng>")`.
2. `legal_documents.id = uuid5(NS, version)`; mỗi Điều `id = uuid5(NS, f"{version}|{article_number}")`.
3. Thay "xoá cả bộ luật rồi tạo lại" bằng **upsert**: Điều đã có → cập nhật `chapter`, `title`,
   `content`; Điều mới → thêm; Điều có trong DB nhưng **không còn trong JSON** → xoá riêng Điều đó.
   Dùng `INSERT ... ON CONFLICT (id) DO UPDATE` của PostgreSQL (SQLAlchemy `postgresql.insert`).
4. Vẫn chạy trong 1 transaction; lỗi → `rollback`.
5. In tóm tắt: thêm N, cập nhật M, xoá K.

**Checklist:**
- [ ] Đã kiểm `ON DELETE` của `clause_citations.legal_chunk_id` (mục 3)
- [ ] Nạp 2 lần liên tiếp → cùng tập `chunk_id`, thêm 0 / cập nhật 0 / xoá 0
- [ ] Sửa 1 chữ trong 1 Điều → chỉ Điều đó "cập nhật", `chunk_id` giữ nguyên
- [ ] Hai máy nạp cùng file JSON → **cùng** `chunk_id`
- [ ] Test (dùng DB thật → đánh dấu `integration`)

✅ **Xong khi:** `chunk_id` không bao giờ đổi trừ khi Điều bị đổi số hoặc đổi bộ luật. Báo Người Graph
chạy lại G1/C2.

---

### V1 — `legal_repository`: lấy Điều theo danh sách `chunk_id` · 2h *(sau C0)*

**Vì sao cần:** FAISS và Neo4j chỉ trả **mã**. Hybrid search giai đoạn 4 và kiểm chứng trích dẫn cần
**nội dung + tên luật** để đưa LLM và điền `clause_citations`.

**Làm ở file:** `backend/app/repositories/legal_repository.py`, `backend/tests/test_legal_repository.py`

**Cách làm:** `lay_dieu_theo_ids(ids: list[str]) -> dict[str, dict]` — **1 truy vấn** `legal_chunks JOIN
legal_documents WHERE id IN (...)`, trả `{chunk_id: {law, law_type, article_number, title, content}}`.
Mã không tồn tại → không có trong kết quả (người gọi tự bỏ).

**Checklist:**
- [ ] 1 truy vấn cho cả danh sách (không lặp N lần)
- [ ] Mã lạ bị bỏ qua, không lỗi
- [ ] Có `law` (tên bộ luật) — tránh nhầm "Điều 25" giữa 2 luật (lỗi L8)

---

### V2 — `hybrid_search.py` · 6h *(sau C0, V1, G3)*

**Vì sao cần:** chỗ ghép duy nhất giữa Vector và Graph — trái tim của GraphRAG.

**Đọc kỹ:** `GRAPHRAG_SPEC.md` mục 5.2 (giả mã — bám từng bước), 5.3 (vì sao graph ưu tiên), mục 8 (van
an toàn — bắt buộc).

**Làm ở file:** `backend/app/rag/hybrid_search.py`, `backend/tests/test_hybrid_search.py`

**Cách làm:** `hybrid_search(clause: str, law_types: list[str], dung_graph: bool = True) -> list[LegalContextItem]`
1. **Vector:** `vector_store.search(clause, k=RAG_VECTOR_TOP_K, law_type=law_types)` → `rank_group = 2`.
2. **Graph (nếu `dung_graph`):** với mỗi kết quả vector, `graph_search.tim_lien_quan(chunk_id,
   RAG_GRAPH_PER_NODE)` trong `try/except Exception` → lỗi thì `logger.warning` và **tiếp tục chỉ với
   vector**. Mỗi node mới: `rank_group = 1`, `score` kế thừa node gốc, `via_relation`, `expanded_from`.
3. **Gộp:** khử trùng theo `chunk_id` (vector thấy trước giữ bản vector — đúng spec), sắp
   `(rank_group tăng, score giảm)`, cắt `RAG_MAX_CONTEXT`.
4. **Nội dung:** `legal_repository.lay_dieu_theo_ids()`; `chunk_id` không còn trong DB → bỏ + cảnh báo
   (dấu hiệu chưa chạy C2).
5. **CLI** (`if __name__ == "__main__"`): đối số câu hỏi + `--contract-type` → in bảng (dùng ở M2).
6. Tham số `dung_graph=False` để V7 đo "chỉ vector".

**Checklist (test với `search`, `tim_lien_quan`, `lay_dieu_theo_ids` giả — không cần Docker):**
- [ ] `tim_lien_quan` ném lỗi → vẫn trả kết quả vector, có cảnh báo
- [ ] Graph đứng **trước** vector
- [ ] Không bao giờ vượt `RAG_MAX_CONTEXT`
- [ ] Graph mở rộng ra Điều vector đã có → không trùng
- [ ] Mỗi phần tử đúng kiểu `LegalContextItem`, có `law`

✅ **Xong khi:** 5 test xanh; sẵn sàng ghép M2.

---

### V3 — `rag_service`: cầu nối Analysis → GraphRAG · 2h *(sau V2)*

**Làm ở file:** `backend/app/services/rag_service.py`

**Cách làm:**
- `khoi_dong() -> None`: `vector_store.build_index()` + nạp model (gọi `search` thử 1 lần) — **chỉ gọi 1
  lần khi worker/server khởi động**, không gọi trong vòng lặp điều khoản.
- `lay_legal_context(clause, contract_type) -> list[LegalContextItem]`: tra
  `CONTRACT_TYPE_TO_LAW_TYPES[contract_type]` (không có → `ValueError`) → `hybrid_search`.

**Checklist:**
- [ ] Gọi `lay_legal_context` 2 lần liên tiếp → lần 2 không nạp lại model (đo thời gian)
- [ ] `contract_type` lạ → báo lỗi rõ

---

### V4 — `prompts.py` + `llm_service.py` · 6h *(sau C0, C4)*

**Đọc kỹ:** `API_CONTRACT_LexGuardAI.md` Phụ lục A.1 (schema), A.5 (checklist mọi lời gọi LLM), mục 4
(`failed` → `LLM_SERVICE_UNAVAILABLE`). Xem cách gọi đã chạy được trong `data/scripts/test_llm_connection.py`.

**Làm ở file:** `backend/app/rag/prompts.py`, `backend/app/services/llm_service.py`,
`backend/tests/test_llm_service.py`

**Cách làm:**
1. `prompts.py`: prompt phân tích điều khoản — vai trò, luật chơi: **chỉ dùng `legal_context` được
   đưa**, chỉ **chọn** `source_id` có trong danh sách, không tự viết số Điều/tên luật, không đủ căn cứ →
   `INSUFFICIENT_EVIDENCE`, trả **JSON thuần** đúng khuôn A.1. Phần dữ liệu: điều khoản + danh sách
   `[source_id] Điều N (tên luật): nội dung`.
2. `llm_service.danh_gia_dieu_khoan(clause, legal_context) -> LLMClauseOutput`:
   - `temperature = LLM_TEMPERATURE` (thấp), timeout `LLM_TIMEOUT_SECONDS`
   - parse + validate bằng `LLMClauseOutput`; sai khuôn → **thử lại 1 lần** kèm thông báo lỗi; vẫn sai →
     `LLMUnavailableError`
   - mạng lỗi / hết hạn chờ / 429 / 5xx → `LLMUnavailableError` (định nghĩa trong file này)
   - phần gọi HTTP/SDK tách thành 1 hàm nhỏ để test thay bằng LLM giả
3. Ghi log: thời gian gọi, số token (nếu có) — để ước lượng chi phí.

**Checklist (test với LLM giả):**
- [ ] JSON đúng khuôn → trả `LLMClauseOutput`
- [ ] Sai khuôn lần 1, đúng lần 2 → thành công
- [ ] Sai khuôn 2 lần → `LLMUnavailableError`
- [ ] Hết hạn chờ → `LLMUnavailableError`
- [ ] 1 lần chạy thật với khoá thật trên 3 điều khoản mẫu, ghi lại thời gian từng lần

---

### V5 — Facade `ai_analysis.py` + bàn giao backend · 3h *(sau V3, V4, G4)*

**Vì sao cần:** backend chỉ cần biết **1 file**, không cần hiểu FAISS/Neo4j/prompt.

**Làm ở file:** `backend/app/services/ai_analysis.py` (mới), `backend/tests/test_ai_analysis.py`

**Cách làm:**
```
khoi_dong_ai() -> None                                   # = rag_service.khoi_dong()
phan_tich_dieu_khoan(clause, contract_type) -> KetQuaDieuKhoan
    legal_context = rag_service.lay_legal_context(clause, contract_type)
    nếu rỗng hoặc điểm cao nhất < RAG_MIN_SCORE  → INSUFFICIENT_EVIDENCE, KHÔNG gọi LLM
    output = llm_service.danh_gia_dieu_khoan(clause, legal_context)      # có thể ném LLMUnavailableError
    return citation_service.kiem_chung(output, legal_context)
```
- Thêm `RAG_MIN_SCORE` vào `core/config.py` + `.env.example`, **mặc định 0 (tắt)** cho tới khi V7 chọn
  ngưỡng.
- Bàn giao (M3): ngồi với người làm backend 30 phút — cách gọi `khoi_dong_ai()` khi Celery worker khởi
  động, vòng lặp `tach_dieu_khoan` → `phan_tich_dieu_khoan`, bắt `LLMUnavailableError` → `status = failed`.

**Checklist:**
- [ ] Test với LLM giả: ngữ cảnh rỗng → không gọi LLM
- [ ] Test integration: 1 hợp đồng mẫu → danh sách `KetQuaDieuKhoan` hợp lệ
- [ ] Người làm backend gọi được từ code của họ

✅ **Xong khi:** mốc M3 — phần AI có "API" cho backend.

---

### V6 — Dữ liệu luật đủ · 12–15h *(sau C1, C2)*

**Vì sao cần:** kho mới 45 Điều lao động; điều khoản về kỷ luật, làm thêm giờ, nghỉ phép, chấm dứt chưa
có căn cứ. Điều khoản thuê nhà chung chung (đặt cọc, phạt vi phạm, chấm dứt) cũng chưa có Điều dân sự
phù hợp (đo thật: điểm chỉ 0,3–0,56).

**Làm ở file:** `backend/app/rag/chunker.py`, `data/scripts/chunk_to_json.py` (mới), `data/laws/*`

**Cách làm:**
1. Sửa `chunker.py` (lỗi đã tái hiện, xem `LOG-TUAN-2-VECTOR.md` mục 3): chuẩn hoá NFC + NBSP + khoảng
   trắng đầu dòng; bỏ dòng "Phần thứ…", "Mục N" không dấu chấm, chân văn bản; nhận "CHƯƠNG" hoa và
   "Điều N:"; chuẩn hoá `chapter` thành "Chương <La Mã>". Mỗi lỗi 1 test.
2. `chunk_to_json.py`: văn bản thô → `chunk_law_text()` → JSON đúng khuôn; tự kiểm: 0 chunk, `content`
   rỗng, số Điều trùng/nhảy, tổng ≠ `--expect-count` → thoát mã lỗi. Nghiệm thu bằng 45 Điều đã soát tay.
3. Ưu tiên phạm vi: các Chương về hợp đồng lao động, tiền lương, thời giờ làm việc/nghỉ ngơi, **kỷ luật
   (Chương VIII)**; Điều dân sự về đặt cọc, phạt vi phạm, bồi thường, chấm dứt/huỷ bỏ hợp đồng (Leader
   duyệt danh sách số Điều).
4. Nạp bằng `python -m app.rag.build_graph` (nhờ C1, `chunk_id` cũ không đổi).

**Checklist:**
- [ ] Mọi lỗi chunker đã biết có test và xanh
- [ ] Script nghiệm thu khớp 45 Điều cũ
- [ ] Soát chéo: kiểm tự động + ≥ 10 Điều ngẫu nhiên + toàn bộ Chương VIII
- [ ] Kiểm đồng bộ 0 lệch; Bài kiểm thử 1 không giảm (ghi rõ model)

---

### V7 — Đánh giá truy xuất + ngưỡng "không đủ căn cứ" · 6h *(sau V2, G6)*

**Vì sao cần:** mục tiêu dự án recall ≥ 80%; khi bảo vệ phải chứng minh **graph có giúp** bằng số liệu.
Hiện hệ thống luôn trả đủ k Điều kể cả khi không Điều nào phù hợp.

**Làm ở file:** `data/scripts/danh_gia_truy_xuat.py` (mới), `.env` / `core/config.py` (`RAG_MIN_SCORE`)

**Cách làm:**
1. Đọc nhãn G6 + `rag_queries_week1.json` (bổ sung `expected_law`).
2. Với mỗi điều khoản: `hybrid_search(..., dung_graph=False)` và `dung_graph=True` → **recall@k** (Điều
   đúng — theo cặp `(luật, số Điều)` — có trong kết quả), **MRR**; tách theo `labor`/`lease`.
3. Ngưỡng: vẽ/in phân bố điểm top-1 của điều khoản **có** Điều đúng trong kho và điều khoản **không có**;
   chọn ngưỡng cân bằng (ghi rõ đánh đổi: bỏ sót bao nhiêu / chặn được bao nhiêu).
4. Ghi bảng kết quả vào `docs/ke-hoach/` (kèm tên model embedding + ngày chạy).

**Checklist:**
- [ ] Bảng: vector vs vector+graph × lao động vs thuê nhà
- [ ] `RAG_MIN_SCORE` đã chọn, có lý do bằng số
- [ ] So sánh theo cặp `(luật, số Điều)`, không theo số Điều đơn thuần (lỗi L8)

---

## 8. NGƯỜI GRAPH — CHI TIẾT TỪNG TASK

### G1 — `graph_builder` đồng bộ với PostgreSQL · 3h *(sau C1)*

**Vì sao cần:** lỗi L1, L5 — `MERGE` không xoá node cũ; `ON CREATE SET` không cập nhật khi tiêu đề/nội
dung đổi; `Chapter.number` đang là "Chương III" (spec: "III").

**Làm ở file:** `backend/app/rag/graph_builder.py`

**Cách làm:**
1. Đổi `ON CREATE SET` → `SET` cho `LegalDocument`, `Article` (luôn cập nhật).
2. Dọn node mồ côi: `MATCH (a:Article) WHERE NOT a.chunk_id IN $ids DETACH DELETE a` (`$ids` = toàn bộ
   `chunk_id` trong PostgreSQL); tương tự `LegalDocument`, `Chapter` không còn Điều.
3. `Chapter.number` = số La Mã tách bằng regex; `title` giữ chuỗi đầy đủ.
4. Xoá quan hệ `REFERENCES` cũ của từng Điều trước khi dựng lại (dẫn chiếu có thể đổi khi sửa nội dung).

**Checklist:**
- [ ] Chạy 2 lần → số node/quan hệ không đổi
- [ ] Xoá 1 Điều khỏi DB → node + quan hệ của nó biến mất
- [ ] Sửa tiêu đề 1 Điều → Neo4j cập nhật
- [ ] `Chapter.number` = "III", không phải "Chương III"

---

### G3 — Driver Neo4j khởi tạo khi cần · 1h

**Vì sao cần:** lỗi L6 — `graph_search.py`, `graph_builder.py` tạo `GraphDatabase.driver(...)` ngay khi
import → mọi file import (kể cả `hybrid_search`) bị gắn chặt Neo4j; khó thay bằng hàm giả; không đóng kết
nối khi tắt.

**Làm ở file:** `backend/app/rag/graph_search.py`, `backend/app/rag/graph_builder.py`

**Cách làm:** `_get_driver()` tạo ở lần dùng đầu (giống `vector_store._get_model()`), `close_driver()` để
gọi khi tắt; giữ nguyên chữ ký `tim_lien_quan(chunk_id, gioi_han)` và khoá trả về (C0).

**Checklist:**
- [ ] `import app.rag.graph_search` không mở kết nối
- [ ] Test hiện có vẫn xanh

---

### G2 — `entity_extractor`: dẫn chiếu chéo luật, danh sách Điều, gỡ `xfail` · 3h

**Vì sao cần:** lỗi L4 — "khoản 5 Điều 328 **của Bộ luật Tố tụng hình sự**" bị hiểu là Điều 328 của chính
bộ luật đang xét; khi kho lớn sẽ nối nhầm. Spec 4.2 có mẫu "các Điều 24, 25 và 26" — regex hiện chỉ bắt
số đứng ngay sau chữ "Điều".

**Đọc:** `GRAPHRAG_SPEC.md` mục 4.1–4.2.

**Làm ở file:** `backend/app/rag/entity_extractor.py`, `backend/tests/test_entity_extractor.py`

**Cách làm:**
1. Sau mỗi lần khớp "Điều N", xem đoạn ngay sau (khoảng 60 ký tự): nếu là "của Bộ luật/Luật <tên>" mà
   tên **không phải** "này" → bỏ qua số đó.
2. Bắt danh sách: "các Điều 24, 25 và 26" → [24, 25, 26] (cùng áp dụng luật bỏ qua ở bước 1).
3. Sửa để 3 test `xfail` hiện có thành test xanh (hoặc xoá nếu ca đó không còn đúng — ghi lý do).

**Checklist:**
- [ ] Câu thật "khoản 5 Điều 328 của Bộ luật Tố tụng hình sự" → không bắt 328
- [ ] "theo Điều 24 của Bộ luật này" → vẫn bắt 24
- [ ] "các Điều 24, 25 và 26" → [24, 25, 26]
- [ ] 0 test `xfail`
- [ ] Chạy lại `build_graph` → ghi số `REFERENCES` trước/sau

---

### G4 — `citation_service`: kiểm chứng trích dẫn · 4h *(sau C0, V1)*

**Vì sao cần:** lớp bảo vệ quan trọng nhất (`GRAPHRAG_SPEC.md` mục 9) — LLM chỉ được **chọn** trong tập đã
đưa; backend tự điền tên luật, số Điều, nội dung từ DB.

**Đọc:** `API_CONTRACT_LexGuardAI.md` mục 4 (Bước 3 — kiểm chứng), Phụ lục A.5.

**Làm ở file:** `backend/app/services/citation_service.py`, `backend/tests/test_citation_service.py`

**Cách làm:** `kiem_chung(output: LLMClauseOutput, legal_context: list[LegalContextItem]) -> KetQuaDieuKhoan`
1. Bỏ mọi `source_id` không có trong `legal_context` (ghi log số bị bỏ — chỉ số "LLM bịa").
2. Không còn trích dẫn hợp lệ mà `assessment_status = ASSESSED` → chuyển `INSUFFICIENT_EVIDENCE`, đặt
   `risk_level`, `is_violation`, `confidence` = null.
3. Điền `legal_chunk_id`, `law`, `article`, `quote` (nội dung Điều, cắt hợp lý) **từ `legal_context`**,
   không lấy từ chữ LLM viết.

**Checklist:**
- [ ] `source_id` lạ bị loại
- [ ] Hết trích dẫn hợp lệ → INSUFFICIENT_EVIDENCE, các trường đúng null
- [ ] `law/article/quote` lấy từ dữ liệu, không từ LLM
- [ ] Trích dẫn trùng → chỉ giữ 1

---

### G5 — `clause_splitter`: tách điều khoản · 5h *(sau C4 cho phần LLM dự phòng)*

**Đọc:** `API_CONTRACT_LexGuardAI.md` Phụ lục A.3; `HUONG_DAN_THUC_HIEN_LexGuardAI.md` Sprint 3 ("regex
trước, LLM dự phòng").

**Làm ở file:** `backend/app/services/clause_splitter.py`, `backend/tests/test_clause_splitter.py`,
`backend/tests/fixtures/` (hợp đồng mẫu **tự soạn**, không dùng hợp đồng thật của người khác)

**Cách làm:** `tach_dieu_khoan(working_text) -> list[DieuKhoan]`
1. Regex dòng bắt đầu bằng "Điều N" (chuẩn hoá NFC + khoảng trắng trước, rút kinh nghiệm từ chunker).
2. Không nhận ra cấu trúc (0 hoặc 1 điều khoản cho văn bản dài) → gọi LLM theo schema A.3, validate
   Pydantic.
3. Bỏ phần đầu (tên hai bên, căn cứ) và phần chữ ký nếu không thuộc điều khoản nào.

**Checklist:**
- [ ] 3 hợp đồng mẫu (lao động, thuê nhà, 1 mẫu đánh số "1., 2." không có chữ "Điều") tách đúng
- [ ] Nhánh LLM có test với LLM giả
- [ ] Văn bản rỗng → danh sách rỗng, không lỗi

---

### G6 — Gán nhãn 15–20 hợp đồng · 15–20h *(BẮT ĐẦU TỪ TUẦN 1, làm xen kẽ)*

**Vì sao cần:** không có dữ liệu có nhãn → không có recall → không chứng minh được hệ thống tốt bao nhiêu.
Đây là việc hay bị đánh giá thấp và dồn cuối nhất.

**Đọc:** `data/evaluation/README.md`; quy định "không commit hợp đồng thật của người khác" trong
`00-BAT-DAU-TU-DAY.md`.

**Làm ở file:** `data/evaluation/contracts/` (văn bản hợp đồng — tự soạn hoặc đã ẩn danh),
`data/evaluation/labels/` (JSON nhãn)

**Định dạng nhãn (mỗi hợp đồng 1 file):**
```json
{ "contract_id": "lao_dong_01", "contract_type": "labor",
  "clauses": [
    { "clause_no": 3, "content": "...",
      "expected": [ { "law_type": "labor", "article_number": "Điều 25" } ],
      "expected_risk": "HIGH", "co_vi_pham": true, "ghi_chu": "thử việc 90 ngày > 60" }
  ] }
```
- Khoảng 60% lao động, 40% thuê nhà; có cả điều khoản **đúng luật** và **vi phạm**; có điều khoản
  **không có căn cứ trong kho** (để đo ngưỡng).
- Mỗi nhãn Điều phải nằm trong kho hiện có — nếu cần Điều chưa có → ghi vào danh sách gửi V6.

**Checklist:**
- [ ] ≥ 15 hợp đồng, ≥ 150 điều khoản có nhãn
- [ ] Người RAG/Vector soát chéo ≥ 20% số nhãn
- [ ] Danh sách Điều còn thiếu đã gửi V6

---

### G7 — Đánh giá đầu-cuối có LLM + phân tích lỗi · 5h *(sau V5, G6)*

**Làm ở file:** `data/scripts/danh_gia_dau_cuoi.py` (mới)

**Cách làm:** với mỗi hợp đồng có nhãn: `tach_dieu_khoan` → `phan_tich_dieu_khoan` → so với nhãn:
- **recall trích dẫn** (Điều đúng có trong citations), **độ đúng mức rủi ro**, **tỉ lệ cảnh báo sai**
  (mục tiêu ≤ 20%), tỉ lệ `INSUFFICIENT_EVIDENCE`, thời gian + chi phí mỗi hợp đồng
- **phân loại lỗi:** do truy xuất (Điều đúng không có trong `legal_context`) hay do LLM (có trong ngữ
  cảnh nhưng LLM đánh giá/trích sai) → gửi đúng người sửa

**Checklist:**
- [ ] Bảng số liệu ghi rõ model embedding + model LLM + ngày chạy
- [ ] Danh sách lỗi đã phân loại, mỗi loại có đề xuất sửa

---

## 9. DEFINITION OF DONE — TOÀN BỘ PHẦN AI

- [ ] `pytest -m "not integration"` xanh trên mọi máy; `pytest -m integration` xanh khi Docker bật
- [ ] `chunk_id` tất định; nạp lại luật không làm đổi mã
- [ ] `python -m app.rag.build_graph` dựng toàn bộ 3 kho; kiểm đồng bộ 0 lệch trên cả hai máy
- [ ] `hybrid_search` đạt Bài kiểm thử 3, 4; van an toàn hoạt động khi tắt Neo4j
- [ ] `phan_tich_dieu_khoan()` chạy đầu-cuối với LLM thật; trích dẫn đã kiểm chứng; lỗi LLM → `LLMUnavailableError`
- [ ] `tach_dieu_khoan()` tách đúng 3 mẫu
- [ ] Người làm backend đã gọi được 2 hàm trên từ Celery task
- [ ] Kho luật đủ phạm vi đã chốt; chunker hết lỗi đã biết
- [ ] ≥ 15 hợp đồng có nhãn; bảng recall vector vs vector+graph; `RAG_MIN_SCORE` có lý do bằng số
- [ ] Recall ≥ 80% (hoặc báo cáo rõ khoảng cách + nguyên nhân + hướng sửa)
- [ ] Tài liệu thiết kế khớp code (C5)
- [ ] Toàn bộ code đã qua PR có review, merge vào `main`

---

## 10. QUY TRÌNH GIT + KHI NÀO LÀM RIÊNG / KHI NÀO MERGE

| Bước | Làm gì |
|---|---|
| 1 | Trước mỗi task: `git checkout main && git pull` → tạo nhánh mới từ `main`, đặt tên theo task (`v2-hybrid-search`, `g1-graph-builder-sync`) |
| 2 | Chỉ sửa file mình sở hữu (mục 5); cần sửa file người kia → nhắn trước |
| 3 | Trước khi mở PR: `pytest -m "not integration"` xanh + test của task xanh; đụng dữ liệu → chạy kiểm đồng bộ |
| 4 | Commit: `feat(rag): ...`, `fix(graph): ...`, `data: ...`, `docs: ...` |
| 5 | PR vào `main`, người kia review; merge xong xoá nhánh, báo nhóm |

**Làm riêng khi:** task chỉ đụng file của mình và chỉ dùng giao diện đã merge (C0).

**Merge ngay, không chờ cuối tuần, khi:** đổi file chung (`types.py`, `config.py`, `schemas/llm.py`),
đổi chữ ký hàm, đổi cách sinh `chunk_id`, hoặc task đó chặn task của người kia (cột "Chặn bởi" mục 5).

**Ngồi chung trên một máy khi:** M2 (ghép graph thật vào hybrid search) và M3 (bàn giao backend) — luôn
chạy `build_graph` + kiểm đồng bộ trước khi ghép.

**Không merge dồn:** mỗi mốc M0–M4 phải nằm trong `main` đúng hạn; nhánh sống quá 3 ngày → chia nhỏ.

---

## 11. KHÔNG LÀM TRONG KẾ HOẠCH NÀY

| Phần | Để dành cho | Vì sao |
|---|---|---|
| Endpoint `app/api/*`, Celery task, ghi `analysis_clauses`/`clause_citations`, `status` phiên | Người làm backend | Phần AI chỉ cung cấp 2 hàm (mục đầu) |
| Chat hỏi đáp theo điều khoản (Phụ lục A.2) | Sprint 5 | Chỉ làm khi lõi đạt chỉ số (`HUONG_DAN` mục chat) |
| Luật Nhà ở, luật khác ngoài BLLĐ + BLDS | Khi Leader quyết | Enum `law_type` chỉ có `labor`, `civil` |
| Tách mảnh Điều dài | Không cần | Qwen3 đọc hết Điều (đã đo) |
| Mã hoá điều khoản theo lô, gọi LLM song song | Khi có máy GPU và đo thấy chậm | Trên CPU đo không có lợi |
| Chuyển sang vector database (pgvector…) | Khi kho rất lớn | Vài trăm Điều, FAISS đủ |

**Nếu trễ, cắt theo thứ tự:** nhánh LLM của tách điều khoản (giữ regex) → Điều lao động ngoài các Chương
ưu tiên → MRR (giữ recall) → số hợp đồng gán nhãn xuống 10.
**Không được cắt:** van an toàn Neo4j, kiểm chứng trích dẫn, `chunk_id` tất định, bộ đánh giá có số liệu.
