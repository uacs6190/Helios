"""The library of good sources. It remembers which sites and pages proved right, what they are good for and when they were last read,
so that a search starts there and not from zero. A place in the library is a reason to look there first, never a proof for a claim."""
import re
from collections import Counter
from datetime import date

from . import base, guard as g

KINDS = {                                            # what a source can be asked for
    "official": "the maker of a thing about its own product: releases, limits, instructions. Its promises are still only claims",
    "tester": "measures things itself and shows how", "research": "papers or studies with a method",
    "reporter": "reports what happened and names where it comes from", "expert": "one person or team about work they do themselves",
    "directory": "lists names. Good for finding, never for judging"}
RESULTS = ("right", "wrong", "open")
STATES = ("trusted", "on trial", "names only", "dropped")
SHARED = (*g.SHARED, "substack.com")                 # here one address holds many authors, so only the exact place counts


def place(url):
    """The address as the library compares it: site and path, without what does not change the page."""
    return base.page(url).split("?")[0].rstrip("/")


def covers(source, url):
    """Does this page belong to the source?"""
    here, there = place(source["link"]), place(url)
    if "/" in here or here in SHARED:
        return there == here or there.startswith(here + "/")
    host = there.split("/")[0]
    return host == here or host.endswith("." + here)


def source(r, data, today):
    """One source. Earlier checks and pages stay, so a mistake is never forgotten."""
    wrong = [f"{k}: missing or too short" for k, n in (("title", 2), ("good_for", 20), ("not_for", 10), ("how", 15)) if not g.said(r.get(k), n)] + g.maker_problems(r)
    topics = [t for t in r.get("topics") or [] if t in g.AREAS] if isinstance(r.get("topics"), list) else []
    if not topics or len(topics) != len(r["topics"]):
        wrong.append("topics: one or more domains from the list")
    if not g.link(r.get("link")):
        wrong.append("link: the https address of the site, or of the part that is meant")
    if r.get("kind") not in KINDS:
        wrong.append("kind: must be one of " + ", ".join(KINDS))
    every = r.get("changes_every")
    if isinstance(every, bool) or not isinstance(every, int) or not 1 <= every <= 365:
        wrong.append("changes_every: after how many days it is worth reading again, 1 to 365")
    read = base.day(r.get("last_read"))
    if not read or read > today or len(str(r.get("last_read"))) != 10:
        wrong.append("last_read: the day on which it was really opened, YYYY-MM-DD")
    if wrong:
        raise g.Refused("\n".join(wrong))
    before = data["source"].get(base.low(r["title"]))
    twin = next((s for s in data["source"].values() if s is not before and place(s["link"]) == place(r["link"])), None)
    if twin:
        wrong.append(f"link: this address is already in the library as {twin['title']}")
    checks, pages = {(place(c["page"]), base.low(c["says"])): c for c in (before or {}).get("checks", [])}, {place(p["url"]): p for p in (before or {}).get("pages", [])}
    for number, c in enumerate(base.rows(r.get("checks")), 1):
        if not g.said(c.get("says"), 10) or not g.link(c.get("page")) or not covers(r, c["page"]) or c.get("result") not in RESULTS:
            wrong.append(f"checks.{number}: needs says, a page of this source and result ({', '.join(RESULTS)})")
        elif c["result"] != "open" and (not g.link(c.get("compared_with")) or covers(r, c["compared_with"]) or not g.said(c.get("who"), 2)):
            wrong.append(f"checks.{number}: right or wrong needs compared_with, a page outside this source, and who wrote it")
        else:
            old = checks.get((place(c["page"]), base.low(c["says"])))
            if old and old["result"] == "wrong" and c["result"] != "wrong" and not g.said(c.get("because"), 20):
                wrong.append(f"checks.{number}: this was wrong before. Say under because why it is {c['result']} now")
                continue
            checks[place(c["page"]), base.low(c["says"])] = {**{k: g.words(c.get(k), 300) for k in ("says", "page", "result", "compared_with", "who", "because")}, "day": today.isoformat()}
    for number, p in enumerate(base.rows(r.get("pages")), 1):
        if not g.link(p.get("url")) or not covers(r, p["url"]) or not g.said(p.get("holds"), 10):
            wrong.append(f"pages.{number}: needs a url of this source and holds, what can be found there")
        else:
            pages[place(p["url"])] = {"url": p["url"], "holds": g.words(p["holds"], 250), "read": today.isoformat()}
    if r.get("dropped") and not g.said(r["dropped"], 15):
        wrong.append("dropped: say why this source is no longer used")
    if wrong:
        raise g.Refused("\n".join(wrong))
    checks = list(checks.values())
    right, bad = {place(c["page"]) for c in checks if c["result"] == "right"}, [c for c in checks if c["result"] == "wrong"]
    if r.get("dropped") or bad and len(bad) >= len(right):
        state = "dropped"
    elif r["kind"] == "directory":
        state = "names only"
    elif r["kind"] == "official" and pages and not bad or len(right) >= 2 and len(bad) * 4 <= len(right):
        state = "trusted"
    else:
        state = "on trial"
    return base.finish("source", {
        "title": g.words(r["title"], 100), "link": r["link"], "kind": r["kind"], "topic": topics[0], "topics": topics, "state": state, "good_for": g.words(r["good_for"], 400),
        "not_for": g.words(r["not_for"], 400), "how": g.words(r["how"], 400), "changes_every": every, "last_read": r["last_read"], "newest": g.words(r.get("newest"), 200),
        "checks": checks[-30:] if not bad else bad[-15:] + [c for c in checks if c["result"] != "wrong"][-15:], "pages": sorted(pages.values(), key=lambda p: p["read"])[-40:],
        "dropped": g.words(r.get("dropped"), 300), **g.maker_part(r)}, today, [])


def due(s, today):
    """Is it worth opening this source again?"""
    return (today - date.fromisoformat(s["last_read"])).days >= s["changes_every"]


def addresses(data):
    """Every page that any entry rests on: {place: [(day, name of the entry, what it says)]}."""
    out = {}

    def add(url, day, name, says=""):
        if g.link(url):
            out.setdefault(place(url), []).append((str(day)[:10], name, g.words(says, 160)))
    for k in data["knowledge"].values():
        add(k["source"], k["saved"], k["title"], k["what"])
        for e in k["evidence"]:
            add(e["url"], k["saved"], k["title"], e["says"])
    for x in data["paper"].values():
        add(x["link"], x["saved"], x["title"], x["gist"])
        add(x["pdf"], x["saved"], x["title"], x["gist"])
    for c in data["projects"]:
        add(c.get("link"), c["looked"], c["tool"], c["what"])
        add(((c.get("app") or {}).get("free") or {}).get("source"), c["looked"], c["tool"], ((c.get("app") or {}).get("free") or {}).get("plan"))
    for b in data["brief"].values():
        for i in base.told(b) + b.get("dangers", []) + b.get("footnotes", []) + b.get("alerts", []):
            add(i["source"], b["date"], f"brief of {b['date']}", i.get("headline") or i.get("text"))
    for s in data["source"].values():
        for p in s["pages"]:
            add(p["url"], p["read"], s["title"], p["holds"])
    return out


def seen(text, urls, today):
    """Was this page read before, and what do we know from it?"""
    data, out = base.read(text), []
    known = addresses(data)
    for url in urls:
        s = max((s for s in data["source"].values() if covers(s, url)), key=lambda s: len(place(s["link"])), default=None)
        about = f" Source: {s['title']}, {s['state']}" + (f". {s['dropped'] or 'It was wrong too often'}" if s["state"] == "dropped" else "") if s else ""
        hits = sorted(known.get(place(url), []), reverse=True)
        if not hits:
            out.append(f"NEW    {url}.{about}")
            continue
        old = s and s["state"] != "dropped" and (today - date.fromisoformat(hits[0][0])).days >= s["changes_every"]
        out.append(f"{'AGAIN ' if old else 'READ  '} {url}, on {hits[0][0]}.{about}" + (f". It changes about every {s['changes_every']} days, so look for what is new" if old else ""))
        out += [f"   {name}: {says}" for _, name, says in dict.fromkeys(hits)][:6]
    return "\n".join(out)


def often(data):
    """Sites that entries rest on again and again, but that nobody has checked for the library yet."""
    count = Counter()
    for url in addresses({**data, "projects": []}):        # the own page of a tool says nothing about how good a source is
        if any(covers(s, "https://" + url) for s in data["source"].values()):
            continue
        host = url.split("/")[0]
        count["/".join(url.split("/")[:2]) if host in SHARED else host] += 1
    return [(where, n) for where, n in count.most_common() if n >= 2 and where not in SHARED and not re.match(r"(arxiv\.org/(abs|pdf|html))$", where)]


def show(s, today):
    again = "read it again" if due(s, today) else "nothing new expected yet"
    return "\n".join([f"{s['title']}: {s['state']}, {s['kind']}, {s['link']}", f"   good for: {s['good_for']}", f"   not for: {s['not_for']}", f"   how: {s['how']}",
                      f"   last read {s['last_read']}, changes about every {s['changes_every']} days: {again}" + (f". Newest thing seen: {s['newest']}" if s["newest"] else ""),
                      f"   checked: {sum(c['result'] == 'right' for c in s['checks'])} right, {sum(c['result'] == 'wrong' for c in s['checks'])} wrong", *(f"   page: {p['url']} {p['holds']}" for p in s["pages"])])


def sources(text, wanted, today):
    """Where to look first for a domain or a few words."""
    data = base.read(text)
    asked, every = [base.low(w) for w in wanted if base.low(w)], sorted(data["source"].values(), key=lambda s: (STATES.index(s["state"]), s["title"].lower()))
    fits = [s for s in every if not asked or any(w in s["topics"] if w in g.AREAS else w in base.low(str(s)) for w in asked)]
    out = ["LOOK HERE FIRST. A good source is no proof: open the page and check the exact claim", *(show(s, today) for s in fits if s["state"] in STATES[:2])]
    names = [s for s in fits if s["state"] == "names only"]
    out += ["", "FOR NAMES ONLY", *(show(s, today) for s in names)] if names else []
    bad = [s for s in every if s["state"] == "dropped"]
    out += ["", "DO NOT USE", *(f"{s['title']}, {s['link']}: {s['dropped'] or 'wrong too often'}" for s in bad)] if bad else []
    more = often(data)
    out += ["", "USED OFTEN, NOT CHECKED YET. Check them and add the good ones: " + ", ".join(f"{w} ({n})" for w, n in more[:12])] if more else []
    return "\n".join(out if fits or bad or more else ["The library has nothing for this yet. Search, then add the sources that proved right."])
