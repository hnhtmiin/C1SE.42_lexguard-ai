"""Kiểm thử vector_store.py: lưu/nạp chỉ mục FAISS và bộ lọc loại luật của search().

Không cần PostgreSQL và không cần tải model embedding: dùng chỉ mục giả, model giả, ghi file vào
thư mục tạm của pytest (không đụng file chỉ mục thật trong backend/data/).
"""
import pickle

import faiss
import numpy as np
import pytest

from app.rag import vector_store as vs


def _dat_chi_muc(monkeypatch, vectors, chunk_ids, law_types, fingerprint="dau-van-tay-1"):
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    monkeypatch.setattr(vs, "_index", index)
    monkeypatch.setattr(vs, "_chunk_ids", chunk_ids)
    monkeypatch.setattr(vs, "_law_types", law_types)
    monkeypatch.setattr(vs, "_data_fingerprint", fingerprint)


@pytest.fixture
def chi_muc_gia(tmp_path, monkeypatch):
    """Chỉ mục giả: 3 vector 4 chiều — id-1 (labor), id-2 (civil), id-3 (labor). File lưu vào thư mục tạm."""
    monkeypatch.setattr(vs, "FAISS_INDEX_PATH", str(tmp_path / "faiss.index"))
    monkeypatch.setattr(vs, "EMBEDDING_MODEL", "model-A")

    vectors = np.random.default_rng(0).random((3, 4), dtype=np.float32)
    faiss.normalize_L2(vectors)
    _dat_chi_muc(monkeypatch, vectors, ["id-1", "id-2", "id-3"], ["labor", "civil", "labor"])
    return vectors


def _xoa_chi_muc_trong_bo_nho(monkeypatch):
    monkeypatch.setattr(vs, "_index", None)
    monkeypatch.setattr(vs, "_chunk_ids", [])
    monkeypatch.setattr(vs, "_law_types", [])
    monkeypatch.setattr(vs, "_data_fingerprint", "")


class _ModelGia:
    """Model giả: luôn trả về đúng một vector cho trước làm vector câu hỏi."""

    def __init__(self, vector):
        self._vector = vector

    def encode(self, texts, normalize_embeddings=True):
        return np.array([self._vector])


# ---------- Lưu / nạp file ----------


def test_save_tao_du_hai_file_va_khong_con_file_tam(chi_muc_gia, tmp_path):
    vs.save_index()
    ten_file = sorted(p.name for p in tmp_path.iterdir())
    assert ten_file == ["faiss.index.faiss", "faiss.index.pickle"]


def test_save_roi_load_lai_giong_het_ca_nhan_loai_luat(chi_muc_gia, monkeypatch):
    vs.save_index()
    _xoa_chi_muc_trong_bo_nho(monkeypatch)

    assert vs.load_index("dau-van-tay-1") is True
    assert vs._index.ntotal == 3
    assert vs._chunk_ids == ["id-1", "id-2", "id-3"]
    assert vs._law_types == ["labor", "civil", "labor"]
    assert vs._data_fingerprint == "dau-van-tay-1"


def test_load_thieu_file_tra_false(chi_muc_gia):
    # Chưa gọi save_index() nên chưa có file nào
    assert vs.load_index() is False


def test_load_tu_choi_khi_doi_model(chi_muc_gia, monkeypatch):
    """Cùng số chiều vẫn phải bị từ chối: vector của 2 model khác nhau không dùng chung được."""
    vs.save_index()
    _xoa_chi_muc_trong_bo_nho(monkeypatch)
    monkeypatch.setattr(vs, "EMBEDDING_MODEL", "model-B")

    assert vs.load_index("dau-van-tay-1") is False
    assert vs._index is None  # không bị nạp nhầm


def test_load_tu_choi_khi_du_lieu_luat_doi(chi_muc_gia, monkeypatch):
    vs.save_index()
    _xoa_chi_muc_trong_bo_nho(monkeypatch)

    assert vs.load_index("dau-van-tay-khac") is False
    assert vs._index is None


def test_load_khong_truyen_dau_van_tay_thi_bo_qua_buoc_kiem_du_lieu(chi_muc_gia, monkeypatch):
    vs.save_index()
    _xoa_chi_muc_trong_bo_nho(monkeypatch)

    assert vs.load_index() is True


def test_load_file_pickle_hong_tra_false(chi_muc_gia, tmp_path, monkeypatch):
    vs.save_index()
    _xoa_chi_muc_trong_bo_nho(monkeypatch)
    (tmp_path / "faiss.index.pickle").write_bytes(b"day-khong-phai-pickle")

    assert vs.load_index("dau-van-tay-1") is False


def test_load_tu_choi_file_dinh_dang_cu_chua_co_loai_luat(chi_muc_gia, tmp_path, monkeypatch):
    """File v1 (chỉ có chunk_ids) phải bị bỏ qua và dựng lại, không được nạp thiếu nhãn loại luật."""
    vs.save_index()
    meta_path = tmp_path / "faiss.index.pickle"
    meta = pickle.loads(meta_path.read_bytes())
    meta["format"] = 1
    del meta["law_types"]
    meta_path.write_bytes(pickle.dumps(meta))
    _xoa_chi_muc_trong_bo_nho(monkeypatch)

    assert vs.load_index("dau-van-tay-1") is False


def test_load_tu_choi_khi_so_nhan_loai_luat_lech_so_vector(chi_muc_gia, tmp_path, monkeypatch):
    vs.save_index()
    meta_path = tmp_path / "faiss.index.pickle"
    meta = pickle.loads(meta_path.read_bytes())
    meta["law_types"] = ["labor"]  # chỉ 1 nhãn cho 3 vector
    meta_path.write_bytes(pickle.dumps(meta))
    _xoa_chi_muc_trong_bo_nho(monkeypatch)

    assert vs.load_index("dau-van-tay-1") is False


def test_load_that_bai_khong_lam_hong_chi_muc_dang_co(chi_muc_gia, monkeypatch):
    vs.save_index()
    chi_muc_dang_co = vs._index
    monkeypatch.setattr(vs, "EMBEDDING_MODEL", "model-B")

    assert vs.load_index() is False
    assert vs._index is chi_muc_dang_co


def test_save_khi_chua_co_chi_muc_bao_loi(tmp_path, monkeypatch):
    monkeypatch.setattr(vs, "FAISS_INDEX_PATH", str(tmp_path / "faiss.index"))
    monkeypatch.setattr(vs, "_index", None)
    with pytest.raises(RuntimeError):
        vs.save_index()


# ---------- Dấu vân tay dữ liệu ----------


def test_dau_van_tay_khong_phu_thuoc_thu_tu_dong():
    a = [("id-1", "labor", "noi dung 1"), ("id-2", "civil", "noi dung 2")]
    b = [("id-2", "civil", "noi dung 2"), ("id-1", "labor", "noi dung 1")]
    assert vs._make_fingerprint(a) == vs._make_fingerprint(b)


def test_dau_van_tay_doi_khi_sua_noi_dung_doi_id_doi_loai_luat_hoac_them_dieu():
    goc = [("id-1", "labor", "noi dung 1"), ("id-2", "civil", "noi dung 2")]
    van_tay_goc = vs._make_fingerprint(goc)

    sua_noi_dung = [("id-1", "labor", "noi dung 1 (da sua)"), ("id-2", "civil", "noi dung 2")]
    doi_id = [("id-1-moi", "labor", "noi dung 1"), ("id-2", "civil", "noi dung 2")]
    doi_loai_luat = [("id-1", "civil", "noi dung 1"), ("id-2", "civil", "noi dung 2")]
    them_dieu = goc + [("id-3", "labor", "noi dung 3")]

    for bien_the in (sua_noi_dung, doi_id, doi_loai_luat, them_dieu):
        assert vs._make_fingerprint(bien_the) != van_tay_goc


# ---------- search() không lọc ----------


def test_search_tra_ve_dung_chunk_id_va_score_giam_dan(chi_muc_gia, monkeypatch):
    monkeypatch.setattr(vs, "_get_model", lambda: _ModelGia(chi_muc_gia[0]))

    ket_qua = vs.search("cau hoi bat ky", k=2)

    assert [chunk_id for chunk_id, _ in ket_qua][0] == "id-1"
    assert len(ket_qua) == 2
    diem = [score for _, score in ket_qua]
    assert diem == sorted(diem, reverse=True)
    assert diem[0] == pytest.approx(1.0, abs=1e-5)


# ---------- search() có lọc loại luật ----------


def test_loc_chi_tra_ve_dieu_thuoc_loai_luat_duoc_phep(chi_muc_gia, monkeypatch):
    monkeypatch.setattr(vs, "_get_model", lambda: _ModelGia(chi_muc_gia[0]))

    assert [cid for cid, _ in vs.search("x", k=3, law_type="labor")] == ["id-1", "id-3"]
    assert [cid for cid, _ in vs.search("x", k=3, law_type="civil")] == ["id-2"]


def test_loc_it_dieu_hon_k_thi_tra_ve_it_hon_khong_bao_loi(chi_muc_gia, monkeypatch):
    monkeypatch.setattr(vs, "_get_model", lambda: _ModelGia(chi_muc_gia[0]))

    ket_qua = vs.search("x", k=3, law_type="civil")  # chỉ có 1 Điều civil nhưng xin 3

    assert len(ket_qua) == 1


def test_loc_loai_luat_khong_ton_tai_tra_ve_rong(chi_muc_gia, monkeypatch):
    monkeypatch.setattr(vs, "_get_model", lambda: _ModelGia(chi_muc_gia[0]))

    assert vs.search("x", k=3, law_type="housing") == []
    assert vs.search("x", k=3, law_type=[]) == []


def test_loc_nhieu_loai_luat_bang_khong_loc(chi_muc_gia, monkeypatch):
    monkeypatch.setattr(vs, "_get_model", lambda: _ModelGia(chi_muc_gia[0]))

    assert vs.search("x", k=3, law_type=["labor", "civil"]) == vs.search("x", k=3)


def test_loc_khong_lam_doi_diem_so_cua_dieu(chi_muc_gia, monkeypatch):
    """Lọc chỉ thu hẹp ứng viên; điểm của cùng một Điều phải y hệt khi không lọc."""
    monkeypatch.setattr(vs, "_get_model", lambda: _ModelGia(chi_muc_gia[0]))

    khong_loc = dict(vs.search("x", k=3))
    co_loc = dict(vs.search("x", k=3, law_type="labor"))

    for chunk_id, diem in co_loc.items():
        assert diem == pytest.approx(khong_loc[chunk_id], abs=1e-6)


def test_loc_truoc_bang_xep_hang_het_roi_bo_luat_khac(tmp_path, monkeypatch):
    """Tính chất cốt lõi: search(law_type=X) PHẢI bằng 'xếp hạng toàn bộ rồi chỉ giữ Điều thuộc X'.

    Thử trên 40 vector ngẫu nhiên, nhiều câu hỏi ngẫu nhiên, nhiều tập loại luật và nhiều k.
    """
    rng = np.random.default_rng(1)
    vectors = rng.random((40, 8), dtype=np.float32)
    faiss.normalize_L2(vectors)
    chunk_ids = [f"id-{i}" for i in range(40)]
    law_types = ["labor" if i % 3 else "civil" for i in range(40)]  # trộn lẫn hai luật
    _dat_chi_muc(monkeypatch, vectors, chunk_ids, law_types)

    for _ in range(25):
        cau_hoi = rng.random(8, dtype=np.float32)
        cau_hoi /= np.linalg.norm(cau_hoi)
        monkeypatch.setattr(vs, "_get_model", lambda cau_hoi=cau_hoi: _ModelGia(cau_hoi))
        xep_het = vs.search("x", k=40)  # không lọc, xếp hạng toàn bộ

        for tap_luat in ("labor", "civil", ["labor"], ["civil", "labor"]):
            cho_phep = {tap_luat} if isinstance(tap_luat, str) else set(tap_luat)
            for k in (1, 3, 10, 40):
                mong_doi = [(cid, d) for cid, d in xep_het if law_types[chunk_ids.index(cid)] in cho_phep][:k]
                thuc_te = vs.search("x", k=k, law_type=tap_luat)
                assert [c for c, _ in thuc_te] == [c for c, _ in mong_doi]
                assert [d for _, d in thuc_te] == pytest.approx([d for _, d in mong_doi], abs=1e-6)
