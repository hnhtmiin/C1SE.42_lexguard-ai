# 05 — KIỂM THỬ SAU MỖI TASK

> Mở file này ở **Bước 6** của quy trình nhận task (`02-NHAN-TASK-LAM-SAO.md`) — ngay trước khi tạo Pull Request.

---

## Vì sao kiểm thử lúc code song song lại khó

Ba nhóm làm cùng lúc, nên khi bạn xong một task, rất có thể **phần đối tác chưa xong**: Mobile viết xong màn hình nhưng Backend chưa có API thật; Backend viết xong API nhưng AI chưa nạp xong kho luật.

Nếu chờ tất cả cùng xong mới test, cả nhóm sẽ ngồi im chờ nhau. Cách đúng là kiểm thử theo **ba tầng**, từ hẹp đến rộng — không tầng nào cần chờ tầng khác.

```
Tầng 1 — TỰ KIỂM THỬ       Không cần chờ ai. Làm sau MỌI task.
Tầng 2 — KIỂM THỬ QUA /docs  Cần phần mình chạy được. Làm khi test API thật.
Tầng 3 — KIỂM THỬ NỐI THẬT   Cần nhiều phần đã xong. Làm định kỳ, không phải mỗi task.
```

---

## TẦNG 1 — Tự kiểm thử (làm sau MỌI task, không chờ ai)

Nguyên tắc: **giả lập phần mình chưa có**, chỉ kiểm tra đúng phần mình vừa viết.

### Nếu bạn là Backend Dev

Viết một bài kiểm thử tự động (dùng `pytest`), **thay Repository thật bằng dữ liệu giả** — không cần database chạy, không cần AI thật.

Ví dụ với task "API tải hợp đồng lên":

```python
# backend/tests/test_contracts.py

def test_upload_file_qua_lon_bi_tu_choi():
    """File 15MB phải bị từ chối với mã lỗi đúng."""
    response = client.post("/api/contracts/upload", files={"file": file_15mb})
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"

def test_upload_dung_dinh_dang_thi_thanh_cong():
    response = client.post("/api/contracts/upload", files={"file": file_pdf_hop_le})
    assert response.status_code == 201
    assert response.json()["status"] == "extracted"
    assert "session_id" in response.json()
```

**Nguyên tắc quan trọng:** một bài test cho **một hành vi**. Với mỗi endpoint, luôn viết đủ ba loại:

| Loại | Kiểm tra gì | Ví dụ |
|---|---|---|
| Đường chính | Dữ liệu đúng → kết quả đúng | Tải file PDF hợp lệ → trả `201` |
| Đường lỗi | Dữ liệu sai → đúng mã lỗi | File 15MB → trả `413 FILE_TOO_LARGE` |
| Đường biên | Trường hợp ranh giới | File đúng 10MB (giới hạn) → vẫn được nhận |

Chạy toàn bộ test:
```bash
cd backend
pytest
```

### Nếu bạn là Mobile Dev

**Không cần chờ Backend xong.** Tạo dữ liệu giả **đúng y hệt** ví dụ JSON trong API Contract, gán thẳng vào màn hình để xem giao diện có đúng không.

```dart
// Dữ liệu giả tạm thời — LẤY NGUYÊN VĂN từ API Contract mục 4.2
final ketQuaGia = {
  "session_id": "9c1e...",
  "status": "completed",
  "summary": {"high": 2, "medium": 1, "low": 4, "insufficient": 1},
  "clauses": [ /* ... đúng khuôn trong tài liệu ... */ ]
};
```

Tự kiểm tra bằng mắt: màu sắc theo mức rủi ro đã đúng chưa? Trường hợp `insufficient_evidence` (không đủ căn cứ) có hiển thị khác với rủi ro thấp không? Nếu danh sách `citations` rỗng, giao diện có vỡ không?

**Khi Backend đã xong thật:** chỉ đổi đúng **một dòng** — từ đọc dữ liệu giả sang gọi API thật. Nếu màn hình đã viết đúng theo khuôn API Contract từ đầu, sẽ chạy ngay không cần sửa gì thêm.

### Nếu bạn là Admin Dev

Tương tự Mobile — dùng dữ liệu giả đúng khuôn trong `GET /admin/statistics`, `GET /admin/users`... để dựng giao diện trước.

---

## TẦNG 2 — Kiểm thử qua `/docs` (khi phần của bạn đã chạy thật)

Dành cho Backend Dev khi vừa viết xong một endpoint thật (không còn giả lập).

**Các bước:**

1. Chạy server: `uvicorn app.main:app --reload`
2. Mở `http://localhost:8000/docs`
3. Tìm đúng endpoint, bấm **"Try it out"**
4. Thử với dữ liệu **giống ví dụ trong API Contract**
5. Đối chiếu kết quả trả về — **từng tên trường một** — với khuôn đã ghi trong tài liệu

**Danh sách kiểm tra nhanh:**

- [ ] Tên trường trả về đúng chính tả (viết đúng `session_id`, không phải `sessionId` hay `session_Id`)
- [ ] Kiểu dữ liệu đúng (số vẫn là số, không biến thành chuỗi `"5"`)
- [ ] Gọi thiếu trường bắt buộc → trả `400 VALIDATION_ERROR` kèm `details.fields`
- [ ] Gọi khi chưa đăng nhập → trả `401`
- [ ] Gọi hai lần liên tiếp (nếu có state machine) → lần hai trả `409 INVALID_STATE`

> 💡 Sai một chữ hoa/thường trong tên trường (`Status` thay vì `status`) là lỗi phổ biến nhất khiến Mobile báo "gọi được nhưng không hiển thị gì" — vì app tìm đúng tên trường mà không thấy.

---

## TẦNG 3 — Kiểm thử nối thật (định kỳ, không phải sau từng task)

Đây là lúc **thật sự chạy Backend + Mobile cùng lúc**, xem chúng nói chuyện được với nhau không. Không làm sau mỗi task nhỏ — làm **theo mốc**, ví dụ cuối mỗi tuần hoặc khi một luồng lớn (như "tải lên → xem kết quả") đã có đủ các mảnh.

**Chuẩn bị:**
1. Bật Backend: `uvicorn app.main:app --reload`
2. Sửa `mobile/.env`: trỏ `API_BASE_URL` về đúng địa chỉ Backend (xem `04-GIAI-THICH-ENV.md` mục B1)
3. Chạy app: `flutter run`

**Kiểm thử theo kịch bản người dùng thật**, không phải từng API riêng lẻ:

```
Kịch bản: "Tải hợp đồng và xem báo cáo"
  1. Mở app → đăng nhập
  2. Bấm "New scan" → chọn file PDF thật
  3. Xem màn Review & Edit → văn bản có đọc đúng không?
  4. Bấm "Check for risks" → có chuyển sang màn Analyzing không?
  5. Đợi kết quả → màn Result có hiện đúng số điều khoản, đúng màu rủi ro không?
  6. Bấm vào một điều khoản → trích dẫn luật có hiện đúng không?
```

Ghi lại **ngay** trong nhóm chat nếu có bước nào vỡ — đừng tự sửa một mình nếu lỗi nằm ở phần người khác phụ trách.

---

## Checklist theo loại task

### Task thêm một API mới (Backend)

- [ ] Viết test cho đường chính + đường lỗi + đường biên (Tầng 1)
- [ ] Tự gọi thử qua `/docs`, đối chiếu từng trường với API Contract (Tầng 2)
- [ ] Kiểm tra đã xử lý đúng các mã lỗi liệt kê trong API Contract cho endpoint đó
- [ ] Nếu đụng tới bảng mới/cột mới → đã tạo migration Alembic chưa?

### Task thêm một màn hình mới (Mobile/Admin)

- [ ] Dựng bằng dữ liệu giả đúng khuôn JSON trong API Contract (Tầng 1)
- [ ] Thử với dữ liệu "xấu": danh sách rỗng, chuỗi rất dài, thiếu trường tuỳ chọn — giao diện có vỡ không?
- [ ] Thử trạng thái lỗi: mất mạng, server trả `500` — có thông báo cho người dùng không, hay app treo?
- [ ] Khi Backend đã có thật → nối thử (Tầng 3) trước khi tạo Pull Request

### Task đổi cấu trúc database

- [ ] Đã tạo migration bằng `alembic revision --autogenerate`, không sửa tay database
- [ ] Chạy `alembic upgrade head` trên máy mình để chắc chắn migration không lỗi
- [ ] Báo trong nhóm — vì mọi người cần `git pull` rồi tự chạy `alembic upgrade head` trên máy họ để có cấu trúc bảng giống nhau

### Task về phần AI/RAG

- [ ] Test bằng câu hỏi mẫu trước, **chưa vội tích hợp**: gõ một câu (vd "thử việc 90 ngày") → có ra đúng Điều luật mong đợi không?
- [ ] Kiểm tra riêng phần kiểm chứng trích dẫn: cố tình cho AI trả `source_id` giả → hệ thống có loại bỏ đúng không?
- [ ] Chỉ ghép vào pipeline chính sau khi bước trên đã ổn

---

## Ba lỗi thường gặp khi kiểm thử

**1. Chỉ thử "đường chính", quên đường lỗi.** Test một lần thấy chạy được là coi như xong — nhưng người dùng thật sẽ bấm sai, mất mạng, gửi file hỏng. Luôn thử cả ba loại (chính/lỗi/biên) như bảng ở Tầng 1.

**2. Mobile chờ Backend xong 100% mới bắt đầu code.** Sai — dùng dữ liệu giả đúng khuôn API Contract để code song song, không phải ngồi chờ.

**3. Sửa lỗi ở "đầu bên kia" một mình.** Nếu app gọi API mà kết quả sai, đừng tự ý sửa API Contract hay code Backend một mình để "cho chạy được". Báo nhóm — có thể là lỗi hiểu sai khuôn dữ liệu, sửa sai chỗ sẽ tạo thêm lệch pha.

---

## Tóm tắt một câu

**Tầng 1 tự làm luôn, không chờ ai. Tầng 2 làm khi phần mình chạy thật. Tầng 3 làm định kỳ theo mốc, không phải sau từng task.** Cứ theo đúng ba tầng này, code song song mà không cần đợi nhau.
