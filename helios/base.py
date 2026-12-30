"""The shared base behind both sides. The brief and the workbench read and write the same two databases, and everything is linked:
knowledge names the projects that do it, a brief item must be stored in a database, and an upgrade must point to its evidence."""
import re
from datetime import date, timedelta

from . import guard as g
from .guard import Refused, link, long, said, sealed, words
from .verify import MEASURED

STATES = ("experimental", "tested", "in use", "established")     # how well something is proven, from least to most
KINDS = ("practice", "pattern", "standard", "finding", "fact")      # a fact is an ability, limit or date that the maker documents, never a promise of quality
UPGRADES = ("recommended", "approved", "done", "dropped")
LABELS = ("confirmed", "official", "company claim")                 # shown by outsiders, documented fact of the maker, promise of the maker
ALIKE = 0.6                                                      # share of common words from which two texts tell the same story
SECTIONS = {"news": ("projects", "knowledge"), "research": ("knowledge",), "skills": ("projects",), "apps": ("projects",), "projects": ("projects",)}      # parts of a brief in reading order, and where each is stored
EFFECTS = ("better", "same", "worse", "cannot tell")
ACTIONS = ("use", "try", "watch", "know")
READ = ("whole paper", "main text")                              # an abstract alone is not a read paper
ALERTS = ("offer", "deadline", "change")                         # whatever is dangerous goes into its own part
JARGON = ("mcp", "rag", "moe", "mixture-of-experts", "subagent", "embedding", "quantization", "quantized", "harness", "effort level", "prompt injection", "fine-tuning", "inference",
          "context window", "benchmark", "placebo", "code index", "supply chain", "parameters")        # words that a brief has to explain
PRIVATE = ("part", "upgrade")                                      # what the person uses and decided. It lives only on their computer, never in the store or the repository
BRIEF_WORDS = 400                                                # a brief is read in one sitting. Details are given when somebody asks
ITEM = {"headline": 90, "what": 260, "for_us": 150, "new": 150}      # characters for each field of an item
DATED = re.compile(r"\b\d{1,2}(st|nd|rd|th)? (of )?(January|February|March|April|May|June|July|August|September|October|November|December)\b|\b(January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}\b|\bversion \d+\.\d+\.\d+")
RECENT = 14                                                      # days in which a publication still counts as news

FORMS = {
    "knowledge": {
        "title": "the practice or finding in a few words", "topic": "one of: " + ", ".join(g.AREAS), "kind": ", ".join(KINDS),
        "what": "what it is, in plain words", "why_it_works": "", "reuse": "in which later work this will be looked up, and what is done differently then", "how_to_use": ["short steps for using it"], "limits": ["when not to use it"],
        "source": "https link to the original", "published": "YYYY-MM-DD or YYYY-MM", "own_places": ["sites of the authors"],
        "evidence": [{"says": "", "quote": "exact words", "url": "", "who": "", "kind": "independent, official or author", "setup": "for numbers: models and tasks"}],
        "used_by": [{"who": "", "url": "where they say so"}], **g.EFFECT, "state": ", ".join(STATES) + ", outdated",
        "projects": ["names from the projects database that do this"], "replaces": ["titles from the knowledge database"],
        "changed": "only for an entry that exists: what changed", "would_change": "", **g.MADE_BY},
    "brief": {
        "date": "YYYY-MM-DD", "title": "", "summary": "what matters most, in three sentences",
        "alerts": [{"kind": ", ".join(ALERTS), "text": "one or two sentences: what it is, who gets it, what to do", "until": "YYYY-MM-DD, or empty when there is no end", "source": "https", "from": "the company or person it comes from"}],
        **{part: [{"headline": f"at most {ITEM['headline']} characters", "topic": "a domain from the list", "what": f"the main point in one or two sentences, at most {ITEM['what']} characters",
                   "for_us": f"what to do with it, and for which work, at most {ITEM['for_us']} characters", "action": ", ".join(ACTIONS), "label": " or ".join(LABELS), "source": "https original", "published": "YYYY-MM-DD",
                   "stored": ["names in the " + " or ".join(where) + " database" + (", or empty: news need not be stored" if part == "news" else "")], "new": "only when an earlier brief had this subject: what we did not know then", **g.MADE_BY}] for part, where in SECTIONS.items()},
        "do": [{"what": "one thing that is worth doing now", "takes": "how long", "gain": "what it brings", "until": "YYYY-MM-DD when it is no longer worth it after a day, or empty. Taken from the alert when it rests on one", "rests_on": ["a tested entry, a tool that is WORTH IT, or the source of an alert or danger of this brief"]}],
        "dangers": [{"headline": "", "text": "what happens and who is hit, at most 260 characters", "do": "how to stay clear of it, at most 170 characters", "source": "https", "published": "YYYY-MM-DD", "from": "who found or reported it", "new": ""}],
        "terms": [{"word": "a word that a newcomer does not know", "meaning": "in plain words. Better: use a plain word and leave this empty"}],
        "empty": ["the parts in which nothing was good enough"], "nothing": {"do": "only when nothing is worth doing now: why"},
        "footnotes": [{"text": "unproven but interesting, one or two sentences", "source": "https"}],
        "learn": f"one idea worth understanding, at most 300 characters. The whole brief has at most {BRIEF_WORDS} words"},
    "upgrade": {
        "title": "", "based_on": ["names from either database"], "part": "part of our system", "now": "how it is today", "after": "how it would be",
        "why": "", "steps": ["exact changes"], "effort": "minutes, hours, days or weeks", "risk": "", "undo": "how to go back",
        "measure": "how we will see that it helped", **g.EFFECT, "state": ", ".join(UPGRADES), "reason": "for approved, done and dropped: what was decided and why"},
    "night": {
        "night": "YYYY-MM-DD", "area": "the domains of this run", "leading": ["the most used and most respected projects and papers of these domains, each stored in a database"],
        "searches": {part: ["what was searched"] for part in SECTIONS},
        "library": ["sources of the library that were opened first"], "library_unused": "only when none was opened: why none fits",
        "last_change": {"effect": ", ".join(EFFECTS), "seen": "what the last change of Helios did to this result, and how that shows"}},
    "lesson": {
        "title": "what the old things were, in a few words", "topic": "a domain from the list", "retired": ["names of the entries that go"], "replaced_by": "the better entry, or the one that sums them up",
        "why": "why the new one is better", "lessons": ["what stays useful: design ideas and mistakes to avoid, one sentence each"]},
    "paper": {
        "title": "exact title", "topic": "a domain from the list", "authors": "first authors and where they work", "link": "https page of the paper", "pdf": "https address of the file itself",
        "published": "YYYY-MM-DD or YYYY-MM", "version": "", "read": " or ".join(READ), "gist": "the whole paper in two sentences", "question": "what it wanted to find out", "method": "how it was done: what was compared, on what, how often",
        "results": [{"found": "one result with its numbers", "where": "section or table"}], "limits": ["what it does not show"], "use": ["what we do because of it"], "terms": [{"word": "", "meaning": "in plain words"}],
        "supports": ["titles from the knowledge database"], "missing": "what was not read or could not be checked", "changed": "only for a note that exists: what changed", **g.MADE_BY},
    "source": {
        "title": "name of the site or author", "link": "https address of the site, or of the part that is meant", "kind": "official, tester, research, reporter, expert or directory", "topics": ["domains from the list"],
        "good_for": "what can be found there", "not_for": "where it is weak or has an interest of its own", "how": "the quickest way to what is new: a feed, a file, a search",
        "changes_every": "days after which it is worth reading again, as a number", "last_read": "YYYY-MM-DD", "newest": "the newest thing seen there, so that the next visit starts after it",
        "checks": [{"says": "one exact claim of this source", "page": "its page", "result": "right, wrong or open", "compared_with": "a page outside this source", "who": "who wrote that page", "because": "only when a wrong one is right now"}],
        "pages": [{"url": "a page worth opening again", "holds": "what is there"}], "dropped": "only to stop using it: why", **g.MADE_BY},
    "part": {"part": "", "uses": "what we use for it now", "purpose": "", "weak": ["known weaknesses"],
             "projects": ["names from the projects database that are installed or in use for this"]}}
NAME = {"knowledge": "title", "brief": "date", "upgrade": "title", "part": "part", "night": "night", "lesson": "title", "paper": "title", "source": "title"}


def read(text):
    """Everything in the saved answers of the database, by kind. Changed entries are named and not used."""
    cards, nights, broken = g.read_database(text)
    out = {"projects": cards, "nights": nights, "broken": broken, **{k: {} for k in FORMS}}
    for name, d in g.documents(text):
        if "entry" not in d:
            continue
        kind = d["entry"]
        if kind not in FORMS or d.get("seal") != g.seal(d) or not said(d.get(NAME[kind])):
            broken.append(name)
        else:
            out[kind][low(d[NAME[kind]])] = d                    # a later line replaces an earlier one
    return out


def low(value):
    return " ".join(str(value or "").lower().split())


def lines(value, least=8, most=8, size=400):
    return [words(v, size) for v in value if said(v, least)][:most] if isinstance(value, list) else []


def rows(value, most=40):
    return [v for v in value if isinstance(v, dict)][:most] if isinstance(value, list) else []


def many(name, value, count, most):
    some = [v for v in value if isinstance(v, str)] if isinstance(value, list) else []
    return ([f"{name}: {len(some)} entries, at most {count}. Keep the ones that change what somebody does"] if len(some) > count else []) + [w for n, v in enumerate(some, 1) for w in long(f"{name}.{n}", v, most)]


def day(value):
    try:
        return date.fromisoformat(value if len(value) == 10 else value + "-01")
    except (TypeError, ValueError):
        return None


def missing(names, data, *kinds):
    """Names that are in none of the given databases."""
    names = [n for n in names if isinstance(n, str)] if isinstance(names, list) else []
    return [n for n in names if not ("projects" in kinds and g.same(n, data["projects"]) or "knowledge" in kinds and low(n) in data["knowledge"])]


def finish(entry, record, today, wrong):
    everything = " ".join(str(v) for k, v in record.items() if k != "evidence")
    if g.SAFE.search(everything):
        wrong.append("never call anything safe: say what was checked and what was not")
    if wrong:
        raise Refused("\n".join(wrong))
    return sealed({"entry": entry, **record, "saved": today.isoformat(), "rules": g.rules_version()})


def knowledge(r, data, today):
    wrong = [f"{k}: missing or too short" for k, n in (("title", 5), ("what", 40), ("why_it_works", 20), ("would_change", 5)) if not said(r.get(k), n)]
    wrong += g.effect_problems(r) + g.maker_problems(r)
    if not said(r.get("reuse"), 25):
        wrong.append("reuse: in which later work will this be looked up, and what will be done differently then? Without an answer it is no knowledge: tell it in the brief and do not store it")
    if DATED.search(f"{r.get('title')} {r.get('what')}"):
        wrong.append("what: this tells an event. Events, single attacks, releases and prices belong in the brief. Store only the lasting rule behind it, and put the date under published")
    wrong += long("what", r.get("what"), 350) + long("why_it_works", r.get("why_it_works"), 200) + long("reuse", r.get("reuse"), 200) + many("how_to_use", r.get("how_to_use"), 5, 140) + many("limits", r.get("limits"), 3, 140)
    if len(rows(r.get("evidence"))) > 3:
        wrong.append("evidence: at most three, the strongest ones")
    for number, e in enumerate(rows(r.get("evidence")), 1):
        wrong += long(f"evidence.{number}.says", e.get("says"), 200) + long(f"evidence.{number}.quote", e.get("quote"), 150) + long(f"evidence.{number}.setup", e.get("setup"), 120)
    if r.get("topic") not in g.AREAS or r.get("kind") not in KINDS or r.get("state") not in (*STATES, "outdated"):
        wrong.append("topic, kind and state: use the listed words")
    when = day(r.get("published"))
    if not link(r.get("source")) or not when or when > today:
        wrong.append("source and published: the original https link and its real date")
    before = data["knowledge"].get(low(r.get("title")))
    if before and not said(r.get("changed"), 15):
        wrong.append(f"changed: this entry exists ({before['state']}). Say what changed")
    if low(r.get("title")) in gone(data) and not said(r.get("changed"), 15):
        wrong.append(f"changed: this was replaced by {gone(data)[low(r.get('title'))]!r}. Say why it is needed again")
    outside, official, evidence = set(), set(), []
    fake = {"tool": "", "link": r.get("source") or "", "own_places": r.get("own_places") if isinstance(r.get("own_places"), list) else [], "kind": "method"}
    for number, e in enumerate(rows(r.get("evidence")), 1):
        page = link(e.get("url"))
        if not page or not said(e.get("says"), 10) or not said(e.get("quote"), 12) or not said(e.get("who"), 2):
            wrong.append(f"evidence.{number}: needs says, quote, url and who")
            continue
        number_claim = bool(MEASURED.search(e["says"]))
        if number_claim and not said(e.get("setup"), 4):
            wrong.append(f"evidence.{number}: a number or comparison needs its setup, or 'not stated'")
        host, kind = page.hostname.lower().removeprefix("www."), e.get("kind")
        if kind == "official" and any(host == o or host.endswith("." + o) for o in g.OFFICIAL):
            official.add(host)
        elif kind == "independent" and not g.own(e["url"], fake, e["who"]):
            outside.add(low(e["who"]))
        else:
            kind = "author"
        evidence.append({**{k: words(e.get(k), 400) for k in ("says", "quote", "url", "who", "setup")}, "kind": kind})
    if not evidence:
        wrong.append("evidence: at least one source that was opened")
    users = [{"who": words(u["who"], 100), "url": u["url"]} for u in rows(r.get("used_by")) if said(u.get("who"), 2) and link(u.get("url"))]
    best = 0
    if outside or official:
        best = 1 if outside else 0
        if users:
            best = 2
        if users and outside and len(outside) + len(official) >= 2:
            best = 3
    if r.get("kind") == "fact":
        best = 3 if evidence else 0                              # the maker knows best what its own product can do
        if MEASURED.search(str(r.get("what"))):
            wrong.append("what: a fact holds no promise of speed, savings or quality. Leave it out, or save it as a finding")
    state = r.get("state")
    if state in STATES and STATES.index(state) > best:
        state = STATES[best]
    steps, limits = lines(r.get("how_to_use")), lines(r.get("limits"))
    if state == "experimental" and len(words(r.get("what"), 5000)) > 600:
        wrong.append("what: an experimental finding is a footnote. Keep it to a few sentences")
    if state != "experimental" and (not steps or not limits):
        wrong.append("how_to_use and limits: needed for everything that is more than experimental")
    replaces = [x for x in r.get("replaces") or [] if isinstance(x, str)]
    for n in missing(r.get("projects") or [], data, "projects"):
        wrong.append(f"projects: {n!r} is not in the projects database. Store its card first")
    for n in missing(replaces, data, "knowledge"):
        wrong.append(f"replaces: {n!r} is not in the knowledge database")
    if replaces and state == "experimental":
        wrong.append("replaces: an experimental finding cannot replace anything yet")
    if wrong:
        raise Refused("\n".join(wrong))
    return finish("knowledge", {
        "title": words(r["title"], 120), "topic": r["topic"], "kind": r["kind"], "what": words(r["what"]), "why_it_works": words(r["why_it_works"], 700), "reuse": words(r["reuse"], 200),
        "how_to_use": steps, "limits": limits, "source": r["source"], "published": r["published"], "evidence": evidence, "used_by": users,
        **g.effect_part(r), "state": state, "asked_state": r["state"], "projects": [x for x in r.get("projects") or [] if isinstance(x, str)][:12],
        "replaces": replaces[:8], "changed": words(r.get("changed"), 400), "would_change": words(r["would_change"], 400), **g.maker_part(r)}, today, wrong)


def told(b):
    """All items of a brief in reading order."""
    return [i for part in SECTIONS for i in b.get(part, [])]


def gone(data):
    """Names of retired entries, each with the entry that replaced it."""
    return {low(n): x["replaced_by"] for x in data["lesson"].values() for n in x["retired"]}


def page(url):
    """An address without the parts that do not change the page."""
    return re.sub(r"^https?://(www\.)?", "", str(url or "").split("#")[0].split("?utm")[0]).rstrip("/").lower()


def alike(a, b):
    """Do two items tell the same story? Compared are the longer words of headline and text."""
    one, two = ({w for w in re.findall(r"[a-z0-9.-]{4,}", low(f"{i.get('headline', '')} {i.get('what', i.get('text', ''))}"))} for i in (a, b))
    return len(one & two) >= 5 and len(one & two) / min(len(one), len(two)) >= ALIKE


def repeated(item, earlier):
    """What an earlier brief already told, or nothing."""
    before = [(b, i) for b in earlier for i in told(b) + b.get("dangers", []) + b["footnotes"]]
    same = next(((b, i, True) for b, i in before if page(i["source"]) == page(item.get("source"))), None)
    return same or next(((b, i, False) for b, i in before if {low(x) for x in i["stored"]} & {low(x) for x in item.get("stored") or []} or alike(i, item)), None)


def alerts(r, wrong, earlier):
    kept, start, sent = [], day(r.get("date")), {page(a["source"]) for b in earlier for a in b.get("alerts", [])}
    for number, a in enumerate(rows(r.get("alerts")), 1):
        name, end = f"alerts.{number}", day(a.get("until"))
        if a.get("kind") not in ALERTS or not said(a.get("text"), 20) or len(words(a["text"], 5000)) > 300 or not link(a.get("source")):
            wrong.append(f"{name}: needs a kind from the list, one or two sentences and an https source")
        if a.get("until") and (not end or start and end < start):
            wrong.append(f"{name}: until must be a real date that is not over yet, or empty")
        if a.get("kind") == "deadline" and not a.get("until"):
            wrong.append(f"{name}: a deadline needs its last day under until")
        if not said(a.get("from"), 2):
            wrong.append(f"{name}: from must name the company or person it comes from")
        if page(a.get("source")) in sent:
            wrong.append(f"{name}: this alert was already sent")
        kept.append({k: words(a.get(k), 300) for k in ("kind", "text", "until", "source", "from")})
    return kept


def brief(r, data, today):
    wrong, now, here, earlier = [], set(), [], sorted((b for b in data["brief"].values() if b["date"] != r.get("date")), key=lambda b: b["date"], reverse=True)

    def fresh(name, item):
        """Nothing is told twice. A subject may come back only with something new."""
        if page(item.get("source")) in now:
            wrong.append(f"{name}: this source is already used in this brief")
        now.add(page(item.get("source")))
        if twin := next((i for i in here if alike(i, item)), None):
            wrong.append(f"{name}: tells the same story as {twin.get('headline') or twin.get('text', '')[:60]!r}. Make one item of them")
        here.append(item)
        if found := repeated(item, earlier):
            b, i, same = found
            title = i.get("headline") or i["text"][:60]
            if same:
                wrong.append(f"{name}: this source was already in an earlier brief, {b['date']}: {title}")
            elif not said(item.get("new"), 25):
                wrong.append(f"{name}: already told on {b['date']}: {title}. Leave it out, or say under new what we did not know then")
            elif name.startswith("news") and (day(item.get("published")) or today) <= day(b["date"]):
                wrong.append(f"{name}: older than the brief of {b['date']} that told it, so it is not news")

    if not day(r.get("date")) or len(str(r.get("date"))) != 10 or day(r["date"]) > today + timedelta(days=1):
        wrong.append("date: YYYY-MM-DD")
    if not said(r.get("title"), 5) or not said(r.get("summary"), 40):
        wrong.append("title and summary: needed, also when little happened")
    parts, notes, nothing = {}, [], r.get("nothing") if isinstance(r.get("nothing"), dict) else {}
    empty, named = [p for p in SECTIONS if not rows(r.get(p))], r.get("empty") if isinstance(r.get("empty"), list) else []
    if set(empty) != set(named):
        wrong.append(f"empty: name exactly the parts in which nothing was good enough, here {empty}. The reader sees them, so nothing is left out in silence")
    wrong += long("summary", r.get("summary"), 350) + long("learn", r.get("learn"), 300)
    for part, where in SECTIONS.items():
        parts[part] = []
        for number, i in enumerate(rows(r.get(part)), 1):
            name = f"{part}.{number}"
            if not all(said(i.get(k), n) for k, n in (("headline", 8), ("what", 40), ("for_us", 15))):
                wrong.append(f"{name}: needs headline, what and for_us")
            for k, most in ITEM.items():
                wrong += long(f"{name}.{k}", i.get(k), most)
            if i.get("action") not in ACTIONS:
                wrong.append(f"{name}: action must be one of {', '.join(ACTIONS)}. What leads to nothing does not belong in the brief")
            if i.get("topic") not in g.AREAS or i.get("label") not in LABELS:
                wrong.append(f"{name}: topic from the list, label {' or '.join(LABELS)}. Unproven things go to the footnotes")
            when = day(i.get("published"))
            if not link(i.get("source")) or not when or when > today:
                wrong.append(f"{name}: the original https source and its real date")
            elif part == "news" and when < today - timedelta(days=RECENT):
                wrong.append(f"{name}: published {i['published']}, so it is not news. A proven older find belongs under research or projects")
            if i.get("label") == "official" and MEASURED.search(f"{i.get('headline')} {i.get('what')}"):
                wrong.append(f"{name}: a promise of speed, savings or quality is a company claim, not official")
            fresh(name, i)
            wrong += g.maker_problems(i, f"{name}: ")
            stored = [x for x in i.get("stored") or [] if isinstance(x, str)] if isinstance(i.get("stored"), list) else []
            if not stored and part != "news" or missing(stored, data, *where):      # news passes. What lasts is stored first
                wrong.append(f"{name}: store it in the {' or '.join(where)} database first, and name it exactly under stored")
            card = part in ("skills", "apps", "projects") and stored and g.same(stored[0], data["projects"])
            if card and (right := g.SORTS.get(card.get("kind"), "projects")) != part:
                wrong.append(f"{name}: {card['tool']} belongs under {right}. Under skills stand single skills, under apps finished apps and services, and everything else is a project")
            parts[part].append({**{k: words(i.get(k), 900) for k in ("headline", "topic", "what", "for_us", "action", "label", "source", "published", "new")}, "stored": stored, **g.maker_part(i),
                                **({"verdict": card["decision"]} if card else {}), **({"free": card["app"]["free"]["plan"], "reach": card["app"]["reach"]} if card and card.get("app") else {})})
        parts[part].sort(key=lambda i: list(g.AREAS).index(i["topic"]) if i["topic"] in g.AREAS else 99)
    for number, n in enumerate(rows(r.get("footnotes")), 1):
        if not said(n.get("text"), 30) or len(words(n["text"], 5000)) > 250 or not link(n.get("source")):
            wrong.append(f"footnotes.{number}: one or two sentences and an https source")
        fresh(f"footnotes.{number}", n)
        notes.append({"text": words(n.get("text"), 250), "source": n.get("source"), "stored": []})
    dangers = []
    for number, x in enumerate(rows(r.get("dangers")), 1):
        name, when = f"dangers.{number}", day(x.get("published"))
        if not all(said(x.get(k), n) for k, n in (("headline", 8), ("text", 30), ("do", 15), ("from", 2))) or len(words(x["text"], 5000)) > 260 or len(words(x["do"], 5000)) > 170 or not link(x.get("source")) or not when or when > today:
            wrong.append(f"{name}: needs headline, a text of at most 260 characters, do with at most 170, from, an https source and its real date")
        fresh(name, x)
        dangers.append({**{k: words(x.get(k), 500) for k in ("headline", "text", "do", "source", "published", "from", "new")}, "stored": []})
    sent, todo = alerts(r, wrong, earlier), []
    if not rows(r.get("do")) and not said(nothing.get("do"), 20):
        wrong.append("do: name what is worth doing now, or say under nothing.do why nothing is")
    if len(rows(r.get("do"))) > 3:
        wrong.append("do: three things at most")
    for number, x in enumerate(rows(r.get("do")), 1):
        rests = [n for n in x.get("rests_on") or [] if isinstance(n, str)]
        if not all(said(x.get(k), n) for k, n in (("what", 15), ("takes", 3), ("gain", 15))):
            wrong.append(f"do.{number}: needs what, takes and gain")
        if not any(page(n) in {page(a["source"]) for a in [*sent, *dangers]} or low(n) in data["knowledge"] and proven(n, data) >= 1 or (c := g.same(n, data["projects"])) and c["decision"] == "WORTH IT" for n in rests):
            wrong.append(f"do.{number}: rests_on needs a tested entry, a tool that is WORTH IT, or the source of an alert or danger in this brief")
        last = min([a["until"] for a in sent if a["until"] and page(a["source"]) in {page(n) for n in rests}] + [x.get("until")] * bool(x.get("until")), default="")
        if x.get("until") and not day(x["until"]):
            wrong.append(f"do.{number}: until must be a real date, or empty")
        todo.append({**{k: words(x.get(k), 300) for k in ("what", "takes", "gain")}, "until": last, "rests_on": rests})
    terms = [{k: words(x.get(k), 250) for k in ("word", "meaning")} for x in rows(r.get("terms"), 20) if said(x.get("word"), 2) and said(x.get("meaning"), 10)]
    shown = low(" ".join(str(v) for i in [r, *rows(r.get("alerts")), *todo, *dangers, *notes, *(i for part in SECTIONS for i in rows(r.get(part)))] for k, v in i.items() if k in ("title", "summary", "learn", "headline", "what", "for_us", "text", "do", "gain") and isinstance(v, str)))
    for w in JARGON:
        if re.search(rf"\b{re.escape(w)}s?\b", shown) and not any(w in low(t["word"]) or low(t["word"]) in w for t in terms):
            wrong.append(f"terms: explain {w!r}, or use a plain word")
    done = {"date": r.get("date"), "title": words(r.get("title"), 140), "summary": words(r.get("summary"), 900), "do": todo, "dangers": dangers, "terms": terms, "alerts": sent, **parts,
            "empty": empty, "nothing": {"do": words(nothing.get("do"), 200)} if not todo else {}, "footnotes": notes, "learn": words(r.get("learn"), 1500)}
    size = length(done)
    if size > BRIEF_WORDS:
        wrong.append(f"length: {size} words, at most {BRIEF_WORDS}. Drop the weakest items first, then shorten. Whoever wants more asks")
    return finish("brief", done, today, wrong)


def length(b):
    """How many words a reader sees."""
    fields = ("title", "summary", "learn", "headline", "what", "for_us", "new", "text", "do", "gain", "takes", "word", "meaning")
    return sum(len(v.split()) for i in [b, *b["do"], *b["dangers"], *b["terms"], *b["alerts"], *b["footnotes"], *told(b)] for k, v in i.items() if k in fields and isinstance(v, str))


def shrink(data, today):
    """(old briefs as one line for each item, names of old runs that can go). Only what stops a repetition stays, and deadlines that are still open."""
    briefs, line = sorted(data["brief"].values(), key=lambda b: b["date"], reverse=True), ("headline", "topic", "source", "published", "stored", "replaced_by")
    out = {}
    for b in briefs[1:]:
        if b.get("short"):
            continue
        items = lambda part: [{k: i[k] for k in line if k in i} for i in b.get(part, [])]
        out[b["date"]] = sealed({"entry": "brief", "date": b["date"], "title": b["title"], "summary": b["summary"], "short": True, "do": [], "terms": [], "learn": "", "empty": [], "nothing": {},
                                 "alerts": b.get("alerts", []), "dangers": items("dangers"), "footnotes": [{"text": words(n["text"], 90), "source": n["source"], "stored": n.get("stored") or []} for n in b.get("footnotes", [])],
                                 **{part: items(part) for part in SECTIONS}, "saved": b["saved"], "rules": b["rules"]})
    return out, [n["night"] for n in sorted(data["night"].values(), key=lambda n: n["night"], reverse=True)[7:]]


def waiting(data):
    """Upgrades that need a yes or no, always in the same order, so that a number means the same everywhere."""
    return sorted((u for u in data["upgrade"].values() if u["state"] == "recommended"), key=lambda u: low(u["title"]))


def deadlines(data, today):
    """Everything with a last day from all briefs that is not over yet, the most urgent first."""
    return sorted({(a["until"], a["text"], a["source"]) for b in data["brief"].values() for a in b.get("alerts", []) if a.get("until") and a["until"] >= today.isoformat()})


def kit(text, job, wanted=()):
    """What was found for a kind of work: what is proven, what to look at, what to leave alone, and what nobody has proven yet."""
    data, areas = read(text), list(dict.fromkeys(g.JOBS[job][1] + g.JOBS["any"][1]))
    old, asked = replaced(data), [low(w) for w in wanted]
    fits = lambda x: sum(w in low(f"{x['title']} {x['what']} {x['how_to_use']}") for w in asked)
    good = sorted((k for k in data["knowledge"].values() if k["topic"] in areas and k["state"] in STATES[1:] and k["kind"] != "fact" and low(k["title"]) not in old), key=lambda k: (-fits(k), areas.index(k["topic"]), -STATES.index(k["state"])))
    cards = [c for c in data["projects"] if c["area"] in areas]
    out = [f"INCOMPLETE: load projects and knowledge first", ""] if not data["projects"] or not data["knowledge"] else []
    out += [f"FOUND FOR: {g.JOBS[job][0]}", "", "PROVEN outside the makers"]
    for k in good:
        out += [f"{k['title']} ({k['state']}). {k['what']}", *(f"   - {x}" for x in k["how_to_use"]), *(f"   but: {x}" for x in k["limits"][:2])]
    out += [] if good else ["nothing yet"]
    for title, some in (("SKILLS", [c for c in cards if c.get("kind") == "skill"]), ("APPS AND SERVICES", [c for c in cards if c.get("kind") == "app"]), ("TOOLS", [c for c in cards if c.get("kind") not in g.SORTS])):
        out += ["", title, *([f"{c['tool']}: {status(c, data)}, {c['decision']}. {c['what'][:200]}" for c in some if status(c, data) in ("using", "implement")] or ["none is in use or ready for this"])]
    look = [c["tool"] for c in cards if status(c, data) == "between"]
    out += ["", "NOT DECIDED YET, needs a full review before use: " + ", ".join(look)] if look else []
    out += ["", "LEAVE THESE ALONE, already checked", *(f"{c['tool']}: {c['why'][:160]}" for c in cards if status(c, data) == "scrapped")]
    bad = [f"{x['headline']}. {x.get('do') or x['source']}" for b in sorted(data["brief"].values(), key=lambda b: b["date"], reverse=True)[:7] for x in b.get("dangers", [])]
    out += ["", "DANGERS NOW", *bad] if bad else []
    out += ["", "NOTHING PROVEN YET for: " + (", ".join(gaps(data, areas)) or "none") + ". Search there next"]
    return "\n".join(out)


def gaps(data, areas):
    return [t for t in areas if not any(k["topic"] == t and k["kind"] != "fact" and k["state"] in STATES[1:] and low(k["title"]) not in replaced(data) for k in data["knowledge"].values())]


def night(r, data, today):
    """The record of one research run. A run that looked only for news does not pass."""
    wrong, searches = [], r.get("searches") if isinstance(r.get("searches"), dict) else {}
    if not day(r.get("night")) or len(str(r.get("night"))) != 10 or not said(r.get("area"), 3):
        wrong.append("night and area: the date as YYYY-MM-DD and the domains")
    for part in SECTIONS:
        if not lines(searches.get(part), 5):
            wrong.append(f"searches.{part}: nothing was searched. A run covers news, research, skills, apps and projects")
    leading = lines(r.get("leading"), 2, 40)
    if len(leading) < 3:
        wrong.append("leading: at least three leading projects or papers of these domains")
    for n in missing(leading, data, "projects", "knowledge"):
        wrong.append(f"leading: {n!r} is in no database. Store it, also when it is rejected")
    first, good = lines(r.get("library"), 2, 40), [s["title"] for s in data["source"].values() if s["state"] == "trusted"]
    if good and not first and not said(r.get("library_unused"), 25):
        wrong.append("library: name the sources of the library that were opened first, or say under library_unused why none fits. The command sources shows them")
    for n in first:
        if low(n) not in data["source"]:
            wrong.append(f"library: {n!r} is not in the library")
    change = r.get("last_change") if isinstance(r.get("last_change"), dict) else {}
    if change.get("effect") not in EFFECTS or not said(change.get("seen"), 20):
        wrong.append(f"last_change: did the last change of Helios make this result better? effect ({', '.join(EFFECTS)}) and what shows it")
    return finish("night", {"night": r.get("night"), "last_change": {k: words(change.get(k), 400) for k in ("effect", "seen")}, "area": words(r.get("area"), 200), "leading": leading, "library": first, "library_unused": words(r.get("library_unused"), 300),
                            "searches": {part: lines(searches.get(part), 5, 40) for part in SECTIONS}}, today, wrong)


def proven(name, data):
    """How well something is proven, from 0 to 3."""
    known, card = data["knowledge"].get(low(name)), g.same(name, data["projects"])
    return STATES.index(known["state"]) if known and known["state"] in STATES else {"WORTH IT": 2, "WATCH": 1}.get(card["decision"], 0) if card else 0


def paper(r, data, today):
    """A reading note, so that a good paper is read once and not again and again."""
    wrong = [f"{k}: missing or too short" for k, n in (("title", 8), ("authors", 3), ("gist", 60), ("question", 20), ("method", 80)) if not said(r.get(k), n)]
    when, results = day(r.get("published")), [{k: words(x.get(k), 400) for k in ("found", "where")} for x in rows(r.get("results"), 12) if said(x.get("found"), 15) and said(x.get("where"), 3)]
    if r.get("topic") not in g.AREAS or r.get("read") not in READ:
        wrong.append(f"topic from the list, read: {' or '.join(READ)}. An abstract alone is not enough for a note")
    if not link(r.get("link")) or not link(r.get("pdf")) or not when or when > today:
        wrong.append("link, pdf and published: https addresses and the real date")
    if len(results) < 3:
        wrong.append("results: at least three, each with the section or table where it stands")
    limits, use = lines(r.get("limits"), 10, 10), lines(r.get("use"), 10, 8)
    if len(limits) < 2 or not use:
        wrong.append("limits and use: at least two limits, and what we do because of it")
    if not said(r.get("missing"), 5):
        wrong.append("missing: say what was not read, or that everything was read")
    backs = [x for x in r.get("supports") or [] if isinstance(x, str)][:8]
    if not backs or missing(backs, data, "knowledge") or not any(proven(x, data) >= 1 for x in backs):
        wrong.append("supports: at least one entry of the knowledge database that is tested or better. Only papers that proved useful get a note")
    wrong += g.maker_problems(r)
    if low(r.get("title")) in data["paper"] and not said(r.get("changed"), 15):
        wrong.append("changed: this paper has a note. Say what changed")
    return finish("paper", {**{k: words(r.get(k), 200) for k in ("title", "authors", "link", "pdf", "published", "version")}, "topic": r.get("topic"), "read": r.get("read"), "gist": words(r.get("gist"), 400), "question": words(r.get("question"), 400),
                            "method": words(r.get("method"), 1200), "results": results, "limits": limits, "use": use, "terms": [{k: words(x.get(k), 250) for k in ("word", "meaning")} for x in rows(r.get("terms"), 10) if said(x.get("word"), 2)],
                            "supports": backs, "missing": words(r.get("missing"), 300), "changed": words(r.get("changed"), 300), **g.maker_part(r)}, today, wrong)


def note(x):
    """The whole reading note as text."""
    return "\n".join([x["title"], f"{x['authors']}. {x['published']}, {x['version']}. Read: {x['read']}. Not read or checked: {x['missing']}", x["link"], "", x["gist"], "", f"Question: {x['question']}", f"Method: {x['method']}", "", "Results:",
                      *(f"- {i['found']} ({i['where']})" for i in x["results"]), "Limits:", *(f"- {i}" for i in x["limits"]), "What we do because of it:", *(f"- {i}" for i in x["use"]), *(["Words:"] if x["terms"] else []), *(f"- {i['word']}: {i['meaning']}" for i in x["terms"]),
                      "Supports: " + ", ".join(x["supports"])])


def papers(text, wanted=()):
    """The full notes that fit the words, or the list of all notes."""
    all_, asked = list(read(text)["paper"].values()), [low(w) for w in wanted]
    return "\n\n".join(note(x) for x in all_ if all(w in low(str(x)) for w in asked)) if asked else "\n".join(f"{x['title']}: {x['gist']}" for x in all_)


def lesson(r, data, today):
    """Old entries give way to a better one. Only what can still be learned from them is kept."""
    wrong, names = [], lines(r.get("retired"), 2, 60)
    wrong += [f"{k}: missing or too short" for k, n in (("title", 5), ("why", 20)) if not said(r.get(k), n)]
    if r.get("topic") not in g.AREAS:
        wrong.append("topic: a domain from the list")
    if not names:
        wrong.append("retired: name the entries that go")
    for n in missing(names, data, "projects", "knowledge"):
        wrong.append(f"retired: {n!r} is in no database")
    better = r.get("replaced_by")
    if not said(better, 2) or missing([better], data, "projects", "knowledge") or low(better) in {low(n) for n in names}:
        wrong.append("replaced_by: an entry that stays, exactly as in the database")
    elif proven(better, data) < max([1, *(proven(n, data) for n in names)]):
        wrong.append("replaced_by: must be tested, and proven at least as well as what it replaces. New is not enough")
    kept = lines(r.get("lessons"), 15, 5, 300)
    if not kept:
        wrong.append("lessons: at least one idea to keep or mistake to avoid")
    for u in data["upgrade"].values():
        if u["state"] in ("recommended", "approved") and {low(x) for x in u["based_on"]} & {low(n) for n in names}:
            wrong.append(f"retired: the open upgrade {u['title']!r} rests on it. Settle that first")
    links = [data["knowledge"][low(n)]["source"] if low(n) in data["knowledge"] else g.same(n, data["projects"])["link"] for n in names if not missing([n], data, "projects", "knowledge")]
    return finish("lesson", {"title": words(r.get("title"), 120), "topic": r.get("topic"), "retired": names, "replaced_by": words(better, 160), "why": words(r.get("why"), 400), "lessons": kept, "sources": links}, today, wrong)


def upgrade(r, data, today, night=False):
    wrong = [f"{k}: missing or too short" for k, n in (("title", 5), ("now", 10), ("after", 10), ("why", 20), ("effort", 3), ("risk", 5), ("undo", 5), ("measure", 8))
             if not said(r.get(k), n)]
    wrong += g.effect_problems(r)
    steps, based = lines(r.get("steps"), 5, 20), r.get("based_on")
    if not steps:
        wrong.append("steps: the exact changes")
    if low(r.get("part")) not in data["part"]:
        wrong.append("part: must be a part of our system: " + (", ".join(p["part"] for p in data["part"].values()) or "none is stored yet"))
    if not isinstance(based, list) or not based or missing(based, data, "projects", "knowledge"):
        wrong.append("based_on: name the entries it rests on, exactly as in the databases")
    elif r.get("state") != "dropped":
        proven = [n for n in based if (c := g.same(n, data["projects"])) and c["decision"] == "WORTH IT"
                  or low(n) in data["knowledge"] and data["knowledge"][low(n)]["state"] in STATES[1:]]
        if not proven:
            wrong.append("based_on: at least one entry must be WORTH IT or tested. Experimental things are watched, not built in")
    if r.get("state") not in UPGRADES:
        wrong.append("state: " + ", ".join(UPGRADES))
    elif r["state"] != "recommended" and not said(r.get("reason"), 10):
        wrong.append("reason: what was decided and why")
    before = data["upgrade"].get(low(r.get("title")))
    if night and r.get("state") != "recommended":
        wrong.append("state: the night run may only recommend. Everything else is decided in a conversation")
    if night and before and before["state"] != "recommended":
        wrong.append(f"title: this was already decided ({before['state']}). Do not reopen it at night")
    if r.get("state") == "done" and (not before or before["state"] not in ("approved", "done")):
        wrong.append("state: only an approved upgrade can be done")
    if wrong:
        raise Refused("\n".join(wrong))
    return finish("upgrade", {**{k: words(r.get(k), 900) for k in ("title", "part", "now", "after", "why", "effort", "risk", "undo", "measure", "reason")},
                              "based_on": based, "steps": steps, **g.effect_part(r), "state": r["state"]}, today, wrong)


def part(r, data, today):
    wrong = [f"{k}: missing" for k in ("part", "uses", "purpose") if not said(r.get(k), 3)]
    names = [n for n in r.get("projects") or [] if isinstance(n, str)][:20]
    wrong += [f"projects: {n!r} is not in the projects database. Store its card first" for n in missing(names, data, "projects")]
    return finish("part", {**{k: words(r.get(k), 500) for k in ("part", "uses", "purpose")}, "weak": lines(r.get("weak")), "projects": names}, today, wrong)


def status(card, data):
    """Where a project stands for us: using, implement, between or scrapped."""
    named = [n for p in data["part"].values() for n in p.get("projects", [])]
    if any(g.same(n, [card]) for n in named):
        return "using"
    beaten = {g.plain_name(t) for c in data["projects"] for t in c.get("better_than", [])}
    if card["decision"] == "WORTH IT":
        return "scrapped" if g.plain_name(card["tool"]) in beaten else "implement"
    return "between" if card["decision"] in ("WATCH", "WAITING") else "scrapped"


CHECK = {"knowledge": knowledge, "brief": brief, "upgrade": upgrade, "part": part, "night": night, "lesson": lesson, "paper": paper, "source": lambda r, data, today: __import__("helios.library", fromlist=["source"]).source(r, data, today)}


# ----------------------------------------------------------------- reading both databases

def replaced(data):
    return {low(t): k["title"] for k in data["knowledge"].values() for t in k["replaces"]}


def show(k, data):
    by = replaced(data).get(low(k["title"]))
    return "\n".join([f"{k['title']}: {k['state']} {k['kind']}, {k['published']}" + (f", by {k['maker']['name']} ({k['maker']['kind']})" if k.get("maker") else "") + (f"  [replaced by {by}]" if by else ""), f"   {k['what']}",
                      f"   effect: {g.effect_line(k)}. For {k['applies_to']}", *(f"   use: {x}" for x in k["how_to_use"]), *(f"   limit: {x}" for x in k["limits"]),
                      *(["   projects: " + ", ".join(k["projects"])] if k["projects"] else []), f"   source: {k['source']}"])


def brief_line(k, by, size=130):
    text = k["what"] if len(k["what"]) <= size else k["what"][:size].rsplit(" ", 1)[0] + " ..."
    return f"{k['title']}: {k['state']} {k['kind']}" + (f"  [replaced by {by}]" if by else "") + f". {text}"


def domain(text, topic):
    """Everything about one domain, in full."""
    data = read(text)
    return "\n".join([f"KNOWLEDGE in {topic}", *(show(k, data) for k in data["knowledge"].values() if k["topic"] == topic), "", "PAPERS", *(f"{x['title']}: {x['gist']}" for x in data["paper"].values() if x["topic"] == topic), "", "PROJECTS", g.history(text, topic)])


def overview(text, today=None):
    """What a session has to know at its start. It stays short: domain, find, known and paper show the rest."""
    data, out, today = read(text), [], today or date.today()
    by = replaced(data)
    if data["broken"]:
        out += ["PROBLEM: these entries were changed or did not pass the rules. Do not trust them, and say so in the report:", *data["broken"], ""]
    empty = [n for n, k in (("knowledge", "knowledge"), ("projects", "projects"), ("briefs", "brief"), ("nights", "nights")) if not data[k]]
    if empty:
        out += [f"INCOMPLETE: nothing was loaded for {', '.join(empty)}. Load these collections first. Go on only when they are empty in the store as well", ""]
    if not data["part"]:
        out += ["NOT LOADED: what is in use. It is only in mine.jsonl on the person's computer. Load it, or say that this part is missing, and never guess it", ""]
    last = deadlines(data, today)
    out += ["WHAT WE COLLECT FOR. The command kit shows everything found for one of these"]
    for job, (what, areas) in g.JOBS.items():
        bare = gaps(data, areas)
        out.append(f"{job}: {what}. Proven practice in {len(areas) - len(bare)} of {len(areas)} domains" + (f", missing: {', '.join(bare)}" if bare else ""))
    need = sorted({t for _, a in g.JOBS.values() for t in gaps(data, a)}, key=lambda t: -sum(t in a for _, a in g.JOBS.values()))
    out += ["Search these gaps first, they matter for the most kinds of work: " + (", ".join(need[:6]) or "none"), ""]
    skills = [c for c in data["projects"] if c.get("kind") == "skill"]
    bare = [job for job, (_, areas) in g.JOBS.items() if not any(c["area"] in areas and status(c, data) in ("using", "implement", "between") for c in skills)]
    out += [f"SKILLS: {len(skills)} single skills are known, {sum(c['decision'] == 'WORTH IT' for c in skills)} of them worth it. No good or promising one yet for: {', '.join(bare) or 'none'}", ""]
    apps = [c for c in data["projects"] if c.get("kind") == "app"]
    stale = [c["tool"] for c in apps if c["decision"] not in ("SKIP", "AVOID", "PASSED") and (today - date.fromisoformat(c["app"]["free"]["checked"])).days > g.FREE_AGAIN]
    out += [f"APPS AND SERVICES: {len(apps)} are known. " + "; ".join(f"{r}: {', '.join(c['tool'] for c in apps if c['app']['reach'] == r) or 'none'}" for r in g.REACH), *(["Their free plan was read long ago, look again: " + ", ".join(stale)] if stale else []), ""]
    from . import library
    kept = [s for s in data["source"].values() if s["state"] != "dropped"]
    out += [f"LIBRARY: {len(kept)} sources, {sum(s['state'] == 'trusted' for s in kept)} trusted. Before any search on the internet run the command sources with the domain, and seen with a link. Worth reading again: " + (", ".join(s["title"] for s in kept if library.due(s, today)) or "none"), ""]
    unchecked = [c["tool"] for c in data["projects"] if status(c, data) == "using" and c["decision"] != "WORTH IT"]
    out += ["IN USE WITHOUT A GOOD FULL REVIEW, review these before any new find: " + ", ".join(unchecked), ""] if unchecked else []
    out += ["OPEN DEADLINES", *(f"{d}: {t} {s}" for d, t, s in last), ""] if last else []
    out += ["WHAT IS IN USE. Private: it never goes into the store, the repository or a brief", *(f"{p['part']}: {p['uses']}. {p['purpose']}" + "".join(f"\n   weak: {w}" for w in p["weak"]) + (f"\n   installed or in use: {', '.join(p['projects'])}" if p.get("projects") else "") for p in data["part"].values())]
    out += ["", "TO DECIDE. Ask these by number, so that the answer can be: 1 yes, 2 no", *([f"{n}. {u['title']}? ({u['part']}) {u['why']}" for n, u in enumerate(waiting(data), 1)] or ["nothing"])]
    done = [f"{u['state']}: {u['title']} ({u['part']}). {u['reason']}" for u in data["upgrade"].values() if u["state"] != "recommended"]
    out += ["DECIDED", *done] if done else []
    out += ["", f"KNOWLEDGE, {len(data['knowledge'])} entries. The command find shows them in full"]
    for topic in g.AREAS:
        here = sorted((k for k in data["knowledge"].values() if k["topic"] == topic), key=lambda k: (-(STATES + ("",)).index(k["state"]) if k["state"] in STATES else 1, k["title"]))
        out += [f"== {topic}", *(brief_line(k, by.get(low(k["title"]))) for k in here)] if here else []
    bare = [x.get("title") or x["tool"] for x in [*data["knowledge"].values(), *data["paper"].values(), *data["projects"]] if not x.get("maker")]
    out += ["", "MAKER MISSING, find out who made these and use the command label: " + ", ".join(bare)] if bare else []
    out += ["", "PAPERS, already read. The command paper shows the note, so do not open them again", *(x["title"] for x in data["paper"].values())] if data["paper"] else []
    out += ["", "REPLACED, only the lessons are kept", *(f"{x['title']} -> {x['replaced_by']}: " + " ".join(x["lessons"]) for x in data["lesson"].values())] if data["lesson"] else []
    recent = sorted(data["brief"].values(), key=lambda b: b["date"], reverse=True)[:7]
    out += ["", "LAST BRIEFS, do not repeat", *(f"{b['date']} {b['title']}: " + "; ".join(i["headline"] for i in told(b) + b.get("dangers", [])) for b in recent)]
    return "\n".join(out) + "\n\nPROJECTS\n" + g.history(text)


def find(text, wanted):
    """Search both databases at once and follow the links in both directions."""
    data, asked = read(text), [low(w) for w in wanted if low(w)]
    fits = lambda d: sum(w in low(str(d)) for w in asked)
    out = []
    known = sorted((k for k in data["knowledge"].values() if fits(k)), key=fits, reverse=True)[:12]
    cards = sorted((c for c in data["projects"] if fits(c)), key=fits, reverse=True)[:12]
    for k in known:
        out.append("KNOWLEDGE  " + show(k, data))
    for c in cards:
        out.append("PROJECT    " + g.show(c))
        out += [f"   does: {k['title']} ({k['state']})" for k in data["knowledge"].values() if g.plain_name(c["tool"]) in {g.plain_name(p) for p in k["projects"]}]
    out += [f"PAPER      {x['title']}: {x['gist']} Full note: paper DATABASE {x['title'].split()[0]}" for x in data["paper"].values() if fits(x)]
    out += [f"REPLACED   {x['title']} ({', '.join(x['retired'])}) by {x['replaced_by']}. {x['why']} " + " ".join(x["lessons"]) for x in data["lesson"].values() if fits(x)]
    names = {low(k["title"]) for k in known} | {low(c["tool"]) for c in cards}
    out += [f"UPGRADE    {u['state']}: {u['title']}. {u['reason'] or u['why']}" for u in data["upgrade"].values() if fits(u) or names & {low(b) for b in u["based_on"]}]
    out += [f"BRIEF      {b['date']}: {i['headline']}" for b in data["brief"].values() for i in told(b) + b.get("dangers", []) if fits(i) or names & {low(s) for s in i.get("stored", [])}]
    return "\n".join(out) or "Nothing in either database."
