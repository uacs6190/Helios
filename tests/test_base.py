import copy, json, sys
from datetime import date
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[1]))
from scout import base as b, guard as g, __main__ as cli
from test_guard import EFFECT, card, wrap
DAY = date(2001, 1, 20)

def know(**k):
    r = {"title": "Check quotes with code", "topic": "reliability", "kind": "practice", "what": "Every quote an AI gives is searched for in the source by a small program.",
         "why_it_works": "A program cannot be talked into seeing a quote.", "how_to_use": ["search the exact words in the source"], "limits": ["does not prove the meaning"],
         "source": "https://paper.example.org/1", "published": "2001-01-10", "own_places": ["paper.example.org"], "evidence": [
            {"says": "invented quotes are common", "quote": "many quotes were invented", "url": "https://blog.example.com/a", "who": "ann", "kind": "independent", "setup": ""}],
         "used_by": [], **{"effect": EFFECT(quality="better"), "applies_to": "any model"}, "state": "tested", "projects": [], "replaces": [], "changed": "", "would_change": "a counter example"}
    r.update(k); return r
OTHER = {"says": "it was confirmed again", "quote": "we saw the same thing", "url": "https://lab.example.net/b", "who": "bob", "kind": "independent", "setup": ""}
USER = [{"who": "a known team", "url": "https://team.example.com/x"}]
PART = {"part": "Main assistant", "uses": "a large model", "purpose": "does the work", "weak": []}
def db(*entries): return b.read(wrap(*entries))
def full():
    k = b.knowledge(know(), db(), DAY); return k, b.part(PART, db(), DAY), card("x/y"), card("w/z", "WATCH")
def item(**k):
    return dict({"headline": "A new way to check quotes", "topic": "reliability", "what": "A group published a way to check every quote with code.", "matters": "It removes one kind of mistake.",
                 "for_us": "We can add it to our reviews.", "label": "confirmed", "source": "https://paper.example.org/1", "published": "2001-01-15", "action": "use", "stored": ["Check quotes with code"]}, **k)
WHY = "The usual places were searched, and nothing new was good enough for us."
def told(**k): return item(**dict({"source": "https://github.com/x/y", "stored": ["x/y"]}, **k))
def news(**k): return dict({"date": "2001-01-20", "title": "Quotes and tools", "summary": "One useful finding this week, and nothing else that changes our work.", "news": [item()], "research": [], "projects": [], "nothing": {"research": WHY, "projects": WHY}, "alerts": [], "footnotes": [], "learn": "", "changes": []}, **k)
def up(**k):
    return dict({"title": "Check quotes in reviews", "based_on": ["Check quotes with code"], "part": "Main assistant", "now": "quotes are trusted", "after": "quotes are searched", "why": "it removes invented quotes",
                 "steps": ["add the search step"], "effort": "hours", "risk": "small", "undo": "remove the step", "measure": "count invented quotes", "effect": EFFECT(quality="better"), "applies_to": "any model", "state": "recommended", "reason": ""}, **k)
def no(call, text):
    with pytest.raises(g.Refused) as e: call()
    assert text in str(e.value), str(e.value)

@pytest.mark.parametrize("more,wanted,got", [
    ({}, "established", "tested"), ({"evidence": []}, "tested", None), ({"used_by": USER}, "established", "in use"),
    ({"used_by": USER, "evidence": [know()["evidence"][0], OTHER]}, "established", "established"), ({"evidence": [know()["evidence"][0], OTHER]}, "established", "tested"),
    ({"evidence": [dict(OTHER, url="https://paper.example.org/2")]}, "tested", "experimental"), ({"evidence": [dict(OTHER, kind="official")]}, "tested", "experimental"),
    ({"evidence": [dict(OTHER, kind="official", url="https://owasp.org/x")], "used_by": USER}, "established", "in use"), ({"evidence": [dict(OTHER, kind="official")], "used_by": USER}, "established", "experimental"), ({}, "experimental", "experimental")])
def test_the_state_never_exceeds_the_evidence(more, wanted, got):
    r = know(state=wanted, **more)
    if got is None: no(lambda: b.knowledge(r, db(), DAY), "evidence")
    else: assert b.knowledge(r, db(), DAY)["state"] == got

def test_two_papers_on_one_site_have_different_authors():
    other = dict(know()["evidence"][0], url="https://arxiv.org/abs/2")
    r = know(source="https://arxiv.org/abs/1", own_places=[], evidence=[other]); assert b.knowledge(r, db(), DAY)["state"] == "tested"
    same = know(source="https://arxiv.org/abs/1", own_places=[], evidence=[dict(other, url="https://arxiv.org/abs/1")]); assert b.knowledge(same, db(), DAY)["state"] == "experimental"

def test_knowledge_refusals():
    k, *_ = full()
    for change, text in (({"effect": {}}, "effect.speed"), ({"applies_to": "x"}, "applies_to"), ({"published": "2001-02-01"}, "real date"), ({"source": "http://x.y"}, "https"), ({"how_to_use": []}, "how_to_use"),
                         ({"projects": ["no/such"]}, "projects database"), ({"replaces": ["Nothing"]}, "knowledge database"), ({"what": "It is safe to use for everything you have."}, "never call anything safe"),
                         ({"state": "experimental", "what": "long words " * 80}, "footnote"), ({"evidence": [dict(OTHER, says="it is 3x faster")]}, "setup")):
        no(lambda: b.knowledge(know(**change), db(), DAY), text)
    no(lambda: b.knowledge(know(), db(k), DAY), "changed")
    assert b.knowledge(know(changed="a second test was published"), db(k), DAY)["state"] == "tested"
    no(lambda: b.knowledge(know(title="Newer way", state="experimental", replaces=["Check quotes with code"]), db(k), DAY), "cannot replace")

def test_links_go_both_ways():
    _, p, c, w = full()
    k = b.knowledge(know(projects=["x/y"]), db(c), DAY); n = b.brief(news(), db(k, c), DAY); u = b.upgrade(up(), db(k, p, c), DAY)
    text = wrap(k, p, c, w, n, u)
    for words in (["x/y"], ["check quotes"]):
        found = b.find(text, words)
        for part in ("KNOWLEDGE", "UPGRADE", "BRIEF") + (("does: Check quotes",) if words == ["x/y"] else ()): assert part in b.find(text, ["quotes"]) or part in found
    assert "does: Check quotes with code" in b.find(text, ["x/y"]) and "projects: x/y" in b.find(text, ["quotes"])
    view = b.overview(text, DAY)
    for part in ("Main assistant: a large model", "recommended: Check quotes", "Check quotes with code: tested", "BASELINE STILL MISSING", "x/y: WORTH IT", "2001-01-20 Quotes"): assert part in view
    assert "PROBLEM" not in view and b.find(text, ["zzz"]).startswith("Nothing")

def test_replaced_knowledge_is_marked():
    k, *_ = full(); new = b.knowledge(know(title="Newer way", replaces=["Check quotes with code"]), db(k), DAY)
    assert "[replaced by Newer way]" in b.overview(wrap(k, new), DAY)

def test_the_brief_is_tied_to_the_databases():
    k, p, c, w = full(); d = db(k, p, c, w)
    assert b.brief(news(), d, DAY)
    for change, text in ((dict(stored=[]), "store it"), (dict(stored=["not there"]), "store it"), (dict(published="2000-12-01"), "not news"), (dict(published="2001-01-25"), "real date"),
                         (dict(label="unproven"), "footnotes"), (dict(source="x"), "https"), (dict(for_us=""), "for_us"), (dict(action="ignore"), "action")):
        no(lambda: b.brief(news(news=[item(**change)]), d, DAY), text)
    old = b.brief(news(date="2001-01-17"), d, DAY); no(lambda: b.brief(news(), db(k, p, c, w, old), DAY), "earlier brief")
    no(lambda: b.brief(news(footnotes=[{"text": "x" * 700, "source": "https://a.example.com", "stored": ["x/y"]}]), d, DAY), "few sentences")
    no(lambda: b.brief(news(footnotes=[{"text": "An early result that may matter later.", "source": "https://a.example.com", "stored": ["nope"]}]), d, DAY), "database first")

def test_a_brief_has_news_research_and_projects():
    k, p, c, w = full(); d = db(k, p, c, w)
    for part in b.SECTIONS: no(lambda: b.brief(news(**{"news": [], "nothing": {x: WHY for x in b.SECTIONS if x != part}}), d, DAY), f"{part}: empty")
    old = dict(published="1999-01-01"); assert b.brief(news(research=[item(**old, source="https://paper.example.org/2")], projects=[told(**old)]), d, DAY)["projects"][0]["verdict"] == "WORTH IT"
    no(lambda: b.brief(news(research=[told()]), d, DAY), "research.1: store it in the knowledge"); no(lambda: b.brief(news(projects=[item()]), d, DAY), "projects.1: store it in the projects")

def test_items_are_grouped_by_domain():
    d = db(*full()); mixed = [item(topic=t, source=f"https://a.example.com/{n}") for n, t in enumerate(("security", "models", "security", "agents"))]
    assert [i["topic"] for i in b.brief(news(news=mixed), d, DAY)["news"]] == ["models", "agents", "security", "security"]

def test_alerts_are_short_and_still_valid():
    d = db(*full()); a = {"kind": "offer", "text": "Twice the usage for a short time, a good moment for heavy work.", "until": "2001-01-31", "source": "https://a.example.com"}
    assert b.brief(news(alerts=[a]), d, DAY)["alerts"] == [a] and b.brief(news(alerts=[dict(a, kind="change", until="")]), d, DAY)
    for change, text in ((dict(until="2001-01-19"), "not over yet"), (dict(until="soon"), "real date"), (dict(kind="deadline", until=""), "last day"), (dict(text="x" * 301), "one or two sentences"), (dict(kind="news"), "from the list"), (dict(source=""), "https")):
        no(lambda: b.brief(news(alerts=[dict(a, **change)]), d, DAY), text)

def test_a_run_covers_all_three_kinds_and_the_leaders():
    data = full(); d = db(*data); r = {"night": "2001-01-20", "area": "reliability", "leading": ["x/y", "w/z", "Check quotes with code"], "searches": {"news": ["news of the week"], "research": ["papers on quotes"], "projects": ["most used tools"]}}
    done = b.night(r, d, DAY); assert "projects: most used tools" in b.overview(wrap(*data, done), DAY)
    for part in b.SECTIONS: no(lambda: b.night(dict(r, searches=dict(r["searches"], **{part: []})), d, DAY), f"searches.{part}")
    no(lambda: b.night(dict(r, leading=["x/y"]), d, DAY), "at least three"); no(lambda: b.night(dict(r, leading=["x/y", "w/z", "famous/one"]), d, DAY), "in no database"); no(lambda: b.night(dict(r, night="x"), d, DAY), "night and area")
    changed = dict(done, area="other things"); assert "most used tools" not in g.history(wrap(changed), DAY) and b.overview(wrap(changed), DAY).startswith("PROBLEM")

def test_the_page_knows_every_domain():
    page = Path(__file__).parents[1] / "page/index.html"
    if page.exists():
        known = page.read_text(encoding="utf-8").split("const AREAS={")[1].split("};")[0]
        assert [k.strip('"') for k in __import__("re").findall(r'(?:^|,)("?[a-z-]+"?):"', known)] == list(g.AREAS)

def test_upgrades_need_proof_and_a_decision():
    k, p, c, w = full(); d = db(k, p, c, w); weak = b.knowledge(know(title="Early idea", state="experimental"), db(), DAY)
    assert b.upgrade(up(), d, DAY, night=True)["state"] == "recommended" and b.upgrade(up(based_on=["x/y"]), d, DAY)
    for change, text in ((dict(based_on=[]), "based_on"), (dict(based_on=["w/z"]), "WORTH IT or tested"), (dict(part="Something else"), "part"), (dict(steps=[]), "steps"), (dict(undo=""), "undo"),
                         (dict(state="approved"), "reason"), (dict(state="done", reason="it was built in"), "only an approved")):
        no(lambda: b.upgrade(up(**change), d, DAY), text)
    no(lambda: b.upgrade(up(based_on=["Early idea"]), db(weak, p), DAY), "WORTH IT or tested")
    no(lambda: b.upgrade(up(state="approved", reason="decided in a talk"), d, DAY, night=True), "only recommend")
    yes = b.upgrade(up(state="approved", reason="decided in a talk"), d, DAY); d2 = db(k, p, c, w, yes)
    no(lambda: b.upgrade(up(), d2, DAY, night=True), "already decided"); assert b.upgrade(up(state="done", reason="built and measured"), d2, DAY)["state"] == "done"

def test_changed_entries_are_reported():
    k, *_ = full(); bad = dict(k, state="established"); view = b.overview(wrap(bad), DAY); assert view.startswith("PROBLEM") and "Check quotes" not in view.split("KNOWLEDGE,")[1]
    assert b.overview(wrap({"entry": "nonsense"}), DAY).startswith("PROBLEM")

def test_the_newest_version_counts():
    k, *_ = full(); new = b.knowledge(know(changed="tested by more people", what="A newer description of how quotes are searched by a program."), db(k), DAY)
    assert db(k, new)["knowledge"]["check quotes with code"]["what"].startswith("A newer")

def test_command_line(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path); k, p, c, w = full(); Path("db.txt").write_text(wrap(k, p, c, w))
    go = lambda *a: (cli.run(list(a)), capsys.readouterr().out)
    assert go("overview", "db.txt")[0] == 0 and "x/y" in go("find", "db.txt", "x/y")[1] and "KNOWN" in go("known", "db.txt", "x/y")[1]
    for kind in ("code", "service", "method", "card", *b.FORMS): assert json.loads(go("form", kind)[1])
    Path("k.json").write_text(json.dumps(know(title="Another practice", state="established")))
    assert "lowered from established" in go("save", "knowledge", "k.json", "db.txt")[1] and g.seal(json.loads(Path("k.json").read_text())) == json.loads(Path("k.json").read_text())["seal"]
    Path("u.json").write_text(json.dumps(up(state="approved", reason="decided in a talk"))); monkeypatch.setattr(sys, "argv", ["scout", "save", "upgrade", "u.json", "db.txt", "--night"])
    assert cli.main() == 1 and "REFUSED" in capsys.readouterr().out
    Path("bad.json").write_text("[1,2]"); monkeypatch.setattr(sys, "argv", ["scout", "save", "knowledge", "bad.json", "db.txt"]); assert cli.main() == 1

def test_new_measures_limit_a_verdict():
    from test_guard import good
    def call(**k): x = good("method"); x.update(k); return g.judge(x, today=DAY)["call"]
    assert call() == "WORTH IT" and call(effect=EFFECT(speed="same")) == "SKIP" and call(effect=EFFECT(speed="same", ease="unknown")) == "WATCH"
    assert call(effect=EFFECT(quality="worse")) == "WATCH" and call(maturity="research") == "WATCH" and call(applies_to="other models only") == "WATCH"
    for k in ("effect", "maturity", "applies_to"): no(lambda: call(**{k: None}), k)
