import os
from typing import Any, Dict, List


def load_document(path: str) -> Dict[str, Any]:
    ext = os.path.splitext(path)[1].lower()
    if ext in [".pdf"]:
        return _load_pdf(path)
    if ext in [".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"]:
        return _load_image(path)
    if ext in [".docx"]:
        return _load_docx(path)
    if ext in [".xlsx", ".xls"]:
        return _load_excel(path)
    return _load_text_like(path)


def _load_pdf(path: str) -> Dict[str, Any]:
    import pdfplumber

    texts: List[Dict[str, Any]] = []
    tables: List[Dict[str, Any]] = []
    with pdfplumber.open(path) as pdf:
        for page_index, page in enumerate(pdf.pages):
            t = page.extract_text() or ""
            if t.strip():
                texts.append({"type": "paragraphs", "page": page_index + 1, "text": t})
            try:
                tbls = page.extract_tables() or []
                for tbl in tbls:
                    tables.append({"type": "table", "page": page_index + 1, "table": tbl})
            except Exception:
                pass
    return {"kind": "pdf", "elements": texts + tables}


def _load_image(path: str) -> Dict[str, Any]:
    try:
        from PIL import Image
    except Exception as e:
        raise RuntimeError("Pillow is required for image OCR") from e
    import pytesseract

    img = Image.open(path)
    text = pytesseract.image_to_string(img) or ""
    return {"kind": "image", "elements": [{"type": "paragraphs", "text": text}]}


def _load_docx(path: str) -> Dict[str, Any]:
    from docx import Document

    doc = Document(path)
    elements: List[Dict[str, Any]] = []
    for p in doc.paragraphs:
        if p.text and p.text.strip():
            elements.append({"type": "paragraphs", "text": p.text})
    for tbl in doc.tables:
        grid = []
        for row in tbl.rows:
            grid.append([cell.text for cell in row.cells])
        elements.append({"type": "table", "table": grid})
    return {"kind": "docx", "elements": elements}


def _load_excel(path: str) -> Dict[str, Any]:
    import pandas as pd

    elements: List[Dict[str, Any]] = []
    xls = pd.ExcelFile(path)
    for sheet in xls.sheet_names:
        df = xls.parse(sheet)
        elements.append({"type": "table", "sheet": sheet, "table": df.fillna("").values.tolist()})
    return {"kind": "excel", "elements": elements}


def _load_text_like(path: str) -> Dict[str, Any]:
    import pandas as pd

    ext = os.path.splitext(path)[1].lower()
    if ext in [".csv"]:
        try:
            df = pd.read_csv(path)
            return {"kind": "csv", "elements": [{"type": "table", "table": df.fillna('').values.tolist()}]}
        except Exception:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            return {"kind": "text", "elements": [{"type": "paragraphs", "text": txt}]}
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        txt = f.read()
    return {"kind": "text", "elements": [{"type": "paragraphs", "text": txt}]}
