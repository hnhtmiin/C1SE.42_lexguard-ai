-- ============================================================
--  lệnh chạy : Get-Content -Raw .\tests\seed_chat_test.sql | docker exec -i c1se42_lexguard-ai-db-1 psql -v ON_ERROR_STOP=1 -U lexguard -d lexguard
--  Tài khoản demo:  user1@example.com  /  MatKhau@123
--  Tài khoản admin:  admin@lexguard.vn  /  MatKhau@123
--  Tài khoản Google: google@gmail.com / không có mk
--  lệnh kiểm tra bảng : docker exec -it c1se42_lexguard-ai-db-1 psql -U lexguard -d lexguard -c "\dt"
-- ============================================================

-- ---------- 1. User demo ----------
INSERT INTO users (id, email, password_hash, auth_provider, provider_user_id, role, is_active, created_at) VALUES
('11111111-1111-1111-1111-111111111111', 'admin@lexguard.vn',
 '$2b$12$PR3vCYUpSABcmLl9qGFlQOCy69rKM5h3cbuASDXC7Bc8xGBKgUp5G', 'local', NULL, 'admin', TRUE, '2026-08-01 08:00:00'),
('22222222-2222-2222-2222-222222222222', 'user1@example.com',
 '$2b$12$PR3vCYUpSABcmLl9qGFlQOCy69rKM5h3cbuASDXC7Bc8xGBKgUp5G', 'local', NULL, 'user', TRUE, '2026-08-15 09:30:00'),
('33333333-3333-3333-3333-333333333333', 'user2@example.com',
 '$2b$12$PR3vCYUpSABcmLl9qGFlQOCy69rKM5h3cbuASDXC7Bc8xGBKgUp5G', 'local', NULL, 'user', FALSE, '2026-08-20 14:00:00'),
('44444444-4444-4444-4444-444444444444', 'google@gmail.com',
 NULL, 'google', 'google-sub-1001', 'user', TRUE, '2026-09-01 10:00:00')
ON CONFLICT DO NOTHING;

INSERT INTO refresh_tokens (id, user_id, token_hash, expires_at, revoked) VALUES
('a1000000-0000-0000-0000-000000000001', '22222222-2222-2222-2222-222222222222',
 'hash-refresh-user1-active', '2026-12-01 09:30:00', FALSE),
('a1000000-0000-0000-0000-000000000002', '22222222-2222-2222-2222-222222222222',
 'hash-refresh-user1-revoked', '2026-12-01 09:30:00', TRUE),
('a1000000-0000-0000-0000-000000000003', '11111111-1111-1111-1111-111111111111',
 'hash-refresh-admin-active', '2026-12-01 08:00:00', FALSE)
ON CONFLICT DO NOTHING;

INSERT INTO audit_logs (id, user_id, action, entity, created_at) VALUES
('a2000000-0000-0000-0000-000000000001', '22222222-2222-2222-2222-222222222222', 'register', 'users', '2026-08-15 09:30:00'),
('a2000000-0000-0000-0000-000000000002', '22222222-2222-2222-2222-222222222222', 'login', 'users', '2026-09-08 10:29:00'),
('a2000000-0000-0000-0000-000000000003', '22222222-2222-2222-2222-222222222222', 'upload_contract', 'analysis_sessions', '2026-09-08 10:30:00'),
('a2000000-0000-0000-0000-000000000004', '44444444-4444-4444-4444-444444444444', 'login_google', 'users', '2026-09-10 11:00:00'),
('a2000000-0000-0000-0000-000000000005', '11111111-1111-1111-1111-111111111111', 'lock_account', 'users', '2026-09-12 16:00:00')
ON CONFLICT DO NOTHING;

INSERT INTO password_reset_tokens (id, user_id, token_hash, expires_at, used, created_at) VALUES
('a3000000-0000-0000-0000-000000000001', '22222222-2222-2222-2222-222222222222',
 'hash-otp-user1-unused', '2026-11-07 10:00:00', FALSE, '2026-11-06 10:00:00'),
('a3000000-0000-0000-0000-000000000002', '22222222-2222-2222-2222-222222222222',
 'hash-otp-user1-used', '2026-09-02 10:00:00', TRUE, '2026-09-01 10:00:00')
ON CONFLICT DO NOTHING;

INSERT INTO legal_documents (id, title, law_type, version, effective_date, source) VALUES
  ('665558dd-5891-51d7-b274-ab5106495cc9', 'Bộ luật Lao động 2019', 'labor', '45/2019/QH14', '2021-01-01', 'https://vanban.chinhphu.vn/?docid=198540 (Bộ-luật-45-2019-QH14.docx, Công báo 993+994/2019)'),
  ('dec87c61-5850-5775-aefb-a6ca5bfaeca2', 'Bộ luật Dân sự 2015', 'civil', '91/2015/QH13', '2017-01-01', 'https://thuvienphapluat.vn/van-ban/Quyen-dan-su/Bo-luat-dan-su-2015-296215.aspx'),
  ('d8ca92ba-2262-53bd-8fa2-82412b6991bd', 'Nghị định 145/2020/NĐ-CP quy định chi tiết và hướng dẫn thi hành một số điều của Bộ luật Lao động về điều kiện lao động và quan hệ lao động', 'labor', '145/2020/NĐ-CP', '2021-02-01', 'testing/Nghị-định-145-2020-NĐ-CP.docx'),
  ('960ad61e-c84c-5931-81d8-ed5cd02a149c', 'Nghị định 293/2025/NĐ-CP quy định mức lương tối thiểu đối với người lao động làm việc theo hợp đồng lao động', 'labor', '293/2025/NĐ-CP', '2026-01-01', 'testing/nghi_dinh-293-2025-nd-cp_1111074354.docx')
ON CONFLICT DO NOTHING;

INSERT INTO legal_chunks (id, legal_document_id, chapter, article_number, title, content) VALUES
  ('dc85464d-5602-5944-a7dd-18ba153e2095', '665558dd-5891-51d7-b274-ab5106495cc9', 'Chương III', 'Điều 24', 'Thử việc', '1. Người sử dụng lao động và người lao động có thể thỏa thuận nội dung thử việc ghi trong hợp đồng lao động hoặc thỏa thuận về thử việc bằng việc giao kết hợp đồng thử việc.

2. Nội dung chủ yếu của hợp đồng thử việc gồm thời gian thử việc và nội dung quy định tại các điểm a, b, c, đ, g và h khoản 1 Điều 21 của Bộ luật này.

3. Không áp dụng thử việc đối với người lao động giao kết hợp đồng lao động có thời hạn dưới 01 tháng.'),
  ('5758c7b3-3257-5340-b990-3d3702a408fb', '665558dd-5891-51d7-b274-ab5106495cc9', 'Chương III', 'Điều 25', 'Thời gian thử việc', 'Thời gian thử việc do hai bên thỏa thuận căn cứ vào tính chất và mức độ phức tạp của công việc nhưng chỉ được thử việc một lần đối với một công việc và bảo đảm điều kiện sau đây:

1. Không quá 180 ngày đối với công việc của người quản lý doanh nghiệp theo quy định của Luật Doanh nghiệp, Luật Quản lý, sử dụng vốn nhà nước đầu tư vào sản xuất, kinh doanh tại doanh nghiệp;

2. Không quá 60 ngày đối với công việc có chức danh nghề nghiệp cần trình độ chuyên môn, kỹ thuật từ cao đẳng trở lên;

3. Không quá 30 ngày đối với công việc có chức danh nghề nghiệp cần trình độ chuyên môn, kỹ thuật trung cấp, công nhân kỹ thuật, nhân viên nghiệp vụ;

4. Không quá 06 ngày làm việc đối với công việc khác.'),
  ('e5b96e50-53c7-5261-8fb4-a272a6740188', '665558dd-5891-51d7-b274-ab5106495cc9', 'Chương VI', 'Điều 90', 'Tiền lương', '1. Tiền lương là số tiền mà người sử dụng lao động trả cho người lao động theo thỏa thuận để thực hiện công việc, bao gồm mức lương theo công việc hoặc chức danh, phụ cấp lương và các khoản bổ sung khác.

2. Mức lương theo công việc hoặc chức danh không được thấp hơn mức lương tối thiểu.

3. Người sử dụng lao động phải bảo đảm trả lương bình đẳng, không phân biệt giới tính đối với người lao động làm công việc có giá trị như nhau.'),
  ('50ec1c2f-e203-52ea-8b11-6c01b04ec223', 'dec87c61-5850-5775-aefb-a6ca5bfaeca2', 'Chương XVI', 'Điều 472', 'Hợp đồng thuê tài sản', 'Hợp đồng thuê tài sản là sự thỏa thuận giữa các bên, theo đó bên cho thuê giao tài sản cho bên thuê để sử dụng trong một thời hạn, bên thuê phải trả tiền thuê.

Hợp đồng thuê nhà ở, hợp đồng thuê nhà để sử dụng vào mục đích khác được thực hiện theo quy định của Bộ luật này, Luật nhà ở và quy định khác của pháp luật có liên quan.'),
  ('9438af17-9daf-544c-8123-7b8963bbd3e4', '960ad61e-c84c-5931-81d8-ed5cd02a149c', '', 'Điều 3', 'Mức lương tối thiểu', '1. Quy định mức lương tối thiểu tháng và mức lương tối thiểu giờ đối với người lao động làm việc cho người sử dụng lao động theo vùng như sau:

2. Danh mục địa bàn vùng I, vùng II, vùng III, vùng IV được quy định tại Phụ lục ban hành kèm theo Nghị định này.

3. Việc áp dụng địa bàn vùng được xác định theo nơi hoạt động của người sử dụng lao động như sau:
a) Người sử dụng lao động hoạt động trên địa bàn thuộc vùng nào thì áp dụng mức lương tối thiểu quy định đối với địa bàn đó.
b) Người sử dụng lao động có đơn vị, chi nhánh hoạt động trên các địa bàn có mức lương tối thiểu khác nhau thì đơn vị, chi nhánh hoạt động ở địa bàn nào, áp dụng mức lương tối thiểu quy định đối với địa bàn đó.
c) Người sử dụng lao động hoạt động trong khu công nghiệp, khu chế xuất, khu công nghệ cao, khu công nghệ số tập trung nằm trên các địa bàn có mức lương tối thiểu khác nhau thì áp dụng theo địa bàn có mức lương tối thiểu cao nhất.
d) Người sử dụng lao động hoạt động trên địa bàn có sự thay đổi tên hoặc chia thì tạm thời áp dụng mức lương tối thiểu quy định đối với địa bàn trước khi thay đổi tên hoặc chia cho đến khi Chính phủ có quy định mới.
đ) Người sử dụng lao động hoạt động trên địa bàn được thành lập mới từ một địa bàn hoặc nhiều địa bàn có mức lương tối thiểu khác nhau thì áp dụng mức lương tối thiểu theo địa bàn có mức lương tối thiểu cao nhất cho đến khi Chính phủ có quy định mới.'),
  ('134646c2-bf9d-5f44-88f1-4532332efb39', 'd8ca92ba-2262-53bd-8fa2-82412b6991bd', 'Chương IV', 'Điều 25', 'Trình tự, thủ tục cấp giấy phép', '1. Doanh nghiệp gửi một bộ hồ sơ theo quy định tại Điều 24 Nghị định này đến Sở Lao động - Thương binh và Xã hội nơi doanh nghiệp đặt trụ sở chính để đề nghị cấp giấy phép.

2. Sau khi kiểm tra đủ giấy tờ quy định tại Điều 24 Nghị định này, Sở Lao động - Thương binh và Xã hội cấp giấy biên nhận ghi rõ ngày, tháng, năm nhận hồ sơ đề nghị cấp giấy phép.

3.	Trong thời hạn 20 ngày làm việc kể từ ngày nhận được hồ sơ bảo đảm theo quy định, Sở Lao động - Thương binh và Xã hội thẩm tra, trình Chủ tịch Ủy ban nhân dân cấp tỉnh cấp giấy phép đối với doanh nghiệp. Trường hợp hồ sơ không bảo đảm theo quy định, trong thời hạn 10 ngày làm việc kể từ ngày tiếp nhận hồ sơ, Sở Lao động - Thương binh và Xã hội có văn bản yêu cầu doanh nghiệp hoàn thiện hồ sơ.

4.	Trong thời hạn 07 ngày làm việc kể từ ngày nhận được hồ sơ trình của Sở Lao động - Thương binh và Xã hội, Chủ tịch Ủy ban nhân dân cấp tỉnh xem xét, cấp giấy phép đối với doanh nghiệp; trường hợp không cấp giấy phép thì có văn bản trả lời doanh nghiệp trong đó nêu rõ lý do không cấp giấy phép.

5.	Không cấp giấy phép trong các trường hợp sau đây:
a)	Không bảo đảm điều kiện theo quy định tại Điều 21 Nghị định này;
b)	Đã sử dụng giấy phép giả để hoạt động cho thuê lại lao động;
c)	Có người đại diện theo pháp luật đã từng là người đại diện theo pháp luật của doanh nghiệp bị thu hồi giấy phép vì những lý do tại các điểm d, đ và điểm e khoản 1 Điều 28 Nghị định này trong 05 năm liền kề trước khi đề nghị cấp giấy phép hoạt động cho thuê lại lao động;
d)	Có người đại diện theo pháp luật đã từng là người đại diện theo pháp luật của doanh nghiệp sử dụng giấy phép giả.')
ON CONFLICT DO NOTHING;

-- 4 phiên, phủ 4 trạng thái. 2 phiên còn hạn, 2 phiên hết hạn (test 410 SESSION_EXPIRED).
INSERT INTO analysis_sessions (id, user_id, contract_type, source_type, status, working_text,
  analysis_started_at, completed_at, created_at, expires_at) VALUES
('d1000000-0000-0000-0000-000000000001', '22222222-2222-2222-2222-222222222222', 'labor', 'uploaded', 'completed',
 'HỢP ĐỒNG LAO ĐỘNG' || E'\n' || 'Điều 1. Công việc: nhân viên văn phòng.' || E'\n' || 'Điều 2. Thời gian thử việc là 90 ngày.' || E'\n' || 'Điều 3. Mức lương 15.000.000 đồng/tháng.',
 '2026-09-08 10:31:00', '2026-09-08 10:31:38', '2026-09-08 10:30:00', '2026-11-07 10:30:00'),
('d1000000-0000-0000-0000-000000000002', '22222222-2222-2222-2222-222222222222', 'lease', 'generated', 'extracted',
 'HỢP ĐỒNG THUÊ NHÀ' || E'\n' || 'Điều 1. Bên thuê: Nguyễn Văn A.' || E'\n' || 'Điều 2. Tiền cọc bằng 3 tháng tiền thuê.',
 NULL, NULL, '2026-10-01 08:00:00', '2026-11-07 08:00:00'),
('d1000000-0000-0000-0000-000000000003', '44444444-4444-4444-4444-444444444444', 'labor', 'uploaded', 'failed',
 'HỢP ĐỒNG LAO ĐỘNG' || E'\n' || 'Điều 1. Công việc: kế toán.',
 '2026-09-20 09:00:00', NULL, '2026-09-20 08:59:00', '2026-09-21 08:59:00'),
('d1000000-0000-0000-0000-000000000004', '22222222-2222-2222-2222-222222222222', 'lease', 'uploaded', 'analyzing',
 'HỢP ĐỒNG THUÊ MẶT BẰNG' || E'\n' || 'Điều 1. Địa điểm: quận 1.',
 '2026-11-06 09:00:00', NULL, '2026-11-06 08:58:00', '2026-09-01 08:58:00')
ON CONFLICT DO NOTHING;

INSERT INTO analysis_clauses (id, session_id, clause_no, content, assessment_status, risk_level, is_violation, reason, confidence) VALUES
('e1000000-0000-0000-0000-000000000001', 'd1000000-0000-0000-0000-000000000001', 2,
 'Thời gian thử việc là 90 ngày.', 'ASSESSED', 'HIGH', TRUE,
 'Thời gian thử việc vượt quá giới hạn 60 ngày đối với công việc cần trình độ cao đẳng trở lên.', 0.86),
('e1000000-0000-0000-0000-000000000002', 'd1000000-0000-0000-0000-000000000001', 3,
 'Mức lương 15.000.000 đồng/tháng.', 'ASSESSED', 'LOW', FALSE,
 'Mức lương cao hơn mức lương tối thiểu vùng, không phát hiện vi phạm.', 0.74),
('e1000000-0000-0000-0000-000000000003', 'd1000000-0000-0000-0000-000000000002', 2,
 'Tiền cọc bằng 3 tháng tiền thuê.', 'INSUFFICIENT_EVIDENCE', NULL, NULL,
 'Không đủ căn cứ để đánh giá điều khoản này.', NULL)
ON CONFLICT DO NOTHING;

INSERT INTO clause_citations (id, clause_id, legal_chunk_id, law, article, quote) VALUES
('f1000000-0000-0000-0000-000000000001', 'e1000000-0000-0000-0000-000000000001',
 '5758c7b3-3257-5340-b990-3d3702a408fb', 'Bộ luật Lao động 2019', 'Điều 25',
 'Không quá 60 ngày đối với công việc có chức danh nghề nghiệp cần trình độ cao đẳng trở lên.'),
('f1000000-0000-0000-0000-000000000002', 'e1000000-0000-0000-0000-000000000002',
 'e5b96e50-53c7-5261-8fb4-a272a6740188', 'Bộ luật Lao động 2019', 'Điều 90',
 'Mức lương theo công việc hoặc chức danh không được thấp hơn mức lương tối thiểu.')
ON CONFLICT DO NOTHING;

INSERT INTO analysis_messages (id, session_id, clause_id, role, content, answer_status, citation_chunk_ids, created_at) VALUES
('91000000-0000-0000-0000-000000000001', 'd1000000-0000-0000-0000-000000000001',
 'e1000000-0000-0000-0000-000000000001', 'user',
 'Nếu thời gian thử việc đổi thành 60 ngày thì sao?', NULL, NULL, '2026-09-08 10:40:00'),
('91000000-0000-0000-0000-000000000002', 'd1000000-0000-0000-0000-000000000001',
 'e1000000-0000-0000-0000-000000000001', 'assistant',
 'Với thời gian thử việc 60 ngày, điều khoản sẽ phù hợp với quy định tại Điều 25.',
 'ANSWERED', '["5758c7b3-3257-5340-b990-3d3702a408fb"]'::jsonb, '2026-09-08 10:40:05')
ON CONFLICT DO NOTHING;

INSERT INTO analysis_history (id, user_id, label, contract_type, risk_high_count, risk_medium_count, risk_low_count, insufficient_count, created_at) VALUES
('81000000-0000-0000-0000-000000000001', '22222222-2222-2222-2222-222222222222',
 'HĐ lao động thử việc 90 ngày', 'labor', 1, 0, 1, 0, '2026-09-08 10:31:38'),
('81000000-0000-0000-0000-000000000002', '22222222-2222-2222-2222-222222222222',
 NULL, 'lease', 0, 1, 2, 1, '2026-09-20 15:00:00'),
('81000000-0000-0000-0000-000000000003', '44444444-4444-4444-4444-444444444444',
 'HĐ thuê mặt bằng quận 1', 'lease', 2, 1, 4, 1, '2026-09-10 11:30:00')
ON CONFLICT DO NOTHING;

-- 2 lượt phân tích ẩn danh: lượt 1 có 2 dòng vi phạm, lượt 2 có 1 dòng.
-- total_analyses = COUNT(DISTINCT anonymous_analysis_id) = 2, không phải 3.
INSERT INTO analysis_stats (id, anonymous_analysis_id, contract_type, law_type, violation_category, risk_level, created_at) VALUES
('71000000-0000-0000-0000-000000000001', '61000000-0000-0000-0000-000000000001', 'labor', 'labor', 'trial_period', 'HIGH', '2026-09-08 10:31:38'),
('71000000-0000-0000-0000-000000000002', '61000000-0000-0000-0000-000000000001', 'labor', 'labor', 'wage', 'LOW', '2026-09-08 10:31:38'),
('71000000-0000-0000-0000-000000000003', '61000000-0000-0000-0000-000000000002', 'lease', 'civil', 'deposit', 'MEDIUM', '2026-09-10 11:30:00')
ON CONFLICT DO NOTHING;
