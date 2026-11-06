# LexGuard AI — GraphRAG xử lý như thế nào

Tài liệu trình bày cho **khách hàng / người không viết code**.
Số liệu lấy từ code thật tại nhánh `AI_brach`, ngày 05/11/2026.

---

## 1. Hành trình tổng thể — từ lúc tải hợp đồng đến lúc nhận báo cáo

```mermaid
flowchart TD
    A["📄 Khách tải hợp đồng lên<br/>PDF · ảnh chụp · Word"] --> B["Đọc & làm sạch văn bản<br/>nhận diện chữ từ ảnh nếu cần"]
    B --> C["Tách hợp đồng thành<br/>từng điều khoản riêng"]
    C --> D["Khách chọn loại hợp đồng<br/>Lao động hay Thuê nhà"]
    D --> E["⭐ GRAPH RAG<br/>Tìm điều luật làm căn cứ"]
    E --> F["AI đọc điều khoản<br/>và các điều luật được đưa"]
    F --> G["🔒 Cửa kiểm chứng<br/>đối chiếu trích dẫn với kho luật"]
    G --> H["✅ Báo cáo từng điều khoản<br/>an toàn / cần cân nhắc / vi phạm"]

    classDef rag fill:#ffe9b3,stroke:#d97706,stroke-width:3px
    classDef guard fill:#d1fae5,stroke:#059669,stroke-width:2px
    class E rag
    class G guard
```

**Một câu:** hợp đồng được tách nhỏ → mỗi điều khoản được tra xem luật nào điều chỉnh → AI chỉ được quyền kết luận dựa trên những điều luật đã tra ra → một "cửa kiểm chứng" đối chiếu lại từng trích dẫn với kho luật trước khi đưa vào báo cáo.

---

## 2. Giai đoạn chuẩn bị — "soạn thư viện" (chạy một lần khi nạp luật)

```mermaid
flowchart TD
    L["📚 Văn bản luật gốc<br/>Bộ luật Lao động 2019<br/>Bộ luật Dân sự 2015"] --> S["Nhận diện và tách<br/>thành từng Điều"]
    S --> Q{"Kiểm tra chất lượng<br/>trùng số · thiếu Điều · rỗng nội dung"}
    Q -->|"Không đạt"| X["🛑 Chấm dứt<br/>không cho vào kho"]
    Q -->|"Đạt"| K["🗄️ Tủ luật<br/>lưu nguyên văn từng Điều"]
    K --> V["🧭 Bản đồ ý nghĩa<br/>mỗi Điều thành một dấu vết<br/>để tìm theo 'gần nghĩa'"]
    K --> G["🕸️ Bản đồ dẫn chiếu<br/>nối vạch giữa các Điều<br/>luật này nhắc luật kia"]
    G --> G1["Đọc từng Điều, tìm câu<br/>'theo quy định tại Điều X'"]
    G1 --> G2["Tạo vạch nối<br/>Điều nhắc → Điều được nhắc"]

    classDef stop fill:#fee2e2,stroke:#dc2626
    class X stop
```

### Kho luật hiện có

| Thành phần | Số lượng |
|---|---|
| Văn bản luật | 2 |
| Chương | 5 |
| Điều luật | **56** |
| Vạch nối dẫn chiếu | **27** |

Ví dụ vạch nối có thật: **Điều 34 → Điều 35, 36, 42, 43** (Điều về các trường hợp chấm dứt hợp đồng, dẫn chiếu sang từng trường hợp cụ thể).

---

## 3. Giai đoạn xử lý cho MỘT điều khoản — lõi của GraphRAG

```mermaid
flowchart TD
    D0["Một điều khoản hợp đồng<br/>vd: 'Thời gian thử việc: 90 ngày'"] --> D1["B1 · Tìm theo ý nghĩa<br/>lấy 3 Điều gần nghĩa nhất<br/>chỉ trong bộ luật được chọn"]
    D1 --> D2{"Bản đồ dẫn chiếu<br/>có truy cập được không?"}
    D2 -->|"Không (máy lỗi, mất mạng)"| D5["⛑️ Tự động chuyển sang<br/>chỉ dùng kết quả B1<br/>KHÔNG báo lỗi cho khách"]
    D2 -->|"Có"| D3["B2 · Đi thêm 1 bước trên bản đồ<br/>mỗi Điều tìm được kéo theo<br/>tối đa 2 Điều nó dẫn chiếu"]
    D3 --> D4["B3 · Gộp và xếp hạng<br/>bỏ trùng · Điều từ bản đồ đứng trước ·<br/>giữ tối đa 8 Điều"]
    D4 --> D6["B4 · Lấy nguyên văn điều luật<br/>từ tủ luật — không lấy chữ AI chép"]
    D5 --> D6
    D6 --> D7{"Có điều luật đủ liên quan?"}
    D7 -->|"Không"| D8["🟶 Trả lời: KHÔNG ĐỦ CĂN CỨ<br/>không hỏi AI · đỡ tốn · đỡ đoán mò"]
    D7 -->|"Có"| D9["B5 · AI phân tích<br/>chỉ được CHỌN trong 8 Điều đã đưa<br/>cấm tự viết số Điều / tên luật"]
    D9 --> D10["B6 · 🔒 Cửa kiểm chứng<br/>loại mọi trích dẫn không có trong 8 Điều<br/>bỏ trùng · bổ sung nguyên văn từ tủ"]
    D10 --> D11{"Còn trích dẫn hợp lệ?"}
    D11 -->|"Hết"| D8
    D11 -->|"Còn"| D12["🟢 Kết quả cuối<br/>Rủi ro Cao / Trung / Thấp<br/>+ lý do + điều luật dẫn chứng"]

    classDef safe fill:#dbeafe,stroke:#2563eb
    classDef warn fill:#ffedd5,stroke:#ea580c
    classDef guard fill:#d1fae5,stroke:#059669,stroke-width:3px
    class D5,D8 safe
    class D9 warn
    class D10 guard
```

### Con số cấu hình đang chạy thật

| Bước | Giá trị | Ý nghĩa |
|---|---|---|
| B1 | 3 | số Điều lấy theo ý nghĩa |
| B2 | 1 bước, 2 Điều mỗi Điều tìm được | phạm vi lan trên bản đồ |
| B3 | 8 | trần số điều luật gửi cho AI |

---

## 4. "Bản đồ dẫn chiếu" nhìn từ ngoài vào

```mermaid
graph TD
    B["📘 Bộ luật Lao động 2019"] --> C1["📗 Chương III<br/>Hợp đồng lao động"]
    B --> C2["📗 Chương X<br/>An toàn lao động"]
    C1 --> A20["Điều 20<br/>Loại hợp đồng lao động"]
    C1 --> A25["Điều 25<br/>Thời gian thử việc"]
    C1 --> A26["Điều 26<br/>Tiền lương thử việc"]
    A24["Điều 24<br/>Thử việc"] -.->|"dẫn chiếu"| A20
    A24 -.->|"dẫn chiếu"| A25
    A25 -.->|"dẫn chiếu"| A26
    A20 -.->|"dẫn chiếu"| A25

    style A25 fill:#ffe9b3,stroke:#d97706,stroke-width:3px
```

**Cách đọc:** ô vàng là Điều khách đang cần. Bản đồ cho biết Điều đó "hay được nhắc cùng" những Điều nào — nên dù câu tìm kiếm chỉ gợi được một Điều, hệ thống vẫn kéo đủ cả nhóm liên quan. Đây chính là chỗ GraphRAG hơn một ô tìm kiếm thông thường.

---

## 5. Vì sao cách này đáng tin

| Cơ chế | Ý nghĩa với khách hàng |
|---|---|
| Chỉ kết luận dựa trên điều luật có trong kho | Không có chuyện AI "nói luật" theo trí nhớ |
| Cửa kiểm chứng trích dẫn | AI tự bịa số Điều sẽ bị loại, không vào được báo cáo |
| Đường "không đủ căn cứ" | Hệ thống nói thẳng "chưa đủ cơ sở" thay vì đoán bừa |
| Bản đồ lỗi → vẫn chạy bằng ô tìm nghĩa | Hợp đồng vẫn được xử lý, không gián đoạn |
| Lấy nguyên văn từ tủ luật | Câu trích dẫn trong báo cáo là chữ thật của luật |

---

## 6. Kết quả đo thực tế (05/11/2026)

Chạy trên 15 hợp đồng mẫu, 152 điều khoản, do nhóm tự soạn và gán nhãn:

| Chỉ số | Kết quả | Mục tiêu |
|---|---|---|
| Tìm đúng điều luật để dẫn chứng | **87,2%** | ≥ 80% ✅ |
| Mức rủi ro đúng | 78,7% | — |
| Cảnh báo sai (đúng luật mà báo vi phạm) | **0,0%** | ≤ 20% ✅ |
| Hợp đồng thuê nhà | 98,2% | — |
| Hợp đồng lao động | 79,8% | — |

---

## 7. Hai điểm trung thực phải nói kèm khi trình bày

1. **Bước "tải file / nhận diện chữ / dựng báo cáo" chưa nối xong.** Trong code, các phần việc đó hiện mới là khung trống. Phần GraphRAG (bước ⭐) đã chạy thật và đo được như mục 6.
2. **Ngưỡng "đủ liên quan" đang đặt bằng 0**, tức điều khoản nào cũng được cho qua để hỏi AI, kể cả khi tra được Điều rất lệch. Cần đặt ngưỡng thật thì quy trình mới khít như sơ đồ mục 3.
