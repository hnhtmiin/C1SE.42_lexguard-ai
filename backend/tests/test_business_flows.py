"""Kiểm thử nghiệp vụ thực tế cho Auth (Quên mật khẩu) và Chat."""
import uuid
from datetime import datetime, timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app
from app.core.database import SessionLocal
from app.core.security import hash_password, verify_password, create_access_token
from app.models.user import User, UserRole, AuthProvider, PasswordResetToken
from app.models.analysis import AnalysisSession, AnalysisClause, SessionStatus, MessageRole
from app.services.auth_service import _hash_otp


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.fixture(scope="module")
def db_session():
    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture
def clean_test_user(db_session):
    test_email = "test_pw_flow@example.com"
    # Dọn dẹp trước test
    db_session.execute(text("DELETE FROM audit_logs WHERE user_id IN (SELECT id FROM users WHERE email = :e)"), {"e": test_email})
    db_session.execute(text("DELETE FROM password_reset_tokens WHERE user_id IN (SELECT id FROM users WHERE email = :e)"), {"e": test_email})
    db_session.execute(text("DELETE FROM refresh_tokens WHERE user_id IN (SELECT id FROM users WHERE email = :e)"), {"e": test_email})
    db_session.execute(text("DELETE FROM users WHERE email = :e"), {"e": test_email})
    db_session.commit()

    # Tạo user mẫu
    initial_pw = "OldP@ssw0rd123"
    user = User(
        email=test_email,
        password_hash=hash_password(initial_pw),
        auth_provider=AuthProvider.local,
        role=UserRole.user,
        is_active=True
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    yield user, initial_pw

    # Dọn dẹp sau test
    try:
        db_session.rollback()
        user_id = str(user.id)
        db_session.execute(text("DELETE FROM audit_logs WHERE user_id = :u"), {"u": user_id})
        db_session.execute(text("DELETE FROM password_reset_tokens WHERE user_id = :u"), {"u": user_id})
        db_session.execute(text("DELETE FROM refresh_tokens WHERE user_id = :u"), {"u": user_id})
        db_session.execute(text("DELETE FROM users WHERE id = :u"), {"u": user_id})
        db_session.commit()
    except Exception:
        db_session.rollback()


def test_01_forgot_password_and_otp_generation(client, clean_test_user, db_session):
    user, _ = clean_test_user

    # 1. Gửi request quên mật khẩu
    resp = client.post("/api/auth/forgot-password", json={"email": user.email})
    assert resp.status_code == 200
    assert "gửi mã xác nhận" in resp.json()["message"]

    # 2. Kiểm tra token sinh ra trong database
    tokens = db_session.query(PasswordResetToken).filter(PasswordResetToken.user_id == user.id).all()
    assert len(tokens) == 1
    token = tokens[0]
    assert token.used is False
    assert token.expires_at > datetime.utcnow()

    # 3. Request email không tồn tại: vẫn trả 200 (chống dò user)
    resp_fake = client.post("/api/auth/forgot-password", json={"email": "non_existent@example.com"})
    assert resp_fake.status_code == 200


def test_02_verify_otp_flow(client, clean_test_user, db_session):
    user, _ = clean_test_user
    test_otp = "123456"
    token_hash = _hash_otp(test_otp, user.email)
    expires = datetime.utcnow() + timedelta(minutes=15)

    reset_token = PasswordResetToken(user_id=user.id, token_hash=token_hash, expires_at=expires, used=False)
    db_session.add(reset_token)
    db_session.commit()

    # OTP đúng -> 204
    resp = client.post("/api/auth/verify-reset-otp", json={"email": user.email, "code": test_otp})
    assert resp.status_code == 204

    # OTP sai -> 401
    resp_wrong = client.post("/api/auth/verify-reset-otp", json={"email": user.email, "code": "654321"})
    assert resp_wrong.status_code == 401
    assert resp_wrong.json()["error"]["code"] == "RESET_TOKEN_INVALID"


def test_03_reset_password_success_and_login_with_new_password(client, clean_test_user, db_session):
    user, _ = clean_test_user
    test_otp = "888999"
    token_hash = _hash_otp(test_otp, user.email)
    expires = datetime.utcnow() + timedelta(minutes=15)

    reset_token = PasswordResetToken(user_id=user.id, token_hash=token_hash, expires_at=expires, used=False)
    db_session.add(reset_token)
    db_session.commit()

    new_pw = "NewS3cureP@ssword"

    # Reset password -> 204
    resp = client.post("/api/auth/reset-password", json={"email": user.email, "code": test_otp, "new_password": new_pw})
    assert resp.status_code == 204

    # Kiểm tra token đã được đánh dấu used
    db_session.refresh(reset_token)
    assert reset_token.used is True

    # Kiểm tra cơ chế hash đồng bộ với đăng nhập
    db_session.refresh(user)
    assert verify_password(new_pw, user.password_hash) is True

    # Thử đăng nhập bằng mật khẩu mới qua /api/auth/login
    login_resp = client.post("/api/auth/login", json={"email": user.email, "password": new_pw})
    assert login_resp.status_code == 200
    assert "access_token" in login_resp.json()

    # Thử lại mật khẩu cũ -> phải thất bại
    old_login_resp = client.post("/api/auth/login", json={"email": user.email, "password": clean_test_user[1]})
    assert old_login_resp.status_code == 401


def test_04_reset_password_edge_cases(client, clean_test_user, db_session):
    user, _ = clean_test_user

    # Trường hợp 1: Token đã hết hạn
    expired_otp = "111222"
    exp_token = PasswordResetToken(
        user_id=user.id,
        token_hash=_hash_otp(expired_otp, user.email),
        expires_at=datetime.utcnow() - timedelta(minutes=1),
        used=False
    )
    db_session.add(exp_token)
    db_session.commit()

    resp_exp = client.post("/api/auth/reset-password", json={"email": user.email, "code": expired_otp, "new_password": "ValidP@ssword1"})
    assert resp_exp.status_code in [401, 410]

    # Trường hợp 2: Token đã sử dụng
    used_otp = "333444"
    used_token = PasswordResetToken(
        user_id=user.id,
        token_hash=_hash_otp(used_otp, user.email),
        expires_at=datetime.utcnow() + timedelta(minutes=15),
        used=True
    )
    db_session.add(used_token)
    db_session.commit()

    resp_used = client.post("/api/auth/reset-password", json={"email": user.email, "code": used_otp, "new_password": "ValidP@ssword1"})
    assert resp_used.status_code == 401
    assert resp_used.json()["error"]["code"] == "RESET_TOKEN_INVALID"


def test_05_chat_business_rules(client, clean_test_user, db_session, monkeypatch):
    user, _ = clean_test_user
    token = create_access_token(subject=str(user.id), extra_claims={"role": user.role.value})
    auth_header = {"Authorization": f"Bearer {token}"}

    # Giả lập RAG + LLM để test nhanh không gọi dịch vụ thật (quy tắc AGENTS.md)
    from app.rag.types import LegalContextItem
    from app.schemas.llm import LLMChatOutput, LLMCitation
    from app.services import llm_service, rag_service

    # source_id phải là chunk có thật trong DB vì citation trong response được làm giàu từ legal_chunks
    chunk_id = db_session.execute(text("SELECT id FROM legal_chunks LIMIT 1")).scalar()
    if chunk_id is None:
        pytest.skip("Chưa nạp kho luật (legal_chunks rỗng) — chạy data/scripts/load_laws.py")
    fake_ctx = [
        LegalContextItem(
            source_id=str(chunk_id),
            law="Bộ luật Lao động 2019",
            law_type="labor",
            article="Điều 25",
            title="Thử việc",
            content="Thời gian thử việc không quá 180 ngày đối với công việc của người quản lý doanh nghiệp.",
            retrieval_method="vector",
            score=0.81,
        )
    ]
    monkeypatch.setattr(rag_service, "lay_legal_context", lambda question, contract_type: fake_ctx)

    def fake_chat(clause, previous_analysis, recent_chat, legal_context, question):
        if "ly hôn" in question:
            return LLMChatOutput(
                answer_status="OUT_OF_SCOPE",
                answer="Câu hỏi của bạn không liên quan đến luật.",
            )
        return LLMChatOutput(
            answer_status="ANSWERED",
            answer="Thử việc 30 ngày là phù hợp quy định.",
            citations=[LLMCitation(source_id=fake_ctx[0].source_id)],
        )

    monkeypatch.setattr(llm_service, "tra_loi_chat", fake_chat)

    # Tạo session đã hoàn thành
    session_id = uuid.uuid4()
    clause_id = uuid.uuid4()

    sess = AnalysisSession(
        id=session_id,
        user_id=user.id,
        contract_type="labor",
        status=SessionStatus.completed,
        working_text="Hợp đồng thử việc",
        expires_at=datetime.utcnow() + timedelta(hours=24)
    )
    db_session.add(sess)
    db_session.commit()

    clause = AnalysisClause(
        id=clause_id,
        session_id=session_id,
        clause_no=1,
        content="Thời gian thử việc là 30 ngày."
    )
    db_session.add(clause)
    db_session.commit()

    # 1. Tải danh sách messages khi rỗng
    get_resp = client.get(f"/api/analysis/{session_id}/clauses/{clause_id}/messages", headers=auth_header)
    assert get_resp.status_code == 200
    data = get_resp.json()
    assert data["items"] == []
    assert data["remaining_questions"] == 20

    # 2. Gửi câu hỏi in-scope -> LLM giả trả ANSWERED kèm citation đã kiểm chứng
    send_resp = client.post(
        f"/api/analysis/{session_id}/clauses/{clause_id}/chat",
        json={"message": "Thời gian thử việc này có đúng quy định không?"},
        headers=auth_header
    )
    assert send_resp.status_code == 200
    chat_reply = send_resp.json()
    assert chat_reply["remaining_questions"] == 19
    assert chat_reply["answer_status"] == "ANSWERED"
    assert len(chat_reply["citations"]) == 1
    assert chat_reply["citations"][0]["legal_chunk_id"] == str(chunk_id)

    # 3. Gửi câu hỏi out-of-scope -> OUT_OF_SCOPE, citations rỗng
    out_resp = client.post(
        f"/api/analysis/{session_id}/clauses/{clause_id}/chat",
        json={"message": "Tôi muốn ly hôn thì chia tài sản thế nào?"},
        headers=auth_header
    )
    assert out_resp.status_code == 200
    out_body = out_resp.json()
    assert out_body["answer_status"] == "OUT_OF_SCOPE"
    assert out_body["citations"] == []

    # 4. Khi API tải thất bại (clause không tồn tại) -> 404 NOT_FOUND
    fake_clause_id = uuid.uuid4()
    not_found_resp = client.get(f"/api/analysis/{session_id}/clauses/{fake_clause_id}/messages", headers=auth_header)
    assert not_found_resp.status_code == 404
    assert not_found_resp.json()["error"]["code"] == "NOT_FOUND"

    # 5. Khi hết lượt câu hỏi (mock insert 20 tin nhắn của user) -> 429 CHAT_LIMIT_EXCEEDED
    for i in range(20):
        db_session.execute(
            text(
                "INSERT INTO analysis_messages (id, session_id, clause_id, role, content, created_at) "
                "VALUES (:id, :s, :c, 'user', :content, :now)"
            ),
            {
                "id": uuid.uuid4(),
                "s": session_id,
                "c": clause_id,
                "content": f"Câu hỏi test {i}",
                "now": datetime.utcnow(),
            },
        )
    db_session.commit()

    limit_resp = client.post(
        f"/api/analysis/{session_id}/clauses/{clause_id}/chat",
        json={"message": "Hỏi thêm câu thứ 21?"},
        headers=auth_header,
    )
    assert limit_resp.status_code == 429
    assert limit_resp.json()["error"]["code"] == "CHAT_LIMIT_EXCEEDED"

    # 6. Khi session hết hạn -> 410 SESSION_EXPIRED
    sess.expires_at = datetime.utcnow() - timedelta(minutes=5)
    db_session.commit()

    exp_chat_resp = client.get(f"/api/analysis/{session_id}/clauses/{clause_id}/messages", headers=auth_header)
    assert exp_chat_resp.status_code == 410
    assert exp_chat_resp.json()["error"]["code"] == "SESSION_EXPIRED"

    # Dọn dẹp
    db_session.execute(text("DELETE FROM analysis_messages WHERE session_id = :s"), {"s": session_id})
    db_session.execute(text("DELETE FROM analysis_clauses WHERE session_id = :s"), {"s": session_id})
    db_session.execute(text("DELETE FROM analysis_sessions WHERE id = :s"), {"s": session_id})
    db_session.commit()


def test_06_re_analyze_updates_history_without_duplicates(client, clean_test_user, db_session):
    from app.models.stats import AnalysisHistory
    from app.models.analysis import RiskLevel, AssessmentStatus

    user, _ = clean_test_user
    token = create_access_token(subject=str(user.id), extra_claims={"role": user.role.value})
    auth_header = {"Authorization": f"Bearer {token}"}

    session_id = uuid.uuid4()
    clause_id = uuid.uuid4()

    sess = AnalysisSession(
        id=session_id,
        user_id=user.id,
        contract_type="labor",
        status=SessionStatus.completed,
        working_text="Hợp đồng lao động",
        expires_at=datetime.utcnow() + timedelta(hours=24),
    )
    db_session.add(sess)
    db_session.commit()

    clause = AnalysisClause(
        id=clause_id,
        session_id=session_id,
        clause_no=1,
        content="Điều khoản thử việc",
        assessment_status=AssessmentStatus.ASSESSED,
        risk_level=RiskLevel.HIGH,
        reason="Vi phạm",
    )
    db_session.add(clause)
    db_session.commit()

    # Dọn dẹp history cũ nếu có
    db_session.query(AnalysisHistory).filter(AnalysisHistory.user_id == user.id).delete()
    db_session.commit()

    # Lần 1: Gọi re-analyze -> Tạo bản ghi history đầu tiên
    resp1 = client.post(f"/api/analysis/{session_id}/re-analyze", headers=auth_header)
    assert resp1.status_code == 202
    assert resp1.json()["status"] == "completed"

    histories_after_1 = (
        db_session.query(AnalysisHistory).filter(AnalysisHistory.user_id == user.id).all()
    )
    assert len(histories_after_1) == 1
    assert histories_after_1[0].risk_high_count == 1

    # Thay đổi rủi ro của clause để kiểm tra việc cập nhật
    clause.risk_level = RiskLevel.LOW
    db_session.commit()

    # Lần 2: Gọi re-analyze tiếp -> Mục 9.4: Cập nhật bản ghi hiện tại, KHÔNG tạo thêm bản ghi mới
    resp2 = client.post(f"/api/analysis/{session_id}/re-analyze", headers=auth_header)
    assert resp2.status_code == 202

    histories_after_2 = (
        db_session.query(AnalysisHistory).filter(AnalysisHistory.user_id == user.id).all()
    )
    assert len(histories_after_2) == 1
    assert histories_after_2[0].risk_high_count == 0
    assert histories_after_2[0].risk_low_count == 1

    # Dọn dẹp
    db_session.query(AnalysisHistory).filter(AnalysisHistory.user_id == user.id).delete()
    db_session.execute(text("DELETE FROM analysis_clauses WHERE session_id = :s"), {"s": session_id})
    db_session.execute(text("DELETE FROM analysis_sessions WHERE id = :s"), {"s": session_id})
    db_session.commit()


def test_generated_contracts_follow_option_a(
    client,
    clean_test_user,
    db_session,
):
    user, _ = clean_test_user

    headers = {
        "Authorization": f"Bearer {create_access_token(subject=str(user.id))}"
    }

    # Dữ liệu hợp lệ theo Data Dictionary V1.0.
    payload = {
        "template_id": "tpl_labor_basic",
        "contract_type": "labor",
        "data": {
            # A. Employer
            "employer_name": "Example Company",
            "employer_address": "123 Nguyen Van Linh, Da Nang",
            "employer_representative": "Nguyen Van A",
            "employer_representative_title": "Director",

            # B. Employee
            "employee_name": "Tran Van B",
            "employee_dob": "1995-05-15",
            "employee_gender": "male",
            "employee_address": "456 Le Duan, Da Nang",
            "employee_id_number": "012345678901",

            # C. Work
            "job_title": "Software Developer",
            "job_description": "Develop and maintain software applications.",
            "work_location": "Da Nang",

            # D. Contract term / Probation
            "contract_term": "fixed",
            "start_date": "2026-01-01",
            "end_date": "2027-01-01",

            # E. Salary
            "salary": 10000000,
            "salary_payment_method": "bank_transfer",
            "salary_payment_period": "month",
            "salary_allowances": "Phụ cấp ăn trưa theo quy định công ty.",
            "salary_review_policy": "Lương được xem xét định kỳ hằng năm.",

            # F. Working conditions
            "working_hours": "08 giờ/ngày, từ thứ Hai đến thứ Sáu.",
            "rest_period": "Nghỉ hằng tuần theo quy định.",
            "protective_equipment": "Trang bị theo yêu cầu công việc.",
        },
    }

    # Ghi nhận số AnalysisSession trước khi Generate.
    sessions_before = (
        db_session.query(AnalysisSession)
        .filter(AnalysisSession.user_id == user.id)
        .count()
    )

    # 1. Generate lần thứ nhất.
    first = client.post(
        "/api/contracts/generate",
        json=payload,
        headers=headers,
    )

    assert first.status_code == 201

    first_body = first.json()

    assert first_body["contract_type"] == "labor"
    assert isinstance(first_body["text"], str)
    assert first_body["text"].strip() != ""
    assert "session_id" not in first_body

    # 2. Generate lần thứ hai.
    second = client.post(
        "/api/contracts/generate",
        json=payload,
        headers=headers,
    )

    assert second.status_code == 201

    second_body = second.json()

    assert second_body["contract_type"] == "labor"
    assert isinstance(second_body["text"], str)
    assert second_body["text"].strip() != ""
    assert "session_id" not in second_body

    # 3. Hai lần Generate không được tạo AnalysisSession.
    sessions_after_generate = (
        db_session.query(AnalysisSession)
        .filter(AnalysisSession.user_id == user.id)
        .count()
    )

    assert sessions_after_generate == sessions_before

    # 4. Chỉ khi người dùng chọn Check for risks,
    # Flutter mới gọi analyze-draft.
    analyze_response = client.post(
        "/api/contracts/analyze-draft",
        json={
            "contract_type": "labor",
            "text": first_body["text"],
        },
        headers=headers,
    )

    assert analyze_response.status_code == 201

    analyze_body = analyze_response.json()

    assert "session_id" in analyze_body
    assert analyze_body["session_id"] is not None
    assert analyze_body["contract_type"] == "labor"
    assert analyze_body["text"] == first_body["text"]

    # 5. Xác nhận lúc này mới có thêm một AnalysisSession.
    sessions_after_analyze = (
        db_session.query(AnalysisSession)
        .filter(AnalysisSession.user_id == user.id)
        .count()
    )

    assert sessions_after_analyze == sessions_before + 1

    # 6. Xác nhận session thực sự tồn tại trong database.
    created_session = (
        db_session.query(AnalysisSession)
        .filter(
            AnalysisSession.id == uuid.UUID(analyze_body["session_id"]),
            AnalysisSession.user_id == user.id,
        )
        .one_or_none()
    )

    assert created_session is not None
    assert created_session.working_text == first_body["text"]


def test_uploaded_drafts_appear_in_history_and_open_for_review(client, clean_test_user, monkeypatch):
    user, _ = clean_test_user
    headers = {"Authorization": f"Bearer {create_access_token(subject=str(user.id))}"}
    monkeypatch.setattr("app.services.extraction_service.read_image_text", lambda data, ext: "Hợp đồng đã đọc")

    uploads = []
    for page in range(4):
        response = client.post(
            "/api/contracts/upload",
            headers=headers,
            files={"file": (f"page-{page}.jpg", b"mock image", "image/jpeg")},
            data={"contract_type": "labor"},
        )
        assert response.status_code == 201
        uploads.append(response.json()["session_id"])

    recent = client.get("/api/history?page_size=3", headers=headers).json()
    assert recent["total"] == 4
    assert [row["id"] for row in recent["items"]] == list(reversed(uploads[1:]))
    older = client.get("/api/history?page_size=3&page=2", headers=headers).json()
    assert [row["id"] for row in older["items"]] == [uploads[0]]

    draft = client.get(f"/api/contracts/{uploads[-1]}", headers=headers).json()
    assert draft["status"] == "extracted"
    assert draft["text"] == "Hợp đồng đã đọc"


def test_delete_account_with_password_reset_token(client, clean_test_user, db_session):
    user, _ = clean_test_user
    user_id = user.id
    headers = {"Authorization": f"Bearer {create_access_token(subject=str(user_id))}"}
    reset = PasswordResetToken(
        user_id=user_id,
        token_hash=uuid.uuid4().hex,
        expires_at=datetime.utcnow() + timedelta(minutes=30),
    )
    db_session.add(reset)
    db_session.commit()
    reset_id = reset.id

    assert client.delete("/api/auth/me", headers=headers).status_code == 204
    db_session.expire_all()
    assert db_session.query(User).filter_by(id=user_id).one_or_none() is None
    assert db_session.query(PasswordResetToken).filter_by(id=reset_id).one_or_none() is None
