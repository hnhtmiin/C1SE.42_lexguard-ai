
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.models.analysis import AnalysisMessage, ClauseCitation
from app.models.legal import LegalChunk, LegalDocument
from app.rag.chunk_id import ma_dieu, ma_van_ban
from app.services.legal_corpus_persistence_service import (
    LegalCorpusConflictError,
    persist_legal_corpus,
)


VERSION = "45/2019/QH14"


def tao_van_ban(articles=None):
    return {
        "title": "Bo luat Lao dong 2019",
        "law_type": "labor",
        "version": VERSION,
        "effective_date": "2021-01-01",
        "source": "https://example.com/labor-code",
        "articles": articles if articles is not None else [
            {
                "chapter": "Chuong I",
                "article_number": "Dieu 1",
                "title": "Pham vi dieu chinh",
                "content": "Quy dinh ve pham vi dieu chinh.",
            }
        ],
    }


def tao_article(article_number, content="Noi dung dieu luat"):
    return {
        "chapter": "Chuong I",
        "article_number": article_number,
        "title": f"Tieu de {article_number}",
        "content": content,
    }


def tao_chunk(article_number, content="Noi dung dieu luat", chunk_id=None):
    return SimpleNamespace(
        id=chunk_id or ma_dieu(VERSION, article_number),
        legal_document_id=uuid4(),
        chapter="Chuong I",
        article_number=article_number,
        title=f"Tieu de {article_number}",
        content=content,
        article_no=None,
        is_substantive=True,
        parent_article=None,
    )


def tao_db(
    existing_document=None,
    existing_chunks=None,
    citations=None,
    messages=None,
):
    """Mock SQLAlchemy Session va cac query repository su dung."""
    db = MagicMock()
    db.get.return_value = None

    document_query = MagicMock()
    document_query.filter.return_value.order_by.return_value.limit.return_value.all.return_value = (
        [existing_document] if existing_document is not None else []
    )

    chunks_query = MagicMock()
    chunks_query.filter.return_value.order_by.return_value.all.return_value = (
        existing_chunks or []
    )

    citation_query = MagicMock()
    citation_query.filter.return_value.all.return_value = citations or []

    message_query = MagicMock()
    message_query.filter.return_value.all.return_value = messages or []

    def query_side_effect(model):
        if model is LegalDocument:
            return document_query
        if model is LegalChunk:
            return chunks_query
        if model is ClauseCitation:
            return citation_query
        if model is AnalysisMessage:
            return message_query

        raise AssertionError(f"Unexpected query model: {model}")

    db.query.side_effect = query_side_effect
    return db


def test_add_van_ban_moi():
    db = tao_db()

    result = persist_legal_corpus(db, tao_van_ban(), mode="add")

    assert result == {
        "them": 1,
        "cap_nhat": 0,
        "khong_doi": 0,
        "xoa": 0,
    }

    added_objects = [call.args[0] for call in db.add.call_args_list]

    assert len(added_objects) == 2
    assert isinstance(added_objects[0], LegalDocument)
    assert added_objects[0].id == ma_van_ban(VERSION)
    assert isinstance(added_objects[1], LegalChunk)
    assert added_objects[1].id == ma_dieu(VERSION, "Dieu 1")


def test_add_tu_choi_van_ban_da_ton_tai():
    existing_document = SimpleNamespace(
        id=uuid4(),
        version=VERSION,
    )
    db = tao_db(existing_document=existing_document)

    with pytest.raises(LegalCorpusConflictError):
        persist_legal_corpus(db, tao_van_ban(), mode="add")

    db.add.assert_not_called()


def test_replace_tim_van_ban_legacy_theo_version():
    legacy_document_id = uuid4()
    existing_document = SimpleNamespace(
        id=legacy_document_id,
        version=VERSION,
        title="Bo luat cu",
        law_type="labor",
        effective_date=None,
        source=None,
    )
    legacy_chunk_id = uuid4()
    old_chunk = tao_chunk(
        "Dieu 1",
        content="Noi dung cu",
        chunk_id=legacy_chunk_id,
    )
    db = tao_db(existing_document, [old_chunk])

    result = persist_legal_corpus(
        db,
        tao_van_ban([tao_article("Dieu 1", "Noi dung moi")]),
        mode="replace",
    )

    assert result == {
        "them": 0,
        "cap_nhat": 1,
        "khong_doi": 0,
        "xoa": 0,
    }
    assert existing_document.id == legacy_document_id
    assert old_chunk.id == legacy_chunk_id
    assert old_chunk.content == "Noi dung moi"


def test_replace_giu_chunk_id_legacy_khi_cap_nhat():
    existing_document = SimpleNamespace(
        id=uuid4(),
        version=VERSION,
        title="Bo luat cu",
        law_type="labor",
        effective_date=None,
        source=None,
    )
    legacy_chunk_id = uuid4()
    old_chunk = tao_chunk(
        "Dieu 1",
        content="Noi dung cu",
        chunk_id=legacy_chunk_id,
    )
    db = tao_db(existing_document, [old_chunk])

    persist_legal_corpus(
        db,
        tao_van_ban([tao_article("Dieu 1", "Noi dung moi")]),
        mode="replace",
    )

    assert old_chunk.id == legacy_chunk_id
    assert old_chunk.content == "Noi dung moi"


def test_replace_xoa_dieu_khong_con_trong_du_lieu_neu_khong_co_citation():
    existing_document = SimpleNamespace(
        id=uuid4(),
        version=VERSION,
        title="Bo luat Lao dong 2019",
        law_type="labor",
        effective_date=None,
        source=None,
    )
    old_chunk_1 = tao_chunk("Dieu 1")
    old_chunk_2 = tao_chunk("Dieu 2")
    db = tao_db(existing_document, [old_chunk_1, old_chunk_2])

    result = persist_legal_corpus(
        db,
        tao_van_ban([tao_article("Dieu 1")]),
        mode="replace",
    )

    assert result == {
        "them": 0,
        "cap_nhat": 0,
        "khong_doi": 1,
        "xoa": 1,
    }
    db.delete.assert_called_once_with(old_chunk_2)


def test_replace_giu_chunk_co_citation_khi_xoa():
    existing_document = SimpleNamespace(
        id=uuid4(),
        version=VERSION,
        title="Bo luat Lao dong 2019",
        law_type="labor",
        effective_date=None,
        source=None,
    )
    old_chunk_1 = tao_chunk("Dieu 1")
    old_chunk_2 = tao_chunk("Dieu 2")
    citation = SimpleNamespace(legal_chunk_id=old_chunk_2.id)

    db = tao_db(
        existing_document,
        [old_chunk_1, old_chunk_2],
        citations=[citation],
    )

    result = persist_legal_corpus(
        db,
        tao_van_ban([tao_article("Dieu 1")]),
        mode="replace",
    )

    assert result["xoa"] == 1
    assert old_chunk_2.is_active is False
    assert old_chunk_2.law_title_snapshot == "Bo luat Lao dong 2019"
    db.delete.assert_not_called()



def test_replace_tu_choi_neu_van_ban_chua_ton_tai():
    db = tao_db()

    with pytest.raises(LegalCorpusConflictError):
        persist_legal_corpus(db, tao_van_ban(), mode="replace")

    db.add.assert_not_called()


def test_phan_biet_dieu_2_2a_2b():
    articles = [
        tao_article(number, f"Noi dung {number}")
        for number in ("Dieu 2", "Dieu 2a", "Dieu 2b")
    ]
    db = tao_db()

    result = persist_legal_corpus(
        db,
        tao_van_ban(articles),
        mode="add",
    )

    assert result["them"] == 3

    added_objects = [call.args[0] for call in db.add.call_args_list]
    chunks = [
        obj for obj in added_objects
        if isinstance(obj, LegalChunk)
    ]

    assert len({chunk.id for chunk in chunks}) == 3
    assert {chunk.article_number for chunk in chunks} == {
        "Dieu 2",
        "Dieu 2a",
        "Dieu 2b",
    }


def test_tu_choi_article_number_bi_trung():
    articles = [
        tao_article("Dieu 1", "Noi dung 1"),
        tao_article("Dieu 1", "Noi dung 1 khac"),
    ]
    db = tao_db()

    with pytest.raises(ValueError, match="Trung so dieu luat"):
        persist_legal_corpus(
            db,
            tao_van_ban(articles),
            mode="add",
        )

    db.query.assert_not_called()


def test_tu_choi_law_type_khong_hop_le():
    data = tao_van_ban()
    data["law_type"] = "unknown"
    db = tao_db()

    with pytest.raises(ValueError, match="law_type khong hop le"):
        persist_legal_corpus(db, data)

    db.query.assert_not_called()


def test_tu_choi_chunk_cu_trung_article_number():
    existing_document = SimpleNamespace(
        id=uuid4(),
        version=VERSION,
        title="Bo luat cu",
        law_type="labor",
        effective_date=None,
        source=None,
    )
    old_chunks = [
        tao_chunk("Dieu 1", chunk_id=uuid4()),
        tao_chunk("Dieu 1", chunk_id=uuid4()),
    ]
    db = tao_db(existing_document, old_chunks)

    with pytest.raises(
        LegalCorpusConflictError,
        match="nhieu chunk trung article_number",
    ):
        persist_legal_corpus(
            db,
            tao_van_ban([tao_article("Dieu 1")]),
            mode="replace",
        )

    db.add.assert_not_called()
    db.delete.assert_not_called()


def test_replace_tao_chunk_moi_khi_chunk_cu_co_clause_citation():
    existing_document = SimpleNamespace(
        id=uuid4(),
        version=VERSION,
        title="Bo luat Lao dong 2019",
        law_type="labor",
        effective_date=None,
        source=None,
    )
    old_chunk = tao_chunk("Dieu 1", content="Noi dung cu")
    citation = SimpleNamespace(legal_chunk_id=old_chunk.id)

    db = tao_db(
        existing_document,
        [old_chunk],
        citations=[citation],
    )

    result = persist_legal_corpus(
        db,
        tao_van_ban([tao_article("Dieu 1", "Noi dung moi")]),
        mode="replace",
    )

    assert result["cap_nhat"] == 1
    assert old_chunk.content == "Noi dung cu"
    assert old_chunk.is_active is False
    assert old_chunk.law_title_snapshot == "Bo luat Lao dong 2019"

    added_chunks = [
        call.args[0]
        for call in db.add.call_args_list
        if isinstance(call.args[0], LegalChunk)
    ]

    assert len(added_chunks) == 1
    assert added_chunks[0].content == "Noi dung moi"
    assert added_chunks[0].is_active is True
    assert added_chunks[0].id != old_chunk.id



def test_replace_giu_chunk_co_analysis_message_citation_khi_xoa():
    existing_document = SimpleNamespace(
        id=uuid4(),
        version=VERSION,
        title="Bo luat Lao dong 2019",
        law_type="labor",
        effective_date=None,
        source=None,
    )
    old_chunk_1 = tao_chunk("Dieu 1")
    old_chunk_2 = tao_chunk("Dieu 2")

    message = SimpleNamespace(
        citation_chunk_ids=[str(old_chunk_2.id)],
    )

    db = tao_db(
        existing_document,
        [old_chunk_1, old_chunk_2],
        messages=[message],
    )

    result = persist_legal_corpus(
        db,
        tao_van_ban([tao_article("Dieu 1")]),
        mode="replace",
    )

    assert result["xoa"] == 1
    assert old_chunk_2.is_active is False
    assert old_chunk_2.law_title_snapshot == "Bo luat Lao dong 2019"
    db.delete.assert_not_called()
