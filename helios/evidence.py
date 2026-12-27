"""Builds the numbered evidence the judge sees. Each item says what kind of source it is."""
import json
import re
from collections import Counter
from dataclasses import dataclass

from .checks import SCRIPT, facts, install_files
from .collect import readme_of
from .model import LEAD

PROJECT, CODE, RECORD, OUTSIDE = "project_text", "code", "record", "independent"


@dataclass
class Item:
    id: str
    kind: str
    source: str
    text: str
    first_line: int = 1
    tested: bool = False        # an outside source that really tried the tool


def build(subject, findings, limits):
    items, left = [], [limits.evidence_chars]

    def add(kind, source, text, first=1, cap=12_000, tested=False):
        text = (text or "")[:min(cap, left[0])]
        if text.strip():
            left[0] -= len(text)
            items.append(Item(f"E{len(items) + 1}", kind, source, text, first, tested))

    repo = subject.artifact("repo")
    for r in subject.reviews:                       # first, so that nothing can push them out
        if r.verified:
            add(OUTSIDE, f"{r.url} [{r.label}]", f"{r.title}\n{r.quote}", cap=2000, tested=r.label == "tested it")
    add(RECORD, "facts Helios measured", json.dumps(facts(subject), indent=1))
    if subject.discussions:
        add(PROJECT, "Hacker News titles (anyone can post these)", json.dumps(subject.discussions[:10], indent=1), cap=3000)
    if subject.issues:
        add(PROJECT, "GitHub issues with the most reactions (anyone can post these)", json.dumps(subject.issues, indent=1), cap=4000)
    if repo:
        add(RECORD, "file counts Helios measured", shape(repo))
        readme = readme_of(repo)
        if readme:
            add(PROJECT, f"repo:{readme.path}", readme.text, cap=45_000)
    seen = set()
    for f in findings:
        context, first, kind = around(subject, f)
        if context and (f.where, first) not in seen and len(seen) < 45:
            seen.add((f.where, first))
            add(kind, f"{f.where} (script {'note' if f.level == LEAD else 'warning'}: {f.title})", context, first, cap=1800)
    for a in subject.artifacts:
        if "package.json" in a.files:
            add(CODE, f"{a.kind}:package.json", a.files["package.json"].text, cap=5000)
        for item in install_files(a)[:5]:
            add(CODE, f"{a.kind}:{item.path} (runs on install)", item.text, cap=9000)
    if repo and readme_of(repo):
        for source, text, first in support(repo, readme_of(repo).text):
            add(CODE, f"repo:{source}", text, first, cap=900)
    return items


def shape(repo):
    """Counts that let claims such as '165 languages' be checked."""
    kinds = Counter(p.rsplit(".", 1)[-1].lower() for p in repo.files if "." in p.rsplit("/", 1)[-1])
    plain = lambda name: re.fullmatch(r"[\w.@/-]{1,80}", name)       # a file name must not be able to make a claim
    names = Counter(n for n in (p.rsplit("/", 1)[-1] for p in repo.files) if plain(n))
    children = {}
    for path in repo.files:
        parts = path.split("/")
        for depth in range(1, len(parts)):
            children.setdefault("/".join(parts[:depth]), set()).add(parts[depth])
    lines = [f"{len(repo.files)} files in total",
             "file types: " + ", ".join(f"{k} {v}" for k, v in kinds.most_common(15)),
             "file names used 10 times or more: " + ", ".join(f"{k} {v}" for k, v in names.most_common(15) if v >= 10)]
    big = sorted(((n, c) for n, c in children.items() if plain(n)), key=lambda kv: -len(kv[1]))[:25]
    lines += [f"folder {name} has {len(entries)} direct entries" for name, entries in big if len(entries) >= 8]
    return "\n".join(lines)


def around(subject, finding):
    """The lines around a finding, and whether they are code or the project's own words."""
    kind, _, path = finding.where.partition(":")
    for a in subject.artifacts:
        item = a.files.get(path)
        if a.kind == kind and item and item.text and finding.line:
            lines = item.text.split("\n")
            first = max(0, finding.line - 9)
            text = "\n".join(line[:400] for line in lines[first:finding.line + 9])
            return text, first + 1, CODE if SCRIPT.search(path) or path.endswith((".json", ".pth")) else PROJECT
    # The quote may come from the project (a package.json, say), so it is never a neutral record.
    return (f"{finding.title}: {finding.quote}" if finding.quote else ""), 1, PROJECT


def support(repo, readme):
    """Code that mentions the unusual words of the README's concrete claims."""
    common = set("with this that from your into have will more than over only using through support supports every "
                 "local files data code model models token tokens tools agent agents claude python install".split())
    claims = [l.strip() for l in readme.split("\n") if re.match(r"\s*([-*|]|\d+\.)\s", l) or re.search(r"\b\d+\+?\s+[a-z]", l)][:60]
    code = [f for p, f in sorted(repo.files.items(), key=lambda kv: kv[0].count("/"))
            if f.text and SCRIPT.search(p) and len(f.text) < 200_000 and not re.search(r"(^|/)(tests?|vendor\w*|dist)/", p)][:1500]
    known = [(f, set(re.findall(r"[A-Za-z][A-Za-z_-]{4,}", f.text))) for f in code]       # once per file, or this takes minutes
    shown = set()
    for claim in claims:
        words = [w for w in re.findall(r"[A-Za-z][A-Za-z_-]{4,}", claim) if w.lower() not in common][:8]
        best = None
        for item, present in known:
            # An exact name such as csv_reader or loadModel says more than an ordinary word.
            score = sum(1 + bool(re.search(r"[a-z]_[a-z]|[a-z][A-Z]", w)) for w in words if w in present)
            if words and score >= 2 and (best is None or score > best[0]):
                best = (score, item, next(w for w in words if w in present))
        if best and (best[1].path, best[2]) not in shown:
            shown.add((best[1].path, best[2]))
            line = best[1].text.count("\n", 0, best[1].text.find(best[2]))
            yield best[1].path, "\n".join(l[:200] for l in best[1].text.split("\n")[max(0, line - 3):line + 8]), max(0, line - 3) + 1
        if len(shown) >= 30:
            return
