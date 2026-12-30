"""Keeps the databases small and brings them home: outdated entries shrink to a lesson, and everything can be written into one local file."""
import json
import re
import sqlite3
from pathlib import Path

from . import base, guard as g

HOME = {"knowledge": "knowledge", "lesson": "knowledge", "paper": "knowledge", "source": "knowledge", "brief": "briefs", "upgrade": "mine", "part": "mine", "night": "nights"}
SHORT = ("headline", "topic", "source", "published", "stored")            # what is left of an item in an old brief


def home(d):
    return HOME.get(d.get("entry")) or ("projects" if "tool" in d else "nights" if "searches" in d else None)


def newest(text):
    """The last version of every document, by collection and id."""
    return {(home(d), i): d for i, d in g.documents(text) if home(d)}


def label(makers, text):
    """Adds the maker to entries that have none yet: {name: {maker, trusted}}. Returns the new entries by collection and id."""
    out, left, wrong = {}, {base.low(n): v for n, v in makers.items()}, []
    for (where, i), d in newest(text).items():
        name = base.low(d.get("tool") or d.get("title"))
        if name in left and (where == "projects" or d.get("entry") in ("knowledge", "paper")):
            try:
                out[f"{where}/{i}"] = g.label(d, left.pop(name))
            except g.Refused as problem:
                wrong.append(f"{name}: {problem}")
    if left or wrong:
        raise g.Refused("\n".join([*wrong, *(f"{n}: is in no database" for n in left)]))
    return out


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
        if d.get("entry") == "paper" and {base.low(x) for x in d["supports"]} <= names:
            delete.append(f"{where}/{i}")                                # nothing that stays rests on this paper
        if d.get("entry") == "brief":
            short, changed = {k: v for k, v in d.items() if k != "seal"}, False
            for part in base.SECTIONS:
                short[part] = [{**{k: item[k] for k in SHORT}, "replaced_by": kept["replaced_by"]}
                               if {base.low(n) for n in item["stored"]} <= names and "replaced_by" not in item else item for item in d.get(part, [])]
                changed |= short[part] != d.get(part, [])
            if changed:
                briefs[i] = g.sealed(short)
    return kept, briefs, delete


def made(x):
    m = x.get("maker") or {}
    return {"made_by": m.get("name"), "maker_kind": m.get("kind"), "trusted_by": [f"{t['who']} {t['how']}: {t['url']}" for t in x.get("trusted", [])]}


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
    table("dangers", ("date", "headline", "text", "do", "source", "published"), [{"date": b["date"], **x} for b in briefs for x in b.get("dangers", [])])
    table("items", ("date", "part", "topic", "headline", "what", "for_us", "action", "label", "source", "published", "stored", "new", "replaced_by", "made_by", "maker_kind"),
          [{"date": b["date"], "part": part, **i, **made(i)} for b in briefs for part in base.SECTIONS for i in b.get(part, [])])
    table("knowledge", ("title", "topic", "kind", "state", "what", "why_it_works", "how_to_use", "limits", "source", "published", "made_by", "maker_kind", "trusted_by"), [{**k, **made(k)} for k in data["knowledge"].values()])
    table("projects", ("tool", "kind", "origin", "area", "status", "decision", "what", "why", "positives", "negatives", "cautions", "quick_look", "asked_for", "link", "looked", "made_by", "maker_kind", "trusted_by"), [{**c, **made(c), "quick_look": [f"{k}: {v}" for k, v in c.get("quick", {}).items()], "asked_for": "yes" if c.get("suggested") else "", "status": base.status(c, data)} for c in data["projects"]])
    table("papers", ("title", "topic", "authors", "published", "version", "read", "gist", "question", "method", "results", "limits", "use", "terms", "supports", "missing", "link", "pdf"),
          [{**x, "results": [f"{i['found']} ({i['where']})" for i in x["results"]], "terms": [f"{i['word']}: {i['meaning']}" for i in x["terms"]]} for x in data["paper"].values()])
    table("apps", ("tool", "area", "status", "reach", "started", "free_plan", "free_limits", "card_needed", "free_checked", "without_it", "runs_on", "link"),
          [{**c, **c["app"], "status": base.status(c, data), "free_plan": c["app"]["free"]["plan"], "free_limits": c["app"]["free"]["limits"], "card_needed": c["app"]["free"]["card"], "free_checked": c["app"]["free"]["checked"]} for c in data["projects"] if c.get("app")])
    table("sources", ("title", "link", "kind", "state", "topics", "good_for", "not_for", "how", "changes_every", "last_read", "newest", "checks", "pages", "dropped"),
          [{**s, "checks": [f"{c['result']}: {c['says']} {c['page']} compared with {c['compared_with']}" for c in s["checks"]], "pages": [f"{p['url']} {p['holds']}" for p in s["pages"]]} for s in data["source"].values()])
    table("in_use", ("part", "uses", "purpose", "weak", "projects"), data["part"].values())
    table("lessons", ("title", "topic", "retired", "replaced_by", "why", "lessons", "sources"), data["lesson"].values())
    table("upgrades", ("title", "state", "part", "now", "after", "why", "steps", "reason"), data["upgrade"].values())
    table("originals", ("collection", "id", "json"), [{"collection": c, "id": i, "json": json.dumps(d, ensure_ascii=False)} for (c, i), d in newest(text).items()])
    db.commit()
    file.write_bytes(db.serialize())
    db.close()
    return {"briefs": len(briefs), "knowledge": len(data["knowledge"]), "projects": len(data["projects"]), "papers": len(data["paper"]), "lessons": len(data["lesson"]), "bytes": file.stat().st_size}


def downloads(text):
    """A Windows file that fetches the papers. It holds only plain addresses, because a database entry must never become a command."""
    out = ["@echo off", "rem Downloads the papers of the knowledge base into the folder papers. Files that are already there are skipped.", 'cd /d "%~dp0"', "if not exist papers mkdir papers"]
    for x in base.read(text)["paper"].values():
        if re.fullmatch(r"https://[a-z0-9.-]+/[A-Za-z0-9._/-]+", x["pdf"]):
            name = re.sub(r"[^A-Za-z0-9]+", "_", x["title"]).strip("_")[:80]
            out += [f'if not exist "papers\\{name}.pdf" (', f"  echo {name}", f'  curl.exe -fsSL -o "papers\\{name}.pdf" "{x["pdf"]}" || echo   could not be downloaded', "  timeout /t 3 /nobreak >nul", ")"]
    return "\r\n".join([*out, "echo Done.", "pause", ""])


def mine(text):
    """What the person uses and decided, one entry in each line. This file stays on their computer."""
    return "".join(json.dumps({"id": i, "data": d}, ensure_ascii=False) + "\n" for (where, i), d in newest(text).items() if where == "mine")


def page(text, html):
    """The page with all data inside, for the own computer. It also shows what is in use and what waits for a decision."""
    data = {k: [] for k in ("projects", "knowledge", "briefs", "upgrades", "system")}
    for (where, _), d in newest(text).items():
        where = {"upgrade": "upgrades", "part": "system"}.get(d.get("entry"), where)
        if where in data:
            data[where].append(d)
    inside = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return html.replace('<script type="module">', f"<script>globalThis.heliosData={inside}</script>\n<script type=\"module\">", 1)


def readable(text):
    """All briefs as plain text, newest first."""
    out, names = [], {"news": "NEWS", "research": "RESEARCH AND PAPERS", "skills": "SKILLS", "apps": "APPS AND SERVICES", "projects": "PROJECTS"}
    for b in sorted(base.read(text)["brief"].values(), key=lambda b: b["date"], reverse=True):
        out += ["=" * 70, f"{b['date']}  {b['title']}", "=" * 70, "", b["summary"], ""]
        out += ["DO THIS", *(f"- {x['what']}" + (f" Until {x['until']}." if x.get("until") else "") + f" Takes: {x['takes']}. Gain: {x['gain']}" for x in b["do"]), ""] if b.get("do") else []
        out += ["DANGER", *(f"- {x['headline']}." + (f" {x['text']} What to do: {x['do']}" if x.get("text") else "") + f" {x['source']}" for x in b["dangers"]), ""] if b.get("dangers") else []
        out += ["ALERTS", *(f"- {a['text']}" + (f" Until {a['until']}." if a["until"] else "") + f" {a['source']}" for a in b.get("alerts", [])), ""] if b.get("alerts") else []
        for part, name in names.items():
            out += [name, ""] if b.get(part) else []
            for i in b.get(part, []):
                out += [f"[{g.AREAS[i['topic']]}] {i['headline']}" + (f" - by {i['maker']['name']}, {i['maker']['kind']}" if i.get("maker") else "")]
                out += [f"Replaced by {i['replaced_by']}."] if i.get("replaced_by") else [] if b.get("short") else [i["what"], *([f"Free: {i['free']}"] if i.get("free") else []), f"For us, {i['action']}: {i['for_us']}"]
                out += [f"{i['source']}, {i['published']}", ""]
        out += ["Searched, nothing good enough: " + ", ".join(names[p].lower() for p in b["empty"]), ""] if b.get("empty") else []
        out += ["NOT PROVEN YET", *(f"- {n['text']} {n['source']}" for n in b["footnotes"]), ""] if b["footnotes"] else []
        out += ["WORTH UNDERSTANDING", b["learn"], ""] if b.get("learn") else []
        out += ["WORDS EXPLAINED", *(f"- {t['word']}: {t['meaning']}" for t in b["terms"]), ""] if b.get("terms") else []
    return "\n".join(out)
