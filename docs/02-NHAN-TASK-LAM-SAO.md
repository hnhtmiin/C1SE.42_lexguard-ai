# 02 — NHẬN MỘT TASK THÌ BẮT ĐẦU TỪ ĐÂU

> Đây là file bạn sẽ mở lại nhiều lần nhất. Mỗi khi nhận việc mới, làm theo đúng 7 bước dưới đây.

---

## Quy trình 7 bước (áp dụng cho mọi task)

```
1. Đọc kỹ task           →  Hiểu phải làm gì
2. Tra API Contract      →  Biết dữ liệu vào/ra
3. Tạo nhánh Git         →  Không code thẳng vào main
4. Xác định file cần sửa →  Biết viết ở đâu
5. Code                  →  Theo đúng thứ tự lớp
6. Tự kiểm tra           →  Chạy thử trước khi báo xong
7. Tạo Pull Request      →  Nhờ người khác xem lại
```

Dưới đây giải thích từng bước, kèm **ví dụ thật xuyên suốt**.

---

## Ví dụ xuyên suốt

Giả sử bạn nhận task:

> **LEX-021 — Làm API tải hợp đồng lên**

---

## BƯỚC 1 — Đọc kỹ task, hỏi lại nếu chưa rõ

Trước khi mở code, trả lời được ba câu:

- **Ai dùng chức năng này?** → Người dùng cuối, trên app Flutter.
- **Đầu vào là gì?** → File hợp đồng + loại hợp đồng.
- **Đầu ra là gì?** → Mã phiên làm việc + văn bản đã trích xuất.

Chưa rõ thì **hỏi ngay trong nhóm**, đừng đoán. Code sai hướng nửa ngày tốn hơn hỏi một câu.

---

## BƯỚC 2 — Tra API Contract (bước quan trọng nhất)

Mở `docs/thiet-ke/API_CONTRACT_LexGuardAI.md`, tìm đúng endpoint của task.

Với LEX-021, tìm thấy mục `POST /api/contracts/upload`. Đọc và ghi ra ba thứ:

**Nhận vào gì:**
```
file: <contract.pdf | contract.docx | photo.jpg>
contract_type: "labor" | "lease"   (BẮT BUỘC)
```

**Trả về gì:**
```json
{
  "session_id": "9c1e...",
  "filename": "hopdong.pdf",
  "extraction_method": "pdf",
  "contract_type": "labor",
  "text": "HỢP ĐỒNG LAO ĐỘNG...",
  "status": "extracted",
  "expires_at": "2026-09-09T10:30:00Z"
}
```

**Lỗi nào có thể xảy ra:**
```
413 FILE_TOO_LARGE          — file quá 10MB
415 UNSUPPORTED_FILE_TYPE   — không phải pdf/docx/png/jpg
422 EXTRACTION_FAILED       — đọc file thất bại
```

> ⚠️ **API Contract là luật.** Không tự đổi tên trường, không tự thêm/bớt trường. Nếu thấy nó thiếu gì đó thật sự, **nêu trong nhóm** để cả ba bên cùng chốt — vì đổi một chỗ là hai bên kia phải sửa theo.

---

## BƯỚC 3 — Tạo nhánh Git riêng

**Không bao giờ code thẳng vào `main`.**

```bash
git checkout main
git pull origin main                      # lấy code mới nhất
git checkout -b feature/LEX-021-upload-api
```

Quy ước đặt tên nhánh: `feature/<mã-task>-<mô-tả-ngắn-không-dấu>`

---

## BƯỚC 4 — Xác định file cần sửa

Mở `03-GIAI-THICH-TUNG-FILE.md` để tra. Với LEX-021 (backend), sẽ đụng vào:

| File | Sửa gì |
|---|---|
| `app/schemas/contract.py` | Định nghĩa khuôn dữ liệu vào/ra |
| `app/api/contracts.py` | Khai báo endpoint, nhận request |
| `app/services/document_service.py` | Logic: đọc file, tạo phiên |
| `app/repositories/analysis_repository.py` | Lưu phiên vào database |
| `app/models/analysis.py` | Bảng `analysis_sessions` (nếu chưa có) |

---

## BƯỚC 5 — Code theo đúng thứ tự lớp

Đây là phần dễ rối nhất với người mới. **Backend có 4 lớp**, và phải code **từ trong ra ngoài**:

```
Model       (bảng trong database)
   ↑
Repository  (câu lệnh truy vấn database)
   ↑
Service     (logic nghiệp vụ — phần lớn công việc ở đây)
   ↑
Router/API  (nhận request, gọi service, trả kết quả)
```

### Vì sao phải tách 4 lớp

Hình dung một nhà hàng:

- **Model** = kho nguyên liệu (dữ liệu nằm ở đâu)
- **Repository** = người vào kho lấy đồ (chỉ người này được vào kho)
- **Service** = đầu bếp (nấu món — chứa logic)
- **Router** = phục vụ bàn (nhận order, bưng món ra)

Nếu phục vụ bàn tự vào kho nấu ăn thì lúc đầu có vẻ nhanh, nhưng khi nhà hàng đông lên sẽ loạn. Tách lớp để: sửa cách lưu dữ liệu chỉ cần sửa Repository; kiểm thử logic chỉ cần thay Repository bằng dữ liệu giả.

### Thứ tự code cụ thể cho LEX-021

**① Model** — khai báo bảng `analysis_sessions` trong `app/models/analysis.py` (theo đúng ERD trong `docs/thiet-ke/DATABASE_ERD_LexGuardAI.md`).

**② Repository** — trong `app/repositories/analysis_repository.py`, viết hàm tạo phiên mới và lưu vào database. **Chỉ file này được thao tác trực tiếp với database.**

**③ Service** — trong `app/services/document_service.py`, viết logic: kiểm tra định dạng file → kiểm tra dung lượng → đọc văn bản (DOCX / PDF / OCR) → gọi repository lưu phiên → trả kết quả.

**④ Schema** — trong `app/schemas/contract.py`, khai báo khuôn dữ liệu trả về **đúng y hệt** API Contract.

**⑤ Router** — trong `app/api/contracts.py`, khai báo endpoint: nhận file, kiểm tra đăng nhập, gọi service, trả response. **Không viết logic ở đây.**

> 💡 **Nguyên tắc vàng:** nếu thấy mình đang viết logic phức tạp trong file `api/`, hoặc viết câu lệnh database trong file `services/` — là đang làm sai lớp.

### Nếu task là GraphRAG (Track B)

Thứ tự khác hẳn — **không phải 4 lớp**, mà theo chuỗi phụ thuộc dữ liệu:

```
config.py → chunker.py → vector_store.py → entity_extractor.py
   → graph_builder.py → graph_search.py → hybrid_search.py
```

**Ba quy tắc riêng cho Track B:**

1. **Đọc `docs/thiet-ke/GRAPHRAG_SPEC.md` trước.** Mọi quyết định (node có thuộc tính gì, mở rộng mấy bước, gộp thế nào) **đã chốt sẵn** — không tự quyết định, không đoán.
2. **Test từng file bằng CLI trước khi ghép.** Ví dụ viết xong `vector_store.py` thì chạy thử luôn: nạp 20 Điều, gõ một câu, xem có ra đúng Điều mong đợi không. Đừng viết hết rồi mới test — lỗi sẽ rất khó tìm.
3. **Mọi tham số đọc từ `.env`**, không hardcode. Ví dụ `RAG_MAX_CONTEXT` phải đọc qua `config.py`, không viết thẳng số `8` vào code — vì sẽ cần chỉnh khi làm thí nghiệm ở Sprint 4.

**Ví dụ task LEX-042 "Dựng quan hệ REFERENCES trong Neo4j":**
- Đọc GRAPHRAG_SPEC mục 3 (schema quan hệ) và mục 4 (thuật toán dựng đồ thị)
- Sửa `entity_extractor.py` (regex bắt "Điều N") và `graph_builder.py` (tạo quan hệ)
- **Nhớ bước đối chiếu PostgreSQL** trước khi tạo quan hệ — bỏ bước này là tạo ra node "ma"
- Test: mở Neo4j Browser, chạy `MATCH ()-[r:REFERENCES]->() RETURN count(r)` — phải > 0, rồi kiểm tay 5 quan hệ ngẫu nhiên xem có đúng không

### Nếu task là Mobile

Thứ tự tương tự nhưng khác tên:

```
Model (kiểu dữ liệu)  →  Service (gọi API)  →  Provider (trạng thái)  →  Screen (giao diện)
```

**Mẹo lớn cho Mobile:** không cần chờ backend làm xong. Lấy thẳng ví dụ JSON trong API Contract làm **dữ liệu giả**, dựng giao diện trước. Khi backend xong thì chỉ đổi từ dữ liệu giả sang gọi API thật — giao diện không phải sửa gì.

---

## BƯỚC 6 — Tự kiểm tra trước khi báo xong

> 📄 Xem đầy đủ cách kiểm thử theo từng loại task ở `05-KIEM-THU-SAU-TASK.md`. Tóm tắt nhanh bên dưới.

**Backend:** mở `http://localhost:8000/docs`, tìm endpoint vừa làm, bấm **"Try it out"** rồi thử thật.

Phải thử cả **trường hợp đúng** và **trường hợp lỗi**:

- ✔ Tải file PDF hợp lệ → trả về đúng khuôn trong API Contract chưa?
- ✔ Tải file 20MB → có trả `413 FILE_TOO_LARGE` không?
- ✔ Tải file `.zip` → có trả `415 UNSUPPORTED_FILE_TYPE` không?
- ✔ Không đăng nhập → có trả `401` không?

**Mobile:** chạy trên máy ảo, bấm thử luồng thật, thử cả khi tắt mạng.

> ⚠️ "Chạy được trên máy tôi" **chưa phải là xong**. Phải thử cả các trường hợp lỗi — vì người dùng thật sẽ làm đủ thứ mình không ngờ tới.

---

## BƯỚC 7 — Tạo Pull Request

```bash
git add .
git commit -m "feat(backend): thêm API tải hợp đồng lên"
git push origin feature/LEX-021-upload-api
```

Lên GitHub tạo **Pull Request** vào nhánh `main`, mô tả ngắn: làm gì, đã test những gì.

Nhờ **ít nhất một người** trong nhóm xem lại. Được duyệt rồi mới gộp vào `main`.

### Quy ước đặt tên commit

```
feat(backend): thêm API tải hợp đồng lên       ← tính năng mới
fix(mobile): sửa lỗi hiển thị mức rủi ro       ← sửa lỗi
docs(api): cập nhật schema kết quả             ← sửa tài liệu
refactor(backend): tách hàm xử lý OCR          ← dọn code, không đổi chức năng
test(backend): thêm test cho upload API        ← thêm kiểm thử
```

---

## Khi nào một task được coi là XONG

Không phải "code chạy được". Phải đủ **cả 5**:

- ✔ Chạy đúng chức năng như mô tả trong task
- ✔ Đúng khuôn dữ liệu trong API Contract
- ✔ Xử lý được các trường hợp lỗi
- ✔ Có ít nhất một kiểm thử
- ✔ Pull Request được duyệt và đã gộp vào `main`

---

## Ba lỗi người mới hay mắc

**1. Code thẳng vào `main`.** Hậu quả: đè lên code người khác, khó lần lại lỗi. → Luôn tạo nhánh riêng.

**2. Tự đổi tên trường trong API cho "dễ đọc hơn".** Hậu quả: app gọi vào thì lỗi, mất cả buổi dò. → API Contract là luật, muốn đổi phải họp nhóm.

**3. Viết hết mọi thứ vào một file.** Hậu quả: 500 dòng trong `api/contracts.py`, không ai đọc nổi, sửa một chỗ hỏng ba chỗ. → Tách đúng 4 lớp như Bước 5.

---

## Bị kẹt

Thử theo thứ tự: đọc lại API Contract (phần lớn câu hỏi có đáp án ở đó) → xem `03-GIAI-THICH-TUNG-FILE.md` → xem `/docs` của server → đọc kỹ dòng lỗi (thường nói rõ file và dòng nào) → hỏi nhóm.

**Kẹt quá 4 tiếng ở cùng một chỗ thì phải nói ra.** Không ai đánh giá bạn vì hỏi; nhưng ôm việc một tuần không xong thì cả nhóm trễ theo.
