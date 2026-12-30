import copy, json, sys
from datetime import date
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[1]))
from helios import base as b, guard as g, keep, library, __main__ as cli
from test_guard import APP, EFFECT, MAKER, card, wrap
DAY = date(2001, 1, 20)

def know(**k):
    r = {"title": "Check quotes with code", "topic": "reliability", "kind": "practice", "what": "Every quote an AI gives is searched for in the source by a small program.",
         "why_it_works": "A program cannot be talked into seeing a quote.", "reuse": "Looked up before any text with quotes is written, to add the search.", "how_to_use": ["search the exact words in the source"], "limits": ["does not prove the meaning"],
         "source": "https://paper.example.org/1", "published": "2001-01-10", "own_places": ["paper.example.org"], "evidence": [
            {"says": "invented quotes are common", "quote": "many quotes were invented", "url": "https://blog.example.com/a", "who": "ann", "kind": "independent", "setup": ""}],
         "used_by": [], **{"effect": EFFECT(quality="better"), "applies_to": "any model"}, "state": "tested", "projects": [], "replaces": [], "changed": "", "would_change": "a counter example", **MAKER}
    r.update(k); return r
OTHER = {"says": "it was confirmed again", "quote": "we saw the same thing", "url": "https://lab.example.net/b", "who": "bob", "kind": "independent", "setup": ""}
USER = [{"who": "a known team", "url": "https://team.example.com/x"}]
PART = {"part": "Main assistant", "uses": "a large model", "purpose": "does the work", "weak": []}
def db(*entries): return b.read(wrap(*entries))
def full():
    k = b.knowledge(know(), db(), DAY); return k, b.part(PART, db(), DAY), card("x/y"), card("w/z", "WATCH")
def item(**k):
    return dict({"headline": "A new way to check quotes", "topic": "reliability", "what": "A group published a way to check every quote with code.", "matters": "It removes one kind of mistake.",
                 "for_us": "We can add it to our reviews.", "label": "confirmed", "source": "https://paper.example.org/1", "published": "2001-01-15", "action": "use", "stored": ["Check quotes with code"], **MAKER}, **k)
WHY = "The usual places were searched, and nothing new was good enough for us."
OTHER_STORY = {"headline": "Paper boats that cross a lake", "what": "Children folded large boats and sailed them across still water."}
def told(**k): return item(**dict({"source": "https://github.com/x/y", "stored": ["x/y"], "headline": "Notes that sort themselves", "what": "This program puts every written page into the drawer where it belongs."}, **k))
NEW = "A second group has published a much larger test."
DO = {"what": "Search every quote with the small program.", "takes": "ten minutes", "gain": "No invented quote gets through.", "until": "", "rests_on": ["Check quotes with code"]}
CHANGE = {"effect": "better", "seen": "the run found two things that the last one missed"}
def news(**k):
    n = dict({"date": "2001-01-20", "title": "Quotes and tools", "summary": "One useful finding this week, and nothing else that changes our work.", "news": [item()], "research": [], "projects": [], "alerts": [], "footnotes": [], "learn": "", "changes": [], "do": [DO], "dangers": [], "terms": []}, **k)
    return {"empty": [p for p in b.SECTIONS if not n.get(p)], **n}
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
    view = b.overview(text)
    for part in ("Main assistant: a large model", "1. Check quotes in reviews?", "Check quotes with code: tested", "Search these gaps first", "x/y: WORTH IT", "2001-01-20 Quotes"): assert part in view
    assert "PROBLEM" not in view and b.find(text, ["zzz"]).startswith("Nothing")

def test_replaced_knowledge_is_marked():
    k, *_ = full(); new = b.knowledge(know(title="Newer way", replaces=["Check quotes with code"]), db(k), DAY)
    assert "[replaced by Newer way]" in b.overview(wrap(k, new))

def test_the_brief_is_tied_to_the_databases():
    k, p, c, w = full(); d = db(k, p, c, w)
    assert b.brief(news(), d, DAY)
    for change, text in ((dict(stored=["not there"]), "store it"), (dict(published="2000-12-01"), "not news"), (dict(published="2001-01-25"), "real date"),
                         (dict(label="unproven"), "footnotes"), (dict(source="x"), "https"), (dict(for_us=""), "for_us"), (dict(action="ignore"), "action")):
        no(lambda: b.brief(news(news=[item(**change)]), d, DAY), text)
    old = b.brief(news(date="2001-01-17"), d, DAY); no(lambda: b.brief(news(), db(k, p, c, w, old), DAY), "earlier brief")
    no(lambda: b.brief(news(footnotes=[{"text": "x" * 700, "source": "https://a.example.com", "stored": ["x/y"]}]), d, DAY), "one or two sentences")
    assert b.brief(news(news=[item(stored=[])]), d, DAY)["news"] and b.brief(news(footnotes=[{"text": "An early result that may matter later.", "source": "https://a.example.com"}]), d, DAY)      # news and early signs need no entry
    no(lambda: b.brief(news(research=[item(**OTHER_STORY, source="https://paper.example.org/2", stored=[])]), d, DAY), "store it")

def test_a_brief_has_news_research_and_projects():
    k, p, c, w = full(); d = db(k, p, c, w)
    for part in list(b.SECTIONS)[1:]: no(lambda: b.brief(news(empty=[x for x in list(b.SECTIONS)[1:] if x != part]), d, DAY), "empty: name exactly")
    no(lambda: b.brief(news(empty=list(b.SECTIONS)), d, DAY), "empty: name exactly"); assert "Searched, nothing good enough: research and papers, skills" in keep.readable(wrap(k, p, c, w, b.brief(news(), d, DAY)))
    old = dict(published="1999-01-01"); assert b.brief(news(research=[item(**old, **OTHER_STORY, source="https://paper.example.org/2")], projects=[told(**old)]), d, DAY)["projects"][0]["verdict"] == "WORTH IT"
    no(lambda: b.brief(news(research=[told()]), d, DAY), "research.1: store it in the knowledge"); no(lambda: b.brief(news(projects=[item()]), d, DAY), "projects.1: store it in the projects")

def test_items_are_grouped_by_domain():
    d = db(*full()); mixed = [item(topic=t, source=f"https://a.example.com/{n}", headline=f"Story number {n}", what=" ".join(f"word{n}{x}" for x in range(12))) for n, t in enumerate(("security", "models", "security", "agents"))]
    assert [i["topic"] for i in b.brief(news(news=mixed), d, DAY)["news"]] == ["models", "agents", "security", "security"]

def test_alerts_are_short_and_still_valid():
    d = db(*full()); a = {"kind": "offer", "text": "Twice the usage for a short time, a good moment for heavy work.", "until": "2001-01-31", "source": "https://a.example.com", "from": "a company"}
    assert b.brief(news(alerts=[a]), d, DAY)["alerts"] == [a] and b.brief(news(alerts=[dict(a, kind="change", until="")]), d, DAY)
    for change, text in ((dict(until="2001-01-19"), "not over yet"), (dict(until="soon"), "real date"), (dict(kind="deadline", until=""), "last day"), (dict(text="x" * 301), "one or two sentences"), (dict(kind="news"), "from the list"), (dict(source=""), "https"), (dict({"from": ""}), "from must name")):
        no(lambda: b.brief(news(alerts=[dict(a, **change)]), d, DAY), text)

def test_a_run_covers_every_kind_and_the_leaders():
    data = full(); d = db(*data); r = {"night": "2001-01-20", "area": "reliability", "leading": ["x/y", "w/z", "Check quotes with code"], "searches": {"news": ["news of the week"], "research": ["papers on quotes"], "skills": ["skills by their makers"], "apps": ["apps that people rely on"], "projects": ["most used tools"]}, "last_change": CHANGE}
    done = b.night(r, d, DAY); assert "projects: most used tools" in b.overview(wrap(*data, done))
    for part in b.SECTIONS: no(lambda: b.night(dict(r, searches=dict(r["searches"], **{part: []})), d, DAY), f"searches.{part}")
    no(lambda: b.night(dict(r, leading=["x/y"]), d, DAY), "at least three"); no(lambda: b.night(dict(r, leading=["x/y", "w/z", "famous/one"]), d, DAY), "in no database"); no(lambda: b.night(dict(r, night="x"), d, DAY), "night and area")
    for bad in ({}, dict(CHANGE, effect="great"), dict(CHANGE, seen="")): no(lambda: b.night(dict(r, last_change=bad), d, DAY), "last_change")
    changed = dict(done, area="other things"); assert "most used tools" not in g.history(wrap(changed), DAY) and b.overview(wrap(changed)).startswith("PROBLEM")

def sheet(**k):
    return dict({"title": "A study of quotes", "topic": "reliability", "authors": "ann and others", "link": "https://arxiv.org/abs/0101.00001", "pdf": "https://arxiv.org/pdf/0101.00001", "published": "2001-01-10", "version": "v1", "read": "main text",
                 "gist": "Programs find invented quotes that readers miss. The gain is large for long texts.", "question": "Do programs find more invented quotes?", "method": "Two groups checked the same hundred texts. One used a small program and the other one read by eye.",
                 "results": [{"found": f"Result number {n} of the study", "where": f"Table {n}"} for n in (1, 2, 3)], "limits": ["only one language", "only short texts"], "use": ["check quotes with code"], "terms": [{"word": "quote", "meaning": "the exact words of somebody"}],
                 "supports": ["Check quotes with code"], "missing": "the appendix", "changed": "", **MAKER}, **k)

def test_a_good_paper_is_read_once():
    k, *_ = full(); x = b.paper(sheet(), db(k), DAY); text = wrap(k, x)
    view = b.overview(text); assert "PAPERS, already read" in view and "Table 2" not in view and "Table 2" in b.papers(text, ["quotes"]) and "Table 2" not in b.papers(text) and "PAPER " in b.find(text, ["invented"]) and b.papers(text, ["zebra"]) == ""
    weak = b.knowledge(know(title="Early idea", state="experimental"), db(), DAY)
    for change, part in ((dict(read="abstract"), "abstract alone"), (dict(results=sheet()["results"][:2]), "at least three"), (dict(results=[{"found": "Result without its place"}] * 3), "at least three"), (dict(limits=["only one language"]), "two limits"), (dict(use=[]), "two limits"),
                         (dict(supports=[]), "proved useful"), (dict(supports=["not there"]), "proved useful"), (dict(supports=["Early idea"]), "proved useful"), (dict(pdf="x"), "https"), (dict(missing=""), "missing"), (dict(method="short"), "method")):
        no(lambda: b.paper(sheet(**change), db(k, weak), DAY), part)
    no(lambda: b.paper(sheet(), db(k, x), DAY), "has a note"); assert b.paper(sheet(changed="version two has more texts"), db(k, x), DAY)

def test_papers_go_with_the_entry_they_support():
    old, better, r = old_and_new(retired=["Check quotes with code"]); x = b.paper(sheet(), db(old), DAY); both = b.paper(sheet(title="Another study", supports=["Check quotes with code", "Newer way"]), db(old, better), DAY)
    assert len(keep.retire(r, wrap(old, better, x, both), DAY)[2]) == 2

def test_the_download_file_holds_only_addresses(tmp_path, monkeypatch):
    k, *_ = full(); bad = [b.paper(sheet(title=f"Bad paper number {n}", pdf=u), db(k), DAY) for n, u in enumerate(('https://a.example.com/x" & del *', "https://a.example.com/%TEMP%", "https://a.example.com/a?b=c&calc"))]
    file = keep.downloads(wrap(k, b.paper(sheet(title='A "good" & plain % study'), db(k), DAY), *bad)); assert file.count("curl.exe") == 1 and "A_good_plain_study.pdf" in file and "Bad" not in file and "%~dp0" in file and file.count("%") == 1
    monkeypatch.chdir(tmp_path); Path("db.txt").write_text(wrap(k, b.paper(sheet(), db(k), DAY))); assert cli.run(["local", "db.txt", "home"]) == 0 and "Table 3" in Path("home/papers.txt").read_text() and Path("home/download_papers.bat").exists() and cli.run(["paper", "db.txt", "quotes"]) == 0

def test_everything_names_its_maker(tmp_path, monkeypatch):
    k, p, c, w = full(); d = db(k, p, c, w); good = {"who": "Big Lab", "how": "uses it", "url": "https://lab.example.com/x"}
    bad = [dict(maker=None), dict(maker=dict(MAKER["maker"], kind="great")), dict(maker=dict(MAKER["maker"], why="")), dict(maker=dict(MAKER["maker"], name="")), dict(trusted=[dict(good, how="likes it")]), dict(trusted=[dict(good, url="x")]), dict(trusted=[dict(good, who="Ann")])]
    quick = dict(card("q/q", "WAITING"), decision="WAITING", why="It has to wait for a full review.")
    for change in bad:
        for call in (lambda: b.knowledge(know(**change), db(), DAY), lambda: b.brief(news(news=[item(**change)]), d, DAY), lambda: b.paper(sheet(**change), db(k), DAY), lambda: g.short_card(dict(quick, **change), [], DAY)): no(call, "maker" if "maker" in change else "trusted.1")
    assert b.knowledge(know(trusted=[good]), db(), DAY)["trusted"] == [good] and g.short_card(quick, [], DAY)["maker"]["name"] == "ann" and b.brief(news(), d, DAY)["news"][0]["maker"]["kind"] == "personal"
    old = g.sealed({x: v for x, v in c.items() if x not in ("maker", "trusted", "seal")}); assert "MAKER MISSING" in b.overview(wrap(k, old)) and "MAKER MISSING" not in b.overview(wrap(k, c)) and "made by: ann" in b.domain(wrap(k, c), "ai-memory")
    (new,) = keep.label({"X/Y": MAKER}, wrap(k, old)).values(); assert new["maker"] == MAKER["maker"] and new["seal"] == g.seal(new) and {x: new[x] for x in old if x != "seal"} == {x: old[x] for x in old if x != "seal"}
    no(lambda: keep.label({"x/y": {}}, wrap(k, old)), "maker"); no(lambda: keep.label({"no/no": MAKER}, wrap(k, old)), "no database"); no(lambda: keep.label({"x/y": MAKER}, wrap(k, dict(old, why="changed later"))), "was changed")

def test_a_project_has_one_status():
    using, new, watch, no_ = card("x/y"), card("n/n"), card("w/z", "WATCH"), card("p/p", "PASSED"); better = card("b/b", better_than=["n/o"]); old = card("n/o")
    p = b.part(dict(PART, projects=["x/y"]), db(using), DAY); d = db(using, new, watch, no_, better, old, p)
    assert [b.status(c, d) for c in (using, new, watch, no_, old)] == ["using", "implement", "between", "scrapped", "scrapped"] and "in use: x/y" in b.overview(wrap(using, p))
    no(lambda: b.part(dict(PART, projects=["not/there"]), db(using), DAY), "Store its card first")

def test_the_page_knows_every_domain():
    page = Path(__file__).parents[1] / "page/index.html"
    if page.exists():
        known = page.read_text(encoding="utf-8").split("const AREAS={")[1].split("};")[0]
        assert [k.strip('"') for k in __import__("re").findall(r'(?:^|,)("?[a-z-]+"?):"', known)] == list(g.AREAS)
        makers = page.read_text(encoding="utf-8").split("const MAKER={")[1].split("};")[0]
        assert all(f'"{m}":[' in makers or f"{m}:[" in makers for m in g.MAKERS)
        search = page.read_text(encoding="utf-8").split("const WORDS={")[1].split("};")[0]
        assert [k.strip('"') for k in __import__("re").findall(r'(?:^|,)("?[a-z-]+"?):"', search)] == list(g.AREAS)[:-1]

def test_nothing_is_told_twice():
    k, p, c, w = full(); k2 = b.knowledge(know(title="Another subject"), db(), DAY); d = db(k, k2, p, c, w, b.brief(news(date="2001-01-17", news=[item(published="2001-01-10")]), db(k, p, c, w), DAY))
    other = dict(headline="Smaller batteries for phones", what="A factory makes thin cells that hold more power than before.", source="https://z.example.com/1", stored=["Another subject"])
    assert b.brief(news(news=[item(**other)]), d, DAY)
    again = dict(other, stored=["Check quotes with code"]); no(lambda: b.brief(news(news=[item(**again)]), d, DAY), "already told on 2001-01-17")
    no(lambda: b.brief(news(news=[item(source="https://z.example.com/2", stored=["Another subject"])]), d, DAY), "already told")
    late = dict(published="2001-01-19"); assert b.brief(news(news=[item(**dict(again, **late), new=NEW)]), d, DAY); no(lambda: b.brief(news(news=[item(**again, new=NEW, published="2001-01-16")]), d, DAY), "so it is not news")
    assert b.brief(news(news=[item(**dict(other, source="https://z.example.com/9"))], research=[item(**dict(again, **OTHER_STORY), new=NEW, published="2001-01-16")]), d, DAY)
    no(lambda: b.brief(news(news=[item(**dict(other, source="https://z.example.com/9"))], research=[item(**dict(other, source="https://z.example.com/10"))]), d, DAY), "tells the same story")
    hidden = b.brief(news(date="2001-01-18", news=[item(source="https://z.example.com/8", published="2001-01-18", new=NEW)]), d, DAY)
    no(lambda: b.brief(news(news=[item(**dict(again, **late, source="http://www.paper.example.org/1/#top"), new=NEW)]), db(k, k2, p, c, w, *b.read(wrap(k))["brief"].values(), hidden, b.brief(news(date="2001-01-17", news=[item(published="2001-01-10")]), db(k, p, c, w), DAY)), DAY), "earlier brief")
    no(lambda: b.brief(news(news=[item(**other)], research=[item(**other)]), d, DAY), "already used in this brief")
    no(lambda: b.brief(news(news=[item(**other)], footnotes=[{"text": "An early result about quotes that may matter.", "source": "https://z.example.com/3", "stored": ["Check quotes with code"]}]), d, DAY), "footnotes.1: already told")
    a = {"kind": "change", "text": "A default changes and needs a look.", "until": "", "source": "https://a.example.com", "from": "a company"}
    sent = b.brief(news(date="2001-01-17", alerts=[a]), db(k, p, c, w), DAY); no(lambda: b.brief(news(news=[item(**other)], alerts=[a]), db(k, k2, p, c, w, sent), DAY), "already sent")

def test_facts_and_promises_are_kept_apart():
    fact = dict(kind="fact", state="established", what="The program can now start work when another program sends a message.", evidence=[dict(OTHER, kind="author", url="https://paper.example.org/2")])
    k = b.knowledge(know(**fact), db(), DAY); assert k["state"] == "established" and "reliability" in b.overview(wrap(k)).split("Search these gaps first")[1].split("\n")[0]
    no(lambda: b.knowledge(know(**dict(fact, what="The program is now 3x faster than all the other programs.")), db(), DAY), "no promise")
    d = db(*full()); assert b.brief(news(news=[item(label="official")]), d, DAY)
    no(lambda: b.brief(news(news=[item(label="official", what="The new version is 40% faster than the old one, says its maker.")]), d, DAY), "company claim, not official")

def old_and_new(**k):
    old, better = b.knowledge(know(), db(), DAY), b.knowledge(know(title="Newer way", source="https://new.example.com/1"), db(), DAY)
    return old, better, dict({"title": "Checking quotes by hand-made code", "topic": "reliability", "retired": ["Check quotes with code", "w/z"], "replaced_by": "Newer way", "why": "The newer way finds more and needs less work.",
                              "lessons": ["A check by a program cannot be talked into a mistake."]}, **k)

def test_old_entries_shrink_to_a_lesson():
    old, better, r = old_and_new(); _, p, c, w = full(); told_before = b.brief(news(date="2001-01-17", research=[item(**OTHER_STORY, source="https://m.example.com", stored=["Check quotes with code", "Newer way"])], projects=[told()]), db(old, better, p, c, w), DAY); text = wrap(old, better, p, c, w, told_before)
    kept, briefs, delete = keep.retire(r, text, DAY)
    assert len(delete) == 2 and {x.split("/")[0] for x in delete} == {"knowledge", "projects"} and kept["sources"] == [old["source"], w["link"]]
    (short,) = briefs.values(); assert short["news"][0]["replaced_by"] == "Newer way" and "what" not in short["news"][0] and short["projects"] == told_before["projects"] and short["research"] == told_before["research"] and g.seal(short) == short["seal"]
    after = wrap(better, p, c, short, kept); d = b.read(after); view = b.overview(after)
    assert not d["broken"] and "-> Newer way: A check by" in view and "Check quotes with code: tested" not in view and "REPLACED" in b.find(after, ["check quotes"]) and "replaced by Newer way" in g.were_known(after, ["w/z"])
    no(lambda: b.knowledge(know(), d, DAY), "was replaced by"); assert b.knowledge(know(changed="the newer way was withdrawn"), d, DAY)
    no(lambda: b.brief(news(news=[item(stored=["Newer way"])]), d, DAY), "earlier brief")

def test_only_something_proven_replaces():
    old, better, r = old_and_new(); _, p, c, w = full(); weak = b.knowledge(know(title="Newer way", state="experimental"), db(), DAY); strong = b.knowledge(know(used_by=USER, state="in use"), db(), DAY)
    ok = wrap(old, better, c, w); assert keep.retire(r, ok, DAY)
    for text in (wrap(old, weak, c, w), wrap(strong, better, c, w)): no(lambda: keep.retire(r, text, DAY), "New is not enough")
    for change, part in ((dict(retired=[]), "name the entries"), (dict(retired=["nothing here"]), "in no database"), (dict(replaced_by="nothing here"), "an entry that stays"), (dict(replaced_by="w/z"), "an entry that stays"), (dict(lessons=[]), "lessons"), (dict(topic="x"), "topic"), (dict(why=""), "why")):
        no(lambda: keep.retire(dict(r, **change), ok, DAY), part)
    no(lambda: keep.retire(r, wrap(old, better, p, c, w, b.upgrade(up(), db(old, p), DAY)), DAY), "Settle that first")

def test_the_local_copy_is_complete(tmp_path, monkeypatch, capsys):
    import sqlite3
    old, better, r = old_and_new(); _, p, c, w = full(); n = b.brief(news(projects=[told()]), db(old, p, c, w), DAY); text = wrap(old, better, p, c, w, n); monkeypatch.chdir(tmp_path); Path("db.txt").write_text(text); Path("r.json").write_text(json.dumps(r))
    assert cli.run(["local", "db.txt", "home"]) == 0 and cli.run(["local", "db.txt", "home"]) == 0
    con = sqlite3.connect("home/helios.db"); one = lambda q: con.execute(q).fetchone()[0]
    assert (one("select count(*) from items"), one("select count(*) from projects"), one("select count(*) from originals")) == (2, 2, 6) and one("select part from items where headline like '%Notes%' and part='projects'") == "projects"
    back = [json.loads(j) for (j,) in con.execute("select json from originals")]; assert b.overview(wrap(*back)) == b.overview(text)
    shown = Path("home/briefs.txt").read_text(); assert "\nRESEARCH" not in shown and "For us, use" in shown and "A new way to check quotes" in shown
    capsys.readouterr(); assert cli.run(["retire", "r.json", "db.txt", "out"]) == 0; said = capsys.readouterr().out; assert said.index("Store lesson.json") < said.index("delete") and Path("out/lesson.json").exists()
    with pytest.raises(SystemExit): sys.exit(cli.run(["save", "lesson", "r.json", "db.txt"]))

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
    k, *_ = full(); bad = dict(k, state="established"); view = b.overview(wrap(bad)); assert view.startswith("PROBLEM") and "Check quotes" not in view.split("KNOWLEDGE,")[1]
    assert b.overview(wrap({"entry": "nonsense"})).startswith("PROBLEM")

def test_the_newest_version_counts():
    k, *_ = full(); new = b.knowledge(know(changed="tested by more people", what="A newer description of how quotes are searched by a program."), db(k), DAY)
    assert db(k, new)["knowledge"]["check quotes with code"]["what"].startswith("A newer")

def test_the_newest_card_counts():
    old, new = card("x/y", "WATCH"), card("x/y", "WORTH IT"); d = db(old, new)
    assert [c["decision"] for c in d["projects"]] == ["WORTH IT"] and [c["decision"] for c in db(new, old)["projects"]] == ["WATCH"] and len(db(old, dict(new, why="changed"))["projects"]) == 1

def test_command_line(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path); k, p, c, w = full(); Path("db.txt").write_text(wrap(k, p, c, w))
    go = lambda *a: (cli.run(list(a)), capsys.readouterr().out)
    assert go("overview", "db.txt")[0] == 0 and "x/y" in go("find", "db.txt", "x/y")[1] and "KNOWN" in go("known", "db.txt", "x/y")[1]
    for kind in ("code", "service", "method", "card", *b.FORMS): assert json.loads(go("form", kind)[1])
    Path("k.json").write_text(json.dumps(know(title="Another practice", state="established")))
    assert "lowered from established" in go("save", "knowledge", "k.json", "db.txt")[1] and g.seal(json.loads(Path("k.json").read_text())) == json.loads(Path("k.json").read_text())["seal"]
    Path("u.json").write_text(json.dumps(up(state="approved", reason="decided in a talk"))); monkeypatch.setattr(sys, "argv", ["helios", "save", "upgrade", "u.json", "db.txt", "--night"])
    assert cli.main() == 1 and "REFUSED" in capsys.readouterr().out
    Path("bad.json").write_text("[1,2]"); monkeypatch.setattr(sys, "argv", ["helios", "save", "knowledge", "bad.json", "db.txt"]); assert cli.main() == 1

def test_new_measures_limit_a_verdict():
    from test_guard import good
    def call(**k): x = good("method"); x.update(k); return g.judge(x, today=DAY)["call"]
    assert call() == "WORTH IT" and call(effect=EFFECT(speed="same")) == "SKIP" and call(effect=EFFECT(speed="same", ease="unknown")) == "WATCH"
    assert call(effect=EFFECT(quality="worse")) == "WATCH" and call(maturity="research") == "WATCH" and call(applies_to="other models only") == "WATCH"
    for k in ("effect", "maturity", "applies_to"): no(lambda: call(**{k: None}), k)

def test_the_brief_opens_with_what_to_do_to_decide_and_to_avoid():
    k, p, c, w = full(); u = b.upgrade(up(), db(k, p, c), DAY); weak = b.knowledge(know(title="Early idea", state="experimental"), db(), DAY); d = db(k, p, c, w, u, weak)
    n = b.brief(news(), d, DAY); assert n["do"] == [DO] and "decide" not in n and "Check quotes in reviews" not in json.dumps(n)
    a = {"kind": "offer", "text": "Twice the usage for a short time.", "until": "2001-01-31", "source": "https://a.example.com/offer", "from": "a company"}
    assert b.brief(news(do=[dict(DO, rests_on=["https://a.example.com/offer"])], alerts=[a]), d, DAY)["do"][0]["until"] == "2001-01-31" and b.brief(news(do=[dict(DO, until="2001-01-25")]), d, DAY)["do"][0]["until"] == "2001-01-25" and b.brief(news(do=[dict(DO, rests_on=["x/y"])]), d, DAY)
    for bad in (["w/z"], ["Early idea"], [], ["https://a.example.com/offer"]): no(lambda: b.brief(news(do=[dict(DO, rests_on=bad)]), d, DAY), "rests_on")
    no(lambda: b.brief(news(do=[]), d, DAY), "do: name what"); no(lambda: b.brief(news(do=[DO] * 4), d, DAY), "three things"); no(lambda: b.brief(news(do=[dict(DO, takes="")]), d, DAY), "takes"); no(lambda: b.brief(news(do=[dict(DO, until="soon")]), d, DAY), "until must be")
    assert b.brief(news(do=[], nothing={"do": WHY}), d, DAY)["nothing"]["do"] == WHY
    x = {"headline": "A false copy of a tool", "text": "A copy of a known tool steals passwords when it starts.", "do": "Take the tool from its own page only.", "source": "https://s.example.com/1", "published": "2001-01-12", "from": "a security team", "stored": ["x/y"], "new": ""}
    n = b.brief(news(dangers=[x]), d, DAY); text = wrap(k, p, c, w, u, n); assert n["dangers"] == [dict(x, stored=[])] and "A false copy of a tool" in b.overview(text) and "A false copy" in b.find(text, ["false"])
    shown = keep.readable(text); assert shown.index("DO THIS") < shown.index("DANGER") < shown.index("NEWS") and "steals passwords" in shown
    for change in (dict(do=""), dict(source="x"), dict({"from": ""}), dict(published="2001-02-01"), dict(text="x" * 501)): no(lambda: b.brief(news(dangers=[dict(x, **change)]), d, DAY), "dangers.1")
    assert b.brief(news(dangers=[dict(x, stored=["no/no"])], do=[dict(DO, rests_on=[x["source"]])]), d, DAY); no(lambda: b.brief(news(dangers=[dict(x, source="https://paper.example.org/1")]), d, DAY), "already used"); no(lambda: b.brief(news(date="2001-01-21", dangers=[x]), b.read(text), DAY), "dangers.1: this source was already in an earlier brief")
    no(lambda: b.brief(news(alerts=[dict(a, kind="security")]), d, DAY), "from the list")

def test_the_brief_explains_its_words():
    d = db(*full()); hard = item(what="A group connected the checker to an MCP server and to several subagents.")
    no(lambda: b.brief(news(news=[hard]), d, DAY), "explain 'mcp'"); no(lambda: b.brief(news(news=[hard]), d, DAY), "explain 'subagent'"); no(lambda: b.brief(news(learn="A harness is what surrounds a model."), d, DAY), "explain 'harness'")
    terms = [{"word": "MCP server", "meaning": "a small program that gives an AI a tool"}, {"word": "subagent", "meaning": "a second AI that gets one part of the work"}]
    n = b.brief(news(news=[hard], terms=terms), d, DAY); assert n["terms"] == terms and "WORDS EXPLAINED" in keep.readable(wrap(*full(), n)); no(lambda: b.brief(news(news=[hard], terms=[dict(terms[0], meaning="")]), d, DAY), "explain 'mcp'")

def test_the_start_is_short_and_says_when_something_is_missing():
    k, p, c, w = full(); n = b.brief(news(), db(k, p, c, w), DAY); r = b.night({"night": "2001-01-20", "area": "reliability", "leading": ["x/y", "w/z", "Check quotes with code"], "searches": {"news": ["news of the week"], "research": ["papers on quotes"], "skills": ["skills by their makers"], "apps": ["apps that people rely on"], "projects": ["most used tools"]}, "last_change": CHANGE}, db(k, p, c, w), DAY)
    view = b.overview(wrap(k, p, c, w, n, r)); assert "INCOMPLETE" not in view and "limit:" not in view and "+ works" not in view and "limit:" in b.domain(wrap(k, p, c, w), "reliability") and "+ works" in b.domain(wrap(k, p, c, w), "ai-memory") and "x/y" not in b.domain(wrap(k, p, c, w), "reliability")
    for missing_ in ((p, c, n, r), (k, p, n, r), (k, p, c, r), (k, p, c, n)): assert b.overview(wrap(*missing_)).startswith("INCOMPLETE")
    assert "1 yes, 2 no\nnothing" in view
    many = [card(f"a/t{i}", "PASSED") for i in range(300)]; assert len(b.overview(wrap(k, p, *many)).split()) < len(b.overview(wrap(k, p, many[0])).split()) + 5

def test_a_pasted_list_becomes_work(tmp_path, monkeypatch, capsys):
    from helios import paste
    k, p, c, w = full(); old = b.lesson({"title": "An old way of doing it", "topic": "ai-memory", "retired": ["w/z"], "replaced_by": "x/y", "why": "The new one is better in every test.", "lessons": ["Small steps keep older notes alive."]}, db(k, c, w), DAY); text = wrap(k, p, c, card("p/deep-notes", "PASSED"), old)
    pasted = """Things I saw:
1. https://github.com/X/Y/tree/main?tab=readme and https://github.com/new/thing.git,
- New/Thing again
* https://huggingface.co/some/model-7b (looks fast)
• Deep Notes
https://www.youtube.com/watch?v=abc
https://nice-tool.example.com/pricing
Some Tool, another tool
w/z and/or w/o
https://arxiv.org/pdf/0101.00002v3.pdf
"""
    kinds = dict(paste.split(pasted)); assert [n for n, x in kinds.items() if x == "project"] == ["X/Y", "new/thing", "https://huggingface.co/some/model-7b", "https://nice-tool.example.com/pricing", "w/z"] and kinds["https://www.youtube.com/watch?v=abc"] == "page" and kinds["Some Tool"] == kinds["another tool"] == "words" and not any("Things" in n for n in kinds)
    lines, marked = paste.intake(pasted, text); out = "\n".join(lines); part = lambda t: out.split(t)[1].split("\n\n")[0]
    assert "x/y: implement, WORTH IT" in part("KNOWN,") and "p/deep-notes" in part("KNOWN,") and "w/z: replaced by x/y" in part("KNOWN,") and "new/thing" in part("NEW,") and "new/thing" not in part("KNOWN,") and "Some Tool" in part("LOOK UP FIRST") and "youtube" in part("PAGE THAT") and "https://arxiv.org/abs/0101.00002" in part("PAPER,")
    assert len(marked) == 2 and all(m["suggested"] and m["seal"] == g.seal(m) for m in marked.values()); assert paste.intake("x/y", wrap(k, *marked.values()))[1] == {} and paste.intake("   ", text)[0][0].startswith("No project")
    monkeypatch.chdir(tmp_path); Path("db.txt").write_text(text); Path("list.txt").write_text(pasted); assert cli.run(["intake", "list.txt", "db.txt", "out"]) == 0 and len(list(Path("out").iterdir())) == 2 and "Store n" in capsys.readouterr().out
    read = b.paper(sheet(), db(k), DAY); assert "already read, A study of quotes" in "\n".join(paste.intake("https://arxiv.org/pdf/0101.00001", wrap(k, read))[0])

def test_the_kit_gathers_what_a_job_needs():
    k, p, c, w = full(); weak = b.knowledge(know(title="Early idea", state="experimental"), db(), DAY); fact = b.knowledge(know(title="A plain fact", kind="fact", what="The program can start work when a message arrives.", state="established"), db(), DAY); other = b.knowledge(know(title="A way to run local models", topic="local-ai"), db(), DAY)
    bad = card("p/p", "PASSED"); ready = card("n/n"); mine = b.part(dict(PART, projects=["x/y"]), db(c), DAY); x = {"headline": "A false copy of a tool", "text": "A copy of a known tool steals passwords when it starts.", "do": "Take the tool from its own page only.", "source": "https://s.example.com/1", "published": "2001-01-12", "from": "a security team", "stored": ["x/y"], "new": ""}
    n = b.brief(news(dangers=[x]), db(k, mine, c), DAY); text = wrap(k, weak, fact, other, mine, c, w, bad, ready, n); kit = b.kit(text, "research"); part = lambda t: kit.split(t)[1].split("\n\n")[0]
    assert "Check quotes with code (tested)" in part("PROVEN outside") and "- search the exact words" in part("PROVEN outside") and "but: does not prove" in part("PROVEN outside") and not any(t in kit for t in ("Early idea", "A plain fact", "local models"))
    assert "x/y: using" in part("TOOLS") and "n/n: implement" in part("TOOLS") and "w/z" in part("NOT DECIDED") and "w/z" not in part("TOOLS") and "p/p: It did" in part("LEAVE THESE") and "Take the tool from its own page" in part("DANGERS NOW") and "retrieval" in part("NOTHING PROVEN") and "reliability" not in part("NOTHING PROVEN")
    assert "A way to run local models" in b.kit(text, "local") and b.kit(wrap(k), "app").startswith("INCOMPLETE") and not kit.startswith("INCOMPLETE")
    new = b.knowledge(know(title="Newer way", replaces=["Check quotes with code"]), db(k), DAY); assert "Check quotes with code (" not in b.kit(wrap(k, new, c), "research")
    order = b.kit(wrap(k, b.knowledge(know(title="Boats", what="A paper boat is folded with care before it can cross the lake.", topic="retrieval"), db(), DAY), c), "research", ["program"]); assert order.index("Check quotes") < order.index("Boats")
    assert {t for _, a in g.JOBS.values() for t in a} <= set(g.AREAS)

def test_the_start_names_deadlines_and_unchecked_tools():
    k, p, c, w = full(); mine = b.part(dict(PART, projects=["w/z", "x/y"]), db(c, w), DAY); a = {"kind": "offer", "text": "Twice the usage for a short time.", "until": "2001-01-31", "source": "https://a.example.com/offer", "from": "a company"}
    n = b.brief(news(date="2001-01-17", news=[item(published="2001-01-10")], alerts=[a, dict(a, until="", source="https://a.example.com/2")]), db(k, mine, c, w), DAY); text = wrap(k, mine, c, w, n)
    early, late = b.overview(text, date(2001, 1, 31)), b.overview(text, date(2001, 2, 1)); assert "2001-01-31: Twice" in early and early.count("Twice the usage") == 1 and "Twice the usage" not in late
    line = next(x for x in early.split("\n") if x.startswith("IN USE WITHOUT")); assert "w/z" in line and "x/y" not in line

def test_open_questions_keep_their_number():
    k, p, c, w = full(); d = db(k, p, c); one, two = b.upgrade(up(title="Zebra stripes on quotes"), d, DAY), b.upgrade(up(title="A list of quotes"), d, DAY)
    for order in ((one, two), (two, one)): view = b.overview(wrap(k, p, c, *order)); assert "1. A list of quotes?" in view and "2. Zebra stripes on quotes?" in view

def test_every_day_keeps_its_own_copy(tmp_path, monkeypatch):
    k, p, c, w = full(); monkeypatch.chdir(tmp_path); Path("db.txt").write_text(wrap(k, p, c, w)); assert cli.run(["local", "db.txt", "home"]) == 0
    (copy_,) = Path("home/backups").iterdir(); assert date.today().isoformat() in copy_.name and copy_.read_bytes() == Path("home/helios.db").read_bytes() and cli.run(["kit", "db.txt", "app", "quotes"]) == 0

def test_private_entries_stay_on_the_computer(tmp_path, monkeypatch, capsys):
    k, p, c, w = full(); u = b.upgrade(up(), db(k, p, c), DAY); text = wrap(k, p, c, w, u); monkeypatch.chdir(tmp_path); Path("db.txt").write_text(text)
    rows = [json.loads(x)["data"] for x in keep.mine(text).splitlines()]; assert sorted(x["entry"] for x in rows) == ["part", "upgrade"] and b.read(keep.mine(text))["part"]
    for kind, record in (("part", PART), ("upgrade", up())):
        Path("e.json").write_text(json.dumps(record)); capsys.readouterr(); assert cli.run(["save", kind, "e.json", "db.txt"]) == 0; said = capsys.readouterr().out; assert "never goes into the store" in said and "collection" not in said
    Path("k.json").write_text(json.dumps(know(title="Another practice"))); assert cli.run(["save", "knowledge", "k.json", "db.txt"]) == 0 and "collection knowledge" in capsys.readouterr().out
    assert "NOT LOADED: what is in use" in b.overview(wrap(k, c, w)) and "NOT LOADED" not in b.overview(text)
    assert cli.run(["local", "db.txt", "home"]) == 0 and len(Path("home/mine.jsonl").read_text().splitlines()) == 2
    shown = Path("home/helios.html").read_text(); assert "globalThis.heliosData=" in shown and "Check quotes in reviews" in shown and shown.index("globalThis.heliosData=") < shown.index('<script type="module">')
    evil = b.part(dict(PART, uses="a </script><b>model</b>"), db(), DAY); assert "a </script>" not in keep.page(wrap(evil), '<script type="module">')

def test_nothing_private_is_in_the_project():
    import re
    home = Path(__file__).parents[1]; private = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|[\w.+-]+@(?!v?\d)[\w-]+\.(?:com|org|net|edu|mk|io)\b|[A-Z]:\\\\[A-Za-z]|/home/(?!u/)\w+|/Users/\w+")
    assert not (home / "config.json").exists() and not (home / "settings.json").exists() and not list(home.glob("*.jsonl"))
    for f in [*home.glob("*.md"), *home.glob("playbooks/*"), *home.glob("helios/*.py"), *home.glob("page/*"), *home.glob("tools/*.py")]:
        assert not (found := private.search(f.read_text(encoding="utf-8"))), f"{f.name}: {found[0]}"

def test_the_limits_of_the_computer_come_from_a_private_file(tmp_path):
    import subprocess
    run = lambda: subprocess.run([sys.executable, "-c", "from helios import checks as c; print(c.HOME_VRAM, c.HOME_RAM)"], cwd=tmp_path, env={**__import__("os").environ, "PYTHONPATH": str(Path(__file__).parents[1])}, capture_output=True, text=True, check=True).stdout.split()
    assert run() == ["12", "32"]; (tmp_path / "settings.json").write_text('{"vram_gb": 6, "ram_gb": 16}'); assert run() == ["6", "16"]; (tmp_path / "settings.json").write_text("nonsense"); assert run() == ["12", "32"]

def one_skill(name="x/kit/check-quotes", decision="WORTH IT", **k): return card(name, decision, kind="skill", origin="professional", **k)
def test_skills_are_kept_apart_from_projects():
    d = db(*full(), one_skill(), card("x/other")); two = dict(headline="A skill that searches quotes", what="Written steps let an assistant look up each sentence before it repeats one.", source="https://github.com/x/kit/tree/main/skills/check-quotes", stored=["x/kit/check-quotes"])
    n = b.brief(news(skills=[item(**two)]), d, DAY); assert n["skills"][0]["verdict"] == "WORTH IT" and "SKILLS" in keep.readable(wrap(*full(), n))
    no(lambda: b.brief(news(projects=[item(**two)]), d, DAY), "belongs under skills"); no(lambda: b.brief(news(skills=[told()]), d, DAY), "belongs under projects")
    no(lambda: b.brief(news(skills=[item(**dict(two, stored=["Check quotes with code"]))]), d, DAY), "store it in the projects database")
def test_the_start_and_the_kit_name_skills():
    k, p, c, w = full(); view = b.overview(wrap(k, p, c, w)); assert "SKILLS: 0 single skills" in view and "yet for: app, agent, research, data, local, any" in view
    view = b.overview(wrap(k, p, c, w, one_skill())); assert "SKILLS: 1 single skills are known, 1 of them worth it" in view and "yet for: app, data, local, any" in view and "check-quotes: skill, WORTH IT" in view
    assert "yet for: app, agent, research" in b.overview(wrap(k, p, c, w, one_skill(decision="PASSED")))
    kit = b.kit(wrap(k, p, c, w, one_skill()), "agent"); assert "check-quotes" in kit.split("SKILLS")[1].split("TOOLS")[0] and "check-quotes" not in kit.split("TOOLS")[1].split("NOT DECIDED")[0]
def test_links_to_single_skills_are_understood():
    from helios import paste
    for address in ("https://github.com/x/kit/tree/main/skills/check-quotes", "https://github.com/x/kit/blob/main/skills/check-quotes/SKILL.md", "https://skills.sh/x/kit/check-quotes"):
        assert paste.split(address) == [("x/kit/check-quotes", "project")]
        assert paste.intake(address, wrap(one_skill()))[0][0] == "KNOWN, 1"
    assert paste.split("https://github.com/x/kit/tree/main/docs/guide") == [("x/kit", "project")]
    assert "its collection x/kit is known: PASSED" in g.were_known(wrap(card("x/kit", "PASSED")), ["x/kit/new-one"])
def test_the_local_file_marks_skills(tmp_path):
    import sqlite3
    keep.local(wrap(*full(), one_skill()), tmp_path / "h.db"); assert sqlite3.connect(tmp_path / "h.db").execute("select tool, origin from projects where kind = 'skill'").fetchall() == [("x/kit/check-quotes", "professional")]
def test_the_page_shows_every_part_of_a_brief():
    page = Path(__file__).parents[1] / "page/index.html"
    if page.exists():
        text = page.read_text(encoding="utf-8"); parts = text.split("PARTS={")[1].split("}")[0]
        assert [x.split(":")[0] for x in parts.split(",")] == list(b.SECTIONS) and all(f".{x}{{background" in text for x in b.SECTIONS) and all(f"{x}:" in text.split("const ORIGIN={")[1].split("};")[0] for x in g.ORIGINS)

def one_app(name="Linkbox", reach="well known", **k): return card(name, k.pop("decision", "WAITING"), kind="app", app=dict(APP, reach=reach, **k))
def test_apps_have_their_own_part():
    d = db(*full(), one_app(), one_skill()); two = dict(headline="A drawer that every computer can open", what="One folder appears on each machine, and changes travel between them without any setup.", source="https://linkbox.example.org/x", stored=["Linkbox"])
    n = b.brief(news(apps=[item(**two)]), d, DAY); assert n["apps"][0]["free"] == APP["free"]["plan"] and n["apps"][0]["reach"] == "well known" and "Free: " + APP["free"]["plan"] in keep.readable(wrap(*full(), n))
    no(lambda: b.brief(news(projects=[item(**two)]), d, DAY), "belongs under apps"); no(lambda: b.brief(news(apps=[item(**dict(two, stored=["x/kit/check-quotes"]))]), d, DAY), "belongs under skills")
def test_the_start_names_apps_and_old_free_plans():
    k, p, c, w = full(); view = b.overview(wrap(k, p, c, w, one_app()), DAY); assert "APPS AND SERVICES: 1 are known. daily tool: none; well known: Linkbox; upcoming: none" in view and "look again" not in view
    old = one_app(free=dict(APP["free"], checked="2000-10-01")); assert "look again: Linkbox" in b.overview(wrap(k, p, c, w, old), DAY); assert "look again" not in b.overview(wrap(k, p, c, w, one_app(decision="PASSED", free=dict(APP["free"], checked="2000-10-01"))), DAY)
    kit = b.kit(wrap(k, p, c, w, one_app(decision="WORTH IT")), "agent"); assert "Linkbox" in kit.split("APPS AND SERVICES")[1].split("TOOLS")[0] and "free: " + APP["free"]["plan"] in g.show(one_app())
def test_the_local_file_holds_apps_and_sources(tmp_path):
    import sqlite3
    keep.local(wrap(*full(), one_app(), site()), tmp_path / "h.db"); q = sqlite3.connect(tmp_path / "h.db").execute
    assert q("select tool, free_plan from apps").fetchall() == [("Linkbox", APP["free"]["plan"])] and q("select title, state from sources").fetchall() == [("Lab notes", "trusted")]

HIT = {"says": "the tool needs four seconds", "page": "https://lab.example.org/a", "result": "right", "compared_with": "https://other.example.com/a", "who": "ann", "because": ""}
HIT2 = dict(HIT, says="the second tool needs nine seconds", page="https://lab.example.org/b")
def raw(**k): return {**dict(title="Lab notes", link="https://lab.example.org", kind="tester", topics=["evaluation", "coding"], good_for="measured times of many tools", not_for="opinions about people", how="open the list of new tests first", changes_every=7, last_read="2001-01-18", newest="test number nine", checks=[HIT, HIT2], pages=[{"url": "https://lab.example.org/list", "holds": "the list of all tests"}], dropped="", **MAKER), **k}
def site(*before, **k): return library.source(raw(**k), db(*before), DAY)
def test_a_source_has_to_prove_itself():
    assert site()["state"] == "trusted" and site(checks=[HIT])["state"] == "on trial" and site(checks=[HIT, dict(HIT, says="it also needs five megabytes")])["state"] == "on trial"      # two claims on one page are one page
    assert site(checks=[HIT, HIT2, dict(HIT, says="a third thing", result="open", compared_with="")])["state"] == "trusted"
    bad = dict(HIT, says="the moon is near", page="https://lab.example.org/c", result="wrong"); assert site(checks=[HIT, HIT2, bad])["state"] == "on trial" and site(checks=[HIT, bad])["state"] == "dropped" and site(dropped="It was sold to an advertiser.")["state"] == "dropped"
    assert site(kind="directory")["state"] == "names only" and site(kind="official", checks=[])["state"] == "trusted" and site(kind="official", checks=[], pages=[])["state"] == "on trial"
    for change, text in ((dict(title=""), "title"), (dict(link="x"), "link:"), (dict(kind="blog"), "kind"), (dict(topics=["x"]), "topics"), (dict(topics=[]), "topics"), (dict(changes_every=0), "changes_every"), (dict(changes_every=True), "changes_every"), (dict(last_read="2001-02-01"), "last_read"), (dict(last_read="2001-01"), "last_read"), (dict(good_for=""), "good_for"), (dict(maker={}), "maker"),
                         (dict(checks=[dict(HIT, page="https://a.example.com")]), "checks.1"), (dict(checks=[dict(HIT, compared_with="https://lab.example.org/z")]), "outside this source"), (dict(checks=[dict(HIT, who="")]), "who wrote it"), (dict(pages=[{"url": "https://a.example.com", "holds": "something else"}]), "pages.1"), (dict(dropped="bad"), "dropped")):
        no(lambda: site(**change), text)
def test_a_source_never_forgets():
    one = site(checks=[HIT, dict(HIT2, result="wrong")], pages=[{"url": "https://lab.example.org/list", "holds": "the list of all tests"}]); two = site(one, checks=[dict(HIT, says="one more claim", page="https://lab.example.org/d")], pages=[{"url": "https://lab.example.org/new", "holds": "only the new tests"}])
    assert len(two["checks"]) == 3 and any(c["result"] == "wrong" for c in two["checks"]) and len(two["pages"]) == 2 and two["state"] == "on trial"
    no(lambda: site(one, checks=[HIT2]), "wrong before"); assert site(one, checks=[dict(HIT2, because="We had read the wrong line of the table.")])["state"] == "trusted"
    no(lambda: site(one, title="Another name"), "already in the library")
def test_pages_that_were_read_are_known():
    k, p, c, w = full(); s = site(); text = wrap(k, p, c, w, s, one_app()); ask = lambda u, day=DAY, t=text: library.seen(t, [u], day)
    assert ask("https://paper.example.org/1#top").startswith("READ") and "Check quotes with code" in ask("https://www.paper.example.org/1/") and "invented quotes are common" in ask("https://blog.example.com/a") and ask("https://nobody.example.com").startswith("NEW")
    assert ask("https://lab.example.org/list").startswith("READ") and "Lab notes, trusted" in ask("https://lab.example.org/other") and ask("https://lab.example.org/other").startswith("NEW") and ask("https://lab.example.org/list", date(2001, 2, 20)).startswith("AGAIN")
    assert "dropped. It was sold" in ask("https://lab.example.org/list", t=wrap(k, site(dropped="It was sold to an advertiser."))) and "Linkbox" in ask(APP["free"]["source"])
    on_shared = site(link="https://github.com/lab", checks=[], pages=[]); assert library.covers(on_shared, "https://github.com/lab/x") and not library.covers(on_shared, "https://github.com/labs/x") and not library.covers(s, "https://notlab.example.org/x") and library.covers(s, "https://new.lab.example.org/x")
def test_the_library_says_where_to_look_first():
    k, p, c, w = full(); s = site(); text = wrap(k, p, c, w, s, site(title="Big list", link="https://list.example.org", kind="directory", checks=[], pages=[]), site(title="Old page", link="https://old.example.org", checks=[], pages=[], dropped="It copies the makers without saying so."))
    view = library.sources(text, ["coding"], DAY); assert view.index("Lab notes: trusted") < view.index("FOR NAMES ONLY") < view.index("Big list") < view.index("DO NOT USE") < view.index("Old page") and "nothing new expected yet" in view and "read it again" in library.sources(text, [], date(2001, 1, 25)) and "Lab notes: trusted" not in library.sources(text, ["security"], DAY)
    assert "LIBRARY: 2 sources, 1 trusted" in b.overview(text, DAY) and "reading again: none" in b.overview(text, DAY) and "reading again: Big list, Lab notes" in b.overview(text, date(2001, 1, 30)).replace("Lab notes, Big list", "Big list, Lab notes")
    twice = b.knowledge(know(title="Second", source="https://paper.example.org/2", published="2001-01-11"), db(), DAY); assert "paper.example.org (2)" in library.sources(wrap(k, twice), [], DAY) and "paper.example.org (2)" not in library.sources(wrap(k, twice, site(link="https://paper.example.org", checks=[], pages=[])), [], DAY).split("USED OFTEN")[-1]
    assert "USED OFTEN" not in library.sources(wrap(k, one_app()), [], DAY)
    assert "nothing for this yet" in library.sources(wrap(p), [], DAY)
def test_a_run_starts_in_the_library():
    data = (*full(), site()); d = db(*data); r = {"night": "2001-01-20", "area": "reliability", "leading": ["x/y", "w/z", "Check quotes with code"], "searches": {x: ["what people say"] for x in b.SECTIONS}, "last_change": CHANGE}
    no(lambda: b.night(r, d, DAY), "library: name"); no(lambda: b.night(dict(r, library=["No such page"]), d, DAY), "not in the library"); assert b.night(dict(r, library=["Lab notes"]), d, DAY)["library"] == ["Lab notes"] and b.night(dict(r, library_unused="None of them writes about this domain."), d, DAY) and b.night(r, db(*full()), DAY)
def test_the_library_on_the_command_line(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path); Path("known.txt").write_text(wrap(*full())); Path("s.json").write_text(json.dumps(raw())); assert cli.run(["save", "source", "s.json", "known.txt"]) == 0 and "collection knowledge" in capsys.readouterr().out and json.loads(Path("s.json").read_text())["state"] == "trusted"
    assert cli.run(["seen", "known.txt", "https://nobody.example.com"]) == 0 and cli.run(["sources", "known.txt", "coding"]) == 0 and cli.run(["form", "app"]) == 0 and cli.run(["form", "source"]) == 0 and "NEW" in capsys.readouterr().out
def test_the_page_knows_apps_and_sources():
    page = Path(__file__).parents[1] / "page/index.html"
    if page.exists():
        text = page.read_text(encoding="utf-8"); inside = lambda name: text.split(f"const {name}={{")[1].split("};")[0]
        assert all(f'"{x}":' in inside("REACH") or f"{x}:" in inside("REACH") for x in g.REACH) and all(f'"{x}":' in inside("TRUST") or f"{x}:" in inside("TRUST") for x in library.STATES)

def test_only_what_is_used_again_is_stored():
    assert b.knowledge(know(), db(), DAY)["reuse"].startswith("Looked up")
    for change, text in ((dict(reuse=""), "it is no knowledge"), (dict(reuse="useful"), "it is no knowledge"), (dict(what="On 12 March a group broke into a known package and took the passwords of its users."), "tells an event"), (dict(title="Package broken into on March 12"), "tells an event"), (dict(what="Since version 2.1.354 the program starts with another level than it did before."), "tells an event"),
                         (dict(what="x" * 351), "at most 350"), (dict(why_it_works="x" * 201), "at most 200"), (dict(how_to_use=["do this one step"] * 6), "at most 5"), (dict(how_to_use=["x" * 141]), "how_to_use.1"), (dict(limits=["not for this case"] * 4), "at most 3"), (dict(limits=["x" * 141]), "limits.1"),
                         (dict(evidence=[*know()["evidence"], OTHER, OTHER, OTHER]), "at most three"), (dict(evidence=[dict(OTHER, says="x" * 201)]), "evidence.1.says"), (dict(evidence=[dict(OTHER, quote="x" * 151)]), "evidence.1.quote")): no(lambda: b.knowledge(know(**change), db(), DAY), text)
    assert b.knowledge(know(what="It may happen that a program reads a quote in a wrong way, so search it."), db(), DAY)
def test_a_brief_is_read_in_one_sitting():
    d = db(*full()); n = b.brief(news(), d, DAY); assert 30 < b.length(n) < 120
    for change in (dict(headline="x" * 91), dict(what="x" * 261), dict(for_us="x" * 151)): no(lambda: b.brief(news(news=[item(**change)]), d, DAY), "news.1." + next(iter(change)))
    for change, text in ((dict(summary="x " * 200), "summary"), (dict(learn="x " * 160), "learn")): no(lambda: b.brief(news(**change), d, DAY), text)
    many = [item(source=f"https://a.example.com/{i}", headline=f"Story number {i}", what=" ".join(f"w{i}q{x}" for x in range(38))) for i in range(9)]
    no(lambda: b.brief(news(news=many), d, DAY), "at most 400"); assert b.brief(news(news=many[:4]), d, DAY) and "matters" not in n["news"][0]
    x = {"headline": "A false copy of a tool", "text": "x" * 261, "do": "Take the tool from its own page only.", "source": "https://s.example.com/1", "published": "2001-01-12", "from": "a security team"}
    no(lambda: b.brief(news(dangers=[x]), d, DAY), "at most 260"); no(lambda: b.brief(news(dangers=[dict(x, text="A copy of a known tool steals passwords.", do="x" * 171)]), d, DAY), "at most 170")
def test_old_briefs_shrink_and_still_stop_repetitions(tmp_path, monkeypatch, capsys):
    a = {"kind": "offer", "text": "Twice the usage for a short time.", "until": "2001-01-31", "source": "https://a.example.com/offer", "from": "a company"}
    x = {"headline": "A false copy of a tool", "text": "A copy of a known tool steals passwords when it starts.", "do": "Take the tool from its own page only.", "source": "https://s.example.com/1", "published": "2001-01-12", "from": "a security team"}
    data = full(); old = b.brief(news(date="2001-01-17", alerts=[a], dangers=[x]), db(*data), DAY); late = b.brief(news(date="2001-01-18", news=[], projects=[told()], do=[], nothing={"do": WHY}), db(*data, old), DAY)
    out, gone = b.shrink(b.read(wrap(*data, old, late)), DAY); short = out["2001-01-17"]; assert list(out) == ["2001-01-17"] and gone == [] and "what" not in short["news"][0] and "text" not in short["dangers"][0] and short["learn"] == "" and len(json.dumps(short)) < len(json.dumps(old)) * .8
    text = wrap(*data, short, late); d = b.read(text); assert not d["broken"] and b.deadlines(d, DAY) and b.shrink(d, DAY)[0] == {} and "A new way to check quotes" in keep.readable(text) and "A false copy" in b.kit(text, "agent") and "A false copy" in b.overview(text) and keep.local(text, tmp_path / "h.db")["briefs"] == 2
    no(lambda: b.brief(news(), d, DAY), "already in an earlier brief"); no(lambda: b.brief(news(news=[], dangers=[x]), d, DAY), "already in an earlier brief"); no(lambda: b.brief(news(news=[], alerts=[a]), d, DAY), "already sent")
    runs = [g.sealed({"entry": "night", "night": f"2001-01-{n:02d}", "area": "x", "searches": {}, "leading": [], "library": []}) for n in range(1, 10)]; assert b.shrink(db(*runs), DAY)[1] == ["2001-01-02", "2001-01-01"]
    monkeypatch.chdir(tmp_path); Path("known.txt").write_text(wrap(*data, old, late, *runs)); assert cli.run(["shrink", "known.txt", "out"]) == 0 and Path("out/brief-2001-01-17.json").exists() and "delete nights/2001-01-01" in capsys.readouterr().out
