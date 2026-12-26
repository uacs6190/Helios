"""Keeps the databases small and brings them home: outdated entries shrink to a lesson, and everything can be written into one local file."""
import json
import sqlite3
from pathlib import Path

from . import base, guard as g

HOME = {"knowledge": "knowledge", "lesson": "knowledge", "brief": "briefs", "upgrade": "upgrades", "part": "system", "night": "nights"}
SHORT = ("headline", "topic", "source", "published", "stored")            # what is left of an item in an old brief


def home(d):
    return HOME.get(d.get("entry")) or ("projects" if "tool" in d else "nights" if "searches" in d else None)


def newest(text):
    """The last version of every document, by collection and id."""
    return {(home(d), i): d for i, d in g.documents(text) if home(d)}


def retire(record, text, today):
    """(lesson, changed briefs by id, documents to delete). Nothing is deleted here: the caller stores the lesson first."""
    data = base.read(text)
    kept = base.lesson(record, data, today)
    names = {base.low(n) for n in kept["retired"]}
    cards = {g.same(n, data["projects"])["tool"] for n in kept["retired"] if g.same(n, data["projects"])}
    delete, briefs = [], {}
    for (where, i), d in newest(text).items():
        if where == "projects" and d["tool"] in cards or d.get("entry") == "knowledge" and base.low(d["title"]) in names:
            delete.append(f"{where}/{i}")
        if d.get("entry") == "brief":
            short, changed = {k: v for k, v in d.items() if k != "seal"}, False
            for part in base.SECTIONS:
                short[part] = [{**{k: item[k] for k in SHORT}, "replaced_by": kept["replaced_by"]}
                               if {base.low(n) for n in item["stored"]} <= names and "replaced_by" not in item else item for item in d.get(part, [])]
                changed |= short[part] != d.get(part, [])
            if changed:
                briefs[i] = g.sealed(short)
    return kept, briefs, delete


def local(text, file):
    """One SQLite file with readable tables, and all original entries for a restore."""
    data, file = base.read(text), Path(file)
    db = sqlite3.connect(":memory:")

    def table(name, columns, rows):
        db.execute(f"create table {name} ({', '.join(columns)})")
        flat = lambda v: v if isinstance(v, (str, int, type(None))) else "\n".join(map(str, v))
        db.executemany(f"insert into {name} values ({', '.join('?' * len(columns))})", [[flat(row.get(c)) for c in columns] for row in rows])
    briefs = sorted(data["brief"].values(), key=lambda b: b["date"], reverse=True)
    table("briefs", ("date", "title", "summary", "learn"), briefs)
    table("alerts", ("date", "kind", "text", "until", "source"), [{"date": b["date"], **a} for b in briefs for a in b.get("alerts", [])])
    table("items", ("date", "part", "topic", "headline", "what", "matters", "for_us", "action", "label", "source", "published", "stored", "new", "replaced_by"),
          [{"date": b["date"], "part": part, **i} for b in briefs for part in base.SECTIONS for i in b.get(part, [])])
    table("knowledge", ("title", "topic", "kind", "state", "what", "why_it_works", "how_to_use", "limits", "source", "published"), data["knowledge"].values())
    table("projects", ("tool", "area", "status", "decision", "what", "why", "positives", "negatives", "link", "looked"), [{**c, "status": base.status(c, data)} for c in data["projects"]])
    table("lessons", ("title", "topic", "retired", "replaced_by", "why", "lessons", "sources"), data["lesson"].values())
    table("upgrades", ("title", "state", "part", "now", "after", "why", "steps", "reason"), data["upgrade"].values())
    table("originals", ("collection", "id", "json"), [{"collection": c, "id": i, "json": json.dumps(d, ensure_ascii=False)} for (c, i), d in newest(text).items()])
    db.commit()
    file.write_bytes(db.serialize())
    db.close()
    return {"briefs": len(briefs), "knowledge": len(data["knowledge"]), "projects": len(data["projects"]), "lessons": len(data["lesson"]), "bytes": file.stat().st_size}


def readable(text):
    """All briefs as plain text, newest first."""
    out, names = [], {"news": "NEWS", "research": "RESEARCH AND PAPERS", "projects": "PROJECTS"}
    for b in sorted(base.read(text)["brief"].values(), key=lambda b: b["date"], reverse=True):
        out += ["=" * 70, f"{b['date']}  {b['title']}", "=" * 70, "", b["summary"], ""]
        out += ["ALERTS", *(f"- {a['text']}" + (f" Until {a['until']}." if a["until"] else "") + f" {a['source']}" for a in b.get("alerts", [])), ""] if b.get("alerts") else []
        for part, name in names.items():
            out += [name, ""] if b.get(part) else []
            for i in b.get(part, []):
                out += [f"[{g.AREAS[i['topic']]}] {i['headline']}"]
                out += [f"Replaced by {i['replaced_by']}."] if i.get("replaced_by") else [i["what"], f"Why it matters: {i['matters']}", f"For us, {i['action']}: {i['for_us']}"]
                out += [f"{i['source']}, {i['published']}", ""]
        out += ["NOT PROVEN YET", *(f"- {n['text']} {n['source']}" for n in b["footnotes"]), ""] if b["footnotes"] else []
        out += ["WORTH UNDERSTANDING", b["learn"], ""] if b.get("learn") else []
    return "\n".join(out)
