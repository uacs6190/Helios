"""Removes one protection at a time, in a copy. Each removal must make a test fail."""
import shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
home = Path(__file__).parents[1]
CASES = [("guard.py", a, b) for a, b in [
 ('if record["made_properly"] != "yes":', 'if False:'), ('host == o or host.endswith("." + o)', 'host.endswith(o)'), ('== "official" and kind in ("method", "skill"):', '== "official":'), (' and result["call"] == "WORTH IT"],', '],'), ('if kind in ("code", "skill") or found:', 'if kind in ("code", "skill"):'),
 ('and not said(record.get("again_because"), 20)', 'and False'), ('if row.get("answer") not in VERSUS or not said(row.get("why"), 20):', 'if False:'), ('wrong += card_problems(record, today)', 'pass'), ('    wrong += card_problems(record, today)\n    if record.get("decision")', '    if record.get("decision")'),
 ('if v["decision"] == "WORTH IT" and v["answer"] in', 'if False and v["answer"] in'), ('    if twin:', '    if False:'), ('if not ok or d["seal"] != seal(d):', 'if not ok:'), ('if before and before["decision"] not in SHORT:', 'if False:'), ('if record.get("decision") not in SHORT:', 'if False:'),
 ('c["area"] == record["area"] and', 'True and'), ('if row.get("state") not in STATES or not said(row.get("note"), 15):', 'if False:'), ('elif row["state"] == "done" and not sourced(row.get("source")):', 'elif False:'), ('unchecked.append(name)', 'pass'),
 ('if a.get("answer") not in ("real", "harmless") or not said(a.get("why"), 15):', 'if False:'), ('            if shown is None:', '            if False:'), ('elif not link(w.get("source")) and files.find(w.get("source", ""), w["quote"]) is None:', 'elif False:'),
 ('if hits and all(COMMENT.match(l) for l in hits):', 'if False:'), ('if code and not (checks', 'if False and not (checks'), ('if own(proof["url"], record, words(proof["who"], 80)):', 'if False:'), ('and who.strip().lower() != owner', ''), ('if plain["gain"] == "unknown":', 'if False:'),
 ('elif measured and not said(proof.get("hardware"), 4):', 'elif False:'), ('    if total < 3:', '    if False:'), ('if SAFE.search(everything):', 'if False:'), ('if digest != found["files_hash"] or found["rules"] != rules_version():', 'if False:'),
 ('if record["tool"].lower() != (found["repo"]', 'if False and record["tool"].lower() != (found["repo"]'), ('if wanted == 0 and danger != BAD:', 'if False:'), ('call = CALLS[min(wanted, best)]', 'call = CALLS[wanted]'), ('if found and not found["packages"].startswith("ok"):', 'if False:'), ('cap(0, "it is dangerous")', 'pass'),
 ('cap(1, "its main', 'str("'), ('cap(1, "the plain', 'str("'), ('cap(2, "nobody independent', 'str("'), ('cap(2, "the gain', 'str("'), ('cap(2, f"it needs more', 'str(f"'), ('cap(2, "the danger', 'str("'), ('cap(2, "important checks could not be done: " +', 'str("" +'),
 ('if site in SHARED else site', 'if False else site'), ('or parse_repo(origin).lower() != repo.lower()', ''), ('path.lstat().st_mode', 'path.stat().st_mode'), ('    if "better" not in changes:', '    if False:'), ('["change"] == "worse":\n        cap', '["change"] == "xx":\n        cap'), ('if record["maturity"] == "research":', 'if False:'), ('if record["applies_to"] == "other models only" and', 'if False and')]] + [("base.py", a, b) for a, b in [
 ('d.get("seal") != g.seal(d)', 'False'), ('state = STATES[best]', 'pass'), ('and not g.own(e["url"], fake, e["who"])', ''), ('if before and not said(r.get("changed"), 15):', 'if False:'), ('if number_claim and not said(e.get("setup"), 4):', 'if False:'), ('any(host == o or host.endswith("." + o) for o in g.OFFICIAL)', 'True'),
 ('if not evidence:', 'if False:'), ('len(words(r.get("what"), 5000)) > 600:', 'False:'), ('if state != "experimental" and (not steps or not limits):', 'if False:'), ('if replaces and state == "experimental":', 'if False:'), ('for n in missing(r.get("projects") or [], data, "projects"):', 'for n in []:'), ('for n in missing(replaces, data, "knowledge"):', 'for n in []:'),
 ('if g.SAFE.search(everything):', 'if False:'), ('elif part == "news" and when < today - timedelta(days=RECENT):', 'elif False:'), ('or missing(stored, data, *where):', 'or False:'), ('if not stored and part != "news" or', 'if'),
 ('or i.get("label") not in LABELS', ''), ('or len(words(n["text"], 5000)) > 250', ''), ('if low(r.get("part")) not in data["part"]:', 'if False:'), ('if not proven:', 'if False:'),
 ('in STATES[1:]]', 'in STATES]'), ('if night and r.get("state") != "recommended":', 'if False:'), ('if night and before and before["state"] != "recommended":', 'if False:'), ('elif r["state"] != "recommended" and not said(r.get("reason"), 10):', 'elif False:'),
 ('if r.get("state") == "done" and (not before or before["state"] not in ("approved", "done")):', 'if False:'), ('if not steps:', 'if False:'),
 ('if i.get("action") not in ACTIONS:', 'if False:'), ('parts[part].sort(', '(lambda **k: 0)('), ('or start and end < start', 'or False'), ('if a.get("kind") == "deadline" and not a.get("until"):', 'if False:'), ('or len(words(a["text"], 5000)) > 300', 'or False'), ('if a.get("kind") not in ALERTS or', 'if'), ('if not lines(searches.get(part), 5):', 'if False:'), ('if len(leading) < 3:', 'if False:'), ('for n in missing(leading, data, "projects", "knowledge"):', 'for n in []:'),
 ('if page(item.get("source")) in now:', 'if False:'), ('return same or next(', 'return next('), ('elif not said(item.get("new"), 25):', 'elif False:'), ('elif name.startswith("news") and', 'elif False and'), (' or alike(i, item)', ''), ('{low(x) for x in i["stored"]} & {low(x) for x in item.get("stored") or []} or ', ''), ('if page(a.get("source")) in sent:', 'if False:'), ('fresh(f"footnotes.{number}", n)', 'pass'), ('if MEASURED.search(str(r.get("what"))):', 'if False:'), ('if i.get("label") == "official" and', 'if False and'), ('if low(r.get("title")) in gone(data) and', 'if False and'), ('elif proven(better, data) < max([1, *(proven(n, data) for n in names)]):', 'elif False:'), ('max([1, *(proven(n, data) for n in names)])', '1'), ('max([1, *(proven(n, data) for n in names)])', 'max(proven(n, data) for n in names)'), ('if u["state"] in ("recommended", "approved") and', 'if False and'), ('or low(better) in {low(n) for n in names}', 'or False'), ('if not kept:', 'if False:'), ('k["kind"] != "fact" and', '')]]

CASES += [("base.py", a, b) for a, b in [
 ('if any(g.same(n, [card]) for n in named):', 'if False:'), ('return "scrapped" if g.plain_name(card["tool"]) in beaten else "implement"', 'return "implement"'),
 ('for n in missing(names, data, "projects")]', 'for n in []]')]]
CASES += [("base.py", a, b) for a, b in [
 ('if r.get("topic") not in g.AREAS or r.get("read") not in READ:', 'if r.get("topic") not in g.AREAS:'), ('if len(results) < 3:', 'if False:'), (' and said(x.get("where"), 3)]', ']'), ('if len(limits) < 2 or not use:', 'if False:'), (' or not any(proven(x, data) >= 1 for x in backs)', ''), ('if low(r.get("title")) in data["paper"] and', 'if False and'), ('if not said(r.get("missing"), 5):', 'if False:')]]
CASES += [("guard.py", a, b) for a, b in [
 ('if not said(m.get("name"), 2) or m.get("kind") not in MAKERS or not said(m.get("why"), 10):', 'if False:'), ('or not said(m.get("why"), 10):', ':'), ('or t.get("how") not in TRUST or', ' or'), ('elif t["who"].lower().strip() == str(m.get("name")).lower().strip():', 'elif False:'), ('wrong = maker_problems(record) + (app', 'wrong = [] + (app'), ('    if entry.get("seal") != seal(entry):', '    if False:')]]
CASES += [("base.py", a, b) for a, b in [
 ('g.effect_problems(r) + g.maker_problems(r)', 'g.effect_problems(r)'), ('wrong += g.maker_problems(i, f"{name}: ")', 'pass'), ('    wrong += g.maker_problems(r)\n', '    pass\n'), ('if not said(a.get("from"), 2):', 'if False:')]]
CASES += [("keep.py", a, b) for a, b in [
 ('if left or wrong:', 'if wrong:')]]
CASES += [("keep.py", a, b) for a, b in [
 ('{base.low(x) for x in d["supports"]} <= names', '{base.low(x) for x in d["supports"]} & names'), ('if re.fullmatch(r"https://[a-z0-9.-]+/[A-Za-z0-9._/-]+", x["pdf"]):', 'if True:')]]
CASES += [("keep.py", a, b) for a, b in [
 ('<= names and', '& names and'), ('briefs[i] = g.sealed(short)', 'briefs[i] = short'), ('d["tool"] in cards or', 'False or')]]

CASES += [("guard.py", a, b) for a, b in [
 ('(inspect.getsource(f) for f in (_judge, own, rivals))', '(inspect.getsource(f) for f in (judge,))'), ('danger = BAD if level == 2 else OPEN if gaps else WARN if level else CLEAR', 'danger = BAD if level == 2 else WARN if level else OPEN if gaps else CLEAR'),
 ('if explained and record["standing"] not in FIRM:', 'if False:'), ('and record["area"] not in RUNS_OTHERS:', 'and True:'), ('elif before and not said(record.get("again_because"), 15):', 'elif False:'), ('    if suggested(record, before):\n', '    if False:\n'), ('or bool(before and before.get("suggested"))', ''),
 ('"cautions": result["danger_reasons"][:6]', '"cautions": []')]]
CASES += [("base.py", a, b) for a, b in [
 ('if twin := next((i for i in here if alike(i, item)), None):', 'if False:'), (' + b.get("dangers", []) + b["footnotes"]]', ' + b["footnotes"]]'), ('        fresh(name, x)\n', '        pass\n'), ('if not rows(r.get("do")) and not said(nothing.get("do"), 20):', 'if False:'),
 ('if len(rows(r.get("do"))) > 3:', 'if False:'), ('and proven(n, data) >= 1 or (c :=', 'or (c :='), ('and c["decision"] == "WORTH IT" for n in rests):', 'for n in rests):'), ('if re.search(rf"\\b{re.escape(w)}s?\\b", shown) and', 'if False and'),
 ('if change.get("effect") not in EFFECTS or not said(change.get("seen"), 20):', 'if False:'), ('    if empty:\n', '    if False:\n')]]
CASES += [("paste.py", a, b) for a, b in [
 ('if line.rstrip().endswith(":") and not ADDRESS.search(line):', 'if False:'), ('if not NOT_A_REPO.match(r)', 'if True'), ('out.setdefault(g.plain_name(name), (name, kind))', 'out.setdefault(name, (name, kind))'), ('if not card.get("suggested"):', 'if True:'), ('elif base.low(name) in gone:', 'elif False:')]]
CASES += [("base.py", a, b) for a, b in [
 ('and a["until"] >= today.isoformat()})', '})'), ('and k["state"] in STATES[1:] and k["kind"] != "fact" and low(k["title"]) not in old)', ')'),
 ('if status(c, data) in ("using", "implement")]', 'if status(c, data) != "scrapped"]'), ('if not data["projects"] or not data["knowledge"] else []', 'if False else []'), ('sorted((u for u in data["upgrade"].values() if u["state"] == "recommended"), key=lambda u: low(u["title"]))', '[u for u in data["upgrade"].values() if u["state"] == "recommended"]'),
 ('if status(c, data) == "using" and c["decision"] != "WORTH IT"]', 'if status(c, data) == "using"]'), ('if x.get("until") and not day(x["until"]):', 'if False:'), ('for a in sent if a["until"] and page', 'for a in [] if a["until"] and page')]]
CASES += [("paste.py", a, b) for a, b in [('groups["KNOWN" if note else "PAPER"]', 'groups["PAPER"]')]]
CASES += [("base.py", a, b) for a, b in [('    if not data["part"]:\n', '    if False:\n')]]
CASES += [("keep.py", a, b) for a, b in [('if where == "mine")', 'if True)'), ('.replace("<", "\\\\u003c")', '')]]
CASES += [("__main__.py", a, b) for a, b in [('if kind in base.PRIVATE else', 'if False else')]]
CASES += [("checks.py", a, b) for a, b in [('_own.get("vram_gb", 12)', '12')]]
CASES += [("guard.py", a, b) for a, b in [
 ('if (kind == "skill") != ("skill" in found):', 'if False:'), ('if kind == "skill" and record["standing"] in FIRM and', 'if False and'), ('t["who"].lower().strip() for t in record.get("trusted")', 't["who"] for t in record.get("trusted")'), ('if kind == "skill" and found["skill"]["problems"]:', 'if False:'),
 ('if not part.is_relative_to(root) or not part.is_dir():', 'if not part.is_dir():'), ('if main is None or not main.text:', 'if False:'), ('if path and facts.get("license") == "none found":', 'if False:'), ('if record.get("origin") not in ORIGINS:', 'if False:'), ('.split("/") if p.strip()]) != 3:', '.split("/") if p.strip()]) < 0:'), ('elif place and place != name:', 'elif False:'), ('if not 1 <= len(about) <= 1024:', 'if False:'), ('> 500:', '> 5000:')]]
CASES += [("base.py", a, b) for a, b in [('if card and (right := g.SORTS.get(card.get("kind"), "projects")) != part:', 'if False:'), ('and status(c, data) in ("using", "implement", "between") for c in skills)', 'for c in skills)')]]
CASES += [("guard.py", a, b) for a, b in [
 ('if record.get("kind") == "app" else [])', 'if False else [])'), ('or free.get("card") not in ("yes", "no", "unknown")', ''), ('if not looked or not today - timedelta(days=FREE_AGAIN) <= looked <= today:', 'if not looked:'), ('elif link(record.get("link")) and own(p["url"], fake, p["who"]):', 'elif False:'), ('need = 2 if', 'need = 1 if'), ('or len(set(proof.values())) < need:', 'or False:'), ('if a.get("reach") == "upcoming" and started', 'if False and started'), ('if not started or int(started[1]) > today.year:', 'if False:')]]
CASES += [("base.py", a, b) for a, b in [('if good and not first and not said(r.get("library_unused"), 25):', 'if False:'), ('        if low(n) not in data["source"]:\n', '        if False:\n'), ('if c["decision"] not in ("SKIP", "AVOID", "PASSED") and', 'if')]]
CASES += [("library.py", a, b) for a, b in [
 ('if "/" in here or here in SHARED:', 'if here in SHARED:'), ('or host.endswith("." + here)', 'or host.endswith(here)'), ('or covers(r, c["compared_with"])', ''), ('or not covers(r, c["page"])', ''), ('if old and old["result"] == "wrong" and', 'if False and'), ('    if twin:', '    if False:'), ('for c in (before or {}).get("checks", [])', 'for c in []'), ('for p in (before or {}).get("pages", [])', 'for p in []'),
 ('right, bad = {place(c["page"])', 'right, bad = {c["says"]'), ('bad and len(bad) >= len(right)', 'False'), ('len(right) >= 2 and', 'len(right) >= 1 and'), ('and len(bad) * 4 <= len(right)', ''), ('elif r["kind"] == "directory":', 'elif False:'), ('== "official" and pages and not bad', '== "official"'), ('or read > today', ''), ('if s["state"] in STATES[:2]', 'if True'), ('old = s and', 'old = False and')]]
CASES += [("base.py", a, b) for a, b in [
 ('if not said(r.get("reuse"), 25):', 'if False:'), ('if DATED.search(', 'if False and DATED.search('), ('wrong += long("what", r.get("what"), 350)', 'wrong += []'), ('+ many("limits", r.get("limits"), 3, 140)', ''), ('if len(rows(r.get("evidence"))) > 3:', 'if False:'), ('if len(some) > count else []', 'if False else []'), ('if set(empty) != set(named):', 'if False:'),
 ('if size > BRIEF_WORDS:', 'if False:'), ('for k, most in ITEM.items():', 'for k, most in []:'), ('> 260 or len(words(x["do"], 5000)) > 170', '> 2600'), ('for b in briefs[1:]:', 'for b in briefs:'), ('        if b.get("short"):\n', '        if False:\n'), ('reverse=True)[7:]]', 'reverse=True)[6:]]'), ('"alerts": b.get("alerts", []), "dangers"', '"alerts": [], "dangers"')]]
CASES += [("guard.py", a, b) for a, b in [('elif len(record[side]) > 4:', 'elif False:'), ('for w in long(f"{side}.{n}", v, 160)]', 'for w in []]'), ('wrong += long("what", record.get("what"), 320)', 'wrong += []'), ('+ long("reason", record.get("reason"), 260)', '')]]

def one(case):
    name, old, new = case
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); shutil.copytree(home / "helios", t / "helios", ignore=shutil.ignore_patterns("__pycache__")); shutil.copytree(home / "tests", t / "tests", ignore=shutil.ignore_patterns("__pycache__"))
        f = t / "helios" / name; s = f.read_text()
        if old not in s: return case, "NOT FOUND"
        f.write_text(s.replace(old, new, 1))
        return case, "missed" if subprocess.run([sys.executable, "-B", "-m", "pytest", "-xq", "-p", "no:cacheprovider", str(t / "tests/test_guard.py"), str(t / "tests/test_base.py")], capture_output=True).returncode == 0 else ""
with ThreadPoolExecutor(2) as pool: done = list(pool.map(one, CASES))
for c, r in done:
    if r: print(r, c[0], c[1][:90])
print(sum(not r for _, r in done), "of", len(done), "noticed")
