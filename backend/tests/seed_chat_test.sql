-- ============================================================
--  SEED TEST — dữ liệu giả để kiểm thử màn Chat
--  Mục đích: tạo sẵn 1 user + 1 phiên đã "completed" (có điều khoản +
--  trích dẫn) + 1 phiên đã hết hạn, vì luồng POST /analyze chưa được code
--  nên chưa thể sinh session completed từ app.
--
--  Cách chạy (từ thư mục gốc repo):
--    docker compose exec -T db psql -U lexguard -d lexguard < backend/tests/seed_chat_test.sql
--
--  Tài khoản demo:  demo@lexguard.test  /  Test@1234
-- ============================================================

-- ---------- 1. User demo ----------
INSERT INTO users (id, email, password_hash, auth_provider, role, is_active)
VALUES (
    '11111111-1111-4111-8111-111111111111',
    'demo@gmail.com',
    '$2b$12$P45D8VaKnf.EWZQRVVXmm.ACmQ0bE.Yl2RJA7QIOPDErOSisx9mr6', --

    'local',
    'user',
    true
)
ON CONFLICT (id) DO NOTHING;

-- ---------- 2. Kho luật: 1 văn bản + 2 điều ----------
INSERT INTO legal_documents (id, title, law_type, version, effective_date, source)
VALUES (
    '22222222-2222-4222-8222-222222222222',
    'Bộ luật Lao động 2019',
    'labor',
    '45/2019/QH14',
    '2021-01-01',
    'https://vanban.chinhphu.vn'
)
ON CONFLICT (id) DO NOTHING;

INSERT INTO legal_chunks (id, legal_document_id, chapter, article_number, title, content)
VALUES
    (
        'c4d5e6f7-0000-4000-8000-000000000025',
        '22222222-2222-4222-8222-222222222222',
        'Chương III',
        'Điều 25',
        'Thời gian thử việc',
        'Điều 25. Thời gian thử việc
1. Thời gian thử việc do hai bên thoả thuận căn cứ vào tính chất và mức độ phức tạp của công việc nhưng chỉ được thử việc một lần đối với một công việc và bảo đảm điều kiện sau đây:
a) Không quá 180 ngày đối với công việc của người quản lý doanh nghiệp;
b) Không quá 60 ngày đối với công việc có chức danh nghề nghiệp cần trình độ chuyên môn, kỹ thuật từ cao đẳng trở lên;
c) Không quá 30 ngày đối với công việc có chức danh nghề nghiệp cần trình độ chuyên môn, kỹ thuật trung cấp, công nhân kỹ thuật, nhân viên nghiệp vụ;
d) Không quá 06 ngày làm việc đối với công việc khác.'
    ),
    (
        'b2c3d4e5-0000-4000-8000-000000000024',
        '22222222-2222-4222-8222-222222222222',
        'Chương III',
        'Điều 24',
        'Nguyên tắc thử việc',
        'Điều 24. Thử việc
1. Người sử dụng lao động và người lao động có thể thoả thuận về việc làm thử, quyền, nghĩa vụ của hai bên trong thời gian thử việc.
2. Người sử dụng lao động không được yêu cầu người lao động làm thử đối với công việc đã làm thử trước đó.'
    )
ON CONFLICT (id) DO NOTHING;

-- ---------- 3. Phiên đã hoàn tất (để CHAT được) ----------
-- expires_at = now() + 24h  -> còn hạn, status = completed
INSERT INTO analysis_sessions (
    id, user_id, contract_type, source_type, status, working_text,
    analysis_started_at, completed_at, expires_at
)
VALUES (
    '33333333-3333-4333-8333-333333333333',
    '11111111-1111-4111-8111-111111111111',
    'labor',
    'uploaded',
    'completed',
    'HỢP ĐỒNG LAO ĐỘNG
Điều 1. Công việc: Nhân viên kỹ thuật.
Điều 3. Thời gian thử việc của người lao động là 90 ngày.',
    now() - interval '38 seconds',
    now(),
    now() + interval '24 hours'
)
ON CONFLICT (id) DO NOTHING;

INSERT INTO analysis_clauses (
    id, session_id, clause_no, content, assessment_status,
    risk_level, is_violation, reason, confidence
)
VALUES
    (
        'f7162e5e-0000-4000-8000-000000000003',
        '33333333-3333-4333-8333-333333333333',
        3,
        'Thời gian thử việc của người lao động là 90 ngày.',
        'ASSESSED',
        'HIGH',
        true,
        'Thời gian thử việc vượt quá giới hạn pháp luật cho phép.',
        0.86
    ),
    (
        'a1b2c3d4-0000-4000-8000-000000000007',
        '33333333-3333-4333-8333-333333333333',
        7,
        'Hai bên thoả thuận về các nội dung khác theo phụ lục.',
        'INSUFFICIENT_EVIDENCE',
        NULL,
        NULL,
        'Không đủ căn cứ để đánh giá điều khoản này.',
        NULL
    )
ON CONFLICT (id) DO NOTHING;

-- Trích dẫn cho điều khoản HIGH (bắt buộc để chat trả ANSWERED kèm citation)
INSERT INTO clause_citations (id, clause_id, legal_chunk_id, law, article, quote)
VALUES (
    '55555555-5555-4555-8555-555555555555',
    'f7162e5e-0000-4000-8000-000000000003',
    'c4d5e6f7-0000-4000-8000-000000000025',
    'Bộ luật Lao động 2019',
    'Điều 25',
    'Thời gian thử việc không quá 60 ngày đối với công việc có chức danh nghề nghiệp cần trình độ chuyên môn, kỹ thuật từ cao đẳng trở lên.'
)
ON CONFLICT (id) DO NOTHING;

-- ---------- 4. Phiên đã HẾT HẠN (để test SESSION_EXPIRED) ----------
-- expires_at = now() - 1h  -> gọi API sẽ trả 410 SESSION_EXPIRED
INSERT INTO analysis_sessions (
    id, user_id, contract_type, source_type, status, working_text,
    analysis_started_at, completed_at, expires_at
)
VALUES (
    '44444444-4444-4444-8444-444444444444',
    '11111111-1111-4111-8111-111111111111',
    'labor',
    'uploaded',
    'completed',
    'Hợp đồng cũ đã hết hạn lưu.',
    now() - interval '2 hours',
    now() - interval '2 hours',
    now() - interval '1 hour'
)
ON CONFLICT (id) DO NOTHING;

-- ============================================================
--  ID dùng để test trên app / /docs:
--   - session completed : 33333333-3333-4333-8333-333333333333
--   - clause HIGH       : f7162e5e-0000-4000-8000-000000000003
--   - clause no evidence: a1b2c3d4-0000-4000-8000-000000000007
--   - session expired   : 44444444-4444-4444-8444-444444444444
--   - legal chunk       : c4d5e6f7-0000-4000-8000-000000000025
-- ============================================================