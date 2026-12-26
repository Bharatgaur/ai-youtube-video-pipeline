"""Shared text helpers."""
import re


def clean_ai_text(text: str) -> str:
    """Remove markdown and stage directions so the voice does not read them aloud."""
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", text)
    text = re.sub(r"[*#_`]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def chunk_text_by_bytes(text: str, max_bytes: int = 4500) -> list[str]:
    """Split on sentence ends (Google TTS limits bytes per request)."""
    chunks, current = [], ""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        pieces = [sentence] if len(sentence.encode()) <= max_bytes else sentence.split()
        for piece in pieces:
            candidate = f"{current} {piece}".strip()
            if current and len(candidate.encode()) > max_bytes:
                chunks.append(current)
                current = piece
            else:
                current = candidate
    if current:
        chunks.append(current)
    return chunks


def fit_tags(tags: list[str], limit: int = 450) -> list[str]:
    """YouTube caps all tags together at 500 characters (spaces add quote characters)."""
    out, used = [], 0
    for tag in dict.fromkeys(t.strip().lstrip("#").replace("<", "").replace(">", "") for t in tags):
        cost = len(tag) + (2 if " " in tag else 0) + 1
        if tag and used + cost <= limit:
            out.append(tag)
            used += cost
    return out
