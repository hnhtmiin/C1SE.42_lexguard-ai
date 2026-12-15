"""Phase 1 — metadata mới của kho luật: normalize 7-tuple, validator, roundtrip DB dev."""
import importlib.util
import json
from pathlib import Path

from app.core.database import SessionLocal
from app.models.legal import LegalChunk, LegalDocument
from app.services.legal_corpus_persistence_service import (
    _normalize_articles,
    persist_legal_corpus,
)

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "validate_laws", ROOT / "data" / "scripts" / "validate_laws.py"
)
vl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vl)

VERSION = "TEST-META@2026-01-01"


def test_normalize_articles_carries_metadata():
    incoming = _normalize_articles(
        [
            {
                "article_number": "Điều 1",
                "content": "x",
                "article_no": 1,
                "is_substantive": False,
                "parent_article": "Điều 0",
            }
        ]
    )
    tup = incoming["Điều 1"]
    assert len(tup) == 7
    assert tup[4] == 1 and tup[5] is False and tup[6] == "Điều 0"

    default = _normalize_articles([{"article_number": "Điều 2", "content": "y"}])["Điều 2"]
    assert default[4] is None and default[5] is True and default[6] is None


def test_validator_rejects_duplicate_and_empty(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(
        json.dumps(
            {
                "title": "T",
                "law_type": "labor",
                "version": "V",
                "effective_date": "2026-01-01",
                "source": "s",
                "articles": [
                    {"article_number": "Điều 1", "content": "a"},
                    {"article_number": "Điều 1", "content": "b"},
                    {"article_number": "Điều 2", "content": "   "},
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    errs, _ = vl.validate(path)
    assert any("trùng" in e for e in errs)
    assert any("rỗng" in e for e in errs)


def test_persist_roundtrip_metadata():
    db = SessionLocal()
    try:
        old = db.query(LegalDocument).filter_by(version=VERSION).one_or_none()
        if old is not None:
            db.query(LegalChunk).filter_by(legal_document_id=old.id).delete()
            db.delete(old)
            db.commit()

        data = {
            "title": "Test metadata",
            "law_type": "labor",
            "version": VERSION,
            "effective_date": "2026-01-01",
            "source": "test",
            "document_code": "TEST-META",
            "document_type": "law",
            "issuing_body": "Quốc hội",
            "status": "in_force",
            "articles": [
                {
                    "article_number": "Điều 1",
                    "content": "nội dung kiểm thử",
                    "article_no": 1,
                    "is_substantive": False,
                }
            ],
        }
        persist_legal_corpus(db, data, mode="add")
        db.commit()

        doc = db.query(LegalDocument).filter_by(version=VERSION).one()
        assert doc.document_code == "TEST-META"
        assert doc.document_type == "law"
        assert doc.issuing_body == "Quốc hội"
        assert doc.status == "in_force"
        chunk = db.query(LegalChunk).filter_by(legal_document_id=doc.id).one()
        assert chunk.article_no == 1
        assert chunk.is_substantive is False
        assert chunk.parent_article is None
    finally:
        doc = db.query(LegalDocument).filter_by(version=VERSION).one_or_none()
        if doc is not None:
            db.query(LegalChunk).filter_by(legal_document_id=doc.id).delete()
            db.delete(doc)
            db.commit()
        db.close()
