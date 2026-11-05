# Doing Task — Chức năng Chat còn thiếu (Module F — theo `img/quy_trinh_app_LexGuard_AI.md` mục 8 & 9.4)

> Ngày tạo: 2026-11-05 · Nhánh: `feature/chat`
> Các task mobile 1–3 và backend 2 (liên quan nút "New analysis") đã xong — xem mục "Đã xong" cuối file.

## 1. Mobile — Tin nhắn AI mở đầu (Initial Bot Message) [chưa làm]
- **Yêu cầu (mục F1):** khi mở màn chat, AI hiện tin nhắn đầu tiên tóm tắt lý do điều khoản bị gắn cờ (dùng `reason` + `risk_level` của clause).
- **Trạng thái:** `chat_screen.dart` hiện load danh sách rỗng nếu DB chưa có message nào → người dùng thấy màn chat trống.
- **Cách làm gợi ý (ưu tiên phía backend, ít code hơn):** khi user gửi câu hỏi chat đầu tiên của thread (`POST .../chat`), backend tự sinh + lưu tin nhắn `assistant` mở đầu dựa trên `clause.reason` trước khi trả lời câu hỏi — hoặc FE tự ghép 1 "system message" ảo ở đầu danh sách từ `clauseReason` truyền vào `ChatScreen` (thêm 1 constructor param, render như tin assistant, không lưu DB).

## 2. Backend — Chat trả lời bằng RAG + LLM thật (thay mock) [chưa làm]
- **Yêu cầu (API Contract mục 4B.1):** `POST /api/analysis/{session_id}/clauses/{clause_id}/chat` đang trả `MOCK_LEGAL_ANSWER`/`MOCK_OUT_OF_SCOPE_ANSWER` cứng trong `backend/app/services/chat_service.py`.
- **Cần làm (5 bước theo contract):**
  1. Dựng ngữ cảnh từ `session_id + clause_id` (nội dung điều khoản + kết quả phân tích).
  2. Lấy 3–5 tin nhắn gần nhất trong thread.
  3. Chạy lại RAG (GraphRAG: FAISS + Neo4j) với truy vấn = nội dung điều khoản + câu hỏi mới.
  4. Gọi LLM với prompt `CURRENT_CLAUSE + PREVIOUS_ANALYSIS + RECENT_CHAT + LEGAL_CONTEXT + USER_QUESTION`, LLM chỉ được trả schema `{answer_status, answer, citations: [{source_id}]}`.
  5. Kiểm chứng citation: `source_id` không nằm trong `LEGAL_CONTEXT` → loại; hết citation → `INSUFFICIENT_EVIDENCE`; backend tự điền `law`/`article`/`quote` từ `legal_chunks`.
- **Phụ thuộc:** pipeline RAG lõi (`app/rag/*`, `rag_service.py`, `llm_service.py`) — hiện là phần chưa code (lớn nhất trong `process.md` mục 5, Ưu tiên 2).

## 3. Backend — Cơ chế "New analysis" phân tích thật (bước 2. hiện đang shortcut) [chưa làm]
- `POST /api/analysis/{session_id}/re-analyze` đã tạo (trả 202, đặt `status=completed`, cập nhật `analysis_history` theo mục 9.4 — không tạo bản ghi mới).
- **Shortcut hiện tại:** response trả thẳng `status: completed` vì pipeline phân tích (Celery + RAG + LLM) chưa có. Khi pipeline thật (task #2) xong, đổi endpoint này thành: xoá clauses/citations cũ → đặt `status=analyzing` + `analysis_started_at=now()` → đẩy task Celery `analyze(session_id)` → app sẽ polling `GET /analysis/{session_id}` như luồng E1.

## 4. Mobile — Nút "New analysis" ở ngoài màn hết lượt (nếu có) [chưa làm, kiểm tra lại]
- `chat_screen.dart` đã có nút "New analysis" trong card hết 20 câu hỏi (task mobile 3, xong).
- Kiểm tra UI design có yêu cầu nút "New analysis" trực tiếp trong header màn chat không (mục 8 F1 có liệt kê "Nút New analysis: phân tích lại... chạy lại E1 → E3" nhưng không rõ vị trí; hiện chỉ có ở card hết lượt). Nếu cần thêm ở header → sửa `_buildAppBar` trong `chat_screen.dart`.

## 5. Kiểm thử lại khi Docker bật [chưa làm]
- Chạy: `cd backend && ./venv/Scripts/pytest tests/test_business_flows.py` (bây giờ 6 tests, gồm `test_06_re_analyze_updates_history_without_duplicates`).
- Chạy backend + mobile thật: chat hết 20 câu → bấm "New analysis" → màn Analyzing → màn Result.

---

## Đã xong (phiên 2026-11-05)
- **Mobile 1:** bỏ nút "Export report" khỏi card hết lượt hỏi trong `chat_screen.dart` (mục F1 ghi chú: nút export là lỗi bản vẽ UI, export chỉ ở E3).
- **Mobile 2:** sửa text thành *"Start a new analysis to keep going."* (mục 8 ghi chú).
- **Mobile 3:** nút "New analysis" gọi `POST /analysis/{sid}/re-analyze` rồi điều hướng sang `AnalyzingScreen` → `ResultScreen` (`chat_screen.dart`, `analysis_service.dart`, `api_config.dart`).
- **Backend 2:** endpoint `re_analyze` + logic cập nhật `analysis_history` (cùng user + contract_type lấy bản mới nhất, cập nhật count rủi ro; không tạo bản ghi mới — đúng mục 9.4) trong `analysis_service.py` + `api/analysis.py`; kèm test `test_06`.
