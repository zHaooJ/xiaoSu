from pathlib import Path

import pytest

from xiaosu_api.document_index import (
    delete_document,
    index_document,
    list_documents,
    reset_document_index,
    search_documents,
)
from xiaosu_api.document_parser import parse_document
from xiaosu_api.main import create_app


@pytest.fixture(autouse=True)
def clean_document_index() -> None:
    reset_document_index()
    yield
    reset_document_index()


def test_app_registers_document_routes() -> None:
    app = create_app()
    paths = [route.path for route in app.routes if hasattr(route, "path")]

    assert "/api/documents" in paths
    assert "/api/documents/{document_id}" in paths
    assert "/api/documents/search" in paths
    assert paths.index("/api/documents/search") < paths.index("/api/documents/{document_id}")


def test_index_markdown_and_search_with_source() -> None:
    document = index_document(
        filename="员工手册.md",
        content="## 年假制度\n\n员工每年享有 10 天年假，入职满一年后可使用。".encode("utf-8"),
        content_type="text/markdown",
    )

    results = search_documents("年假", limit=3)

    assert document.status == "indexed"
    assert document.chunk_count == 1
    assert results
    assert results[0].filename == "员工手册.md"
    assert "10 天年假" in results[0].text


def test_delete_document_removes_it_from_search() -> None:
    document = index_document(
        filename="FAQ.txt",
        content="报销发票需要提供发票原件、审批单和付款凭证。".encode("utf-8"),
        content_type="text/plain",
    )

    assert search_documents("报销发票")
    assert delete_document(document.id) is True
    assert search_documents("报销发票") == []


def test_same_filename_replaces_previous_document() -> None:
    first = index_document(
        filename="新人入职指南.md",
        content="新人第一天需要领取电脑。".encode("utf-8"),
        content_type="text/markdown",
    )
    second = index_document(
        filename="新人入职指南.md",
        content="新人第一天需要开通账号并参加培训。".encode("utf-8"),
        content_type="text/markdown",
    )

    documents = list_documents()
    results = search_documents("开通账号")

    assert first.id != second.id
    assert len(documents) == 1
    assert documents[0].id == second.id
    assert results and results[0].document_id == second.id
    assert search_documents("领取电脑") == []


def test_unsupported_document_type_fails_fast() -> None:
    with pytest.raises(ValueError):
        index_document(
            filename="制度表格.xlsx",
            content=b"not supported",
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )


def test_parse_docx_fixture(tmp_path: Path) -> None:
    docx_path = tmp_path / "考勤管理办法.docx"
    _write_minimal_docx(docx_path, ["考勤时间为 9:00 到 18:00。", "迟到需在系统中说明原因。"])

    text = parse_document(docx_path)

    assert "考勤时间" in text
    assert "迟到" in text


def test_index_pdf_and_search_with_source(tmp_path: Path) -> None:
    pdf_path = tmp_path / "报销制度.pdf"
    _write_minimal_pdf(pdf_path, "Invoice reimbursement requires original invoice and approval form.")

    document = index_document(
        filename=pdf_path.name,
        content=pdf_path.read_bytes(),
        content_type="application/pdf",
    )
    results = search_documents("invoice reimbursement")

    assert document.status == "indexed"
    assert document.chunk_count == 1
    assert results
    assert results[0].filename == "报销制度.pdf"
    assert "original invoice" in results[0].text


def _write_minimal_docx(path: Path, paragraphs: list[str]) -> None:
    from zipfile import ZipFile

    document_xml = "".join(
        f"<w:p><w:r><w:t>{paragraph}</w:t></w:r></w:p>" for paragraph in paragraphs
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{document_xml}</w:body>"
        "</w:document>"
    )
    with ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", xml)


def _write_minimal_pdf(path: Path, text: str) -> None:
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    page = writer.add_blank_page(width=595, height=842)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
        }
    )
    stream = DecodedStreamObject()
    stream.set_data(
        f"BT /F1 12 Tf 72 760 Td ({text}) Tj ET".encode("utf-8")
    )
    page[NameObject("/Contents")] = stream

    with path.open("wb") as output:
        writer.write(output)
