import os
import uuid
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.analysis import AnalysisSession, ContractType, SourceType, SessionStatus

router = APIRouter(prefix="/api/contracts", tags=["Contracts"])

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_contract_file(
    file: UploadFile = File(...),
    contract_type: ContractType = Form(...),
    db: Session = Depends(get_db)
):
    """
    Tiếp nhận file hợp đồng (PDF, DOCX, ảnh JPG/PNG) từ app, 
    lưu phiên làm việc vào bảng analysis_sessions theo đúng chuẩn Database model.
    """
    # 1. Kiểm tra định dạng file
    allowed_extensions = ('.pdf', '.docx', '.jpg', '.jpeg', '.png')
    if not file.filename.lower().endswith(allowed_extensions):
        raise HTTPException(
            status_code=400, 
            detail="Định dạng file không được hỗ trợ. Vui lòng chọn PDF, DOCX, JPG hoặc PNG."
        )

    # 2. Lưu file vật lý tạm thời (hoặc chuyển qua dịch vụ OCR/Storage sau)
    file_extension = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    try:
        contents = await file.read()
        with open(file_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Không thể lưu file: {str(e)}")

    # 3. Khởi tạo phiên phân tích trong DB (Gán tạm user_id mặc định vì đã lược bỏ màn Login)
    # Trong thực tế, user_id sẽ được lấy tự động từ thông tin Token JWT của người dùng.
    dummy_user_id = uuid.UUID("00000000-0000-0000-0000-000000000001")

    new_session = AnalysisSession(
        user_id=dummy_user_id,
        contract_type=contract_type,
        source_type=SourceType.uploaded,
        status=SessionStatus.extracted,
        working_text=f"Đã tải lên file: {file.filename}" # Nội dung tạm trước khi chạy OCR
    )
    
    db.add(new_session)
    db.commit()
    db.refresh(new_session)

    return {
        "success": True,
        "message": "Tải lên hợp đồng thành công!",
        "data": {
            "session_id": str(new_session.id),
            "filename": file.filename,
            "contract_type": new_session.contract_type.value,
            "status": new_session.status.value,
            "created_at": new_session.created_at.isoformat()
        }
    }