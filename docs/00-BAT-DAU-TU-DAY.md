    # 00 — BẮT ĐẦU TỪ ĐÂY

> Nếu bạn vừa được thêm vào dự án, đây là file đầu tiên cần đọc.

---

## Dự án này làm gì

**LexGuard AI** giúp chủ doanh nghiệp nhỏ kiểm tra hợp đồng lao động / thuê nhà trước khi ký. Người dùng chụp ảnh hoặc tải hợp đồng lên, hệ thống đọc từng điều khoản, đối chiếu với Bộ luật Lao động và Dân sự, rồi báo: điều nào rủi ro cao, vì sao, căn cứ theo Điều luật nào.

Hệ thống gồm **ba phần chạy riêng biệt**:

| Phần | Công nghệ | Ai dùng |
|---|---|---|
| **App di động** | Flutter (Android) | Người dùng cuối |
| **Web quản trị** | Next.js | Quản trị viên |
| **Server (backend)** | Python + FastAPI | Không ai trực tiếp — hai phần trên gọi vào |

**Toàn bộ xử lý AI nằm ở server.** App và web chỉ hiển thị, không tự xử lý gì.

---

## Đọc tài liệu theo thứ tự nào

### Ngày đầu tiên — bắt buộc đọc

| Thứ tự | File | Nội dung | Thời gian |
|---|---|---|---|
| 1 | File này | Bức tranh tổng thể | 5 phút |
| 2 | `01-CAI-DAT-MOI-TRUONG.md` | Cài đặt máy để chạy được dự án | 1–2 giờ (làm theo) |
| 3 | `02-NHAN-TASK-LAM-SAO.md` | Nhận việc rồi bắt đầu từ đâu | 15 phút |

### Khi bắt đầu code — tra cứu khi cần

| File | Khi nào mở ra |
|---|---|
| `03-GIAI-THICH-TUNG-FILE.md` | "File này để làm gì? Tôi phải code gì vào đây?" |
| `04-GIAI-THICH-ENV.md` | "Biến môi trường này nghĩa là gì? Lấy giá trị ở đâu?" |
| `05-KIEM-THU-SAU-TASK.md` | "Code xong rồi, kiểm thử thế nào trước khi tạo Pull Request?" |
| `thiet-ke/API_CONTRACT_LexGuardAI.md` | **Quan trọng nhất** — API nào nhận gì, trả gì |
| `thiet-ke/GRAPHRAG_SPEC.md` | **Bắt buộc với AI Dev** — node schema, thuật toán gộp, câu Cypher mẫu |
| `thiet-ke/DATABASE_ERD_LexGuardAI.md` | Database có bảng nào, lưu gì |
| `thiet-ke/HUONG_DAN_THUC_HIEN_LexGuardAI.md` | Kế hoạch sprint, phân vai, lộ trình |

---

## Ba khái niệm phải hiểu trước khi code

Nếu chưa từng làm dự án kiểu này, ba khái niệm dưới đây là nền tảng. Không hiểu ba cái này thì đọc code sẽ rất rối.

### 1. Client – Server

Hình dung như nhà hàng: **khách** (app Flutter, web admin) gọi món; **bếp** (server FastAPI) nấu rồi trả món ra. Khách không vào bếp, bếp không ra bàn ăn.

Trong dự án: app **không** tự gọi AI, **không** tự đọc database. App chỉ gửi yêu cầu lên server rồi hiển thị kết quả server trả về.

**Vì sao làm vậy:** khoá API của AI (đáng tiền) chỉ nằm trên server. Nếu nhúng vào app, ai tải app về cũng moi được khoá và xài hết tiền của nhóm.

### 2. API

**API là "thực đơn"** — danh sách những gì app được phép yêu cầu server làm. Ví dụ:

```
POST /api/contracts/upload   → "Tôi gửi file hợp đồng này, hãy đọc giúp"
GET  /api/analysis/{id}      → "Kết quả phân tích xong chưa? Cho tôi xem"
```

Toàn bộ thực đơn nằm trong `thiet-ke/API_CONTRACT_LexGuardAI.md`. **File đó đã được chốt cứng** — không ai tự ý sửa một mình.

### 3. GraphRAG — cách hệ thống tránh "AI nói bừa"

AI ngôn ngữ có tật: khi không biết, nó vẫn trả lời rất tự tin và **bịa ra điều luật không tồn tại**. Với dự án pháp lý thì đây là lỗi chết người.

Cách giải quyết gọi là **RAG**:

```
1. Hệ thống TÌM TRƯỚC các điều luật liên quan trong kho luật thật
2. Đưa những điều luật đó cho AI, kèm câu lệnh: "chỉ được dùng đây thôi"
3. AI trả lời và chỉ được CHỌN trong danh sách đã đưa, không được tự viết
4. Server kiểm tra lại: AI có chọn đúng thứ mình đưa không? Nếu bịa → loại bỏ
```

Nhờ vậy mọi cảnh báo đều kèm Điều luật **có thật**, tra được.

**Dự án dùng bản nâng cấp gọi là GraphRAG** — tìm bằng *hai cách* rồi gộp lại:

- **FAISS** tìm theo **ý nghĩa**: "điều luật nào nói về chuyện giống câu này?"
- **Neo4j** tìm theo **quan hệ**: "điều luật vừa tìm được có dẫn chiếu tới điều nào khác không?"

Ví dụ: Điều 25 (thử việc) ghi *"theo quy định tại Điều 24"*. FAISS tìm ra Điều 25, nhưng **không tự biết** phải lấy thêm Điều 24. Neo4j thì biết, vì quan hệ đó đã được dựng sẵn thành một liên kết. Gộp cả hai lại thì AI nhận được đủ căn cứ hơn.

> Chi tiết kỹ thuật: `docs/thiet-ke/GRAPHRAG_SPEC.md`

---

## Ba quy tắc tuyệt đối

**1. Không commit file `.env`.** File này chứa mật khẩu và khoá API. Đã chặn sẵn trong `.gitignore`, đừng cố vượt qua.

**2. Không commit hợp đồng thật của người khác** vào `data/evaluation/contracts/`.

**3. Không tự sửa API Contract.** Muốn đổi phải họp nhóm và cả ba bên (Backend, Mobile, AI) đồng ý.

---

## Bị kẹt thì làm gì

Thử theo thứ tự: tra file hướng dẫn tương ứng ở trên → mở `http://localhost:8000/docs` xem server đang có API nào → hỏi trong nhóm chat.

**Quy tắc nửa ngày:** kẹt quá **4 tiếng** ở cùng một chỗ thì phải nói ra trong nhóm. Ôm việc khó một mình cả tuần là cách nhanh nhất làm vỡ tiến độ.
