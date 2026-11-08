"""Đánh giá đầu-cuối có LLM — task G7.

Chạy từ ``backend/``::

    .venv/bin/python ../data/scripts/danh_gia_dau_cuoi.py
    .venv/bin/python ../data/scripts/danh_gia_dau_cuoi.py --max-contracts 1

Cần: Docker (PostgreSQL/Neo4j) + chỉ mục FAISS + LLM thật (task C4).

Với mỗi hợp đồng có nhãn (``data/evaluation/labels/*.json``, định dạng task G6):
``tach_dieu_khoan(text)`` → ``phan_tich_dieu_khoan()`` → so với nhãn.

Đo: recall trích dẫn, độ đúng mức rủi ro, tỉ lệ cảnh báo sai, tỉ lệ
``INSUFFICIENT_EVIDENCE``, thời gian mỗi hợp đồng; và phân loại lỗi thành
"do truy xuất" (Điều đúng không có trong ``legal_context``) hay "do LLM"
(có trong ngữ cảnh nhưng LLM đánh giá/trích sai) để gửi đúng người sửa.

shortcut: chưa đo được chi phí tiền thật vì ``llm_service._goi_http`` vứt bỏ phần
``usage`` của nhà cung cấp; tạm dùng số lời gọi LLM + thời gian làm chỉ báo. Khi
cần tiền thật thì phải sửa ``llm_service.py`` (file chung) để trả về ``usage``.

Free tier dễ trả HTTP 429 khi gọi dồn dập → mặc định nghỉ ``--delay`` 5s giữa các
lời gọi và thử lại khi gặp 429.
"""

import argparse
import json
import os
import sys
import time
from datetime import date
from pathlib import Path

_GOC = Path(__file__).resolve().parents[2]
_BACKEND_DIR = _GOC / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

_THU_MUC_HOP_DONG = _GOC / "data" / "evaluation" / "contracts"
_THU_MUC_NHAN = _GOC / "data" / "evaluation" / "labels"
_MAC_DINH_OUT = _GOC / "data" / "evaluation" / "ket_qua_danh_gia_dau_cuoi.json"

_DOI_TRUY_XUAT = (
    "Người Vector (V6/V7): Điều kỳ vọng chưa vào được ngữ cảnh — bổ sung Điều vào kho, "
    "chỉnh chunker, hoặc xem lại RAG_MIN_SCORE / RAG_MAX_CONTEXT."
)
_DOI_LLM = "Người LLM (V4): Điều đúng đã có trong ngữ cảnh nhưng LLM đánh giá/trích sai — sửa prompts.py."


# ---------- hàm thuần: test được không cần Docker / LLM ----------


def doc_nhan(paths) -> list[tuple[Path, dict]]:
    """Đọc file nhãn per-contract (task G6); bỏ qua file không có 'contract_id' (nhãn V7)."""
    ket_qua = []
    for p in paths:
        p = Path(p)
        du_lieu = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(du_lieu, dict) and "contract_id" in du_lieu:
            ket_qua.append((p, du_lieu))
    return ket_qua


def anh_xa_loai_luat(goc: Path) -> dict[str, str]:
    """Tên bộ luật → law_type, lấy từ chính file luật trong kho (không đoán)."""
    anh_xa: dict[str, str] = {}
    for f in sorted((goc / "data" / "laws").glob("*.json")):
        du_lieu = json.loads(f.read_text(encoding="utf-8"))
        if "title" in du_lieu and "law_type" in du_lieu:
            anh_xa[du_lieu["title"]] = du_lieu["law_type"]
    return anh_xa


def cap_dieu(trich_dan, map_loai: dict[str, str]) -> set[tuple[str, str]]:
    """Cặp (law_type, article) của các trích dẫn đã kiểm chứng.

    TrichDanDaKiemChung không có law_type nên phải tra từ tên bộ luật.
    """
    return {(map_loai.get(c.law, c.law), c.article) for c in trich_dan}


def phan_loai_loi(nhan: dict, kq, context_set: set, map_loai: dict[str, str]) -> str | None:
    """None = đúng; 'truy_xuat' = Điều đúng không có trong ngữ cảnh; 'llm' = còn lại."""
    ky_vong = {(e["law_type"], e["article_number"]) for e in nhan["expected"]}
    da_trich = cap_dieu(kq.citations, map_loai)

    if ky_vong:
        if not (ky_vong & context_set):
            return "truy_xuat"
        if not (ky_vong & da_trich):
            return "llm"
        if bool(nhan["co_vi_pham"]) != bool(kq.is_violation):
            return "llm"
        if nhan.get("expected_risk") and kq.risk_level != nhan["expected_risk"]:
            return "llm"
        return None

    # Nhãn không trỏ Điều nào trong kho → đúng khi LLM chịu nói INSUFFICIENT_EVIDENCE
    return None if kq.assessment_status == "INSUFFICIENT_EVIDENCE" else "llm"


def cham_mot_dieu(nhan: dict, kq, context_set: set, map_loai: dict[str, str]) -> dict:
    """Chấm 1 điều khoản so với nhãn và phân loại lỗi."""
    ky_vong = {(e["law_type"], e["article_number"]) for e in nhan["expected"]}
    da_trich = cap_dieu(kq.citations, map_loai)
    co_vi_pham_nhan = bool(nhan["co_vi_pham"])
    return {
        "clause_no": nhan["clause_no"],
        "expected": sorted(ky_vong),
        "cited": sorted(da_trich),
        "co_trich_dung": bool(ky_vong & da_trich),
        "risk_dung": kq.risk_level == nhan.get("expected_risk"),
        "vi_pham_dung": co_vi_pham_nhan == bool(kq.is_violation),
        "canh_bao_sai": (not co_vi_pham_nhan) and kq.is_violation is True,
        "bo_sot": co_vi_pham_nhan and kq.is_violation is not True,
        "insufficient": kq.assessment_status == "INSUFFICIENT_EVIDENCE",
        "nhan_vi_pham": co_vi_pham_nhan,
        "loai_loi": phan_loai_loi(nhan, kq, context_set, map_loai),
        "tra_loi": {
            "status": kq.assessment_status,
            "risk_level": kq.risk_level,
            "vi_pham": kq.is_violation,
            "ly_do": kq.reason,
        },
    }


def _ti_le(tu_so: int, mau_so: int) -> float | None:
    return round(tu_so * 100 / mau_so, 1) if mau_so else None


def tong_hop(ds: list[dict]) -> dict:
    """Gộp số liệu 1 hợp đồng (hoặc cả bộ) từ danh sách kết quả từng điều khoản."""
    co_can_cu = [r for r in ds if r["expected"]]
    khong_vi_pham = [r for r in ds if not r["nhan_vi_pham"]]
    co_vi_pham = [r for r in ds if r["nhan_vi_pham"]]
    return {
        "so_dieu": len(ds),
        "so_dieu_co_can_cu": len(co_can_cu),
        "recall": _ti_le(sum(r["co_trich_dung"] for r in co_can_cu), len(co_can_cu)),
        "ti_le_rui_ro_dung": _ti_le(sum(r["risk_dung"] for r in co_can_cu), len(co_can_cu)),
        "ti_le_canh_bao_sai": _ti_le(sum(r["canh_bao_sai"] for r in khong_vi_pham), len(khong_vi_pham)),
        "ti_le_bo_sot": _ti_le(sum(r["bo_sot"] for r in co_vi_pham), len(co_vi_pham)),
        "ti_le_insufficient": _ti_le(sum(r["insufficient"] for r in ds), len(ds)),
        "loi_truy_xuat": sum(r["loai_loi"] == "truy_xuat" for r in ds),
        "loi_llm": sum(r["loai_loi"] == "llm" for r in ds),
    }


def _pt(gia_tri) -> str:
    return "—" if gia_tri is None else f"{gia_tri}%"


def _goi_kem_thu_lai(ham, nghi_khi_429: float, so_lan: int = 3):
    """Gọi LLM; lỗi TẠM THỜI thì nghỉ dài rồi thử lại, lỗi khác ném tiếp.

    llm_service đã tự thử lại nhanh (vài giây); lớp này nghỉ dài theo hạn mức phút
    của free tier, áp cho cả 429 (RATE_LIMITED) lẫn 503 (LLM_SERVICE_UNAVAILABLE).
    """
    for lan in range(1, so_lan + 1):
        try:
            return ham()
        except Exception as loi:  # noqa: BLE001 — chỉ bắt để nhận diện lỗi tạm thời, lỗi khác ném lại
            ma = getattr(loi, "code", None)
            if lan == so_lan or ma not in ("RATE_LIMITED", "LLM_SERVICE_UNAVAILABLE"):
                raise
            print(f"    LLM lỗi tạm thời ({ma}) — nghỉ {nghi_khi_429:.0f}s rồi thử lại ({lan}/{so_lan - 1})", file=sys.stderr)
            time.sleep(nghi_khi_429)


# ---------- chạy thật (cần Docker + FAISS + LLM) ----------


def _in_bao_cao(tieu_de: dict, tung_hd: list[dict], tat_ca: list[dict]) -> None:
    print("\n# Đánh giá đầu-cuối có LLM (G7)\n")
    print(f"- Ngày chạy: {tieu_de['ngay']}")
    print(f"- Model embedding: {tieu_de['embedding_model']}")
    print(f"- Model LLM: {tieu_de['llm_model']} ({tieu_de['llm_provider']})")
    print(f"- Số hợp đồng: {tieu_de['so_hop_dong']} | Số điều khoản: {tieu_de['so_dieu']}")

    print("\n## Theo hợp đồng\n")
    print("| Hợp đồng | Loại | Điều | Recall | Rủi ro đúng | Cảnh báo sai | Bỏ sót | INSUFFICIENT | Giây |")
    print("|---|---|---|---|---|---|---|---|---|")
    for hd in tung_hd:
        print(
            f"| {hd['contract_id']} | {hd['contract_type']} | {hd['so_dieu']} | {_pt(hd['recall'])} "
            f"| {_pt(hd['ti_le_rui_ro_dung'])} | {_pt(hd['ti_le_canh_bao_sai'])} | {_pt(hd['ti_le_bo_sot'])} "
            f"| {_pt(hd['ti_le_insufficient'])} | {hd['giay']} |"
        )

    chung = tong_hop(tat_ca)
    print("\n## Toàn bộ\n")
    print(f"- Recall trích dẫn: **{_pt(chung['recall'])}** ({chung['so_dieu_co_can_cu']} điều có căn cứ)")
    print(f"- Độ đúng mức rủi ro: {_pt(chung['ti_le_rui_ro_dung'])}")
    print(f"- Tỉ lệ cảnh báo sai (mục tiêu ≤ 20%): {_pt(chung['ti_le_canh_bao_sai'])}")
    print(f"- Tỉ lệ bỏ sót vi phạm: {_pt(chung['ti_le_bo_sot'])}")
    print(f"- Tỉ lệ INSUFFICIENT_EVIDENCE: {_pt(chung['ti_le_insufficient'])}")
    print(f"- Lỗi truy xuất: {chung['loi_truy_xuat']} | Lỗi LLM: {chung['loi_llm']}")

    print("\n## Lỗi đã phân loại\n")
    for ma, tieu_de_loi, de_xuat in [
        ("truy_xuat", "Do truy xuất (Điều đúng không có trong ngữ cảnh)", _DOI_TRUY_XUAT),
        ("llm", "Do LLM (Điều đúng có trong ngữ cảnh nhưng trích/đánh giá sai)", _DOI_LLM),
    ]:
        ds_loi = [r for r in tat_ca if r["loai_loi"] == ma]
        print(f"### {tieu_de_loi} — {len(ds_loi)} lỗi\n")
        if not ds_loi:
            print("Không có.\n")
            continue
        print(f"Đề xuất sửa: {de_xuat}\n")
        print("| Hợp đồng | Điều | Kỳ vọng | LLM trích | Rủi ro | Vi phạm |")
        print("|---|---|---|---|---|---|")
        for r in ds_loi:
            print(
                f"| {r['contract_id']} | {r['clause_no']} | {'; '.join(f'{t} {a}' for t, a in r['expected'])} "
                f"| {'; '.join(f'{t} {a}' for t, a in r['cited']) or '—'} "
                f"| {r['tra_loi']['risk_level'] or '—'} | {r['tra_loi']['vi_pham']} |"
            )
        print()


def chay(args) -> int:
    # config.py (.env) và FAISS_INDEX_PATH đều tương đối theo thư mục chạy → phải đứng ở backend/.
    os.chdir(_BACKEND_DIR)
    duong_dan = list(args.labels) or [_THU_MUC_NHAN]
    paths: list[Path] = []
    for p in duong_dan:
        p = Path(p)
        paths += sorted(p.glob("*.json")) if p.is_dir() else [p]
    ds_nhan = doc_nhan(paths)
    if args.max_contracts > 0:
        ds_nhan = ds_nhan[: args.max_contracts]
    if not ds_nhan:
        print("Không tìm thấy file nhãn per-contract nào (cần khóa 'contract_id').", file=sys.stderr)
        return 1

    # Import nặng để trong hàm: phần hàm thuần ở trên test được mà không cần Docker/model.
    from app.core.config import settings
    from app.rag.config import EMBEDDING_MODEL
    from app.services import rag_service
    from app.services.ai_analysis import khoi_dong_ai, phan_tich_dieu_khoan
    from app.services.clause_splitter import tach_dieu_khoan

    print(f"Nạp chỉ mục FAISS + model embedding ({EMBEDDING_MODEL})...")
    khoi_dong_ai()
    map_loai = anh_xa_loai_luat(_GOC)

    tung_hd: list[dict] = []
    tat_ca: list[dict] = []
    for _, nhan in ds_nhan:
        noi_dung = (_THU_MUC_HOP_DONG / f"{nhan['contract_id']}.txt").read_text(encoding="utf-8")
        theo_so = {d.clause_no: d for d in tach_dieu_khoan(noi_dung)}
        bat_dau = time.perf_counter()
        ds = []
        lan_dau = True
        for c in nhan["clauses"]:
            dk = theo_so.get(c["clause_no"])
            if dk is None:
                print(f"CẢNH BÁO: không tách được điều {c['clause_no']} của {nhan['contract_id']}", file=sys.stderr)
                continue
            if args.delay and not lan_dau:
                time.sleep(args.delay)  # giữ nhịp dưới hạn mức phút của free tier
            lan_dau = False
            kq = _goi_kem_thu_lai(
                lambda: phan_tich_dieu_khoan(dk.content, nhan["contract_type"], clause_no=dk.clause_no),
                nghi_khi_429=max(args.delay * 5, 30.0),
            )
            # Gọi lại truy xuất chỉ để có law_type (retrieval_debug không kèm law_type). Không tốn LLM.
            context_set = {
                (d.law_type, d.article)
                for d in rag_service.lay_legal_context(dk.content, nhan["contract_type"])
            }
            ket_qua = cham_mot_dieu(c, kq, context_set, map_loai)
            ket_qua["contract_id"] = nhan["contract_id"]
            ds.append(ket_qua)
            tat_ca.append(ket_qua)
        giay = round(time.perf_counter() - bat_dau, 1)
        print(f"  {nhan['contract_id']}: {len(ds)} điều, {giay}s")
        tung_hd.append(
            {
                "contract_id": nhan["contract_id"],
                "contract_type": nhan["contract_type"],
                "giay": giay,
                **tong_hop(ds),
            }
        )

    tieu_de = {
        "ngay": date.today().isoformat(),
        "embedding_model": EMBEDDING_MODEL,
        "llm_model": settings.LLM_MODEL,
        "llm_provider": settings.LLM_PROVIDER,
        "so_hop_dong": len(tung_hd),
        "so_dieu": len(tat_ca),
    }
    _in_bao_cao(tieu_de, tung_hd, tat_ca)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(
            json.dumps(
                {"tieu_de": tieu_de, "theo_hop_dong": tung_hd, "theo_dieu_khoan": tat_ca},
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"Đã ghi kết quả thô: {args.out}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Đánh giá đầu-cuối có LLM (task G7).")
    parser.add_argument("labels", nargs="*", type=Path, help="File/thư mục nhãn (mặc định: data/evaluation/labels)")
    parser.add_argument("--max-contracts", type=int, default=0, help="Giới hạn số hợp đồng để chạy thử (0 = tất cả)")
    parser.add_argument(
        "--delay",
        type=float,
        default=5.0,
        help="Nghỉ giữa các lời gọi LLM, giây (0 = không nghỉ). Free tier Google dễ bị 429 nếu bắn liên tiếp",
    )
    parser.add_argument("--out", type=Path, default=_MAC_DINH_OUT, help="Nơi ghi kết quả thô JSON (rỗng = không ghi)")
    args = parser.parse_args()
    # Chốt đường dẫn tuyệt đối trước khi chay() đổi thư mục làm việc sang backend/.
    args.labels = [p.resolve() for p in args.labels]
    args.out = args.out.resolve() if args.out else None
    return chay(args)


if __name__ == "__main__":
    sys.exit(main())
