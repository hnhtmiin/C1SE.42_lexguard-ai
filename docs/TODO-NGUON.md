# Nguồn luật còn thiếu (TODO-NGUON)

Ghi nhận các văn bản chưa có nguồn đầy đủ trong `data/raw/`. Nguyên tắc: **không tự viết lại nội dung luật** — chỉ nạp verbatim từ file nguồn.

## 1. Thông tư 05/2024/TT-BXD (nhà ở)
- **Cần:** toàn văn các điều khoản của Thông tư.
- **Hiện có:** chỉ Phụ lục biểu mẫu — `data/raw/Luật Thuê Nhà/Phu luc Thong tu (FINAL 31.7.2024).docx`
  (tiêu đề: "Phụ lục I Mẫu giấy tờ chứng minh đối tượng, điều kiện được hưởng chính sách hỗ trợ về nhà ở xã hội
  (Kèm theo Thông tư số 05/2024/TT-BXD ngày 31/7/2024 …)").
- **Hành động khi có nguồn:** `.docx → .txt` (LibreOffice `--convert-to txt:Text` để giữ số tự động) →
  `data/scripts/chunk_to_json.py --law-type housing --version '05/2024/TT-BXD' --effective-date 2024-08-01` →
  `validate_laws.py` → `load_laws.py`.

## 2. 168/2026/NĐ-CP (tạm nạp từ bản dự thảo)
- **Đang nạp từ:** `data/raw/Luật Lao Động/1. Du thao Nghi dinh 18.5.2026.docx` — là **DỰ THẢO chưa số**
  (Số: `      /2026/NĐ-CP`, ngày để trống), chủ đề là *"Quy định chi tiết một số điều và biện pháp tổ chức,
  hướng dẫn thi hành Luật Dân số"* (16 điều) — **không phải phần thai sản** như mô tả ban đầu của kế hoạch.
- **Đã nạp** với `version = '168/2026/NĐ-CP'`, `effective_date = 2026-07-01` theo yêu cầu người dùng.
- **Cần:** bản chính thức có số/ngày khi ban hành → nạp lại để thay thế.

## 3. Bộ luật Lao động 2019 — bản hợp nhất sau Luật 52/2026/QH16
- **Vướng:** Luật 52/2026/QH16 chỉ chứa **điều khoản sửa đổi** ("Sửa đổi, bổ sung khoản 2 Điều 52 như sau: …"),
  không có toàn văn điều sau khi sửa. Vì vậy **không thể tạo bản mới verbatim** cho các Điều
  52, 53, 54, 73, 92, 112, 119, 133, 151, 202, 205, 211, 214 (và Điều 139 theo Luật Dân số Điều 29 khoản 1).
- **Thêm:** lược đồ hiện tại chỉ có hiệu lực ở cấp **văn bản** (`legal_documents.effective_from/effective_to`,
  migration 0007), chưa có hiệu lực theo từng điều → không diễn đạt được "bản cũ hết hiệu lực 28/2/2027".
- **Cần:** file BLLĐ **hợp nhất** (hoặc văn bản hợp nhất 2026/2027) để tạo phiên bản
  `45/2019/QH14@2027-03-01`; khi đó bản cũ đặt `effective_to = 2027-02-28`.
- Hiện tại: Luật 52/2026/QH16 và Luật Dân số 113/2025/QH15 **đã có trong kho** nên truy vấn vẫn trích được
  căn cứ; chỉ thiếu "bản hợp nhất" của BLLĐ.
