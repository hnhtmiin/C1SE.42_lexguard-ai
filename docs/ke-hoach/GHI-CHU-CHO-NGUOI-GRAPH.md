# GHI CHÚ CHO NGƯỜI GRAPH — từ Người RAG/Vector (29/10)

> Người RAG/Vector đã làm xong toàn bộ task phía mình trong `TRACK-B-HOAN-THIEN-AI.md` (C1, V1–V7)
> **không chờ phía Graph**. Chỗ nào cần code của bạn thì đang dùng **dữ liệu giả / bản tạm** — danh sách
> dưới đây cho biết chỗ đó ở đâu, bạn cần viết gì để thay, và test nào canh giữ.
>
> Nhánh: `vector-hoan-thien` (tách từ `AI_brach`). Mỗi task 1 commit.

---

## 1. VIỆC BẠN PHẢI LÀM NGAY SAU KHI PULL (vì C1 đổi `chunk_id`)

**C1 đã đổi cách sinh `chunk_id`:** giờ là `uuid5(NAMESPACE_LEXGUARD, "<version>|<article_number>")`
(`backend/app/rag/chunk_id.py`) — **cố định** ở mọi máy, mọi lần nạp. Lần nạp đầu tiên sau khi pull sẽ đổi
mã **một lần cuối** (từ ngẫu nhiên sang cố định). Làm đúng thứ tự (đứng ở `backend/`, Docker bật):

```bash
python ../data/scripts/load_laws.py                                   # luật lao động
python ../data/scripts/load_laws.py ../data/laws/civil_code_2015.json # luật dân sự
# Xoá đồ thị cũ (node mang mã cũ) rồi dựng lại — trong Neo4j Browser: MATCH (n) DETACH DELETE n
python -m app.rag.graph_builder
```
Từ giờ nạp lại luật **không** đổi mã nữa. Kiểm: `Điều 25` lao động luôn là `5758c7b3-3257-5340-b990-3d3702a408fb`.

`load_laws.py` giờ **upsert** (cập nhật Điều đã có, thêm Điều mới, chỉ xoá Điều không còn trong JSON) và
in "thêm / cập nhật / không đổi / xoá". `graph_builder` vẫn cần G1 (xoá node mồ côi khi một Điều bị xoá
khỏi JSON, `SET` thay `ON CREATE SET` để cập nhật tiêu đề).

---

## 2. CHỖ ĐANG DÙNG DỮ LIỆU GIẢ / BẢN TẠM — BẠN THAY BẰNG CODE THẬT

| # | Chỗ đang giả | Ở đâu | Bạn cần viết (task) | Test canh giữ |
|---|---|---|---|---|
| 1 | **Graph giả** trong test `hybrid_search` | `backend/tests/test_hybrid_search.py` (fixture `gia`) | Không cần đổi test. `hybrid_search` gọi **thật** `graph_search.tim_lien_quan(chunk_id, gioi_han)` — giữ đúng tên hàm + khoá trả về `{chunk_id, article_number, loai_quan_he}` | `tests/test_giao_dien.py::test_cypher_cua_graph_search_tra_dung_khoa_graph_hit` — đổi alias trong Cypher là đỏ |
| 2 | **Kiểm chứng trích dẫn TẠM** | `backend/app/services/ai_analysis.py` → `_kiem_chung_tam` | **G4:** viết trong `backend/app/services/citation_service.py` hàm **đúng chữ ký** dưới đây. Facade **tự chuyển** sang dùng bản của bạn khi hàm tồn tại (không cần sửa `ai_analysis.py`). Có thể chép thân `_kiem_chung_tam` làm điểm xuất phát | `tests/test_ai_analysis.py::test_dung_citation_service_that_khi_da_co` |
| 3 | **Chưa có tách điều khoản** | — | **G5:** `backend/app/services/clause_splitter.py` → `tach_dieu_khoan(working_text: str) -> list[DieuKhoan]` (`DieuKhoan` trong `app/schemas/llm.py`) | Viết mới `tests/test_clause_splitter.py` |
| 4 | **Nhãn đánh giá MẪU do AI soạn** | `data/evaluation/labels/rag_queries_mau_bo_sung.json` | **G6:** thay/bổ sung bằng nhãn thật từ 15–20 hợp đồng, cùng định dạng (mục 4) | `tests/test_danh_gia.py::test_file_nhan_mau_dung_dinh_dang` |
| 5 | **Ngưỡng `RAG_MIN_SCORE` = 0 (tắt)** | `backend/app/core/config.py`, `.env` | Sau G6: chạy `data/scripts/danh_gia_truy_xuat.py` với nhãn thật → đặt ngưỡng gợi ý vào `.env` | — |

**Chữ ký G4 (bắt buộc đúng để facade tự nhận):**
```python
# backend/app/services/citation_service.py
from app.rag.types import LegalContextItem
from app.schemas.llm import KetQuaDieuKhoan, LLMClauseOutput

def kiem_chung(output: LLMClauseOutput, legal_context: list[LegalContextItem], *,
               clause: str, clause_no: int | None = None) -> KetQuaDieuKhoan:
    """Bỏ source_id không có trong legal_context (LLM bịa) + bỏ trùng; ASSESSED mà hết trích dẫn hợp lệ
    → INSUFFICIENT_EVIDENCE (risk/violation/confidence = None); law/article/quote lấy từ legal_context."""
```
`KetQuaDieuKhoan` tự từ chối "ASSESSED mà không có trích dẫn" — trả sai là ValidationError ngay.

**Gợi ý G5:**
- Dùng `chuan_hoa_van_ban()` trong `app/rag/chunker.py` (NFC, NBSP, thụt dòng) trước khi chạy regex —
  đây đúng là các lỗi đã gặp với chunker.
- Nhánh LLM dự phòng: gọi `llm_service._goi_http(system, user)` (đã có), validate bằng một model Pydantic
  `{"clauses": [{clause_no, content}]}` theo Phụ lục A.3; thêm prompt vào `app/rag/prompts.py`
  (file của Người Vector — nhắn trước hoặc góp ý trong PR).

---

## 3. CODE PHÍA VECTOR BẠN SẼ GỌI / CẦN BIẾT

| Hàm | File | Ghi chú |
|---|---|---|
| `hybrid_search(clause, law_types, dung_graph=True) -> list[LegalContextItem]` | `app/rag/hybrid_search.py` | Graph lỗi → log cảnh báo, chỉ dùng vector, **không gọi graph lại** cho các Điều còn lại. CLI: `python -m app.rag.hybrid_search "..." --contract-type labor` |
| `lay_dieu_theo_ids(ids) -> dict[chunk_id, DieuLuat]` | `app/repositories/legal_repository.py` | Dùng cho G4 nếu cần nội dung đầy đủ hơn `legal_context` |
| `phan_tich_dieu_khoan(clause, contract_type, clause_no=None) -> KetQuaDieuKhoan` | `app/services/ai_analysis.py` | Facade cho backend; dùng cho **G7** (đánh giá đầu-cuối) |
| `khoi_dong_ai()` | `app/services/ai_analysis.py` | Gọi 1 lần trước khi phân tích |
| `chunk_law_text`, `chuan_hoa_van_ban` | `app/rag/chunker.py` | Đã sửa các lỗi đã biết (V6) |
| `chuan_hoa_nhan`, `hang_trung`, `chon_nguong` | `app/rag/danh_gia.py` | Chấm điểm cho V7/G7 |

---

## 4. ĐỊNH DẠNG NHÃN CHO G6 (bộ đánh giá V7 đọc được ngay)

```json
{ "items": [
  { "query": "<nội dung điều khoản>", "contract_type": "labor" | "lease",
    "expected": [ { "law_type": "labor", "article_number": "Điều 25" } ] },
  { "query": "<điều khoản KHÔNG có Điều phù hợp trong kho>", "contract_type": "lease", "expected": [] }
] }
```
- So khớp theo **cặp (law_type, article_number)** — "Điều 25" có ở cả 2 bộ luật.
- `expected: []` = câu ngoài kho, dùng để chọn ngưỡng "không đủ căn cứ" — nên có ~20% câu loại này.
- Muốn thêm mức rủi ro cho G7: thêm trường `"expected_risk": "HIGH"`, `"co_vi_pham": true` (bộ V7 bỏ qua, G7 dùng).

---

## 5. ĐIỂM CẦN BẠN XEM TRONG CODE GRAPH (phát hiện khi ghép)

1. **`lay_so_dieu()` trong `graph_builder.py`** lấy `\d+` từ `article_number` → V6 cho phép "Điều 2a"
   (Điều bổ sung) → "Điều 2a" và "Điều 2" cùng `article_no = 2` → dẫn chiếu có thể nối nhầm. Kho hiện chưa
   có Điều dạng này; chỉ cần lưu ý khi thêm luật sửa đổi.
2. **Kết quả chạy thật trên máy Người Vector** (`graph_builder` của bạn, 56 Điều): 25 quan hệ `REFERENCES`,
   12 lần bỏ qua (không trong kho). Ví dụ hybrid "Thời gian thử việc 90 ngày": vector ra Điều 25, 24, 27;
   graph bổ sung **Điều 21** (qua `REFERENCES`). Điều 24 đã có từ vector nên giữ bản vector (đúng spec 5.2).
3. **Đã sửa giá trị mặc định của `tests/test_rag.py`** (bạn review giúp): ví dụ spec "Điều 25 dẫn chiếu
   Điều 24" là **giả định** — nội dung thật Điều 25 BLLĐ 2019 không nhắc Điều nào, nên
   `tim_lien_quan(Điều 25)` = `[]` và test cũ luôn đỏ. Quan hệ thật: **Điều 24 → Điều 21**. Giờ mặc định
   `VECTOR = "Điều 24"`, `GRAPH = "Điều 21"`; 6/6 test integration xanh. Bài kiểm thử 3 nên ghi theo quan
   hệ thật này.
4. G3 (driver Neo4j khởi tạo khi cần) vẫn nên làm: hiện `graph_search` tạo driver lúc import; `hybrid_search`
   đã import trễ trong hàm và bắt mọi lỗi nên không bị chặn.
