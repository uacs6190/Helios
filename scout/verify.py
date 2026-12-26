"""Checks the judge's answer with plain code. What cannot be proven is dropped (R4).

This layer assumes that the judge may be wrong or manipulated.
"""
import re
from dataclasses import dataclass, field

from .evidence import CODE, OUTSIDE, PROJECT, RECORD
from .model import CAUTION, DANGER, Finding

# Speed, savings and quality can only be confirmed by somebody else's test.
MEASURED = re.compile(r"\d[\d.,]*\s*(%|x\b|×|times\b|tok|ms\b|seconds?\b|fps)|\b(faster|fewer|cheaper|accuracy|state[- ]of[- ]the[- ]art|"
                      r"best|outperform\w*|saves?|savings|reduc\w+|cuts?)\b", re.I)
COMMENT = re.compile(r"^\s*(#|//|/\*|\*|--|<!--|;|\"\"\"|''')")


@dataclass
class Checked:
    warnings: list = field(default_factory=list)       # Finding
    notes: list = field(default_factory=list)          # dicts
    claims: list = field(default_factory=list)         # dicts with a final result
    words: dict = field(default_factory=dict)          # summary and other unproven text
    dropped: list = field(default_factory=list)        # why something was thrown away


def squash(text):
    return re.sub(r"\s+", " ", text).strip()


def text_of(value, limit=600):
    return squash(value)[:limit] if isinstance(value, str) else ""


def locate(item, quote):
    """Line number of a quote inside an item, or None. The judge's own line numbers are never used."""
    wanted = squash(quote)
    if not 12 <= len(wanted) <= 400:
        return None
    flat, lines = [], []
    for number, line in enumerate(item.text.split("\n")):
        for word in line.split():
            flat.append(word)
            lines.append(number)
    joined, position = " ".join(flat), None
    position = joined.find(wanted)
    if position < 0:
        return None
    return item.first_line + lines[min(joined.count(" ", 0, position), len(lines) - 1)]


def rows(answer, key, most):
    value = answer.get(key)
    return [r for r in value[:most] if isinstance(r, dict)] if isinstance(value, list) else []


def verify(answer, items):
    result = Checked()
    known = {i.id: i for i in items}
    find = lambda value: known.get(value) if isinstance(value, str) else None

    for row in rows(answer, "warnings", 40):
        item, title = find(row.get("evidence")), text_of(row.get("title"), 160)
        line = locate(item, text_of(row.get("quote"))) if item else None
        if line is None or not title or row.get("level") not in (DANGER, CAUTION):
            result.dropped.append(f"warning without matching evidence: {title or 'no title'}")
            continue
        result.warnings.append(Finding("judge", row["level"], f"{title}. {text_of(row.get('why'), 400)}".strip(),
                                       item.source, line, text_of(row["quote"], 300), "judge"))

    for row in rows(answer, "notes", 80):
        item = find(row.get("evidence"))
        if item and row.get("opinion") in ("ordinary", "suspicious", "unclear"):
            result.notes.append({"source": item.source, "opinion": row["opinion"], "why": text_of(row.get("why"), 300)})

    for row in rows(answer, "claims", 20):
        claim, origin = text_of(row.get("claim"), 400), find(row.get("claim_evidence"))
        if not origin or origin.kind != PROJECT or locate(origin, claim) is None:
            result.dropped.append(f"claim the project does not make: {claim[:100] or 'empty'}")
            continue
        entry = {"claim": claim, "why": text_of(row.get("why"), 300), "result": "not found", "source": "", "line": 0, "quote": ""}
        said, item, quote = row.get("result"), find(row.get("evidence")), text_of(row.get("quote"), 300)
        if said in ("confirmed", "contradicted"):
            line = locate(item, quote) if item else None
            if line is None:
                result.dropped.append(f"'{said}' without matching evidence: {claim[:100]}")
            elif said == "contradicted":
                entry.update(result=said, source=item.source, line=line, quote=quote)
            elif not proves(item, quote):
                result.dropped.append(f"'confirmed' only by the project's own words: {claim[:100]}")
            elif MEASURED.search(claim) and not (item.kind == OUTSIDE and item.tested):
                entry.update(result="only the project says so", source=item.source, line=line, quote=quote)
            else:
                entry.update(result="confirmed", source=item.source, line=line, quote=quote)
        result.claims.append(entry)

    result.words = {
        "summary": text_of(answer.get("summary"), 700), "simpler_way": text_of(answer.get("simpler_way"), 300),
        "cost": text_of(answer.get("cost"), 300),
        "alternatives": [text_of(a, 160) for a in answer.get("alternatives", [])[:5]] if isinstance(answer.get("alternatives"), list) else [],
        "concepts": [{"term": text_of(c.get("term"), 60), "plain": text_of(c.get("plain"), 300)} for c in rows(answer, "concepts", 4)]}
    return result


def proves(item, quote):
    """The project's own words, including comments in its code, cannot confirm its claims."""
    if item.kind == CODE:
        lines = [l for l in item.text.split("\n") if len(l.strip()) > 3 and (squash(l) in quote or quote in squash(l))]
        return not lines or not all(COMMENT.match(l) for l in lines)
    return item.kind == RECORD or (item.kind == OUTSIDE and item.tested)
