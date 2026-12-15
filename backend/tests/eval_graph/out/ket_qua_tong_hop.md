# Kết quả eval: vector-only vs hybrid (graph) — retrieval tầng context

- Chạy lúc: 2026-11-17 11:47:06 · thời gian: 30s · máy: linux
- EMBEDDING_MODEL: `Qwen/Qwen3-Embedding-0.6B` · RAG_VECTOR_TOP_K=3 · RAG_GRAPH_PER_NODE=2 · RAG_MAX_CONTEXT=8
- Graph: 27 cạnh REFERENCES (từ refs_pairs.json, khớp Neo4j) · số câu: A=14, B=7, C=5
- hybrid chạy 2 lần/câu; câu có kết quả khác nhau giữa các lần: không
- LLM: KHÔNG gọi. Đo thuần retrieval, tất định (trừ Cypher LIMIT không ORDER BY).

## Bảng tổng hợp (full = full recall; recall/precision = trung bình nhóm)

| Nhóm | n | Cấu hình | Hit any | Full recall | Recall TB | Precision TB |
|---|---|---|---|---|---|---|
| A (cần dẫn chiếu) | 14 | vector@3 | 12/14 | 4/14 | 0.57 | 0.38 |
| A (cần dẫn chiếu) | 14 | vector@8 | 14/14 | 11/14 | 0.89 | 0.22 |
| A (cần dẫn chiếu) | 14 | hybrid | 12/14 | 11/14 | 0.82 | 0.30 |
| B (một điều là đủ) | 7 | vector@3 | 7/7 | 7/7 | 1.00 | 0.33 |
| B (một điều là đủ) | 7 | vector@8 | 7/7 | 7/7 | 1.00 | 0.12 |
| B (một điều là đủ) | 7 | hybrid | 7/7 | 7/7 | 1.00 | 0.29 |
| C (gần cạnh, không cần) | 5 | vector@3 | 5/5 | 5/5 | 1.00 | 0.33 |
| C (gần cạnh, không cần) | 5 | vector@8 | 5/5 | 5/5 | 1.00 | 0.12 |
| C (gần cạnh, không cần) | 5 | hybrid | 5/5 | 5/5 | 1.00 | 0.19 |

**Graph rescued (hybrid full, vector@8 KHÔNG full): 2**
- A03: đường đi graph ['40->62', '41->46', '41->36', '43->47', '43->44'] · hybrid=['LĐ-Đ62', 'LĐ-Đ46', 'LĐ-Đ36', 'LĐ-Đ47', 'LĐ-Đ44', 'LĐ-Đ40', 'LĐ-Đ41', 'LĐ-Đ43']
- A04: đường đi graph ['42->47', '42->44', '45->34'] · hybrid=['LĐ-Đ47', 'LĐ-Đ44', 'LĐ-Đ34', 'LĐ-Đ42', 'LĐ-Đ43', 'LĐ-Đ45']

**Graph hurt (vector@8 full, hybrid KHÔNG): 2**
- A05: vN=['LĐ-Đ99', 'LĐ-Đ40', 'LĐ-Đ46', 'LĐ-Đ47', 'LĐ-Đ42', 'LĐ-Đ48', 'LĐ-Đ43', 'LĐ-Đ41'] · hybrid=['LĐ-Đ29', 'LĐ-Đ62', 'LĐ-Đ36', 'LĐ-Đ34', 'LĐ-Đ99', 'LĐ-Đ40', 'LĐ-Đ46']
- A11: vN=['LĐ-Đ20', 'LĐ-Đ34', 'LĐ-Đ45', 'LĐ-Đ36', 'LĐ-Đ39', 'LĐ-Đ31', 'LĐ-Đ35', 'LĐ-Đ41'] · hybrid=['LĐ-Đ47', 'LĐ-Đ46', 'LĐ-Đ20', 'LĐ-Đ34', 'LĐ-Đ45']

**Too easy (nhóm A mà vector@3 đã full — KHÔNG tính làm bằng chứng cho graph): 4**
- A02: v3=['LĐ-Đ29', 'LĐ-Đ99', 'LĐ-Đ97']
- A08: v3=['LĐ-Đ45', 'LĐ-Đ34', 'LĐ-Đ38']
- A12: v3=['LĐ-Đ18', 'LĐ-Đ14', 'LĐ-Đ24']
- A14: v3=['LĐ-Đ37', 'LĐ-Đ36', 'LĐ-Đ34']

## Nhóm A chưa đạt full recall ở hybrid — chẩn đoán

- A05: v3=['LĐ-Đ99', 'LĐ-Đ40', 'LĐ-Đ46'] · hybrid=['LĐ-Đ29', 'LĐ-Đ62', 'LĐ-Đ36', 'LĐ-Đ34', 'LĐ-Đ99', 'LĐ-Đ40', 'LĐ-Đ46'] · limit2=True · Điều gold không lọt top-3 vector → graph không được kích hoạt (không có seed); thiếu trong hybrid: LĐ-Đ42,LĐ-Đ47
- A10: v3=['LĐ-Đ35', 'LĐ-Đ99', 'LĐ-Đ48'] · hybrid=['LĐ-Đ39', 'LĐ-Đ16', 'LĐ-Đ29', 'LĐ-Đ35', 'LĐ-Đ99', 'LĐ-Đ48'] · limit2=True · nguy cơ bị cắt bởi LIMIT 2: LĐ-Đ35 bậc 5>2; thiếu trong hybrid: LĐ-Đ97
- A11: v3=['LĐ-Đ20', 'LĐ-Đ34', 'LĐ-Đ45'] · hybrid=['LĐ-Đ47', 'LĐ-Đ46', 'LĐ-Đ20', 'LĐ-Đ34', 'LĐ-Đ45'] · limit2=True · Điều gold không lọt top-3 vector → graph không được kích hoạt (không có seed); thiếu trong hybrid: LĐ-Đ31,LĐ-Đ36

## Câu nhóm A đủ điều kiện làm bằng chứng (không too_easy)

- A01: v3_full=False vN_full=True hy_full=True
- A03: v3_full=False vN_full=False hy_full=True
- A04: v3_full=False vN_full=False hy_full=True
- A05: v3_full=False vN_full=True hy_full=False
- A06: v3_full=False vN_full=True hy_full=True
- A07: v3_full=False vN_full=True hy_full=True
- A09: v3_full=False vN_full=True hy_full=True
- A10: v3_full=False vN_full=False hy_full=False
- A11: v3_full=False vN_full=True hy_full=False
- A13: v3_full=False vN_full=True hy_full=True
