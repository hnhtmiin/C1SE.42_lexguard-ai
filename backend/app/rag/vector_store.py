"""FAISS: tạo embedding bằng sentence-transformers, dựng chỉ mục, lưu/đọc file .faiss + .pickle, tìm top-K theo ngữ nghĩa.

Quy trình khi gọi build_index():
  1. Đọc toàn bộ legal_chunks (kèm loại luật law_type) từ PostgreSQL (nhanh — chỉ vài trăm dòng).
  2. Tính "dấu vân tay" của dữ liệu đó (băm id + loại luật + nội dung từng Điều).
  3. Nếu đã có file .faiss + .pickle, CÙNG model, CÙNG dấu vân tay -> nạp từ file,
     KHÔNG tính lại embedding (bước chậm nhất).
  4. Ngược lại -> tính embedding mới, dựng chỉ mục rồi lưu ra file cho lần sau.

Vì sao phải kiểm dấu vân tay chứ không chỉ kiểm tên model: load_laws.py xoá rồi tạo lại các Điều,
nên mỗi lần nạp lại luật thì chunk_id (UUID) đổi hết. File chỉ mục cũ khi đó trỏ tới id không
còn tồn tại trong PostgreSQL — nạp nhầm sẽ cho kết quả sai mà không báo lỗi.

Bộ lọc loại luật: TẤT CẢ các bộ luật nằm chung MỘT chỉ mục. Mỗi vector được gắn nhãn law_type
('labor' | 'civil') lúc dựng chỉ mục. Khi search(..., law_type=...), chỉ những vector có nhãn được
phép mới được đem ra so sánh với câu hỏi (lọc TRƯỚC khi xếp hạng). Câu hỏi luôn được embedding
như nhau bất kể lọc gì — bộ lọc chỉ thu hẹp tập "ứng viên", không đổi vector hay điểm số.
"""
import hashlib
import logging
import os
import pickle
from collections.abc import Iterable
from datetime import date
from pathlib import Path

import numpy as np
import faiss
import torch
from sentence_transformers import SentenceTransformer

from app.core.database import SessionLocal
from app.models.legal import LegalChunk, LegalDocument
from app.rag.config import EMBEDDING_MODEL, FAISS_INDEX_PATH

logger = logging.getLogger(__name__)

# Thư mục backend/ — dùng để đường dẫn tương đối trong .env (vd "./data/faiss.index")
# luôn trỏ về backend/data/, bất kể chạy chương trình từ thư mục nào.
_BACKEND_DIR = Path(__file__).resolve().parents[2]

# Tăng số này nếu sau này đổi cấu trúc file .pickle, để file cũ tự bị bỏ qua thay vì đọc sai.
# v1: chỉ có chunk_ids.  v2: thêm law_types (phục vụ bộ lọc loại luật).
_FORMAT_VERSION = 3

# Chỉ HẠ giới hạn độ dài nếu model cho phép quá dài (Qwen3: 32768 token) để chặn tốn bộ nhớ khi gặp
# văn bản khổng lồ; KHÔNG nâng giới hạn của model ngắn (MiniLM: 128 — được huấn luyện ở độ dài đó).
_MAX_SEQ_LENGTH_CAP = 2048

_model: SentenceTransformer | None = None
_index: faiss.IndexFlatIP | None = None
_chunk_ids: list[str] = []
_law_types: list[str] = []  # _law_types[i] = loại luật của vector thứ i (cùng thứ tự với _chunk_ids)
# Phase 6: hiệu lực theo ngày (cấp văn bản) để lọc theo as_of_date.
_effective_from: list[str | None] = []
_effective_to: list[str | None] = []
_status: list[str | None] = []
_data_fingerprint: str = ""


def _get_model() -> SentenceTransformer:
    """Nạp model embedding ở lần dùng đầu tiên, không nạp ngay khi import file này.

    Nhờ vậy nạp chỉ mục từ file (không cần tính embedding) không phải chờ nạp model,
    và các bài test lưu/nạp file chạy được mà không cần tải model.
    """
    global _model
    if _model is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
        # Phải chỉ định rõ kiểu số: nếu để mặc định, Qwen3 được nạp ở bfloat16 — rất chậm trên CPU
        # (đo thực tế: dựng chỉ mục quá 10 phút thay vì ~2 phút). CPU dùng float32, GPU dùng float16.
        dtype = torch.float16 if device == "cuda" else torch.float32
        model = SentenceTransformer(EMBEDDING_MODEL, device=device, model_kwargs={"torch_dtype": dtype})
        if model.max_seq_length and model.max_seq_length > _MAX_SEQ_LENGTH_CAP:
            model.max_seq_length = _MAX_SEQ_LENGTH_CAP
        _model = model
    return _model


def _index_paths() -> tuple[Path, Path]:
    """Đường dẫn 2 file: (file vector .faiss, file metadata .pickle)."""
    base = Path(FAISS_INDEX_PATH)
    if not base.is_absolute():
        base = _BACKEND_DIR / base
    return Path(str(base) + ".faiss"), Path(str(base) + ".pickle")


def _make_fingerprint(rows: list[tuple]) -> str:
    """Dấu vân tay của dữ liệu luật. rows = [(chunk_id, law_type, content, effective_from, effective_to, status), ...].

    Thêm / xoá / sửa nội dung / đổi id / đổi loại luật / đổi hiệu lực của BẤT KỲ Điều nào thì dấu vân tay đổi.
    Không phụ thuộc thứ tự dòng PostgreSQL trả về (đã sắp xếp trước khi băm).
    """
    h = hashlib.sha256()
    for row in sorted(rows):
        for phan in row:
            h.update(str(phan).encode("utf-8"))
            h.update(b"\x00")
    return h.hexdigest()


def save_index() -> None:
    """Lưu chỉ mục đang có trong bộ nhớ ra 2 file: .faiss (vector) và .pickle (metadata).

    FAISS chỉ lưu được vector, không lưu được danh sách chunk_id / loại luật đi kèm, nên phần đó
    (cùng tên model và dấu vân tay dữ liệu) được lưu riêng vào file .pickle.
    """
    if _index is None:
        raise RuntimeError("Chưa có chỉ mục để lưu — hãy gọi build_index() trước.")

    faiss_path, meta_path = _index_paths()
    faiss_path.parent.mkdir(parents=True, exist_ok=True)

    meta = {
        "format": _FORMAT_VERSION,
        "model": EMBEDDING_MODEL,
        "fingerprint": _data_fingerprint,
        "chunk_ids": _chunk_ids,
        "law_types": _law_types,
        "effective_from": _effective_from,
        "effective_to": _effective_to,
        "status": _status,
    }

    # Ghi ra file tạm rồi mới đổi tên: nếu chương trình chết giữa chừng thì không để lại
    # file chỉ mục dở dang (lần sau sẽ bị nạp nhầm).
    tmp_faiss = faiss_path.with_name("_tmp_" + faiss_path.name)
    tmp_meta = meta_path.with_name("_tmp_" + meta_path.name)
    faiss.write_index(_index, str(tmp_faiss))
    with open(tmp_meta, "wb") as f:
        pickle.dump(meta, f)
    os.replace(tmp_faiss, faiss_path)
    os.replace(tmp_meta, meta_path)


def load_index(expected_fingerprint: str | None = None) -> bool:
    """Nạp chỉ mục từ file vào bộ nhớ. Trả về True nếu nạp được, False nếu phải dựng lại.

    Chỉ nạp khi TẤT CẢ đều đúng: có đủ 2 file, đọc được, đúng định dạng hiện tại, cùng model với
    EMBEDDING_MODEL hiện tại, và (nếu có truyền expected_fingerprint) cùng dấu vân tay với dữ liệu
    PostgreSQL hiện tại. Bất kỳ điều kiện nào sai -> trả False và KHÔNG đụng vào chỉ mục đang có
    trong bộ nhớ.
    """
    global _index, _chunk_ids, _law_types, _data_fingerprint, _effective_from, _effective_to, _status

    faiss_path, meta_path = _index_paths()
    if not (faiss_path.exists() and meta_path.exists()):
        return False

    try:
        with open(meta_path, "rb") as f:
            meta = pickle.load(f)
        index = faiss.read_index(str(faiss_path))
    except Exception as loi:  # file hỏng / bị cắt dở -> coi như chưa có, dựng lại
        logger.warning("Không đọc được file chỉ mục FAISS, sẽ dựng lại: %s", loi)
        return False

    if meta.get("format") != _FORMAT_VERSION:
        logger.warning("File chỉ mục FAISS có định dạng cũ, sẽ dựng lại.")
        return False
    if meta.get("model") != EMBEDDING_MODEL:
        logger.warning(
            "File chỉ mục được tạo bằng model '%s' nhưng đang dùng '%s' — sẽ dựng lại.",
            meta.get("model"),
            EMBEDDING_MODEL,
        )
        return False
    if expected_fingerprint is not None and meta.get("fingerprint") != expected_fingerprint:
        logger.warning("Dữ liệu luật trong PostgreSQL đã thay đổi so với file chỉ mục — sẽ dựng lại.")
        return False
    if not (
        index.ntotal
        == len(meta.get("chunk_ids", []))
        == len(meta.get("law_types", []))
        == len(meta.get("effective_from", []))
        == len(meta.get("effective_to", []))
        == len(meta.get("status", []))
    ):
        logger.warning("File chỉ mục không khớp danh sách chunk_id / loại luật (file hỏng?) — sẽ dựng lại.")
        return False

    _index = index
    _chunk_ids = list(meta["chunk_ids"])
    _law_types = list(meta["law_types"])
    _effective_from = list(meta["effective_from"])
    _effective_to = list(meta["effective_to"])
    _status = list(meta["status"])
    _data_fingerprint = meta["fingerprint"]
    return True


def build_index(force: bool = False) -> str:
    """Chuẩn bị chỉ mục FAISS để search() dùng được. Trả về "loaded" hoặc "built".

    - "loaded": nạp từ file, không tính lại embedding (nhanh).
    - "built": tính embedding mới từ dữ liệu PostgreSQL rồi lưu ra file (chậm, chỉ khi cần).
    force=True: bỏ qua file đã lưu, luôn dựng lại.
    """
    global _index, _chunk_ids, _law_types, _data_fingerprint, _effective_from, _effective_to, _status

    db = SessionLocal()
    try:
        # Mỗi Điều kèm loại luật của bộ luật chứa nó (labor / civil) — lấy qua legal_documents.
        ket_qua = (
            db.query(
                LegalChunk.id,
                LegalDocument.law_type,
                LegalChunk.content,
                LegalDocument.effective_from,
                LegalDocument.effective_to,
                LegalDocument.status,
            )
            .join(LegalDocument, LegalChunk.legal_document_id == LegalDocument.id)
            .filter(LegalChunk.is_active.is_(True))
            .filter(LegalChunk.is_substantive.is_(True))
            .all()
        )
    finally:
        db.close()

    if not ket_qua:
        raise RuntimeError("Bảng legal_chunks đang rỗng — hãy nạp luật trước (data/scripts/load_laws.py).")

    rows = [
        (
            str(chunk_id),
            law_type.value,
            content,
            effective_from.isoformat() if effective_from else None,
            effective_to.isoformat() if effective_to else None,
            status,
        )
        for chunk_id, law_type, content, effective_from, effective_to, status in ket_qua
    ]
    fingerprint = _make_fingerprint(rows)

    if not force and load_index(fingerprint):
        return "loaded"

    vectors = _get_model().encode([row[2] for row in rows], normalize_embeddings=True)
    vectors = np.asarray(vectors, dtype="float32")

    dimension = vectors.shape[1]
    _index = faiss.IndexFlatIP(dimension)
    _index.add(vectors)
    _chunk_ids = [row[0] for row in rows]
    _law_types = [row[1] for row in rows]
    _effective_from = [row[3] for row in rows]
    _effective_to = [row[4] for row in rows]
    _status = [row[5] for row in rows]
    _data_fingerprint = fingerprint

    save_index()
    return "built"


def search(
    query: str,
    k: int = 3,
    law_type: str | Iterable[str] | None = None,
    as_of_date: date | None = None,
) -> list[tuple[str, float]]:
    """Tìm k Điều luật gần nghĩa nhất với query. Trả về [(chunk_id, score), ...], score giảm dần.

    law_type: giới hạn tìm trong (các) loại luật này — 'labor', 'civil', hoặc danh sách như
    ['labor', 'civil']. None (mặc định) = tìm trong mọi bộ luật. Nếu loại luật được phép có ít hơn k
    Điều (hoặc không có Điều nào) thì trả về ít hơn k kết quả (hoặc danh sách rỗng), không báo lỗi.
    """
    if _index is None:
        raise RuntimeError("Chưa gọi build_index() — chỉ mục FAISS chưa được dựng.")

    query_vector = _get_model().encode([query], normalize_embeddings=True)
    query_vector = np.asarray(query_vector, dtype="float32")

    duoc_phep = (
        None
        if law_type is None
        else ({law_type} if isinstance(law_type, str) else set(law_type))
    )

    # Phase 6: chỉ lấy điều luật CÓ HIỆU LỰC tại ngày as_of (mặc định hôm nay).
    ngay = (as_of_date or date.today()).isoformat()
    vi_tri = np.array(
        [
            i
            for i, lt in enumerate(_law_types)
            if (duoc_phep is None or lt in duoc_phep)
            and (_effective_from[i] is None or _effective_from[i] <= ngay)
            and (_effective_to[i] is None or ngay <= _effective_to[i])
            and _status[i] != "expired"
        ],
        dtype=np.int64,
    )
    if vi_tri.size == 0:
        logger.warning(
            "Không có Điều nào hợp lệ (loại luật %s, hiệu lực %s).",
            sorted(duoc_phep) if duoc_phep else "mọi loại",
            ngay,
        )
        return []
    if vi_tri.size == len(_chunk_ids):
        scores, indices = _index.search(query_vector, k)
    else:
        # Lọc TRƯỚC khi xếp hạng: chỉ các vector trong vi_tri được so với câu hỏi.
        # (Phải giữ biến bo_chon còn sống đến hết lệnh search, nếu không FAISS đọc vùng nhớ đã giải phóng.)
        bo_chon = faiss.IDSelectorBatch(vi_tri)
        tham_so = faiss.SearchParameters()
        tham_so.sel = bo_chon
        scores, indices = _index.search(query_vector, k, params=tham_so)

    results = []
    for idx, score in zip(indices[0], scores[0]):
        if idx == -1:
            continue
        results.append((_chunk_ids[idx], float(score)))
    return results
