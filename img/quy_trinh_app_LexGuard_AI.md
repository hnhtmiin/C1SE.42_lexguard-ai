# LexGuard AI — Quy trình hoạt động của app (dùng để lập kế hoạch code)

> Nguồn: file `quy_trình_app_chạy.docx` (luồng + ảnh thiết kế). Tài liệu này sắp xếp lại theo module, màn hình, hành vi và điều kiện chuyển màn để dev có thể chia task trực tiếp.
> Mô tả app: kiểm tra rủi ro hợp đồng bằng AI ("Review your contract before you sign"). Chỉ là công cụ tham khảo, không thay thế luật sư.

---

## 1. Tổng quan luồng

```mermaid
flowchart TD
    START([Mở app]) --> LOGIN[A1 Đăng nhập]
    LOGIN -->|Đăng nhập thành công| HOME

    LOGIN -->|Forgot password?| FP1[A2 Quên mật khẩu - nhập email]
    FP1 -->|Gửi OTP| TOAST[Toast: Đã gửi mã OTP]
    TOAST --> FP2[A3 Nhập OTP]
    FP2 -->|Nhập OTP| RP1[A4 Đặt mật khẩu mới]
    RP1 -->|Cập nhật| RP2[A5 Thông báo đổi thành công]
    RP2 --> LOGIN

    subgraph MAIN [Khung chính - Bottom Tab]
        HOME[B1 Home]
        HIST[B2 History]
        PROF[B3 Profile]
    end

    HOME -->|Create contract| C1[C1 Chọn template + điền thông tin]
    C1 --> C2[C2 Thông tin các bên]
    C2 --> C3[C3 Checklist + Generate Contract]

    HOME -->|New scan| S1[D1 New scan]
    S1 -->|Take photo| CAM[D2 Xin quyền camera -> Chụp]
    CAM --> S1
    S1 -->|Choose file| FILE[Chọn ảnh/file trong máy]
    FILE --> S1
    S1 -->|Upload and continue| R1[D3 Review and edit - OCR]
    R1 -->|Export draft| EXP1[(Xuất file nội dung văn bản)]
    R1 -->|Check for risks| AN[E1 Đang phân tích]
    AN -->|Thất bại| FAIL[E2 Analysis failed]
    FAIL -->|Try again| AN
    FAIL -->|Back to Review and edit| R1
    AN -->|Thành công| RES[E3 Kết quả phân tích]
    RES -->|View full article| ART[E4 Full article text]
    ART -->|Close| RES
    RES -->|Ask more about this clause| CHAT[F1 Chat theo điều khoản]
    CHAT -->|New analysis| AN
    RES -->|Export PDF report| EXP2[(Xuất PDF báo cáo)]

    PROF -->|Đăng xuất| LOGIN
    PROF -->|Xoá tài khoản + xác nhận| LOGIN
```

---

## 2. Điều hướng chung

| Thành phần | Mô tả |
|---|---|
| Màn khởi động | Luôn là **A1 Đăng nhập** nếu chưa có phiên đăng nhập |
| Bottom Tab (3 mục, thứ tự cố định) | **Home → History → Profile**; bấm tab nào chuyển sang giao diện tab đó |
| Hiển thị Bottom Tab | Chỉ hiện ở 3 màn gốc B1/B2/B3. Các màn con (tạo contract, scan, profile con, kết quả, chat…) là màn full-screen có nút Back |
| Đăng xuất / xoá tài khoản | Huỷ phiên, quay về A1 và xoá toàn bộ stack điều hướng |

---

## 3. Module A — Xác thực

### A1. Đăng nhập
- Thành phần: logo + tên **LexGuard AI**, ô Email, ô Password, checkbox *Remember me*, link **Forgot password?**, nút **Log in**, nút **Continue with Google**, link **Create an account**.
- Validate (hiện lỗi đỏ dưới ô): email phải hợp lệ ("Please enter a valid business email address"); mật khẩu tối thiểu 8 ký tự.
- Hành vi:
  - Log in thành công → **B1 Home**.
  - Forgot password? → **A2**.
- Chưa có mô tả trong file (xem mục 9): Continue with Google, Create an account.

### A2. Quên mật khẩu — nhập email
- Ô Email (placeholder `minh@company.vn`), nút **Gửi OTP**, link **Quay lại đăng nhập**, nút Back.
- Bấm **Gửi OTP**:
  1. Hiện thông báo (toast/popup) giữa màn hình: **"Đã gửi mã OTP — Hãy kiểm tra hộp thư và nhập mã. Liên kết hết hạn sau 30 phút."**
  2. Sau đó chuyển sang **A3**.

### A3. Nhập OTP
- 6 ô nhập OTP, nút **Nhập OTP**, link **Quay lại đăng nhập**.
- OTP hợp lệ → **A4**. OTP có hiệu lực 30 phút.

### A4. Đặt mật khẩu mới
- Ô *Mật khẩu mới*, ô *Xác nhận mật khẩu mới* (có nút ẩn/hiện), thông báo "Mật khẩu khớp".
- Checklist điều kiện mật khẩu (tick xanh khi đạt): tối thiểu 8 ký tự; có ít nhất 1 chữ số; có ít nhất 1 ký tự đặc biệt.
- Nút **Huỷ** (về A1), nút **Cập nhật**.

### A5. Đổi mật khẩu thành công
- Sau khi bấm **Cập nhật**: hiện thông báo **"Mật khẩu đã đổi thành công"** → tự **chuyển về A1 Đăng nhập**.

---

## 4. Module B — Khung chính

### B1. Home
- Header: "Hi, {tên}" + "{n} contracts reviewed this month".
- 2 nút chức năng:
  - **New scan** (Upload or photograph a contract) → **D1**.
  - **Create contract** (Fill a template, export or analyze) → **C1**.
- Mục **Recent** (3 hợp đồng gần nhất) + link **See all** → **B2 History**.
  - Mỗi dòng: tên hợp đồng, ngày, nhãn trạng thái (`N HIGH RISK` / `LOW RISK` / `ANALYZING...`).
  - Bấm dòng đã phân tích xong → mở kết quả **E3**. Dòng `ANALYZING...` → mở **E1** *(giả định, xem mục 9)*.

### B2. History
- Thống kê tổng: Total / High / Medium / Low.
- Bộ lọc: **All / Labor / Lease**.
- Danh sách hợp đồng: tên, ngày, loại, chip số lượng rủi ro theo mức (H/M/L/?).
- Vuốt trái một mục để **đổi tên / xoá**.
- Ghi chú trên UI: *hợp đồng không được lưu trữ — chỉ lưu nhãn và số lượng rủi ro*.

### B3. Profile
- Header: avatar, email, "Thành viên từ {tháng/năm}".
- Các nút chức năng (nhóm theo mục):

| Nhóm | Nút | Đích đến |
|---|---|---|
| Thông tin cá nhân | Thông tin cá nhân | **B3.1** (màn mới) |
| Tài khoản | Đổi mật khẩu | **B3.2** (màn mới) |
| Pháp lý | Điều khoản dịch vụ | Màn mới *(nội dung chưa có trong file)* |
| Pháp lý | Chính sách bảo mật | Màn mới *(nội dung chưa có trong file)* |
| Phiên đăng nhập | Đăng xuất | Thoát phiên → **A1** |
| Vùng nguy hiểm | Xoá tài khoản | Hộp thoại xác nhận **B3.3** |

- Quy tắc: tất cả nút (trừ Đăng xuất) đều chuyển sang một màn hình mới.

#### B3.1 Thông tin cá nhân
- Đổi ảnh đại diện, Họ và tên (bắt buộc), Ngày sinh (bắt buộc, date picker), Email (chỉ đọc, khoá; ghi chú "Liên hệ quản trị viên để thay đổi email đăng nhập").
- Nút **Huỷ**, **Lưu thay đổi**. **Lưu xong → về B1 Home.**

#### B3.2 Đổi mật khẩu (trong app)
- Ô *Mật khẩu hiện tại*, *Mật khẩu mới*, *Xác nhận mật khẩu mới* + checklist điều kiện như A4.
- Nút **Huỷ**, **Cập nhật**. **Cập nhật xong → về B1 Home.**

#### B3.3 Xoá tài khoản
- Hộp thoại: "Delete your account? Toàn bộ lịch sử phân tích sẽ bị xoá vĩnh viễn, không thể hoàn tác."
- **Delete permanently** → xoá tài khoản, mất tài khoản → **A1**. **Cancel** → đóng hộp thoại.

---

## 5. Module C — Tạo hợp đồng (Create contract) — 3 bước

> Không dùng AI để soạn: nội dung được điền cố định vào template.

### C1. Chọn template + nhập thông tin cơ bản
- Banner: *"Filled deterministically from a fixed template — no AI is used here. Review carefully before signing."*, nhãn `TEMPLATE`.
- Chọn template (ví dụ: *Labor contract (basic)* — Fixed-term, for SMEs).
- Các trường (theo template): Employer name (text), Employee name (text), Salary VND (number), Probation days (number), Start date (date), Contract term (select: Fixed-term…).
- Nút chính → sang **C2**.

### C2. Thông tin các bên
- Thẻ **Party A** thu gọn, có nút **EDIT**.
- Thẻ **Party B (Employee)** đang mở rộng: Legal name*, Entity type*, Registration/ID number*, Representative, Address*, Email*, Phone*.
- Nút **Back** (về C1), **Next** (sang C3). Bắt buộc điền các trường có dấu *.

### C3. Checklist hoàn thiện & tạo hợp đồng
- **Completeness checklist**: Basics & Governing Laws; Party A & Party B validation; Payment, Scope & Termination; Optional: Attachments (cảnh báo nếu thiếu, không chặn).
- 5 mục accordion có thể mở rộng/chỉnh: 1. Payment & Value · 2. Scope & Deliverables · 3. Obligations & Compliance · 4. Confidentiality & IP · 5. Termination & Dispute.
- Nút **Generate Contract**, nút **Back to Steps**.
- Kết quả tạo xong: người dùng có thể **export** hoặc **analyze** (theo mô tả ở Home) — màn kết quả chưa có thiết kế (xem mục 9).

---

## 6. Module D — Quét / tải hợp đồng (New scan)

### D1. New scan
- Hai nút: **Take photo** (Use camera) và **Choose file** (PDF or DOCX).
- Khu vực **Selected file**: hiển thị thumbnail các trang ảnh / tên file đã chọn.
- Nút **Upload & continue** (chỉ bật khi đã có ít nhất 1 file/ảnh).
- Hành vi:
  - **Choose file** → mở bộ chọn file/ảnh của thiết bị → chọn xong quay lại D1, hiện thumbnail.
  - **Take photo** → D2.
  - **Upload & continue** → **D3**.

### D2. Chụp ảnh
1. Màn xin quyền: "Camera Access" với nút **Allow Camera Access** và nút phụ **Upload from Device** (chọn file thay thế).
2. Nếu được cấp quyền → màn camera: khung hướng dẫn tài liệu, **Flash on/off**, **Auto on/off** (tự phát hiện trang), bộ đếm "Page x of y", nút chụp, nút đóng (X).
3. Chụp xong → **quay lại D1**, ảnh vừa chụp xuất hiện thu nhỏ ở *Selected file*. Có thể chụp nhiều trang.
4. Không cấp quyền → ở lại màn xin quyền, dùng **Upload from Device**.
- Ghi chú hiển thị: ảnh được xử lý bảo mật và không lưu.

### D3. Review & edit (kết quả OCR)
- Nhãn `EXTRACTED VIA OCR` + `CONFIDENCE {n}%`, banner nhắc kiểm tra lỗi OCR.
- Nội dung văn bản có thể **bấm vào để sửa trực tiếp**.
- Chỉ báo: "3 clauses will be detected automatically" (số điều khoản tự phát hiện).
- Thanh bước (stepper) phía trên góc phải.
- Hai nút:
  - **Export draft** (nút trái) → xuất file chứa văn bản hiện tại, nguyên trạng ("Export gives you the text as-is").
  - **Check for risks** (nút phải) → chạy phân tích → **E1**.

---

## 7. Module E — Phân tích rủi ro

### E1. Đang phân tích
- Vòng xoay tiến trình + các bước: Text extracted ✔ → Splitting into clauses ✔ → Retrieving relevant law (RAG) → Classifying risk per clause.
- Thông báo: có thể rời màn hình, app sẽ **notify khi xong** (thường < 1 phút). Trên Home hiển thị trạng thái `ANALYZING...`.
- Kết quả: thành công → **E3**; thất bại → **E2**.

### E2. Phân tích thất bại
- Icon cảnh báo, tiêu đề "Analysis failed", mã lỗi (vd. `LLM_SERVICE_UNAVAILABLE`) kèm mô tả.
- **Try again** → chạy lại phân tích (về **E1**).
- **Back to Review & edit** → về **D3**. Văn bản đã sửa được giữ đến khi hết phiên.

### E3. Kết quả phân tích
- **Tổng quan**: nhận xét chung, nhãn trạng thái (vd. *CẦN CHUẨN BỔ SUNG*), 3 ô điểm: Điểm tốt / Cần xem / Cần rà soát (dạng `x/tổng`).
- Danh sách **các điều (Article)**, mỗi thẻ có:
  - Số điều, mô tả vấn đề, nhãn mức độ: **HIGH / MEDIUM / LOW / INSUFFICIENT**, thanh màu cạnh trái tương ứng mức độ.
  - Dòng căn cứ luật (vd. *Labor Code 2019, Article 25*) + độ tin cậy (Confidence 0.86) + link **View full article ›**. Thẻ `INSUFFICIENT` không có căn cứ luật, chỉ hiện "Insufficient evidence to assess this clause".
  - Nút **Ask more about this clause**.
- Nút cuối trang: **Export PDF report**. Footer: "Reference tool only — not a substitute for a lawyer."
- Điều hướng:
  - **View full article** → **E4**.
  - **Ask more about this clause** → **F1**.

### E4. Full article text
- Tên bộ luật, chương/điều, ngày hiệu lực; nội dung đầy đủ của điều luật; nguồn (vd. thuvienphapluat.vn — Law No. 45/2019/QH14).
- Nút **Close** / X → về E3.

---

## 8. Module F — Chat theo điều khoản

### F1. Ask about this clause
- Header: "Ask about this clause" + tên điều và mức độ (vd. *Article 4 — Probation period · HIGH*).
- Tin nhắn AI mở đầu tóm tắt lý do điều khoản bị gắn cờ.
- Người dùng nhập câu hỏi, AI trả lời; câu trả lời có thể kèm thẻ căn cứ luật (vd. *Labor Code 2019, Art. 25*).
- Nếu ngoài phạm vi các điều luật đã truy xuất, AI trả lời "không đủ căn cứ để trả lời chắc chắn".
- Bộ đếm "x/20 questions left" — **tối đa 20 câu hỏi mỗi phiên**.
- Trong khi chat, AI thu thập thêm thông tin từ người dùng.
- Nút **New analysis**: phân tích lại hợp đồng dựa trên thông tin bổ sung từ đoạn chat → chạy lại **E1 → E3**.
- Hết 20 câu: ô nhập bị khoá ("Question limit reached"), hiện thông báo "You've used all 20 questions for this session" và chỉ còn **New analysis** để tiếp tục.

> **Đã chỉnh so với thiết kế:** nút **Export report** nằm cạnh New analysis trong màn chat là lỗi của bản vẽ UI, **không có trong app** → bỏ khỏi cả F1 và màn hết lượt hỏi. Câu thông báo hết lượt nên sửa thành: *"Start a new analysis to keep going."* Việc xuất báo cáo chỉ thực hiện ở E3.

---

## 9. các lưu ý

| # | Nội dung |
|---|---|
| 1 | C1 → C2: nút "Generate contract text" ở C1 trong thiết kế Dùng như nút **Next** sang C2 |
| 2 | Sau khi **Generate Contract** (C3) sẽ chuyển qua D3 Hiện bản hợp đồng dạng văn bản với 2 hành động **Export** hoặc **Analyze** rồi tiếp tục như luồng quét |
| 3 | Thông báo OTP (A2): Toast hiển thị ~2s rồi chuyển |
| 4 | New analysis không tạo hợp đồng mới trong History mà cập nhật kết quả cho hợp đồng hiện tại |

---

## 10. Gợi ý chia giai đoạn code

1. **Nền tảng:** cấu trúc điều hướng (Auth stack, Main tabs, stack màn con), theme/màu, component chung (button, input, toast, dialog, badge mức độ rủi ro).
2. **Module A:** đăng nhập + validate, quên mật khẩu (email → OTP → đặt mật khẩu → về login), quản lý phiên.
3. **Module B:** Home, History (lọc, vuốt đổi tên/xoá), Profile + 3 màn con + hộp thoại xoá tài khoản.
4. **Module D:** New scan, chọn file, camera + xin quyền, Review & edit (OCR, sửa trực tiếp, Export draft).
5. **Module E:** trạng thái phân tích (loading/thành công/thất bại + thông báo), màn kết quả, Full article, Export PDF.
6. **Module F:** chat theo điều khoản, đếm 20 câu hỏi, New analysis tái phân tích.
7. **Module C:** Create contract 3 bước (template cố định, validate, checklist, Generate).
