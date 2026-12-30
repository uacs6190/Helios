"""The rules around a review. Claude finds, reads and decides. This file makes sure that no check was skipped, that quotes
are real, and that a verdict is not better than its evidence. It never runs anything from a project."""
import hashlib
import inspect
import json
import os
import re
import stat
import subprocess
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit

from . import checks
from .archive import LimitExceeded, _Reader
from .collect import Collector, dependencies, parse_repo, readme_of
from .evidence import CODE, Item, around
from .model import CAUTION, DANGER, LEAD, Artifact, Limits, Subject
from .net import Net
from .verify import COMMENT, MEASURED, locate, squash

AGAIN_AFTER = 60                                   # days before the same tool may be judged again
CLEAR, WARN, BAD, OPEN = "NOTHING SERIOUS FOUND", "CAUTION", "DANGEROUS", "CANNOT TELL"
REAL, PARTLY, HYPE = "REAL", "PARTLY", "HYPE"
CALLS = ["AVOID", "SKIP", "WATCH", "WORTH IT"]     # from worst to best
STATES = ("done", "could not check")
AREAS = {                                            # the domains of AI, in the order in which they are shown
    "models": "new models and what they can do", "reasoning": "reasoning techniques and better answers at run time",
    "agents": "agent architecture and orchestration", "long-tasks": "autonomy and long tasks", "multi-agent": "several agents together",
    "coding": "coding agents and software engineering", "automation": "automation of workflows",
    "reliability": "preventing and finding hallucinations and mistakes", "evaluation": "evaluation, benchmarks and testing",
    "security": "prompt injection, isolation, supply chain",
    "ai-memory": "memory and context", "retrieval": "retrieval and knowledge systems",
    "claude-setup": "prompts, instruction files, skills, hooks and scripts that make Claude better",
    "ai-tools": "tool use, MCP and computer control", "token-saving": "speed, tokens and cost",
    "local-ai": "local models, smaller and faster models", "build-systems": "infrastructure, deployment and scaling",
    "leaders": "how leading teams and engineers work", "free-apis": "free AI services", "user-tools": "tools that help the person", "other": "anything else"}
JOBS = {                                             # kinds of work, and the domains that matter for each. They show where searching is worth most
    "app": ("build an app, a website or a program", ("coding", "build-systems", "evaluation", "security")),
    "agent": ("build an agent or an automation", ("agents", "automation", "multi-agent", "long-tasks", "ai-tools", "ai-memory", "reliability", "security")),
    "research": ("find something out or write about it", ("retrieval", "reliability", "reasoning", "ai-memory")),
    "data": ("work with data, numbers or strategies", ("evaluation", "reliability", "coding")),
    "local": ("run models on the own computer", ("local-ai", "models", "free-apis")),
    "any": ("every kind of work with an AI", ("claude-setup", "token-saving", "reliability", "models", "leaders", "user-tools"))}
MAKERS = {                                           # who stands behind it. This says who made it, never that it works
    "major company": "one of the large AI or software companies, or a team of it", "known figure": "a person with a well known record in AI or software",
    "research": "a university or a research lab", "foundation": "an industry body that keeps standards or shared projects",
    "company": "a smaller company", "open source": "people working together in public, not company level", "personal": "mainly one person, not company level", "unknown": "could not be found out"}
TRUST = ("uses it", "tested it", "recommends it", "accepted it")
MEASURES = ("speed", "quality", "ease")
CHANGES = ("better", "same", "worse", "unknown")
MATURITY = ("research", "tested", "in use", "established")
APPLIES = ("any model", "Claude", "other models only")
STANDING = ("standard", "established", "new", "niche", "unknown")      # how it stands in its field, with a source under used_by
MADE = ("yes", "partly", "no")
RUNS_OTHERS = ("local-ai", "free-apis")              # here a tool for other models is the point and no reason against it
FIRM = ("standard", "established")
SHORT = ("PASSED", "WAITING")                       # looked at but not reviewed in full
VERSUS = ("better", "similar", "worse", "different job")

CODE_CHECKS = {
    "identity": "Is this the original project, and not a copy or a look-alike?",
    "owner": "Who is behind it, how old is it, and did the owner change?",
    "install": "What runs during installation?",
    "downloads": "What does it fetch later, and is it checked? Were ready-made programs built from this code?",
    "hidden": "Is anything encoded, scrambled or missing its source?",
    "reach": "Which passwords, files, screens or rights can it reach?",
    "data_leaving": "Which addresses does it contact, and what is sent?",
    "agent_risk": "Can text it reads make it act? Are local ports open without a password?",
    "known_bad": "Known vulnerabilities, malware reports and problems in its dependencies",
    "new_or_wrapper": "What is really new, and what is only wrapped?",
    "independent_proof": "Who without ties to the author tested it?",
    "complaints": "What goes wrong for people, and is it answered?",
    "popularity": "Do stars, forks and issues fit together? This is never proof",
    "craft": "Is it made properly? Tests, handling of errors, releases, documentation, answers to security reports",
    "used_by": "Which known teams or professionals really use it, and what is the usual choice in this field?",
    "windows": "Windows support and difficulty of the setup",
    "cost": "Real cost and limits",
    "licence": "What the licence allows",
    "upkeep": "How many people carry it, and is it maintained?",
    "exit": "How easily can it be removed again, with the data?"}
SERVICE_CHECKS = {
    "identity": "Is this the real provider, and not a reseller or a look-alike?",
    "owner": "Who is behind it, and how does it pay for the free offer?",
    "data_use": "Who sees the data, how long is it kept, and is it used for training?",
    "account": "What does signing up require? Card, phone, identity?",
    "limits": "The true limits: per minute, per day, per model",
    "model_quality": "Which models are really behind it?",
    "terms": "What do the terms forbid or allow?",
    "independent_proof": "Who without ties to the provider tested it?",
    "complaints": "What goes wrong for people?",
    "used_by": "Which known teams or professionals really use it, and what is the usual choice in this field?",
    "cost": "What does it cost after the free part?",
    "upkeep": "How likely is the offer to disappear?",
    "exit": "How easily can one switch to something else?"}
METHOD_CHECKS = {
    "identity": "Is this the original text, and the current version of it?",
    "owner": "Who wrote it, and what have they built with it?",
    "hidden_text": "Does it hold hidden instructions, commands or links that an AI would follow?",
    "effect": "What exactly does it change, and why should that help?",
    "token_cost": "How many tokens does it add to every request, and what does it save?",
    "works_now": "Does it still fit today's models and versions, or fix a problem that is gone?",
    "conflicts": "Does it contradict the official guidance or something we already have?",
    "independent_proof": "Who without ties to the author measured or confirmed the effect?",
    "used_by": "Which known teams or professionals really use it, and what is the usual choice in this field?",
    "complaints": "Where does it fail or make results worse?",
    "licence": "May it be copied and changed?",
    "exit": "How easily can it be removed again?"}
SKILL_CHECKS = {
    "identity": "Is this the maker's own copy of the skill, and not one from a directory or a look-alike?",
    "owner": "Who wrote it, and is that person or team known for this kind of work?",
    "hidden_text": "Does any file hold hidden instructions, or orders that have nothing to do with the job?",
    "scripts": "What do its scripts and commands run, fetch or send? Say so when there are none",
    "reach": "Which tools, files, passwords and accounts does it use or ask for, also under allowed-tools?",
    "trigger": "Does the description say when to use it, so that it starts for the right job and stays quiet otherwise?",
    "content": "What does it hold that the model does not know already? Facts, exact commands and examples, or only general advice?",
    "token_cost": "How long is the description that is always loaded, the main file, and the files that are loaded when needed?",
    "works_now": "Does it still fit today's models and the current versions of the tools it names?",
    "conflicts": "Does it repeat or contradict a built-in ability, the official guidance or a skill we already know?",
    "independent_proof": "Who without ties to the author compared the work with and without it?",
    "used_by": "Which known teams or professionals really use it? Installs and stars are no answer",
    "complaints": "Where does it fail, start at the wrong time or make results worse?",
    "licence": "May it be copied and changed?",
    "upkeep": "When was it last changed, and does its maker keep it up to date?",
    "exit": "What stays behind when its folder is deleted?"}
ORIGINS = {                                          # where a skill comes from. This is no proof that it works
    "official": "made by the company or project whose product or format it is about", "professional": "published by a team or expert for the work they are known for",
    "independent": "by anyone else"}
APP_CHECKS = {
    "identity": "Is this the real maker and the real address, and not a look-alike or a reseller?",
    "owner": "Who is behind it, since when, and who paid for it so far?",
    "money": "How does it earn money, and why is a part free?",
    "free_plan": "What exactly stays free, for how long, and what are the limits? Read it on the maker's own page",
    "data_use": "Who sees the data, where is it kept, and is it used for training or sold?",
    "access": "What may it reach on the computer, in the network and in connected accounts?",
    "known_bad": "Known break-ins, weaknesses and outages, and how the maker dealt with them",
    "install": "What is installed or signed up for? Card, phone, administrator rights?",
    "independent_proof": "Who without ties to the maker tested it or uses it every day, and says so?",
    "used_by": "How many developers rely on it? A survey or known teams, never the maker's own count",
    "complaints": "What do people complain about, and why do they leave?",
    "windows": "On which systems does it run, and how hard is the first start?",
    "upkeep": "How likely is it to be sold, closed or put behind a price?",
    "replaces": "What do people do without it, and which open or built-in way does the same?",
    "exit": "How can one leave again, and take the data along?"}
REACH = {                                            # how much developers rely on an app, and what has to show it
    "daily tool": "most developers of a field use it nearly every day", "well known": "a common choice, but many do without it", "upcoming": "young and growing, and known people already rely on it"}
UPCOMING = 4                                         # years after its start in which an app can still be called upcoming
FREE_AGAIN = 90                                      # days after which a free plan has to be looked up again
SORTS = {"skill": "skills", "app": "apps"}           # cards that are kept apart from ordinary projects, and their part of the brief
CHECKS = {"app": APP_CHECKS, "code": CODE_CHECKS, "service": SERVICE_CHECKS, "method": METHOD_CHECKS, "skill": SKILL_CHECKS}
VITAL = {"app": ("identity", "free_plan", "data_use", "access", "known_bad", "independent_proof"),
         "code": ("identity", "install", "downloads", "hidden", "reach", "data_leaving", "agent_risk", "known_bad", "independent_proof", "craft"),
         "service": ("identity", "data_use", "limits", "terms", "independent_proof"),
         "method": ("identity", "hidden_text", "works_now", "independent_proof"),
         "skill": ("identity", "hidden_text", "scripts", "reach", "trigger", "content", "works_now", "independent_proof")}
DANGER_CHECKS = {"app": ("identity", "data_use", "access", "known_bad"), "code": VITAL["code"][:-2], "service": ("identity", "data_use", "terms"), "method": ("identity", "hidden_text"),
                 "skill": ("identity", "hidden_text", "scripts", "reach")}
# The maker of a model may explain how it works. That is official guidance, but no proof of a measured gain.
OFFICIAL = ("anthropic.com", "claude.com", "openai.com", "ai.google.dev", "learn.microsoft.com", "modelcontextprotocol.io", "nist.gov", "owasp.org")
SAFE = re.compile(r"\b(is|are|looks?|seems?|completely|perfectly|totally|100%)\s+safe\b|\bsafe\s+to\s+(use|install|run)\b", re.I)


# Sites where many people publish. The same address does not mean the same author.
SHARED = ("github.com", "gist.github.com", "huggingface.co", "npmjs.com", "pypi.org", "arxiv.org", "openreview.net", "medium.com", "dev.to", "reddit.com",
          "news.ycombinator.com", "youtube.com", "x.com", "linkedin.com")


QUICK = {"danger": "which reports of malware, leaks or takeovers were searched, and what was found",
         "proof": "who outside the makers tested it, and with what result, or that nobody was found",
         "compared": "how it differs from what we have, and from the simplest known way"}


class Refused(Exception):
    """The record breaks a rule. The message lists everything that is wrong."""


def seal(record):
    body = {k: v for k, v in record.items() if k != "seal"}
    return hashlib.sha256((json.dumps(body, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()


def verdict_rules():
    """Changes only when the rules for a verdict change. A change of the display or of the brief leaves the reviews valid."""
    parts = [*(inspect.getsource(f) for f in (_judge, own, rivals)), (Path(__file__).parent / "checks.py").read_text(encoding="utf-8"), repr((CHECKS, VITAL, DANGER_CHECKS, OFFICIAL, SHARED, RUNS_OTHERS, FIRM))]
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:16]


def rules_version():
    """Changes with any part of the program, so that a scan and its review come from the same version."""
    digest = hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


# ------------------------------------------------------------------- reading a project

def read_folder(folder, limits):
    """Read a clone as plain data. Links are reported, never followed."""
    root, reader = Path(folder), _Reader(limits)
    for base, folders, names in os.walk(root, followlinks=False):
        if Path(base) == root and ".git" in folders:
            folders.remove(".git")
        for name in sorted(names) + [f for f in folders if (Path(base) / f).is_symlink()]:
            path = Path(base) / name
            relative = reader.name(path.relative_to(root).as_posix())
            if relative is None:
                continue
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                target = os.readlink(path)
                if target.startswith("/") or not (path.parent / target).resolve().is_relative_to(root.resolve()):
                    reader.problems.append(f"link points outside the folder: {relative[:120]!r}")
            elif stat.S_ISREG(mode):
                with open(path, "rb") as stream:
                    reader.add(relative, path.stat().st_size, stream)
            else:
                reader.problems.append(f"special file: {relative[:120]!r}")
    if not reader.files:
        raise Refused("the folder is empty")
    digest = hashlib.sha256("\n".join(f"{p} {f.sha256}" for p, f in sorted(reader.files.items())).encode()).hexdigest()
    return reader, digest


def git(folder, *words):
    done = subprocess.run(["git", "-C", str(folder), *words], capture_output=True, text=True, timeout=60)
    return done.stdout.strip() if done.returncode == 0 else ""


def inside(folder, path):
    """The folder of one skill in a clone. It must not lead out of the clone."""
    root = Path(folder).resolve()
    part = (root / path).resolve()
    if not part.is_relative_to(root) or not part.is_dir():
        raise Refused(f"{path!r} is not a folder in this project")
    return part


def skill_facts(folder, path, files):
    """What the open format for skills asks for, and how much text the skill loads."""
    main = files.get("SKILL.md")
    if main is None or not main.text:
        raise Refused("this folder has no SKILL.md. Give the folder of one single skill")
    head = re.match(r"\ufeff?---\s*\n(.*?)\n---\s*(?:\n|$)(.*)", main.text.replace("\r\n", "\n"), re.S)
    top, body = (head[1], head[2]) if head else ("", main.text)

    def field(name):
        found = re.search(rf"^{name}:[ \t]*(.*(?:\n[ \t]+.*)*)", top, re.M)
        return re.sub(r"^[>|][+-]?\s+", "", squash(found[1])).strip("\"' ") if found else ""
    name, about, wrong = field("name"), field("description"), []
    place = path.strip("/").split("/")[-1] if path.strip("/.") else ""
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        wrong.append("its name breaks the open format")
    elif place and place != name:
        wrong.append("its name differs from its folder, which breaks the open format")
    if not 1 <= len(about) <= 1024:
        wrong.append("its description is missing or longer than 1024 characters")
    if len(body.split("\n")) > 500:
        wrong.append("its main file is longer than 500 lines, and all of it is loaded each time")
    texts = [f for f in files.values() if f.text]
    return {"name": name or place or Path(folder).name, "path": path, "description": about[:1024], "allowed_tools": field("allowed-tools"), "problems": wrong,
            "always_loaded": len(name) + len(about), "main_file": len(main.text), "other_text": sum(len(f.text) for f in texts) - len(main.text),
            "scripts": sorted(f.path for f in texts if checks.SCRIPT.search(f.path))}


def scan(folder, repo, net=None, limits=None, path=""):
    """Reads a project, or with path one single skill in it."""
    limits = limits or Limits()
    repo = parse_repo(repo)
    commit, origin = git(folder, "rev-parse", "HEAD"), git(folder, "remote", "get-url", "origin")
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or parse_repo(origin).lower() != repo.lower():
        raise Refused(f"the folder is not a clone of {repo}")
    reader, digest = read_folder(inside(folder, path) if path else folder, limits)
    skill = skill_facts(folder, path, reader.files) if path else None
    subject = Subject(repo.split("/")[1], repo)
    subject.artifacts.append(Artifact("repo", repo, commit, f"https://github.com/{repo}", digest, reader.files, reader.problems, reader.unread))
    subject.sources["repository"] = "ok"
    collector = Collector(net or Net(limits), limits)
    collector.source(subject, "packages", collector.packages)      # what people really install, compared with the code
    if re.fullmatch(r"(registry\.npmjs\.org|pypi\.org): not found \(404\)(; (registry\.npmjs\.org|pypi\.org): not found \(404\))*", subject.sources["packages"]):
        subject.sources["packages"] = "ok, the name in the project is not published anywhere"
    findings, _ = checks.scan(subject)
    rows = []
    for number, f in enumerate(findings, 1):
        near, first, _ = around(subject, f)
        rows.append({"id": f"S{number}", "level": f.level, "check": f.check, "title": f.title, "where": f.where, "line": f.line,
                     "quote": f.quote[:300], "near": near[:1200], "near_from_line": first})
    exact = set().union(*(dependencies(a)[0] for a in subject.artifacts))
    facts = checks.facts(subject)
    if path and facts.get("license") == "none found":            # the licence of a collection lies beside its skills
        above, _ = read_folder(folder, limits)
        subject.artifacts[0].files = {p: f for p, f in above.files.items() if "/" not in p}
        facts.update({k: v for k, v in checks.facts(subject).items() if k.startswith("license")})
        subject.artifacts[0].files = reader.files
    return {"repo": repo, "commit": commit, "files_hash": digest, "files": len(reader.files), "findings": rows, "facts": facts,
            "unread": [p for a in subject.artifacts for p in a.unread], "packages": subject.sources["packages"],
            "installs": [{"kind": a.kind, "name": a.name, "version": a.version, "sha256": a.sha256} for a in subject.artifacts[1:]],
            "runs_on_install": sorted({f"{a.kind}:{i.path}" for a in subject.artifacts for i in checks.install_files(a)}),
            "workflows": sorted(p for p in reader.files if p.startswith(".github/workflows/")),
            "programs": sorted(p for p in reader.files if checks.BINARY.search(p))[:40],
            "dependencies": len(exact), "rules": rules_version(), **({"skill": skill} if skill else {})}


# ------------------------------------------------------------------------ the record

CARD = {"job": "the one job it does, in a few words", "also_known_as": ["old names, package names"],
        "positives": ["one short, concrete line each"], "negatives": ["one short, concrete line each"]}
MADE_BY = {"maker": {"name": "person, team or company", "kind": ", ".join(MAKERS), "why": "how that is known, for example the licence, the organisation page or the record of the person"},
           "trusted": [{"who": "a major company, known figure or conference without ties to the makers", "how": " or ".join(TRUST), "url": "where that can be read"}]}
CARD.update(MADE_BY)


APP = {"free": {"plan": "what stays free, in plain words", "limits": "what the free plan does not allow", "card": "yes, no or unknown: is a payment card needed?", "source": "https page of the maker that says so", "checked": "YYYY-MM-DD"},
       "reach": " or ".join(REACH), "reach_proof": [{"who": "a survey, a known team or an expert without ties to the maker", "says": "what it shows", "url": "https"}],
       "started": "YYYY or YYYY-MM", "without_it": "what people do instead", "runs_on": "Windows, Mac, Linux, phone, browser"}


def app_problems(record, today):
    """An app needs a free plan that was looked up, and proof from outsiders that people rely on it."""
    a, wrong = record.get("app") if isinstance(record.get("app"), dict) else {}, []
    free = a.get("free") if isinstance(a.get("free"), dict) else {}
    if not said(free.get("plan"), 15) or not said(free.get("limits"), 5) or free.get("card") not in ("yes", "no", "unknown") or not link(free.get("source")):
        wrong.append("app.free: needs plan, limits, card (yes, no or unknown) and the page of the maker. Without a free plan it is no find for this part. A trial that ends is not a free plan")
    try:
        looked = date.fromisoformat(str(free.get("checked")))
    except ValueError:
        looked = None
    if not looked or not today - timedelta(days=FREE_AGAIN) <= looked <= today:
        wrong.append(f"app.free.checked: the day on which the free plan was read, at most {FREE_AGAIN} days ago")
    started = re.fullmatch(r"(\d{4})(-\d{2})?", str(a.get("started")))
    if not started or int(started[1]) > today.year:
        wrong.append("app.started: the year in which it became available")
    if not said(a.get("without_it"), 10) or not said(a.get("runs_on"), 3):
        wrong.append("app: needs without_it and runs_on")
    fake, proof = {"tool": str(record.get("tool")), "link": record.get("link"), "own_places": record.get("own_places") or []}, {}
    for number, p in enumerate(a.get("reach_proof") if isinstance(a.get("reach_proof"), list) else [], 1):
        if not isinstance(p, dict) or not said(p.get("who"), 2) or not said(p.get("says"), 10) or not link(p.get("url")):
            wrong.append(f"app.reach_proof.{number}: needs who, says and url")
        elif link(record.get("link")) and own(p["url"], fake, p["who"]):
            wrong.append(f"app.reach_proof.{number}: that page belongs to the maker, who cannot vouch for itself")
        else:
            proof[p["who"].lower().strip()] = link(p["url"]).hostname
    need = 2 if a.get("reach") == "daily tool" else 1
    if a.get("reach") not in REACH:
        wrong.append("app.reach: must be one of " + ", ".join(REACH))
    elif len(proof) < need or len(set(proof.values())) < need:
        wrong.append(f"app.reach: {a['reach']} needs {need} outside {'pages from different places' if need == 2 else 'page'} under reach_proof. Downloads and stars do not count")
    if a.get("reach") == "upcoming" and started and today.year - int(started[1]) > UPCOMING:
        wrong.append(f"app.reach: it started in {started[1]}, so it is not upcoming any more")
    return wrong


def app_part(record):
    a = record["app"]
    return {"free": {k: words(a["free"][k], 400) for k in APP["free"]}, "reach": a["reach"], "reach_proof": [{k: words(p[k], 300) for k in ("who", "says", "url")} for p in a["reach_proof"]][:6],
            **{k: words(a[k], 300) for k in ("started", "without_it", "runs_on")}}


def template(kind):
    if kind == "card":
        return {"kind": "skill for one single skill, app for an app, service or company, otherwise empty", "app": APP, "origin": "only for a skill: " + ", ".join(ORIGINS), "tool": "owner/name or product name, for a skill owner/name/skill", "link": "https://...", "area": "one of: " + ", ".join(AREAS), "what": "two or three sentences",
                **CARD, "decision": "PASSED or WAITING", "why": "why it was not chosen, or why it is worth a review later", "version": "if known",
                "again_because": "only for a project that is stored already: what changed", "suggested": "true when the person asked for it, otherwise false", "quick": dict(QUICK)}
    table = CHECKS[kind]
    record = {
        "kind": kind, "tool": "owner/name or product name", "link": "https://...", "area": "one of: " + ", ".join(AREAS),
        "what": "two or three sentences in plain words", **CARD,
        "again_because": "only for a tool that was judged recently: what changed",
        "against_known": [{"tool": "each tool the rules ask about", "answer": " or ".join(VERSUS), "why": ""}],
        **EFFECT, "maturity": ", ".join(MATURITY), "standing": " or ".join(STANDING), "made_properly": " or ".join(MADE),
        "own_places": ["every website and account that belongs to the makers"],
        "checks": {k: {"question": q, "state": "done or could not check", "note": "what was found", "source": "file in the project, or https link"}
                   for k, q in table.items()},
        "claims": [{"claim": "the project's exact words", "where": "README.md, or an https link for a service",
                    "result": "confirmed, contradicted or not found",
                    "proof": {"kind": "code, independent" + (" or official" if kind in ("method", "skill") else ""), "file": "for code", "quote": "exact words", "url": "for independent",
                              "who": "who tested it", "hardware": "what it was tested on"}}],
        "warnings": [{"level": "danger or caution", "title": "", "why": "", "source": "file or https link", "quote": "exact words"}],
        "plain_alternative": {"name": "the simplest well-known way", "comparison": "", "gain": "large, small, none or unknown"},
        "best_competitor": {"name": "", "comparison": ""},
        "needs": {"vram_gb": None, "ram_gb": None, "other": "system, disk, accounts"},
        "catch": "", "against": "the strongest case against this verdict", "against_search": "the search that was made for it",
        "call": "WORTH IT, WATCH, SKIP or AVOID", "reason": "", "sure": "high, medium or low", "would_change": "what would change the call"}
    if kind != "service":
        record["scan_answers"] = {"S1": {"answer": "real or harmless", "why": "", "file": "", "quote": "code that shows it, not a comment"}}
    if kind == "skill":
        record.update(tool="owner/name/skill, as the scan names it", origin=" or ".join(f"{k} ({v})" for k, v in ORIGINS.items()))
    if kind == "app":
        record["app"] = APP
    if kind not in ("code", "app"):
        record["nothing_is_installed"] = True
    return record


def effect_problems(record):
    """Speed, quality and ease of use, for the person and for the AI. These three decide whether something is worth it."""
    effect, wrong = record.get("effect") if isinstance(record.get("effect"), dict) else {}, []
    for name in MEASURES:
        row = effect.get(name) if isinstance(effect.get(name), dict) else {}
        if row.get("change") not in CHANGES or not said(row.get("why"), 10):
            wrong.append(f"effect.{name}: needs change ({', '.join(CHANGES)}) and why")
    if record.get("applies_to") not in APPLIES:
        wrong.append("applies_to: must be one of " + ", ".join(APPLIES))
    return wrong


def effect_part(record):
    return {"effect": {n: {"change": record["effect"][n]["change"], "why": words(record["effect"][n]["why"], 250)} for n in MEASURES},
            "applies_to": record["applies_to"]}


def effect_line(record):
    return ", ".join(f"{n} {record['effect'][n]['change']}" for n in MEASURES) if record.get("effect") else ""


EFFECT = {"effect": {n: {"change": ", ".join(CHANGES), "why": "for the person and for the AI"} for n in MEASURES}, "applies_to": ", ".join(APPLIES)}


def said(value, least=1):
    return isinstance(value, str) and len(squash(value)) >= least


def words(value, most=1500):
    return squash(value)[:most] if isinstance(value, str) else ""


def link(value):
    try:
        parts = urlsplit(value) if isinstance(value, str) else None
        return parts if parts and parts.scheme == "https" and "." in (parts.hostname or "") else None
    except ValueError:
        return None


def own(url, record, who=""):
    """Does this page belong to the makers? Then it is their word, not a test. A stranger's report in their issues is not."""
    parts = link(url)
    owner = record["tool"].split("/")[0].lower()
    if parts.hostname.lower() == "github.com" and re.fullmatch(r"/[^/]+/[^/]+/(issues|discussions)/\d+/?", parts.path) and who.strip().lower() != owner:
        return False
    host = parts.hostname.lower().removeprefix("www.")
    path = parts.path.lower().strip("/") + "/"
    places = [str(p).lower().removeprefix("https://").removeprefix("www.").strip("/") for p in record["own_places"]]
    if "/" in record["tool"]:
        places += [f"{h}/{owner}" for h in ("github.com", "raw.githubusercontent.com", "huggingface.co")] + [f"{owner}.github.io"]
    main = link(record["link"])
    if main:
        site = main.hostname.lower().removeprefix("www.")
        places.append(site + main.path.lower().rstrip("/") if site in SHARED else site)      # on a shared site only this page is theirs
    for place in filter(None, places):
        name, _, rest = place.partition("/")
        if (host == name or host.endswith("." + name)) and (not rest or path.startswith(rest.strip("/") + "/")):
            return True
    return False


class Folder:
    """The project's files, for looking up quotes."""

    def __init__(self, files):
        self.files = files

    def find(self, path, quote, code=False):
        """Line of a quote. With code=True, documents and comments do not count."""
        item = self.files.get(str(path).removeprefix("repo:").removeprefix("./"))
        if item is None or not item.text or not isinstance(quote, str):
            return None
        if code and not (checks.SCRIPT.search(item.path) or item.path.endswith((".json", ".toml", ".yml", ".yaml", ".cfg", "CMakeLists.txt"))):
            return None
        line = locate(Item("x", CODE, item.path, item.text), quote)
        if line is None:
            return None
        if code:
            wanted = squash(quote)
            hits = [l for l in item.text.split("\n") if len(l.strip()) > 3 and (squash(l) in wanted or wanted in squash(l))]
            if hits and all(COMMENT.match(l) for l in hits):
                return None
        return line


def judge(record, known=(), found=None, folder=None, today=None):
    """Returns the sealed result. Raises Refused with every problem at once."""
    try:
        return _judge(record, known, found, folder, today)
    except (TypeError, AttributeError, KeyError, IndexError) as error:
        raise Refused(f"a part of the record has the wrong form ({type(error).__name__}: {str(error)[:120]}). Compare it with the template") from None


def _judge(record, known, found, folder, today):
    today, wrong = today or date.today(), []
    kind = record.get("kind")
    if kind not in VITAL:
        raise Refused("kind must be code, service, method, skill or app")
    for key in ("tool", "link", "area", "what", "catch", "reason", "would_change", "against", "against_search"):
        if not said(record.get(key), {"against": 60, "reason": 20, "what": 20}.get(key, 3)):
            wrong.append(f"{key}: missing or too short")
    if not link(record.get("link")):
        wrong.append("link: must be an https address")
    if not isinstance(record.get("own_places"), list):
        wrong.append("own_places: must be a list, empty if there are none")
    wrong += card_problems(record, today)
    if record.get("call") not in CALLS:
        wrong.append("call: must be one of " + ", ".join(CALLS))
    wrong += effect_problems(record)
    if record.get("maturity") not in MATURITY:
        wrong.append("maturity: must be one of " + ", ".join(MATURITY))
    if record.get("standing") not in STANDING:
        wrong.append("standing: must be one of " + ", ".join(STANDING))
    if record.get("made_properly") not in MADE:
        wrong.append("made_properly: must be yes, partly or no")
    if record.get("sure") not in ("high", "medium", "low"):
        wrong.append("sure: must be high, medium or low")
    if wrong:
        raise Refused("\n".join(wrong))

    files = Folder({})
    if kind in ("code", "skill") or found:
        if not found or not folder:
            raise Refused("a code project or a skill needs scan.json and the folder")
        if (kind == "skill") != ("skill" in found):
            raise Refused("a skill is scanned with its own folder: scan FOLDER OWNER/NAME PATH. Everything else is scanned without a path")
        reader, digest = read_folder(inside(folder, found["skill"]["path"]) if kind == "skill" else folder, Limits())
        if digest != found["files_hash"] or found["rules"] != rules_version():
            raise Refused("the folder or the rules changed after the scan. Scan again")
        if record["tool"].lower() != (found["repo"] + ("/" + found["skill"]["name"] if kind == "skill" else "")).lower():
            raise Refused("the record and the scan are about different projects")
        files = Folder(reader.files)
    if kind not in ("code", "app") and record.get("nothing_is_installed") is not True:
        wrong.append("nothing_is_installed: if a program must be installed, judge that program as code")

    if kind == "skill" and record["standing"] in FIRM and len({t["who"].lower().strip() for t in record.get("trusted") or []}) < 2:
        wrong.append("standing: a skill is standard or established only when two known parties without ties to its maker use, tested or recommend it, each named under trusted with its page. Installs and stars do not count")

    # 0. What do we already have?
    before = same(record["tool"], known, record.get("also_known_as"))
    if before and before["decision"] not in SHORT and before["looked"] > (today - timedelta(days=AGAIN_AFTER)).isoformat() \
            and not said(record.get("again_because"), 20):
        wrong.append(f"again_because: {before['tool']} was judged on {before['looked']} ({before['decision']}). Say what changed, or drop it")
    given, versus = {}, []
    for row in record.get("against_known") or []:
        given[plain_name(row.get("tool"))] = row
    for card in rivals(record, known):
        row = given.get(plain_name(card["tool"]), {})
        if row.get("answer") not in VERSUS or not said(row.get("why"), 20):
            wrong.append(f"against_known: compare it with {card['tool']} ({card['decision']}: {card['what'][:120]}). "
                         f"Answer with {', '.join(VERSUS)}, and why")
        else:
            versus.append({"tool": card["tool"], "decision": card["decision"], "answer": row["answer"], "why": words(row["why"], 300)})

    def sourced(source):
        return bool(link(source)) or (isinstance(source, str) and source.removeprefix("repo:") in files.files)

    # 1. Every check has an answer and a source.
    table, given, unchecked = CHECKS[kind], record.get("checks"), []
    given = given if isinstance(given, dict) else {}
    for name in table:
        row = given.get(name) if isinstance(given.get(name), dict) else {}
        if row.get("state") not in STATES or not said(row.get("note"), 15):
            wrong.append(f"checks.{name}: needs a state ({' or '.join(STATES)}) and a note")
        elif row["state"] == "done" and not sourced(row.get("source")):
            wrong.append(f"checks.{name}: 'done' needs a source: a file in the project or an https link")
        elif row["state"] != "done":
            unchecked.append(name)

    # 2. Every warning of the fixed scan is answered. A serious one can be explained, but not removed.
    level, reasons, explained = 0, [], False
    answers = record.get("scan_answers") if isinstance(record.get("scan_answers"), dict) else {}
    for f in (found or {}).get("findings", []):
        if f["level"] == LEAD:
            continue
        a = answers.get(f["id"]) if isinstance(answers.get(f["id"]), dict) else {}
        if a.get("answer") not in ("real", "harmless") or not said(a.get("why"), 15):
            wrong.append(f"scan_answers.{f['id']}: answer this warning with real or harmless, and why ({f['title']}, {f['where']}:{f['line']})")
            continue
        if a["answer"] == "harmless":
            shown = files.find(a.get("file", ""), a.get("quote"), code=True)
            if shown is None:
                wrong.append(f"scan_answers.{f['id']}: 'harmless' needs an exact quote from code. Comments and documents do not count")
            elif f["level"] == DANGER:
                level, explained = max(level, 1), True
                reasons.append(f"serious scan warning explained but not removed: {f['title']}")
        else:
            level = max(level, 2 if f["level"] == DANGER else 1)
            reasons.append(f"{f['title']} ({f['where']}:{f['line']})")

    if kind == "skill" and found["skill"]["problems"]:
        level = max(level, 1)
        reasons += found["skill"]["problems"]

    # 3. Warnings by the reviewer need a real source.
    warnings = [w for w in record.get("warnings") or [] if isinstance(w, dict)]
    for number, w in enumerate(warnings, 1):
        if w.get("level") not in (DANGER, CAUTION) or not said(w.get("title"), 5) or not said(w.get("quote"), 12):
            wrong.append(f"warnings.{number}: needs level, title and an exact quote")
        elif not link(w.get("source")) and files.find(w.get("source", ""), w["quote"]) is None:
            wrong.append(f"warnings.{number}: the quote is not in {w.get('source')!r}")
        else:
            level = max(level, 2 if w["level"] == DANGER else 1)
            reasons.append(words(w["title"], 200))

    # 4. Claims. The project's own words prove nothing, and numbers need somebody else's test.
    counts, testers, claims = {"confirmed": 0, "contradicted": 0, "own word": 0, "not found": 0}, set(), []
    official = False
    for number, c in enumerate([c for c in record.get("claims") or [] if isinstance(c, dict)][:20], 1):
        where, proof = c.get("where", ""), c.get("proof") if isinstance(c.get("proof"), dict) else {}
        if not said(c.get("claim"), 12) or (files.find(where, c["claim"]) is None if kind == "code" or not link(where) else False):
            wrong.append(f"claims.{number}: these are not the exact words in {where!r}")
            continue
        result, note = c.get("result"), ""
        if result in ("confirmed", "contradicted"):
            measured = bool(MEASURED.search(c["claim"]))
            if proof.get("kind") == "code":
                line = files.find(proof.get("file", ""), proof.get("quote"), code=True)
                if line is None:
                    wrong.append(f"claims.{number}: the proof is not in the code. Comments and documents do not count")
                    continue
                if measured and result == "confirmed":
                    result, note = "own word", "a number or comparison needs an independent test"
            elif proof.get("kind") == "independent":
                if not link(proof.get("url")) or not said(proof.get("quote"), 12) or not said(proof.get("who"), 2):
                    wrong.append(f"claims.{number}: independent proof needs url, who and quote")
                    continue
                if own(proof["url"], record, words(proof["who"], 80)):
                    result, note = "own word", "that page belongs to the makers"
                elif measured and not said(proof.get("hardware"), 4):
                    wrong.append(f"claims.{number}: say what it was tested on, or 'not stated'")
                    continue
                else:
                    testers.add((link(proof["url"]).hostname.lower().removeprefix("www."), words(proof["who"], 80).lower()))
            elif proof.get("kind") == "official" and kind in ("method", "skill"):
                page = link(proof.get("url"))
                host = page.hostname.lower() if page else ""
                if not any(host == o or host.endswith("." + o) for o in OFFICIAL) or not said(proof.get("quote"), 12):
                    wrong.append(f"claims.{number}: official proof needs a quote and a page of " + ", ".join(OFFICIAL))
                    continue
                if measured and result == "confirmed":
                    result, note = "own word", "official guidance is no proof of a number"
                else:
                    official = True
            else:
                wrong.append(f"claims.{number}: proof.kind must be code or independent (or official for a method or a skill)")
                continue
        elif result != "not found":
            wrong.append(f"claims.{number}: result must be confirmed, contradicted or not found")
            continue
        counts[result] += 1
        claims.append({"claim": words(c["claim"], 300), "result": result, "note": note, "proof": {k: words(v, 400) for k, v in proof.items()}})
    total = sum(counts.values())
    if total < 3:
        wrong.append("claims: at least three of the main claims must be tested")

    # 5. Alternatives and needs.
    plain, rival = record.get("plain_alternative") or {}, record.get("best_competitor") or {}
    if not said(plain.get("name"), 2) or not said(plain.get("comparison"), 20) or plain.get("gain") not in ("large", "small", "none", "unknown"):
        wrong.append("plain_alternative: needs name, comparison and gain (large, small, none or unknown)")
    if not said(rival.get("name"), 2) or not said(rival.get("comparison"), 20):
        wrong.append("best_competitor: needs name and comparison")
    needs = record.get("needs") if isinstance(record.get("needs"), dict) else {}
    for key in ("vram_gb", "ram_gb"):
        if key not in needs or not (needs[key] is None or isinstance(needs[key], (int, float)) and not isinstance(needs[key], bool)):
            wrong.append(f"needs.{key}: a number, or null if it is unknown")
    everything = " ".join(words(record.get(k)) for k in ("what", "catch", "reason", "would_change")) + " ".join(
        words(v.get("note")) for v in given.values() if isinstance(v, dict))
    if SAFE.search(everything):
        wrong.append("never call a tool safe: say what was checked and what was not")
    if wrong:
        raise Refused("\n".join(wrong))

    # 6. The three answers.
    gaps = [n for n in DANGER_CHECKS[kind] if n in unchecked]
    if found and found["unread"]:
        gaps.append(f"{len(found['unread'])} files too large to read")
    if found and not found["packages"].startswith("ok"):
        gaps.append("the published package")
    danger = BAD if level == 2 else OPEN if gaps else WARN if level else CLEAR      # a caution never hides that something was not checked
    reasons += [f"not checked: {g}" for g in gaps]
    yes, no, own_word = counts["confirmed"], counts["contradicted"], counts["own word"]
    if no and no >= yes:
        substance = HYPE
    elif yes * 10 >= total * 7 and not no:
        substance = REAL
    elif yes * 10 >= total * 3:
        substance = PARTLY
    else:
        substance = HYPE if no or own_word * 2 >= total else OPEN
    proof = "strong" if len(testers) >= 2 else "medium" if testers or official else "weak"

    # 7. The best call that this evidence allows. The reviewer may always be stricter.
    best, limits = 3, []

    def cap(rank, why):
        nonlocal best
        limits.append(why)
        best = min(best, rank)

    if danger == BAD:
        cap(0, "it is dangerous")
    if substance == HYPE:
        cap(1, "its main claims do not hold up")
    if plain["gain"] == "none":
        cap(1, "the plain alternative does the same")
    if danger == OPEN:
        cap(2, "the danger question is still open")
    if explained and record["standing"] not in FIRM:           # a stranger could explain away a real attack, a known project is watched by many
        cap(2, "a serious scan warning was explained, and the project is not established enough to rely on that")
    if substance in (PARTLY, OPEN):
        cap(2, "too little of what it claims is confirmed")
    if proof == "weak":
        cap(2, "nobody independent was found who tested it")
    if plain["gain"] == "small" and kind not in ("method", "skill"):          # a method costs nothing and is removed in a minute
        cap(2, "the gain over the plain alternative is small")
    if plain["gain"] == "unknown":
        cap(2, "nobody has shown how much better it is than the plain alternative")
    if any(n in unchecked for n in VITAL[kind]):
        cap(2, "important checks could not be done: " + ", ".join(n for n in VITAL[kind] if n in unchecked))
    if (needs["vram_gb"] or 0) > checks.HOME_VRAM or (needs["ram_gb"] or 0) > checks.HOME_RAM:
        cap(2, f"it needs more than {checks.HOME_VRAM} GB video memory or {checks.HOME_RAM} GB memory")
    if record["made_properly"] != "yes":
        cap(1 if record["made_properly"] == "no" else 2, "it is not made properly" if record["made_properly"] == "no" else "it is only partly made properly")
    if found and found["facts"].get("license") == "none found":
        cap(2, "it has no licence, so there is no right to use it")
    changes = [record["effect"][n]["change"] for n in MEASURES]
    if "better" not in changes:
        cap(2 if "unknown" in changes else 1, "it is not shown to make anything faster, better or easier")
    if record["effect"]["quality"]["change"] == "worse":
        cap(2, "it lowers the quality")
    if record["maturity"] == "research":
        cap(2, "it is still research")
    if record["applies_to"] == "other models only" and record["area"] not in RUNS_OTHERS:
        cap(2, "it is made for other models: take the idea, not the tool")
    for v in versus:
        if v["decision"] == "WORTH IT" and v["answer"] in ("worse", "similar"):
            cap(1 if v["answer"] == "worse" else 2, f"we already have {v['tool']}, and this is {'worse' if v['answer'] == 'worse' else 'not better'}")
    twin = next((c for c in known if found and c.get("files_hash") == found["files_hash"] and plain_name(c["tool"]) != plain_name(record["tool"])), None)
    if twin:
        cap(1, f"its files are identical to {twin['tool']}")
    wanted = CALLS.index(record["call"])
    if wanted == 0 and danger != BAD:
        raise Refused("call: AVOID is for danger. Add the danger as a warning with its source, or use SKIP")
    call = CALLS[min(wanted, best)]

    result = {
        "tool": record["tool"], "link": record["link"], "kind": kind, "area": record["area"], "what": words(record["what"], 600),
        **card_part(record), "against_known": versus, "judged": today.isoformat(), "call": call, "danger": danger, "substance": substance, "proof": proof,
        "suggested": suggested(record, before), "claude_wanted": record["call"], "limited_by": limits if wanted > best else [], "danger_reasons": reasons[:12],
        "reason": words(record["reason"]), "sure": record["sure"], "would_change": words(record["would_change"], 600),
        "catch": words(record["catch"], 600), "against": words(record["against"]), "claims": claims, "claim_counts": counts,
        "plain_alternative": {k: words(plain.get(k), 600) for k in ("name", "comparison", "gain")},
        "best_competitor": {k: words(rival.get(k), 600) for k in ("name", "comparison")},
        **effect_part(record), "maturity": record["maturity"], "standing": record["standing"], "made_properly": record["made_properly"], "needs": {"vram_gb": needs["vram_gb"], "ram_gb": needs["ram_gb"], "other": words(needs.get("other"), 300)},
        "checks": {n: {"state": given[n]["state"], "note": words(given[n]["note"], 500), "source": words(given[n].get("source"), 300)} for n in table},
        "version": found["commit"] if found else today.isoformat(), "files_hash": found["files_hash"] if found else "",
        "installs": found["installs"] if found else [], "rules": verdict_rules()}
    result["seal"] = seal(result)
    return result


def summary(r):
    out = [f"{r['tool']}: {r['call']}  (sure: {r['sure']})", f"  Danger:    {r['danger']}", f"  Substance: {r['substance']}",
             f"  Proof:     {r['proof']}", f"  Made well: {r['made_properly']}. Standing: {r['standing']}. Maturity: {r['maturity']}", f"  Effect:    {effect_line(r)}", f"  Claims:    " + ", ".join(f"{v} {k}" for k, v in r["claim_counts"].items())]
    if r["limited_by"]:
        out.append(f"  The rules lowered this from {r['claude_wanted']}: " + "; ".join(r["limited_by"]))
    out += [f"  This replaces {v['tool']}" for v in r["against_known"] if r["call"] == "WORTH IT" and v["decision"] == "WORTH IT" and v["answer"] == "better"]
    out += [f"  - {x}" for x in r["danger_reasons"]] + [f"  Compared with {v['tool']}: {v['answer']}" for v in r["against_known"]]
    gaps = [n for n, c in r["checks"].items() if c["state"] != "done"]
    out.append("  Not checked: " + (", ".join(gaps) or "nothing on the list"))
    return "\n".join(out) + f"\n  Version:   {r['version']}\n  Seal:      {r['seal'][:16]}"


# --------------------------------------------------------------------- the database

def plain_name(name):
    return re.sub(r"^(https?://)?(www\.)?(github\.com/)?|(\.git)?/?$", "", str(name or "").strip().lower())


def lines(value):
    return [words(v, 220) for v in value if said(v, 8)][:5] if isinstance(value, list) else []


def long(name, value, most):
    """Stored text is short, but it is shortened by the writer. Cutting it off here would lose the end of a sentence without a word."""
    size = len(words(value, 100000))
    return [f"{name}: {size} characters, at most {most}. Say it shorter and keep every number, name and condition"] if size > most else []


def maker_problems(record, name=""):
    """Every entry names its maker, so that the reader knows whether a company, a lab or one person stands behind it."""
    m, wrong = record.get("maker") if isinstance(record.get("maker"), dict) else {}, []
    if not said(m.get("name"), 2) or m.get("kind") not in MAKERS or not said(m.get("why"), 10):
        wrong.append(f"{name}maker: needs name, kind ({', '.join(MAKERS)}) and why, which says how that is known")
    for number, t in enumerate(record.get("trusted") or [], 1):
        if not isinstance(t, dict) or not said(t.get("who"), 2) or t.get("how") not in TRUST or not link(t.get("url")):
            wrong.append(f"{name}trusted.{number}: needs who, how ({', '.join(TRUST)}) and the https page that says so")
        elif t["who"].lower().strip() == str(m.get("name")).lower().strip():
            wrong.append(f"{name}trusted.{number}: the maker cannot vouch for itself")
    return wrong


def maker_part(record):
    return {"maker": {k: words(record["maker"].get(k), 200) for k in ("name", "kind", "why")} if isinstance(record.get("maker"), dict) else {},
            "trusted": [{k: words(t.get(k), 300) for k in ("who", "how", "url")} for t in record.get("trusted") or [] if isinstance(t, dict)][:6]}


def label(entry, record):
    """The same entry with its maker. Nothing else changes."""
    if entry.get("seal") != seal(entry):
        raise Refused("this entry was changed and is not used")
    if wrong := maker_problems(record):
        raise Refused("\n".join(wrong))
    return sealed({**{k: v for k, v in entry.items() if k != "seal"}, **maker_part(record)})


def card_part(record):
    also = record.get("also_known_as")
    return {**({"kind": "skill", "origin": record["origin"]} if record.get("kind") == "skill" else {"kind": "app", "app": app_part(record)} if record.get("kind") == "app" else {}), "job": words(record["job"], 80), "positives": lines(record["positives"]), "negatives": lines(record["negatives"]),
            "also_known_as": [words(a, 120) for a in also if said(a, 2)][:8] if isinstance(also, list) else [], **maker_part(record)}


def card_problems(record, today):
    wrong = maker_problems(record) + (app_problems(record, today) if record.get("kind") == "app" else [])
    if record.get("kind") == "skill":
        if record.get("origin") not in ORIGINS:
            wrong.append("origin: must be one of " + ", ".join(ORIGINS))
        if len([p for p in str(record.get("tool")).split("/") if p.strip()]) != 3:
            wrong.append("tool: a skill is stored as owner/name/skill. A whole collection is a project")
    if record.get("area") not in AREAS:
        wrong.append("area: must be one of " + ", ".join(AREAS))
    if not said(record.get("job"), 5):
        wrong.append("job: the one job it does, in a few words")
    if not said(record.get("what"), 40):
        wrong.append("what: two or three sentences, so that it can be understood later without looking it up")
    for side in ("positives", "negatives"):
        if not lines(record.get(side)):
            wrong.append(f"{side}: at least one concrete line. Every tool has both")
        elif len(record[side]) > 4:
            wrong.append(f"{side}: at most four, the ones that decide")
        wrong += [w for n, v in enumerate(record[side] if isinstance(record.get(side), list) else [], 1) for w in long(f"{side}.{n}", v, 160)]
    wrong += long("what", record.get("what"), 320) + long("why", record.get("why"), 260) + long("reason", record.get("reason"), 260) + long("job", record.get("job"), 80)
    wrong += [w for k in QUICK for w in long(f"quick.{k}", (record.get("quick") or {}).get(k) if isinstance(record.get("quick"), dict) else "", 260)]
    return wrong


def make_card(result):
    """The short memory of a full review."""
    return sealed({"tool": result["tool"], "link": result["link"], "area": result["area"], "what": result["what"],
                   **{k: result[k] for k in ("kind", "origin", "app") if result["kind"] in SORTS and k in result}, **{k: result[k] for k in ("job", "positives", "negatives", "also_known_as", "maker", "trusted")}, "decision": result["call"], "why": result["reason"],
                   "danger": result["danger"], "proof": result["proof"], "standing": result["standing"], "made_properly": result["made_properly"],
                   "effect": result["effect"], "applies_to": result["applies_to"], "maturity": result["maturity"], "version": result["version"], "files_hash": result["files_hash"],
                   "better_than": [v["tool"] for v in result["against_known"] if v["answer"] == "better" and result["call"] == "WORTH IT"],
                   "would_change": result["would_change"], "looked": result["judged"], "depth": "full review", "suggested": result["suggested"], "cautions": result["danger_reasons"][:6], "rules": result["rules"]})


def suggested(record, before):
    """Did the person ask for this project? That stays known through every later review."""
    return record.get("suggested") is True or bool(before and before.get("suggested"))


def sealed(record):
    record["seal"] = seal(record)
    return record


def short_card(record, known, today=None):
    today, wrong = today or date.today(), []
    wrong += card_problems(record, today)
    if record.get("decision") not in SHORT:
        wrong.append("decision: only a full review can give a verdict. Use PASSED or WAITING")
    if not said(record.get("tool"), 2) or not link(record.get("link")):
        wrong.append("tool and link: needed")
    if not said(record.get("why"), 20):
        wrong.append("why: why it was not chosen, or why it should wait")
    if SAFE.search(" ".join(words(record.get(k)) for k in ("what", "why"))):
        wrong.append("never call a tool safe")
    before = same(record.get("tool"), known, record.get("also_known_as"))
    if before and before["decision"] not in SHORT:
        wrong.append(f"tool: {before['tool']} already has a full review ({before['decision']}). A short card must not replace it")
    elif before and not said(record.get("again_because"), 15):
        wrong.append(f"again_because: {before['tool']} was looked at on {before['looked']} ({before['decision']}: {before['why'][:120]}). Say what changed, or leave it")
    quick = record.get("quick") if isinstance(record.get("quick"), dict) else {}
    if suggested(record, before):
        wrong += [f"quick.{k}: {q}" for k, q in QUICK.items() if not said(quick.get(k), 25)]
    if wrong:
        raise Refused("\n".join(wrong))
    return sealed({"tool": record["tool"], "link": record["link"], "area": record["area"], "what": words(record["what"], 600), **card_part(record),
                   "decision": record["decision"], "why": words(record["why"], 600), "version": words(record.get("version"), 80),
                   "suggested": suggested(record, before), "quick": {k: words(quick.get(k), 400) for k in QUICK if said(quick.get(k), 2)},
                   "looked": today.isoformat(), "depth": "quick look"})


def documents(text):
    """Finds the documents in a saved answer of the database, whatever is wrapped around them."""
    decoder, at, found = json.JSONDecoder(), 0, []
    while (at := text.find("{", at)) >= 0:
        try:
            value, end = decoder.raw_decode(text, at)
        except ValueError:
            at += 1
            continue
        at = end
        for row in value.get("documents", value.get("docs", [value])) if isinstance(value, dict) else []:
            if isinstance(row, dict) and isinstance(row.get("data"), dict):
                found.append((str(row.get("id") or row.get("path")), row["data"]))
    return found


def read_database(text):
    """(cards, nights, broken). A card that was changed or never passed the rules is not used."""
    cards, nights, broken = {}, [], []
    for name, d in documents(text):
        if "entry" in d:                               # knowledge, briefs, upgrades, parts and nights: see base.py
            if d["entry"] == "night" and d.get("seal") == seal(d):
                nights.append({**d, "searches": [f"{kind}: {x}" for kind, some in d["searches"].items() for x in some]})
            continue
        if isinstance(d.get("searches"), list):
            nights.append(d)
        elif "decision" in d or "seal" in d:
            ok = all(isinstance(d.get(k), str) for k in ("tool", "area", "what", "decision", "why", "looked", "job", "seal")) \
                and all(isinstance(d.get(k), list) for k in ("positives", "negatives"))
            if not ok or d["seal"] != seal(d):
                broken.append(name)
            else:
                cards.pop(plain_name(d["tool"]), None)      # a later line replaces an earlier one
                cards[plain_name(d["tool"])] = d
    return list(cards.values()), nights, broken


def same(name, known, also=None):
    """The card of this project, also under an older name."""
    wanted = {plain_name(n) for n in [name, *(also if isinstance(also, list) else [])] if n}
    return next((c for c in known if wanted & {plain_name(n) for n in [c["tool"], c.get("link"), *c.get("also_known_as", [])]}), None)


def rivals(record, known):
    """What we already have in the same area: everything worth it, and the newest three to watch."""
    here = [c for c in known if c["area"] == record["area"] and c is not same(record["tool"], known, record.get("also_known_as"))]
    beaten = {plain_name(t) for c in known for t in c.get("better_than", [])}
    good = sorted((c for c in here if c["decision"] == "WORTH IT" and plain_name(c["tool"]) not in beaten), key=lambda c: c["looked"], reverse=True)
    watch = sorted((c for c in here if c["decision"] == "WATCH"), key=lambda c: c["looked"], reverse=True)
    return good[:15] + watch[:3]


def show(c, beaten=()):
    winner = f"  [beaten by {beaten[plain_name(c['tool'])]}]" if plain_name(c["tool"]) in beaten else ""
    old = "" if c.get("depth") != "full review" or c.get("rules") == verdict_rules() else "  [judged under older rules]"
    state = "".join(f", {k}: {c[f]}" for k, f in (("standing", "standing"), ("made properly", "made_properly"), ("proof", "proof")) if c.get(f))
    return "\n".join([f"{c['tool']}: {mark(c)}{c['decision']}, {c.get('depth', '')} on {c['looked']}{winner}{old}", *([f"   made by: {c['maker']['name']} ({c['maker']['kind']})"] if c.get("maker") else []), f"   job: {c['job']}{state}", *([f"   effect: {effect_line(c)}. For {c['applies_to']}"] if c.get("effect") else []), f"   {c['what']}", *([f"   free: {c['app']['free']['plan']} But: {c['app']['free']['limits']} Read on {c['app']['free']['checked']}", f"   {c['app']['reach']}, since {c['app']['started']}. Without it: {c['app']['without_it']}"] if c.get("app") else []),
                      f"   why: {c['why']}", *(f"   + {p}" for p in c["positives"]), *(f"   - {n}" for n in c["negatives"]), *(f"   ! {x}" for x in c.get("cautions", [])), *(f"   {k}: {v}" for k, v in c.get("quick", {}).items())])


def mark(c):
    return f"{c['kind']}, " if c.get("kind") in SORTS else ""


def brief_line(c, size=110):
    """One line for the overview. The command find shows the whole card."""
    text = c["what"] if len(c["what"]) <= size else c["what"][:size].rsplit(" ", 1)[0] + " ..."
    return f"{c['tool']}: {mark(c)}{c['decision']}{', asked for by the person' if c.get('suggested') else ''}. {text}"


def history(text, area=None):
    """The projects. In full for one domain, otherwise only what a session has to know at its start."""
    cards, nights, broken = read_database(text)
    beaten = {plain_name(t): c["tool"] for c in cards for t in c.get("better_than", [])}
    newest = lambda some: sorted(some, key=lambda c: c["looked"], reverse=True)
    out = []
    if broken:
        out += ["PROBLEM: these cards were changed or did not pass the rules. Do not trust them, and say so in the report:", *broken, ""]
    out.append(f"{len(cards)} projects are known. Ask with the command known before looking at any project.")
    for name, meaning in AREAS.items():
        here = [c for c in cards if c["area"] == name]
        if not here or area and name != area:
            continue
        full = newest(c for c in here if c["decision"] == "WORTH IT" and plain_name(c["tool"]) not in beaten) + newest(c for c in here if c["decision"] == "WATCH")
        waiting = newest(c for c in here if c["decision"] == "WAITING")
        rest = [c for c in newest(here) if c not in full and c not in waiting]
        out += ["", f"== {name}: {meaning}"]
        if not area:
            out += [brief_line(c) for c in full] + ([f"waiting for a review: {', '.join(c['tool'] + ' (asked for by the person)' * bool(c.get('suggested')) for c in sorted(waiting, key=lambda c: not c.get('suggested')))}"] if waiting else []) + ([f"not chosen or replaced: {len(rest)}"] if rest else [])
            continue
        out += ["WHAT WE HAVE", *(show(c, beaten) for c in full)] if full else ["Nothing worth it or to watch yet."]
        out += ["WAITING FOR A REVIEW", *(show(c) for c in waiting)] if waiting else []
        out += ["NOT CHOSEN OR REPLACED"] * bool(rest) + [
            f"{c['tool']}: " + (f"replaced by {beaten[plain_name(c['tool'])]}" if c["decision"] == "WORTH IT" else c["decision"])
            + f" on {c['looked']}. {c['why'][:200]}" for c in rest]
    nights = sorted(nights, key=lambda n: str(n.get("night")), reverse=True)[:7]
    out += ["", "LAST NIGHTS, search for something else", *(f"{n.get('night')} {n.get('area')}: {'; '.join(map(str, n['searches']))[:400]}" for n in nights)] if nights and not area else []
    return "\n".join(out)


def were_known(text, names):
    cards, _, _ = read_database(text)
    old = {plain_name(n): d["replaced_by"] for _, d in documents(text) if d.get("entry") == "lesson" and d.get("seal") == seal(d) for n in d["retired"]}
    out = []
    for name in names:
        card = same(name, cards)
        if not card and plain_name(name) in old:
            out.append(f"RETIRED {name}: replaced by {old[plain_name(name)]}")
            continue
        if card:
            out.append("KNOWN  " + show(card))
            continue
        tail = plain_name(name).split("/")[-1]
        twins = [c["tool"] for c in cards if plain_name(c["tool"]).split("/")[-1] == tail]
        home = same("/".join(plain_name(name).split("/")[:2]), cards) if plain_name(name).count("/") == 2 else None
        out.append(f"NEW    {name}" + (f"  (its collection {home['tool']} is known: {home['decision']}. {home['why']})" if home else "") + (f"  (same name as {', '.join(twins)}: is one of them a copy?)" if twins else ""))
    return "\n".join(out)


def text_of(path):
    return Path(path).read_text(encoding="utf-8")


def load(path):
    return json.loads(text_of(path))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=1, ensure_ascii=False), encoding="utf-8")
