import re
from typing import Any, Dict, List


def smart_chunk(elements: List[Dict[str, Any]], target_chars: int = 2000) -> List[Dict[str, Any]]:
    chunks: List[Dict[str, Any]] = []
    seq = 0
    buffer: List[str] = []
    def flush():
        nonlocal seq, buffer
        if buffer:
            text = "\n".join(buffer).strip()
            if text:
                seq += 1
                chunks.append(
                    {
                        "chunk_id": f"c{seq}",
                        "type": "text",
                        "sequence": seq,
                        "context_link": f"{seq-1 if seq>1 else ''}",
                        "content": text,
                    }
                )
            buffer = []
    for el in elements:
        if el.get("type") == "table":
            flush()
            seq += 1
            chunks.append(
                {
                    "chunk_id": f"c{seq}",
                    "type": "table",
                    "sequence": seq,
                    "context_link": f"{seq-1 if seq>1 else ''}",
                    "content": el.get("table", []),
                }
            )
        else:
            txt = el.get("text", "") or ""
            if not txt.strip():
                continue
            parts = split_by_headers_and_paragraphs(txt)
            for p in parts:
                buffer.append(p)
                if sum(len(x) for x in buffer) > target_chars:
                    flush()
    flush()
    return chunks


def split_by_headers_and_paragraphs(text: str) -> List[str]:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    parts: List[str] = []
    buf: List[str] = []
    def commit():
        nonlocal buf
        if buf:
            parts.append("\n".join(buf))
            buf = []
    for ln in lines:
        if is_header_like(ln):
            commit()
            parts.append(ln)
        else:
            buf.append(ln)
            if len("\n".join(buf)) > 800:
                commit()
    commit()
    return parts


def is_header_like(line: str) -> bool:
    if len(line) < 3:
        return False
    if re.match(r"^[A-Z0-9][A-Z0-9 \-\.:]{3,}$", line):
        return True
    if re.match(r"^(Section|Chapter|Invoice|Order|Report)\b", line, re.I):
        return True
    return False
