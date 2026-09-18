# GRAPHRAG SPEC — Đặc tả kỹ thuật cho AI Dev
### LexGuard AI · Track B · Bắt đầu 23/9

> **Mục đích của tài liệu này:** API Contract mô tả *ranh giới client–server*, còn tài liệu này mô tả *bên trong* phần truy xuất luật. Mọi câu hỏi kiểu "node có thuộc tính gì", "mở rộng mấy bước", "gộp kết quả thế nào" đều **đã được chốt sẵn ở đây** — AI Dev không phải tự quyết định, không phải họp lại.
>
> **Nguyên tắc:** các con số trong tài liệu này là **phương án mặc định để bắt đầu code ngay**, không phải chân lý tuyệt đối. Sau khi chạy thí nghiệm ở Sprint 4, có thể điều chỉnh — nhưng phải cập nhật lại tài liệu này và báo nhóm.

---

## 1. Tổng quan kiến trúc

```
        Điều khoản hợp đồng (từ Clause Splitter)
                      │
        ┌─────────────┴─────────────┐
        ↓                           ↓
   VECTOR SEARCH               GRAPH SEARCH
   (FAISS)                     (Neo4j)
   "Điều luật nào              "Điều vừa tìm được
    gần nghĩa?"                 dẫn chiếu Điều nào?"
        │                           │
        └─────────────┬─────────────┘
                      ↓
          MERGE & RANK (mục 5)
          — ưu tiên graph, khử trùng, chặn trần —
                      ↓
      Lấy nội dung gốc từ PostgreSQL qua chunk_id
                      ↓
              legal_context → LLM
```

**Ba nơi lưu dữ liệu và vai trò:**

| Nơi | Giữ gì | Ghi chú |
|---|---|---|
| PostgreSQL | Nội dung gốc điều luật (`legal_chunks`) | **Nguồn dữ liệu đáng tin cậy** |
| FAISS | Vector + `chunk_id` | File tĩnh, dựng lại được |
| Neo4j | Node + quan hệ, mỗi node giữ `chunk_id` | Dựng lại được |

> **`chunk_id` = `legal_chunks.id` (UUID) là mã liên kết chung của cả ba nơi.** Dù tìm bằng cách nào, cuối cùng đều quay về PostgreSQL lấy nội dung — nên nội dung không bao giờ lệch.

---

## 2. NODE SCHEMA (Neo4j)

### 2.1 Quyết định đã chốt

**Dùng `(:Article)`, KHÔNG dùng `(:LegalChunk)`.** Lý do: tên `Article` phản ánh đúng khái niệm pháp lý (một Điều luật), dễ đọc khi viết Cypher.

**Node KHÔNG lưu `content` và KHÔNG lưu `embedding`.** Lý do: nội dung đã có ở PostgreSQL, vector đã có ở FAISS. Lưu trùng ba nơi sẽ dẫn tới lệch dữ liệu khi cập nhật. Neo4j chỉ giữ đúng những gì cần để **định danh và duyệt quan hệ**.

### 2.2 Ba loại node

```cypher
// 1. Bộ luật
(:LegalDocument {
    doc_id: "uuid",              // = legal_documents.id trong PostgreSQL
    title: "Bộ luật Lao động 2019",
    law_type: "labor",           // 'labor' | 'civil'
    version: "45/2019/QH14"
})

// 2. Chương
(:Chapter {
    doc_id: "uuid",              // thuộc bộ luật nào
    number: "III",
    title: "Hợp đồng lao động"
})

// 3. Điều luật — NODE QUAN TRỌNG NHẤT
(:Article {
    chunk_id: "uuid",            // ⭐ = legal_chunks.id — mã liên kết về PostgreSQL
    doc_id: "uuid",              // thuộc bộ luật nào
    article_number: "Điều 25",   // dùng để hiển thị và để regex khớp
    article_no: 25,              // dạng số, để so sánh/sắp xếp
    title: "Thời gian thử việc"
})
```

### 2.3 Ràng buộc bắt buộc tạo trước khi nạp dữ liệu

```cypher
// Đảm bảo không tạo trùng node và tăng tốc truy vấn
CREATE CONSTRAINT article_chunk_id IF NOT EXISTS
FOR (a:Article) REQUIRE a.chunk_id IS UNIQUE;

CREATE CONSTRAINT doc_id IF NOT EXISTS
FOR (d:LegalDocument) REQUIRE d.doc_id IS UNIQUE;

CREATE INDEX article_number_idx IF NOT EXISTS
FOR (a:Article) ON (a.doc_id, a.article_no);
```

> **Vì sao cần `article_no` dạng số riêng:** khi regex bắt được "Điều 24" từ văn bản, ta có số `24` — tra theo số nhanh và chính xác hơn so khớp chuỗi "Điều 24" (có thể lệch khoảng trắng, viết hoa).

---

## 3. RELATIONSHIP SCHEMA

### 3.1 Quyết định đã chốt

**Quan hệ KHÔNG có thuộc tính (property)** ở bản MVP — chỉ là quan hệ trần. Lý do: quan hệ dẫn chiếu pháp luật là **nhị phân** (có dẫn chiếu hoặc không), không cần trọng số. Thêm property chỉ khi có bằng chứng cần tới — tránh phức tạp sớm.

**Chỉ dùng 2 loại quan hệ ở MVP.** `AMENDS` và `GUIDES` để dành, chỉ thêm khi dữ liệu thực sự có luật sửa đổi/nghị định hướng dẫn trong phạm vi đề tài.

### 3.2 Bảng quan hệ

| Quan hệ | Từ → Đến | Ý nghĩa | Dùng ở MVP |
|---|---|---|---|
| `REFERENCES` | `(:Article)` → `(:Article)` | Điều A dẫn chiếu Điều B | ✅ **Bắt buộc** |
| `PART_OF` | `(:Article)` → `(:Chapter)` | Điều thuộc chương nào | ✅ **Bắt buộc** |
| `CONTAINS` | `(:LegalDocument)` → `(:Chapter)` | Bộ luật chứa chương | ✅ Nên có |
| `AMENDS` | `(:Article)` → `(:Article)` | Điều mới sửa đổi điều cũ | ⏸ Để dành |
| `GUIDES` | `(:LegalDocument)` → `(:LegalDocument)` | Nghị định hướng dẫn luật | ⏸ Để dành |

```cypher
// Ví dụ quan hệ thực tế
(:Article {article_number: "Điều 25"})-[:REFERENCES]->(:Article {article_number: "Điều 24"})
(:Article {article_number: "Điều 25"})-[:PART_OF]->(:Chapter {number: "III"})
```

> ⚠️ **Tránh "xây đồ thị để khoe đồ thị".** Đừng thêm `MENTIONS`, `SIMILAR_TO`, `CONFLICTS_WITH`… nếu không có truy vấn nào dùng tới. Mỗi quan hệ phải trả lời được một câu hỏi cụ thể trong pipeline.

---

## 4. GRAPH CONSTRUCTION — Dựng đồ thị thế nào

### 4.1 Nguyên tắc: rule-based (regex), KHÔNG dùng LLM

Trích dẫn pháp luật Việt Nam có mẫu câu khá cố định, nên regex bắt được phần lớn mà **tất định, miễn phí, không bịa**. Để LLM tự sinh quan hệ là thêm một nguồn sai mới — đồ thị dựng sai sẽ khiến hệ thống lấy nhầm căn cứ dù LLM hoàn toàn trung thực.

### 4.2 Regex phát hiện dẫn chiếu

```python
# Các mẫu câu thường gặp trong văn bản luật Việt Nam:
#   "theo quy định tại Điều 24"
#   "quy định tại Điều 24 của Bộ luật này"
#   "Điều 24 và Điều 25"
#   "các Điều 24, 25 và 26"

PATTERN_DIEU = r'Điều\s+(\d+)'
```

### 4.3 Thuật toán dựng đồ thị (giả mã)

```
HÀM dung_do_thi(danh_sach_chunk):

    # ===== Bước 1: Tạo node =====
    VỚI MỖI chunk TRONG danh_sach_chunk:
        MERGE node (:Article {chunk_id: chunk.id})
        Gán: doc_id, article_number, article_no, title

    # ===== Bước 2: Tạo quan hệ PART_OF và CONTAINS =====
    VỚI MỖI chunk:
        NẾU chunk.chapter KHÔNG rỗng:
            MERGE node (:Chapter {doc_id, number: chunk.chapter})
            MERGE (article)-[:PART_OF]->(chapter)
            MERGE (legal_document)-[:CONTAINS]->(chapter)

    # ===== Bước 3: Tạo quan hệ REFERENCES (quan trọng nhất) =====
    VỚI MỖI chunk:
        so_dieu_duoc_nhac = regex_tim_tat_ca(PATTERN_DIEU, chunk.content)

        VỚI MỖI so TRONG so_dieu_duoc_nhac:

            # Bỏ qua tự trỏ về chính mình
            NẾU so == chunk.article_no:
                BỎ QUA

            # ⚠️ BẮT BUỘC: đối chiếu PostgreSQL xem Điều này có THẬT không
            dieu_dich = truy_van_postgres(
                "SELECT id FROM legal_chunks
                 WHERE legal_document_id = ? AND article_no = ?",
                chunk.legal_document_id, so
            )

            NẾU dieu_dich TỒN TẠI:
                MERGE (chunk_node)-[:REFERENCES]->(dieu_dich_node)
                ghi_log("Đã tạo: Điều {chunk.article_no} → Điều {so}")
            NGƯỢC LẠI:
                ghi_log_canh_bao("Điều {so} được nhắc nhưng không có trong kho — bỏ qua")
```

> ⚠️ **Bước đối chiếu PostgreSQL là BẮT BUỘC, không được bỏ.** Văn bản luật có thể nhắc tới Điều của *bộ luật khác* (ngoài phạm vi kho). Nếu tạo quan hệ mù quáng, đồ thị sẽ có node "ma" không có nội dung — khi truy xuất sẽ trả về rỗng và gây lỗi khó tìm.

### 4.4 Dùng `MERGE` chứ không dùng `CREATE`

```cypher
// ĐÚNG — chạy lại nhiều lần không tạo trùng
MERGE (a:Article {chunk_id: $chunk_id})
  ON CREATE SET a.article_number = $article_number, a.title = $title

// SAI — chạy lại lần hai sẽ tạo node trùng
CREATE (a:Article {chunk_id: $chunk_id})
```

*Vì sao quan trọng:* script nạp kho luật sẽ phải chạy lại nhiều lần trong lúc phát triển (sửa lỗi, bổ sung luật). `MERGE` đảm bảo chạy bao nhiêu lần kết quả vẫn như một lần.

---

## 5. HYBRID SEARCH — Thuật toán gộp kết quả

### 5.1 Các tham số đã chốt

| Tham số | Giá trị | Ý nghĩa | Vì sao chọn giá trị này |
|---|---|---|---|
| `RAG_VECTOR_TOP_K` | **3** | FAISS trả về mấy kết quả | 3 là đủ cho một điều khoản; nhiều hơn dễ nhiễu |
| `RAG_GRAPH_MAX_HOP` | **1** | Mở rộng mấy bước trong đồ thị | 2-hop kéo về nhiều điều không liên quan và tăng độ trễ |
| `RAG_GRAPH_PER_NODE` | **2** | Mỗi kết quả vector mở rộng thêm tối đa mấy node | Chặn trường hợp một Điều dẫn chiếu tới 10 Điều khác |
| `RAG_MAX_CONTEXT` | **8** | Trần cứng: tối đa mấy điều luật gửi cho LLM | Chặn phình ngữ cảnh → kiểm soát chi phí và độ trễ |

> Tất cả đọc từ `.env`, **không hardcode trong code**.

### 5.2 Thuật toán (giả mã đầy đủ)

```
HÀM hybrid_search(dieu_khoan_hop_dong) -> danh_sach_legal_context:

    ket_qua = danh sách rỗng
    da_thay = tập hợp rỗng          # để khử trùng theo chunk_id

    # ═══════ GIAI ĐOẠN 1: VECTOR SEARCH (FAISS) ═══════
    vector = tao_embedding(dieu_khoan_hop_dong)
    ket_qua_vector = faiss.tim_top_k(vector, k = RAG_VECTOR_TOP_K)

    VỚI MỖI (chunk_id, diem_tuong_dong) TRONG ket_qua_vector:
        THÊM VÀO ket_qua: {
            chunk_id:          chunk_id,
            retrieval_method:  "vector",
            score:             diem_tuong_dong,
            rank_group:        2                  # nhóm ưu tiên thấp hơn graph
        }
        THÊM chunk_id VÀO da_thay

    # ═══════ GIAI ĐOẠN 2: GRAPH EXPANSION (Neo4j) ═══════
    # Chỉ mở rộng từ các kết quả vector vừa tìm được (1-hop)
    VỚI MỖI kq TRONG ket_qua_vector:

        node_lien_quan = neo4j_tim_lien_quan(
            chunk_id = kq.chunk_id,
            gioi_han = RAG_GRAPH_PER_NODE
        )

        VỚI MỖI node TRONG node_lien_quan:

            NẾU node.chunk_id ĐÃ CÓ TRONG da_thay:
                BỎ QUA                            # khử trùng

            THÊM VÀO ket_qua: {
                chunk_id:          node.chunk_id,
                retrieval_method:  "graph",
                via_relation:      node.loai_quan_he,    # "REFERENCES"
                expanded_from:     kq.chunk_id,
                score:             kq.diem_tuong_dong,   # kế thừa điểm node gốc
                rank_group:        1                     # ⭐ ưu tiên CAO hơn vector
            }
            THÊM node.chunk_id VÀO da_thay

    # ═══════ GIAI ĐOẠN 3: XẾP HẠNG VÀ CHẶN TRẦN ═══════
    # Ưu tiên graph trước (rank_group=1), trong mỗi nhóm sắp theo điểm giảm dần
    SẮP XẾP ket_qua THEO (rank_group TĂNG DẦN, score GIẢM DẦN)

    ket_qua = lay_n_phan_tu_dau(ket_qua, RAG_MAX_CONTEXT)

    # ═══════ GIAI ĐOẠN 4: LẤY NỘI DUNG GỐC TỪ POSTGRESQL ═══════
    VỚI MỖI muc TRONG ket_qua:
        chunk = truy_van_postgres(
            "SELECT article_number, title, content FROM legal_chunks WHERE id = ?",
            muc.chunk_id
        )
        muc.article = chunk.article_number
        muc.content = chunk.content

    TRẢ VỀ ket_qua
```

### 5.3 Vì sao "graph ưu tiên hơn vector"

Theo `solution.md`: *"Graph results được ưu tiên trước (score cao hơn)"*.

Lý do thực tế: nếu Điều 25 ghi rõ *"thực hiện theo quy định tại Điều 24"* thì Điều 24 là **căn cứ trực tiếp, chắc chắn liên quan** — mối liên hệ tường minh do chính văn bản luật khẳng định. Trong khi kết quả vector chỉ là "gần nghĩa theo cảm nhận của mô hình", có thể sai. Căn cứ tường minh đáng tin hơn căn cứ suy đoán.

### 5.4 Định dạng đầu ra (khớp API Contract Phụ lục A)

```json
[
  { "source_id": "uuid-a24", "article": "Điều 24", "content": "...",
    "retrieval_method": "graph", "via_relation": "REFERENCES", "expanded_from": "uuid-a25" },

  { "source_id": "uuid-a25", "article": "Điều 25", "content": "...",
    "retrieval_method": "vector" }
]
```

> `source_id` chính là `chunk_id`. Hai trường `retrieval_method` và `via_relation` **không phải để LLM đọc** — chúng phục vụ ghi log và thí nghiệm so sánh ở Sprint 4.

---

## 6. CÁC CÂU CYPHER CỤ THỂ

### 6.1 Tạo node Article

```cypher
MERGE (a:Article {chunk_id: $chunk_id})
ON CREATE SET
    a.doc_id         = $doc_id,
    a.article_number = $article_number,
    a.article_no     = $article_no,
    a.title          = $title
RETURN a.chunk_id;
```

### 6.2 Tạo quan hệ REFERENCES

```cypher
MATCH (nguon:Article {chunk_id: $chunk_id_nguon})
MATCH (dich:Article  {chunk_id: $chunk_id_dich})
MERGE (nguon)-[:REFERENCES]->(dich);
```

### 6.3 ⭐ Truy vấn mở rộng đồ thị (dùng trong `graph_search.py`)

```cypher
// Từ một Điều, tìm các Điều liên quan (1-hop, cả hai chiều)
MATCH (a:Article {chunk_id: $chunk_id})-[r:REFERENCES]-(lien_quan:Article)
RETURN lien_quan.chunk_id     AS chunk_id,
       lien_quan.article_number AS article_number,
       type(r)                AS loai_quan_he
LIMIT $gioi_han;
```

> **Chú ý dấu `-[r:REFERENCES]-` không có mũi tên:** duyệt **cả hai chiều**. Nếu Điều 25 dẫn chiếu Điều 24, thì khi tìm được Điều 24 trước, ta cũng muốn thấy Điều 25 (vì hai điều này liên quan tới nhau bất kể chiều nào).

### 6.4 Tìm các Điều cùng chương (dự phòng, chỉ dùng khi REFERENCES không có kết quả)

```cypher
MATCH (a:Article {chunk_id: $chunk_id})-[:PART_OF]->(c:Chapter)<-[:PART_OF]-(cung_chuong:Article)
WHERE cung_chuong.chunk_id <> $chunk_id
RETURN cung_chuong.chunk_id AS chunk_id, cung_chuong.article_number AS article_number
LIMIT $gioi_han;
```

### 6.5 Câu kiểm tra khi phát triển (chạy trong Neo4j Browser)

```cypher
// Đếm số node và quan hệ đã tạo
MATCH (a:Article) RETURN count(a) AS so_dieu_luat;
MATCH ()-[r:REFERENCES]->() RETURN count(r) AS so_dan_chieu;

// Xem đồ thị quanh Điều 25 — Neo4j Browser sẽ vẽ ra hình
MATCH p = (a:Article {article_number: "Điều 25"})-[*1..2]-(b)
RETURN p LIMIT 25;
```

---

## 7. KIỂM THỬ BẮT BUỘC TRƯỚC KHI GHÉP VÀO PIPELINE

> Làm đủ 4 bài dưới đây **trước khi** nối vào Analysis Service ở Sprint 3. Nếu bỏ qua, lỗi sẽ khó tìm hơn nhiều khi đã ghép.

**Bài 1 — Chất lượng embedding tiếng Việt (làm SỚM NHẤT, ngay tuần đầu)**
```
Nạp 20–30 Điều → truy vấn "thời gian thử việc 90 ngày"
✅ Đạt: Điều 25 nằm trong top 3
❌ Không đạt → đổi sang paraphrase-multilingual-MiniLM-L12-v2 NGAY
```
*Đây là rủi ro lớn nhất của Track B — phát hiện muộn sẽ rất tốn thời gian.*

**Bài 2 — Đồ thị dựng đúng**
```
Neo4j Browser: MATCH ()-[r:REFERENCES]->() RETURN count(r)
✅ Đạt: số quan hệ > 0 và kiểm tay 5 quan hệ ngẫu nhiên thấy đúng
❌ Không đạt: xem lại regex hoặc bước đối chiếu PostgreSQL
```

**Bài 3 — Mở rộng đồ thị hoạt động**
```
Truy vấn một điều khoản về thử việc
✅ Đạt: kết quả có cả Điều 25 (vector) LẪN Điều 24 (graph, nếu 25 dẫn chiếu 24)
```

**Bài 4 — Chặn trần hoạt động**
```
Truy vấn một điều khoản chung chung
✅ Đạt: số kết quả ≤ RAG_MAX_CONTEXT (8), không bao giờ vượt
```

---

## 8. RỦI RO ĐÃ BIẾT VÀ CÁCH XỬ LÝ

| Rủi ro | Dấu hiệu | Xử lý |
|---|---|---|
| **Embedding kém với tiếng Việt** | Truy vấn tiếng Việt trả kết quả không liên quan | Đổi sang `paraphrase-multilingual-MiniLM-L12-v2` — chỉ đổi tên trong `.env`, **không sửa code** |
| **Đồ thị dựng sai quan hệ** | Kết quả graph trả về điều luật không liên quan | Kiểm tra lại bước đối chiếu PostgreSQL; kiểm tay 10 quan hệ ngẫu nhiên |
| **Kho luật có quá ít dẫn chiếu** | `count(REFERENCES)` rất thấp so với số Điều | Graph ít tác dụng — vẫn chạy được nhờ vector (xem "van an toàn" bên dưới), và đây là **một phát hiện đáng báo cáo** |
| **Ngữ cảnh phình quá to** | LLM chậm, tốn nhiều token | Giảm `RAG_MAX_CONTEXT` hoặc `RAG_GRAPH_PER_NODE` |

### Van an toàn — hệ thống không bao giờ được sập vì đồ thị

```
NẾU Neo4j lỗi hoặc không kết nối được:
    ghi_log_canh_bao("Graph search thất bại — chỉ dùng vector")
    TRẢ VỀ ket_qua_vector          # vẫn chạy bình thường
```

> **Bắt buộc hiện thực van an toàn này.** Graph là *lớp tăng cường*, không phải điều kiện sống còn. Nếu Neo4j trục trặc giữa buổi demo, hệ thống phải tiếp tục chạy bằng vector chứ không được báo lỗi.

---

## 9. GraphRAG KHÔNG tự loại bỏ "ảo giác" — nhắc lại

Ba lớp bảo vệ, thiếu lớp nào cũng hỏng:

```
Lớp 1 — RETRIEVAL   : tìm đúng luật (vector)
Lớp 2 — GRAPH       : bổ sung căn cứ liên quan (đồ thị)
Lớp 3 — VALIDATION  : chặn LLM bịa trích dẫn  ← QUAN TRỌNG NHẤT, KHÔNG ĐƯỢC BỎ
```

GraphRAG chỉ **chuyển một phần rủi ro** từ "LLM bịa" sang "đồ thị dựng sai". Nếu đồ thị tạo nhầm quan hệ, LLM dù trung thực tuyệt đối vẫn nhận sai ngữ cảnh. Vì vậy **bước kiểm chứng `source_id`** (backend đối chiếu trích dẫn LLM trả về với danh sách đã gửi) vẫn giữ nguyên tầm quan trọng như thiết kế ban đầu.

---

## 10. CHECKLIST CHO AI DEV — TRACK B (23/9 – 13/10)

**Tuần 1 (23–29/9)**
- [ ] Học Cypher cơ bản qua Neo4j Browser (`localhost:7474`) — 1–2 ngày
- [ ] Thu thập Bộ luật Lao động 2019, chuẩn hoá JSON theo từng Điều
- [ ] Viết `chunker.py` — cắt luật thành Điều, lưu vào `legal_chunks`

**Tuần 2 (30/9–6/10)**
- [ ] Viết `vector_store.py` — embedding + dựng FAISS
- [ ] ⚠️ **Chạy Bài kiểm thử 1 (embedding tiếng Việt) — ưu tiên cao nhất tuần này**
- [ ] Viết `entity_extractor.py` — regex bắt dẫn chiếu
- [ ] Viết `graph_builder.py` — dựng node + quan hệ trong Neo4j
- [ ] Chạy Bài kiểm thử 2 (đồ thị dựng đúng)

**Tuần 3 (7–13/10)**
- [ ] Viết `graph_search.py` — truy vấn Cypher mở rộng
- [ ] Viết `hybrid_search.py` — gộp theo thuật toán mục 5
- [ ] Chạy Bài kiểm thử 3 và 4
- [ ] Viết khung eval harness (đo được riêng vector / vector+graph)

**Định nghĩa hoàn thành Track B:** gõ một điều khoản vào CLI → nhận danh sách điều luật đúng, mỗi dòng ghi rõ đến từ `vector` hay `graph`, số lượng không vượt trần.
