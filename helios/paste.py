"""Turns a pasted list of projects into work: what is known already, what is new, and what has to be looked up first."""
import re

from . import base, guard as g

ADDRESS = re.compile(r"(?:https?://|www\.)[^\s<>\"'|)\]}]+", re.I)
REPO = re.compile(r"(?<![\w./@-])([A-Za-z0-9][\w-]{0,38}/[A-Za-z0-9][\w.-]{0,99})(?![\w/])")
CODE = ("github.com", "gitlab.com", "codeberg.org", "huggingface.co")
NOT_A_REPO = re.compile(r"^(and/or|n/a|w/o|yes/no|his/her|he/she|either/or|input/output|read/write|\d+/\d+)$", re.I)
PAPERS = ("arxiv.org", "openreview.net", "aclanthology.org", "doi.org")
TALKS = ("youtube.com", "youtu.be", "tiktok.com", "instagram.com", "x.com", "twitter.com", "reddit.com", "linkedin.com", "news.ycombinator.com", "medium.com", "substack.com")


def split(text):
    """[(name, kind)]: a project, a page that may name projects, or only words. Each once, in the order of the list."""
    out = {}

    def add(name, kind):
        name = name.strip().rstrip(".,;:!*`")
        if len(name) > 1:
            out.setdefault(g.plain_name(name), (name, kind))
    for line in str(text).splitlines():
        if line.rstrip().endswith(":") and not ADDRESS.search(line):
            continue                                             # a heading above a list
        rest = line
        for address in ADDRESS.findall(line):
            rest = rest.replace(address, " ")
            url = address.rstrip(".,;:!*`")
            host, _, path = re.sub(r"^(https?://)?(www\.)?", "", url, flags=re.I).partition("/")
            bits = [b for b in re.split(r"[?#]", path)[0].split("/") if b]
            if host.lower() in CODE and len(bits) >= 2:
                bits = bits[1:] if bits[0] in ("datasets", "spaces") and len(bits) > 2 else bits
                name = "/".join(bits[:2]).removesuffix(".git")
                deep = bits[4:-1] if bits[-1].lower() == "skill.md" else bits[4:]
                if bits[2:3] in (["tree"], ["blob"]) and deep and ("skills" in bits[4:] or bits[-1].lower() == "skill.md"):
                    name += "/" + deep[-1]                           # one single skill in a collection
                add(name if host.lower() == "github.com" else f"https://{host.lower()}/{name}", "project")
            elif host.lower() == "skills.sh" and len(bits) == 3:
                add("/".join(bits), "project")                       # the directory names the source, and the source is what counts
            elif any(host.lower() == t or host.lower().endswith("." + t) for t in PAPERS):
                add(re.sub(r"(arxiv\.org)/(?:pdf|html)/([\w.-]+?)(?:v\d+)?(?:\.pdf)?$", r"\1/abs/\2", url, flags=re.I), "paper")
            elif any(host.lower() == t or host.lower().endswith("." + t) for t in TALKS):
                add(url, "page")
            else:
                add(url, "project")
        repos = [r for r in REPO.findall(rest) if not NOT_A_REPO.match(r)]
        for r in repos:
            add(r, "project")
        words = re.sub(r"^\s*(?:[-*•>]+|\d+[.)])\s*", "", rest).strip(" \t-–—:|()[]*`")
        if not repos and not ADDRESS.search(line) and 1 < len(words) <= 80:
            for name in re.split(r"\s*[,;]\s*", words):
                add(name, "words")
    return list(out.values())


def intake(text, database):
    """(lines to read, cards of known projects that now carry the mark that the person asked for them)."""
    data, out, marked = base.read(database), [], {}
    where = {g.plain_name(d["tool"]): i for i, d in g.documents(database) if "tool" in d}
    gone, groups = base.gone(data), {"KNOWN": [], "NEW": [], "PAPER": [], "LOOK UP FIRST": [], "PAGE THAT MAY NAME PROJECTS": []}
    for name, kind in split(text):
        card = g.same(name, data["projects"])
        if not card and kind == "words":
            hits = [c for c in data["projects"] if g.plain_name(c["tool"]).split("/")[-1] == g.plain_name(name).replace(" ", "-")]
            card = hits[0] if len(hits) == 1 else None
        if card:
            groups["KNOWN"].append(f"{card['tool']}: {base.status(card, data)}, {card['decision']} on {card['looked']}. {card['why']}")
            if not card.get("suggested"):
                marked[where[g.plain_name(card["tool"])]] = g.sealed({**{k: v for k, v in card.items() if k != "seal"}, "suggested": True})
        elif kind == "paper":
            note = next((x["title"] for x in [*data["paper"].values(), *data["knowledge"].values()] if base.page(x.get("link") or x.get("source")) == base.page(name)), None)
            groups["KNOWN" if note else "PAPER"].append(f"{name}: already read, {note}" if note else name)
        elif base.low(name) in gone:
            groups["KNOWN"].append(f"{name}: replaced by {gone[base.low(name)]}")
        elif kind == "project":
            groups["NEW"].append(g.were_known(database, [name]).removeprefix("NEW").strip())
        else:
            groups["PAGE THAT MAY NAME PROJECTS" if kind == "page" else "LOOK UP FIRST"].append(name)
    for title, some in groups.items():
        out += [f"{title}, {len(some)}", *(f"- {x}" for x in some), ""] if some else []
    return out or ["No project was found in this text."], marked
