# 04 — GIẢI THÍCH BIẾN MÔI TRƯỜNG (.env)

> Mở file này khi tự hỏi: *"Biến này nghĩa là gì? Lấy giá trị ở đâu?"*

---

## Biến môi trường là gì và vì sao cần

Có những giá trị **không được viết thẳng vào code**:

- **Mật khẩu database, khoá API** — viết vào code rồi đẩy lên GitHub là ai cũng đọc được. Khoá AI bị lộ thì người lạ xài, nhóm mất tiền.
- **Giá trị khác nhau tuỳ máy** — máy bạn chạy database ở `localhost`, nhưng khi lên cloud thì địa chỉ khác. Viết cứng vào code thì mỗi lần đổi phải sửa code.

Giải pháp: để những giá trị đó trong file `.env` **nằm ngoài code**, và file này **không bao giờ được commit** (đã chặn trong `.gitignore`).

### Ba file cần tạo

| Phần | File mẫu | Sao chép thành |
|---|---|---|
| Backend | `.env.example` | `.env` |
| Mobile | `mobile/.env.example` | `mobile/.env` |
| Admin | `admin/.env.example` | `admin/.env.local` ⚠️ |

> ⚠️ Next.js (admin) dùng tên **`.env.local`**, không phải `.env`. Đây là quy ước riêng của Next.js.

---

## A. BACKEND — `.env`

### A1. Database

```
DATABASE_URL=postgresql://lexguard:lexguard123@localhost:5432/lexguard
```

Đọc như sau:

```
postgresql:// lexguard : lexguard123 @ localhost : 5432 / lexguard
             └─tên user┘ └─mật khẩu─┘  └─máy chủ─┘ └cổng┘ └tên DB┘
```

**Lấy ở đâu:** giữ nguyên nếu bạn chạy database bằng `docker compose up -d` — các giá trị này khớp với cấu hình trong `docker-compose.yml`.

### A2. Redis

```
REDIS_URL=redis://localhost:6379/0
```

Redis là nơi xếp hàng các việc nặng (phân tích hợp đồng) để chạy nền. **Giữ nguyên** nếu dùng docker compose.

### A3. Bảo mật / JWT

```
JWT_SECRET=
ACCESS_TOKEN_MINUTES=30
REFRESH_TOKEN_DAYS=14
```

**`JWT_SECRET`** là chuỗi bí mật để "ký" token đăng nhập — giống con dấu chống làm giả. Ai biết chuỗi này có thể tự tạo token giả và đăng nhập thành bất kỳ ai.

**Tự sinh bằng lệnh:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```
Chép kết quả dán vào. Mỗi người có thể dùng chuỗi khác nhau khi phát triển.

**`ACCESS_TOKEN_MINUTES`** — token chính hết hạn sau bao lâu. Để ngắn (30 phút) cho an toàn: nếu bị lộ thì cũng mau hết hiệu lực.

**`REFRESH_TOKEN_DAYS`** — sau bao nhiêu ngày thì bắt đăng nhập lại. Để dài (14 ngày) cho tiện người dùng.

### A4. Mô hình ngôn ngữ (LLM)

```
LLM_PROVIDER=anthropic
LLM_API_KEY=
LLM_MODEL=
LLM_TEMPERATURE=0.1
```

**`LLM_API_KEY`** — 🔑 **do nhóm trưởng cấp.** Đừng tự đăng ký tài khoản riêng, đừng chia sẻ ra ngoài nhóm, đừng chụp màn hình gửi đi. Mỗi lần gọi AI đều tốn tiền thật.

**`LLM_TEMPERATURE`** — độ "sáng tạo" của AI, từ 0 đến 1. Để **thấp (0.1)** vì bài toán pháp lý cần kết quả ổn định và nhất quán, không cần bay bổng. Để cao thì chạy hai lần ra hai kết quả khác nhau — rất tệ khi đánh giá độ chính xác.

### A5. Neo4j (đồ thị quan hệ điều luật)

```
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=lexguard123
```

Neo4j lưu **quan hệ giữa các điều luật** (Điều nào dẫn chiếu Điều nào, thuộc chương nào) — đây là phần "Graph" trong GraphRAG. Chi tiết: `docs/thiet-ke/GRAPHRAG_SPEC.md`.

**`NEO4J_URI`** — địa chỉ kết nối theo giao thức **Bolt** (giao thức riêng của Neo4j, khác HTTP). Cổng `7687` dùng để code kết nối; cổng `7474` (không có trong `.env`, gọi thẳng qua trình duyệt) là giao diện Neo4j Browser để xem đồ thị bằng hình.

**Giữ nguyên ba giá trị này** nếu chạy bằng `docker compose up -d` — khớp sẵn với cấu hình trong `docker-compose.yml`.

### A6. FAISS + Embedding (chỉ mục ngữ nghĩa)

```
EMBEDDING_MODEL=all-MiniLM-L6-v2
EMBEDDING_DIMENSION=384
FAISS_INDEX_PATH=./data/faiss.index
```

Embedding là công đoạn biến câu văn thành dãy số để máy so sánh **theo ý nghĩa**. FAISS là nơi lưu các dãy số đó — **không phải database**, chỉ là thư viện Python ghi ra file tĩnh (`backend/data/faiss.index.faiss` + `.pickle`).

**`EMBEDDING_MODEL`** — tên mô hình tạo embedding, **chạy tại máy, hoàn toàn miễn phí** (không cần khoá API như `LLM_API_KEY` ở trên). Lần chạy đầu tự tải về (~100MB), cần mạng; các lần sau chạy offline.

⚠️ **Nếu tiếng Việt cho kết quả kém**, đổi sang dòng dưới — chỉ đổi tên trong `.env`, **không sửa code**:
```
EMBEDDING_MODEL=paraphrase-multilingual-MiniLM-L12-v2
```
Cách kiểm tra chất lượng: xem `docs/01-CAI-DAT-MOI-TRUONG.md` mục 3B.3.

**`EMBEDDING_DIMENSION`** — độ dài dãy số mà mô hình tạo ra: **384** với `all-MiniLM-L6-v2` (mô hình cũ dùng 1536 là của một nhà cung cấp khác, **không áp dụng ở đây**). ⚠️ Đổi `EMBEDDING_MODEL` mà quên đổi số này theo đúng mô hình mới sẽ làm hỏng chỉ mục FAISS. Không có "database" nào phải khớp — vì **không có cột embedding trong PostgreSQL nữa**, toàn bộ nằm trong file FAISS.

**`FAISS_INDEX_PATH`** — nơi lưu file chỉ mục. Thư mục này đã bị chặn trong `.gitignore` (không commit `.faiss`/`.pickle` lên Git) vì dựng lại được bất cứ lúc nào bằng `build_graph.py`.

### A6b. Tham số GraphRAG (mở rộng theo quan hệ)

```
RAG_VECTOR_TOP_K=3
RAG_GRAPH_MAX_HOP=1
RAG_GRAPH_PER_NODE=2
RAG_MAX_CONTEXT=8
```

Bốn con số này điều khiển cách FAISS và Neo4j phối hợp. Giải thích đầy đủ (kèm lý do chọn từng con số): `docs/thiet-ke/GRAPHRAG_SPEC.md` mục 5.1.

- **`RAG_VECTOR_TOP_K`** — FAISS trả về mấy điều luật gần nghĩa nhất trước khi mở rộng theo đồ thị.
- **`RAG_GRAPH_MAX_HOP`** — mỗi điều luật được mở rộng thêm mấy "bước nhảy" trong đồ thị (1 = chỉ lấy điều được dẫn chiếu trực tiếp).
- **`RAG_GRAPH_PER_NODE`** — mỗi điều luật từ FAISS mở rộng thêm tối đa mấy điều liên quan.
- **`RAG_MAX_CONTEXT`** — trần cứng: tổng số điều luật gửi cho LLM không bao giờ vượt số này, dù hai bước trên tìm được nhiều hơn.

> ⚠️ **Đổi các con số này khi làm thí nghiệm ở Sprint 4 thì sửa ở đây, không sửa trong code** — đây chính là lý do chúng nằm trong `.env` thay vì viết cứng.

### A7. OCR

```
OCR_PROVIDER=vietocr
OCR_API_KEY=
```

**`vietocr`** — chạy ngay trên máy, miễn phí, chuyên tiếng Việt → khuyên dùng khi phát triển, không cần khoá.
**`google_vision`** — chính xác hơn nhưng tốn tiền và cần khoá API.

### A8. Đăng nhập Google

```
GOOGLE_CLIENT_ID=
```

Mã định danh ứng dụng do Google cấp, dùng để **xác minh** token đăng nhập gửi từ app. Nhóm trưởng tạo trên Google Cloud Console rồi cấp cho mọi người.

### A9. Quy tắc nghiệp vụ

```
SESSION_TTL_HOURS=24      # Sau 24 giờ, dữ liệu phân tích tự xoá (bảo vệ quyền riêng tư)
MAX_UPLOAD_MB=10          # File tối đa 10MB
CHAT_MAX_QUESTIONS=20     # Mỗi phiên hỏi tối đa 20 câu (kiểm soát chi phí AI)
RAG_TOP_K=5               # Mỗi điều khoản lấy 5 điều luật liên quan nhất
```

> ⚠️ Bốn con số này lấy từ tài liệu thiết kế. **Chỉ đổi khi cả nhóm thống nhất** — đổi lệch nhau sẽ khiến kết quả kiểm thử không so sánh được giữa các máy.

### A10. Môi trường chạy

```
ENVIRONMENT=development
DEBUG=true
CORS_ORIGINS=http://localhost:3000
```

**`CORS_ORIGINS`** — danh sách địa chỉ được phép gọi vào server. Mặc định là web admin chạy ở cổng 3000. Nếu web admin báo lỗi "CORS" thì kiểm tra biến này.

---

## B. MOBILE — `mobile/.env`

### B1. ⚠️ Địa chỉ server — chỗ hay sai nhất

```
API_BASE_URL=http://10.0.2.2:8000/api
```

**Vì sao không dùng `localhost`:** với điện thoại (hoặc máy ảo), chữ `localhost` nghĩa là **chính cái điện thoại đó**, chứ không phải máy tính của bạn. App sẽ đi tìm server trong chính nó và không thấy gì.

Giống như bạn nói *"gọi về nhà tôi"* nhưng người nghe lại hiểu là nhà **của họ**.

**Chọn đúng một dòng tuỳ cách chạy:**

| Cách chạy | Giá trị |
|---|---|
| Máy ảo Android | `http://10.0.2.2:8000/api` |
| Điện thoại thật, chung Wi-Fi | `http://192.168.1.XXX:8000/api` |
| Server đã lên cloud | `https://ten-server.onrender.com/api` |

**Tìm IP máy tính (cho trường hợp điện thoại thật):**
```bash
# Windows
ipconfig          → tìm dòng "IPv4 Address"
# macOS / Linux
ifconfig          → tìm địa chỉ dạng 192.168.x.x
```

`10.0.2.2` là **địa chỉ đặc biệt** mà máy ảo Android quy ước để trỏ về máy tính đang chạy nó.

### B2. Các biến khác

```
GOOGLE_CLIENT_ID_ANDROID=    # Client ID riêng cho Android, KHÁC với của backend
API_TIMEOUT_SECONDS=90       # Chờ tối đa 90s (phân tích hợp đồng lâu)
POLLING_INTERVAL_SECONDS=3   # Cứ 3 giây hỏi server "xong chưa?"
```

---

## C. ADMIN — `admin/.env.local`

```
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api
```

Web admin chạy trên trình duyệt ở **chính máy tính**, nên dùng `localhost` bình thường — khác với app di động.

**Vì sao có tiền tố `NEXT_PUBLIC_`:** Next.js quy định biến nào cần trình duyệt đọc được thì phải có tiền tố này. Biến không có tiền tố chỉ chạy được ở phía server.

> ⚠️ Vì `NEXT_PUBLIC_` là công khai với trình duyệt, **tuyệt đối không** đặt khoá API hay mật khẩu vào biến có tiền tố này.

---

## D. QUY TẮC AN TOÀN

**1. Không commit file `.env`.** Đã chặn trong `.gitignore`. Kiểm tra trước khi commit:
```bash
git status        # KHÔNG được thấy file .env trong danh sách
```

**2. Lỡ commit khoá API rồi thì sao?** Phải **huỷ khoá đó ngay** và tạo khoá mới. Xoá commit là **không đủ** — lịch sử Git vẫn giữ lại, người khác vẫn lấy được.

**3. Khi thêm biến mới:** thêm vào `.env` của mình **và** thêm dòng tương ứng (để trống giá trị) vào `.env.example`, rồi báo nhóm. Nếu không, người khác kéo code về sẽ lỗi mà không hiểu vì sao.

**4. Không gửi file `.env` qua chat.** Cần chia sẻ khoá thì dùng kênh riêng mà nhóm trưởng chỉ định.

---

## E. LỖI THƯỜNG GẶP

| Lỗi | Nguyên nhân | Cách sửa |
|---|---|---|
| `KeyError: 'DATABASE_URL'` | Chưa tạo file `.env` | Sao chép từ `.env.example` |
| `connection refused` (port 5432) | Database chưa chạy | `docker compose up -d` |
| `ServiceUnavailable` (Neo4j, port 7687) | Neo4j chưa chạy hoặc sai mật khẩu | `docker compose ps` kiểm tra `neo4j` đang `Up`; đối chiếu `NEO4J_PASSWORD` |
| `Can't load index` / lỗi đọc file `.faiss` | Chưa chạy `build_graph.py` lần nào, hoặc đổi `EMBEDDING_MODEL` mà chưa dựng lại chỉ mục | Chạy lại `python -m app.rag.build_graph` để dựng lại từ đầu |
| `Invalid API key` | Khoá sai hoặc còn trống | Hỏi nhóm trưởng |
| App Flutter lỗi mạng | Sai `API_BASE_URL` | Xem lại mục B1 |
| Web admin báo lỗi CORS | Thiếu địa chỉ trong `CORS_ORIGINS` | Thêm `http://localhost:3000` vào backend |
| Biến mới thêm mà không đọc được | Chưa khởi động lại server | Tắt và chạy lại |
