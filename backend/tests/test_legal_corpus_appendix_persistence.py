
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

from app.models.legal import LegalAppendix, LegalChunk, LegalDocument
from app.rag.chunk_id import ma_van_ban
from app.services.legal_corpus_persistence_service import (
    persist_legal_corpus,
)


VERSION = "293/2025/ND-CP"


def tao_du_lieu(appendices):
    return {
        "title": "Nghi dinh 293/2025/ND-CP",
        "law_type": "labor",
        "version": VERSION,
        "effective_date": "2026-01-01",
        "source": None,
        "articles": [
            {
                "chapter": None,
                "article_number": "Dieu 1",
                "title": "Pham vi dieu chinh",
                "content": "Noi dung Dieu 1.",
            }
        ],
        "appendices": appendices,
    }


def tao_phu_luc(content="Noi dung phu luc cu"):
    return SimpleNamespace(
        id=uuid4(),
        legal_document_id=uuid4(),
        appendix_number="1",
        title="DANH MUC DIA BAN AP DUNG",
        content=content,
        is_active=True,
        law_title_snapshot=None,
    )


def tao_db(existing_document=None, existing_appendices=None):
    db = MagicMock()
    db.get.return_value = None

    document_query = MagicMock()
    document_query.filter.return_value.order_by.return_value.limit.return_value.all.return_value = (
        [existing_document] if existing_document is not None else []
    )

    chunks_query = MagicMock()
    chunks_query.filter.return_value.order_by.return_value.all.return_value = []

    appendices_query = MagicMock()
    appendices_query.filter.return_value.all.return_value = (
        existing_appendices or []
    )

    def query_side_effect(model):
        if model is LegalDocument:
            return document_query
        if model is LegalChunk:
            return chunks_query
        if model is LegalAppendix:
            return appendices_query

        raise AssertionError(f"Unexpected query model: {model}")

    db.query.side_effect = query_side_effect
    return db


def test_add_van_ban_co_phu_luc():
    db = tao_db()

    result = persist_legal_corpus(
        db,
        tao_du_lieu([
            {
                "appendix_number": "1",
                "title": "DANH MUC DIA BAN AP DUNG",
                "content": "Noi dung phu luc.",
            }
        ]),
        mode="add",
    )

    assert result["phu_luc_them"] == 1
    assert result["phu_luc_cap_nhat"] == 0
    assert result["phu_luc_khong_doi"] == 0
    assert result["phu_luc_xoa"] == 0

    added_objects = [
        call.args[0] for call in db.add.call_args_list
    ]

    documents = [
        obj for obj in added_objects
        if isinstance(obj, LegalDocument)
    ]
    appendices = [
        obj for obj in added_objects
        if isinstance(obj, LegalAppendix)
    ]

    assert len(documents) == 1
    assert documents[0].id == ma_van_ban(VERSION)

    assert len(appendices) == 1
    assert appendices[0].appendix_number == "1"
    assert appendices[0].content == "Noi dung phu luc."
    assert appendices[0].is_active is True
    assert appendices[0].legal_document_id == documents[0].id


def test_replace_phu_luc_giu_ban_cu_va_tao_ban_moi():
    document_id = uuid4()
    existing_document = SimpleNamespace(
        id=document_id,
        version=VERSION,
        title="Nghi dinh cu",
        law_type="decree",
        effective_date=None,
        source=None,
    )

    old_appendix = tao_phu_luc()
    old_appendix.legal_document_id = document_id

    db = tao_db(
        existing_document=existing_document,
        existing_appendices=[old_appendix],
    )

    result = persist_legal_corpus(
        db,
        tao_du_lieu([
            {
                "appendix_number": "1",
                "title": "DANH MUC DIA BAN AP DUNG",
                "content": "Noi dung phu luc moi.",
            }
        ]),
        mode="replace",
    )

    assert result["phu_luc_them"] == 0
    assert result["phu_luc_cap_nhat"] == 1
    assert result["phu_luc_khong_doi"] == 0
    assert result["phu_luc_xoa"] == 0

    assert old_appendix.content == "Noi dung phu luc cu"
    assert old_appendix.is_active is False
    assert old_appendix.law_title_snapshot == "Nghi dinh cu"

    new_appendices = [
        call.args[0]
        for call in db.add.call_args_list
        if isinstance(call.args[0], LegalAppendix)
    ]

    assert len(new_appendices) == 1
    assert new_appendices[0].content == "Noi dung phu luc moi."
    assert new_appendices[0].is_active is True
    assert new_appendices[0].legal_document_id == document_id


def test_replace_danh_sach_rong_ngung_kich_hoat_phu_luc_cu():
    document_id = uuid4()
    existing_document = SimpleNamespace(
        id=document_id,
        version=VERSION,
        title="Nghi dinh cu",
        law_type="decree",
        effective_date=None,
        source=None,
    )

    old_appendix = tao_phu_luc()
    old_appendix.legal_document_id = document_id

    db = tao_db(
        existing_document=existing_document,
        existing_appendices=[old_appendix],
    )

    result = persist_legal_corpus(
        db,
        tao_du_lieu([]),
        mode="replace",
    )

    assert result["phu_luc_them"] == 0
    assert result["phu_luc_cap_nhat"] == 0
    assert result["phu_luc_khong_doi"] == 0
    assert result["phu_luc_xoa"] == 1

    assert old_appendix.is_active is False
    assert old_appendix.law_title_snapshot == "Nghi dinh cu"

    db.delete.assert_not_called()
