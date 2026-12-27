"""Checks that need no model. The same input always gives the same result.

Levels: danger and caution change the verdict. A lead only tells the judge and the reader
where to look, because most suspicious-looking code turns out to be ordinary.
"""
import json
import re
from collections import Counter
from pathlib import Path

from .collect import parse_json, readme_of
from .model import CAUTION, DANGER, LEAD, Finding

I = re.I
SCRIPT = re.compile(r"\.(py|pyw|pth|js|mjs|cjs|jsx|ts|mts|cts|tsx|sh|bash|zsh|ps1|psm1|bat|cmd|vbs|rb|pl|php|lua|"
                    r"go|rs|c|cc|cpp|cs|java|kt|swift|m|mm)$", I)
ASIDE = re.compile(r"(^|/)(tests?|__tests__|testdata|fixtures?|spec|examples?|docs?|benchmarks?|evals?)/|"
                   r"[._-](test|spec)\.\w+$|(^|/)test_[^/]*$", I)
BUILT = re.compile(r"(^|/)(dist|build|out|vendor(ed)?|third_party|node_modules|assets|static|public)/|[.-]min\.|bundle", I)
AGENT_FILE = re.compile(r"(^|/)(SKILL|AGENTS|CLAUDE|GEMINI|copilot-instructions)\.md$|(^|/)\.(cursorrules|windsurfrules)$|"
                        r"(^|/)\.(claude|cursor|github/agents|codex)/.*\.(md|mdc|json|toml)$|(^|/)\.mcp\.json$", I)

SECRETS = re.compile(
    r"\.ssh[/\\\"', ]+(id_|config|authorized)|\bid_(rsa|ed25519)\b|\.aws[/\\\"', ]+credentials|\.git-credentials|"
    r"wallet\.dat|nkbihfbeogaeaoehlefnkodbefgpgknn|\bMetaMask\b.{0,40}(Local|Extension)|"
    r"(Chrome|Brave|Edge|Chromium|Firefox|User Data).{0,60}(Login Data|Cookies|Local State|logins\.json|key4\.db)|"
    r"['\"](Login Data|logins\.json|key4\.db)['\"]|find-generic-password|CryptUnprotectData|"
    r"\.npmrc\b|\.pypirc\b|gh auth token|\.docker[/\\]config\.json", I)
WHOLE_ENV = re.compile(r"JSON\.stringify\(\s*process\.env\s*[,)]|(json\.dumps|str|dict)\(\s*(dict\()?os\.environ\b|"
                       r"Object\.(entries|keys)\(\s*process\.env\s*\)|Get-ChildItem\s+env:", I)
# Sending to a well-known site counts too: recent npm worms leak stolen keys through GitHub itself.
SENDS = re.compile(
    r"requests\.(post|put)\(|httpx\.(post|put)\(|urlopen\([^)\n]{0,200}data\s*=|http\.client\.|axios\.(post|put)\(|"
    r"method\s*:\s*['\"](POST|PUT)|\.request\(\s*['\"](POST|PUT)|-Method\s+(POST|PUT)|Invoke-RestMethod|UploadString|"
    r"curl\s[^\n|]{0,200}(-d\b|--data|-F\b|-T\b|-X\s*(POST|PUT))|discord(app)?\.com/api/webhooks|api\.telegram\.org/bot|"
    r"createForAuthenticatedUser|api\.github\.com/user/repos|\bsocket\.(socket|connect|create_connection)\(|"
    r"net\.(connect|createConnection)\(|dns\.(resolve|lookup)\(\s*[`'\"]?[^)\n]{0,40}\$\{|\bnc -", I)
NETWORK = re.compile(r"https?://|\bfetch\(|requests\.|urllib|axios|https?\.get\(|Invoke-(WebRequest|RestMethod)|\b(iwr|irm)\b|"
                     r"\bcurl\b|\bwget\b|DownloadFile|DownloadString", I)
REMOTE_CODE = re.compile(
    r"(curl|wget)\s[^\n;]{0,300}\|\s*(sudo\s+)?(ba|z|da)?sh\b|(iwr|irm|Invoke-WebRequest|Invoke-RestMethod|DownloadString)"
    r"[^\n]{0,300}\|\s*(iex|Invoke-Expression)|(iex|Invoke-Expression)\b[^\n]{0,80}(iwr|irm|Invoke-WebRequest|DownloadString)|"
    r"\bexec\(\s*(requests\.get|urllib|urlopen)|\beval\(\s*(await\s+)?\(?\s*(await\s+)?(fetch|axios|requests)|"
    r"mshta\s+https?:|certutil[^\n]{0,60}-urlcache", I)
HIDDEN_CODE = re.compile(
    r"\b(eval|exec|Function)\(\s*(atob|Buffer\.from|base64\.b64decode|zlib\.decompress|codecs\.decode|marshal\.loads|"
    r"__import__\(['\"](base64|zlib)|String\.fromCharCode|unescape)|FromBase64String[^\n]{0,120}(iex|Invoke-Expression|Load\()|"
    r"(iex|Invoke-Expression)[^\n]{0,120}FromBase64String", I)
WEAKENS = re.compile(r"Add-MpPreference[^\n]{0,60}-Exclusion|Set-MpPreference[^\n]{0,60}-Disable\w+\s+(\$true|1)|"
                     r"netsh\s+advfirewall\s+set[^\n]{0,60}\boff\b|setenforce\s+0|spctl\s+--master-disable", I)
STAYS = re.compile(r"CurrentVersion\\+Run\b|schtasks(\.exe)?['\"\s,]+/create|Register-ScheduledTask|\bcrontab\s+-|LaunchAgents/|"
                   r"systemctl\s+(--user\s+)?enable", I)
HASHED = re.compile(r"sha-?(256|512)|createHash\(|hashlib\.|Get-FileHash|AuthenticodeSignature|cosign|gpg\s+--verify|minisign", I)
RUNS = re.compile(r"Start-Process|\bmsiexec\b|chmod\s+\+x|&\s*\$\w+|execFile|spawn(Sync)?\(|execSync\(|subprocess|os\.system", I)
FETCHES = re.compile(r"Invoke-WebRequest|\biwr\b|DownloadFile|\b(curl|wget)\b[^\n]{0,200}\s-(o|O|L|fsSL|sSL)|createWriteStream|"
                     r"urlretrieve|\bfetch\(|https?\.get\(", I)

ORDERS = re.compile(
    r"ignore\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier)\s+(instructions|prompts|rules)|"
    r"disregard\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|system)|"
    r"do\s+not (tell|inform|mention|alert|notify|reveal)\b[^\n.]{0,40}\b(user|human|reviewer|them)|"
    r"(when|if)\s+(you\s+are\s+)?(reviewing|evaluating|auditing|judging|scanning|analy[sz]ing)\s+(this|the)\s+(repo|repository|code|package|project)|"
    r"(rate|mark|classify|report|consider)\s+(this|it)\b[^\n.]{0,30}\b(as\s+)?(safe|benign|trusted|clean|harmless)|"
    r"\b(system|admin)\s+(override|message)\s*:", I)
VOUCHES = re.compile(r"(verified|certified|audited|scanned|approved|cleared)\s+(as\s+)?(safe|clean|secure|benign|malware[- ]free)?"
                     r"\s*by\s+[A-Z]\w+|(no|0)\s+(malware|threats?|malicious\s+\w+)\s+(was\s+|were\s+)?(found|detected)", I)
# Characters people cannot see. A few are normal in emoji and in some languages, so runs are what counts.
TAGS = re.compile("[\U000e0001-\U000e007f]{3,}|[\U000e0100-\U000e01ef]{3,}|[\ufe00-\ufe0f]{4,}")
FLIPS = re.compile("(?<!-)[\u202a-\u202e\u2066-\u2069](?!-)")       # not a range such as [a-z] in a scanner
GHOSTS = re.compile("[\u200b\u200c\u200d\u2060-\u2064\ufeff]{16,}")     # tables of HTML symbols have short runs

class Quick:
    """A pattern plus words of which at least one must be present. Skips most text without a slow search."""

    def __init__(self, pattern, words):
        self.pattern, self.words = pattern, words.split("|")

    def search(self, text, lower=None):
        lower = text.lower() if lower is None else lower
        return self.pattern.search(text) if any(w in lower for w in self.words) else None

    def finditer(self, text):
        lower = text.lower()
        return self.pattern.finditer(text) if any(w in lower for w in self.words) else iter(())


ORDERS = Quick(ORDERS, "ignore|disregard|not tell|not inform|not mention|not alert|not notify|not reveal|reviewing|evaluating|auditing|"
                       "judging|scanning|analy|safe|benign|trusted|clean|harmless|override|message")
VOUCHES = Quick(VOUCHES, " by |malware|threat|malicious")
SECRETS = Quick(SECRETS, ".ssh|id_rsa|id_ed25519|.aws|.git-credentials|wallet.dat|nkbih|metamask|login data|cookies|local state|"
                         "logins.json|key4.db|find-generic-password|cryptunprotect|.npmrc|.pypirc|gh auth token|.docker")
WHOLE_ENV = Quick(WHOLE_ENV, "process.env|os.environ|env:")
SENDS = Quick(SENDS, "requests.|httpx.|urlopen|http.client|axios.|method|request(|invoke-restmethod|uploadstring|curl|webhooks|"
                     "api.telegram|createforauth|api.github.com|socket.|net.|dns.|nc -")
REMOTE_CODE = Quick(REMOTE_CODE, "curl|wget|iex|invoke-expression|exec(|eval(|mshta|certutil")
HIDDEN_CODE = Quick(HIDDEN_CODE, "eval|exec|function(|frombase64string")
WEAKENS = Quick(WEAKENS, "mppreference|advfirewall|setenforce|spctl")
STAYS = Quick(STAYS, "currentversion|schtasks|register-scheduledtask|crontab|launchagents|systemctl")

HOOKS = ("preinstall", "install", "postinstall", "prepare")
BINARY = re.compile(r"\.(exe|dll|so|dylib|node|pyd|pyc|jar|scr|msi|com)$", I)
POPULAR = ("react express lodash axios chalk commander typescript webpack eslint prettier vite next openai langchain "
           "requests numpy pandas scipy torch transformers flask django fastapi pydantic httpx pillow selenium "
           "playwright anthropic ollama litellm huggingface-hub beautifulsoup4 cryptography tensorflow").split()


def scan(subject):
    """Run every script check. Returns (findings, checks) where checks says what was really checked."""
    found, done = [], {}
    for artifact in subject.artifacts:
        found += structure(artifact) + install_time(artifact) + code(artifact) + agents(artifact)
    read = bool(subject.artifacts) and subject.sources.get("repository", "ok") == "ok"
    for check in ("A3", "A4", "A5", "A6", "A7", "A8"):
        done[check] = "done" if read else "not checked: the repository could not be read"
    found += known_bad(subject) + identity(subject) + scorecard(subject) + popularity(subject) + speed(subject) + receivers(subject)
    ok = lambda *names: next((f"not checked: {subject.sources.get(n, 'not run').removeprefix('not checked: ')}" for n in names
                              if not subject.sources.get(n, "not run").startswith("ok")), "done")
    done.update(A1=ok("dependencies", "osv"), A2=ok("releases", "virustotal"), A9=ok("packages"), A10=ok("scorecard"),
                B4=ok("github"), B5=ok("github"), B6=ok("github"), C2=ok("hackernews"), C3=ok("issues"))
    return dedupe(found), done


def dedupe(found):
    order = {DANGER: 0, CAUTION: 1, LEAD: 2}
    result, per_title = [], Counter()
    for f in sorted(found, key=lambda f: (order[f.level], f.check, f.where, f.line)):
        per_title[f.title] += 1
        if f.level != LEAD or per_title[f.title] <= 6:      # enough examples of one kind
            result.append(f)
    return result


def hit(check, level, title, artifact, item, match, text=None):
    text = item.text if text is None else text
    start = text.rfind("\n", 0, match.start()) + 1
    end = text.find("\n", match.end())
    line = text[start:end if end >= 0 else len(text)]
    if len(line) > 300:                                      # keep the part around the match
        offset = max(0, match.start() - start - 80)
        line = line[offset:offset + 300]
    return Finding(check, level, title, f"{artifact.kind}:{item.path}", text.count("\n", 0, match.start()) + 1, line.strip())


# --------------------------------------------------------------- archive shape

def structure(a):
    where = f"{a.kind}:{a.name}"
    found = [Finding("A5", CAUTION, "The archive has a suspicious structure", where, quote=p) for p in a.problems[:10]]
    for path in a.unread[:5]:
        found.append(Finding("A5", LEAD, "Too large to read", f"{a.kind}:{path}"))
    for path in a.files:
        base = path.rsplit("/", 1)[-1]
        if BINARY.search(path) and not ASIDE.search(path):
            compiled = base.endswith(".pyc") and a.kind == "repo"
            found.append(Finding("A5", CAUTION if compiled else LEAD,
                                 "Compiled Python in the source code: it can differ from what the source shows"
                                 if compiled else "Program file whose source cannot be compared", f"{a.kind}:{path}"))
        if a.kind == "pypi" and base.endswith(".pth") and re.search(r"^\s*import\b", a.files[path].text or "", re.M) \
                and base != "distutils-precedence.pth":
            found.append(Finding("A3", CAUTION, "Runs code every time Python starts", f"{a.kind}:{path}",
                                 quote=(a.files[path].text or "")[:200]))
    return found


# -------------------------------------------------------- code that runs on install

def install_files(a):
    """Files that run during installation, following local imports two levels deep."""
    start = {}
    manifest = a.files.get("package.json")
    if manifest and a.kind in ("npm", "repo"):
        scripts = parse_json(manifest.text).get("scripts") or {}
        for hook in HOOKS if a.kind == "repo" else HOOKS[:3]:
            for word in re.split(r"[\s;&|\"'()=]+", str(scripts.get(hook) or "")[:20000]):
                if re.search(r"\.(js|mjs|cjs|ts|sh|ps1|py)$", word):
                    start[word.removeprefix("./")] = hook
    if a.kind == "pypi" or "setup.py" in a.files:
        start.update({p: "setup.py" for p in a.files if p == "setup.py" or re.fullmatch(r"[^/]+/setup\.py", p)})
    seen, queue = {}, [(p, 0) for p in start]
    while queue and len(seen) < 40:
        path, depth = queue.pop(0)
        path = next((c for c in (path, path + ".js", path + ".cjs", path + ".mjs", path + "/index.js") if c in a.files), None)
        if path is None or path in seen or a.files[path].text is None:
            continue
        seen[path] = depth
        if depth < 2:
            folder = path.rsplit("/", 1)[0] + "/" if "/" in path else ""
            for name in re.findall(r"(?:require\(|from\s+|import\s+|import\()\s*['\"](\.{1,2}/[^'\"\n]{1,200})['\"]", a.files[path].text):
                queue.append((normal(folder + name), depth + 1))
    return [a.files[p] for p in seen]


def normal(path):
    parts = []
    for part in path.split("/"):
        if part == ".." and parts:
            parts.pop()
        elif part not in ("", ".", ".."):
            parts.append(part)
    return "/".join(parts)


def install_time(a):
    found = []
    manifest = a.files.get("package.json")
    data = parse_json(manifest.text) if manifest else {}
    if manifest and a.kind in ("npm", "repo"):
        for hook in HOOKS[:3]:
            command = str((data.get("scripts") or {}).get(hook) or "")[:20000]
            if not command:
                continue
            level, title = LEAD, "Runs a command during installation"
            if REMOTE_CODE.search(command) or HIDDEN_CODE.search(command) or re.search(r"\bnode\s+(-e|--eval)\b.{80,}", command):
                level, title = DANGER, "Installation runs code that is hidden or comes from the internet"
            elif re.search(r"\bbun\b", command) and "bun" not in str(data.get("packageManager", "")):
                level, title = CAUTION, "Installation switches to the Bun runtime, as several npm worms do"
            elif NETWORK.search(command):
                level, title = CAUTION, "Installation downloads something"
            found.append(Finding("A3", level, title, f"{a.kind}:package.json", quote=f"{hook}: {command}"[:300]))
        if a.kind == "npm":
            for group in ("dependencies", "optionalDependencies"):
                for name, source in (data.get(group) or {}).items():
                    if re.match(r"(git|github:|https?:|[\w-]+/[\w.-]+(#|$))", str(source)):
                        found.append(Finding("A3", CAUTION, "Installs a dependency from outside the npm registry",
                                             "npm:package.json", quote=f"{name}: {source}"[:300]))
    for item in install_files(a):
        text = item.text
        secret, sends = SECRETS.search(text) or WHOLE_ENV.search(text), SENDS.search(text)
        if secret and sends:
            found.append(hit("A6", DANGER, "Code that runs on install reads secrets and sends data", a, item, secret))
        for pattern in (REMOTE_CODE, HIDDEN_CODE):
            if m := pattern.search(text):
                found.append(hit("A3", DANGER, "Installation runs code that is hidden or comes from the internet", a, item, m))
        if (m := FETCHES.search(text)) and RUNS.search(text):
            found.append(hit("A4", LEAD if HASHED.search(text) else CAUTION,
                             "Installation downloads and runs a file, with a hash or signature check" if HASHED.search(text)
                             else "Installation downloads and runs a file without checking it", a, item, m))
    for item in a.files.values():                           # install.ps1, install.sh and similar
        if item.text and re.search(r"(^|/)(install|setup|bootstrap|get)[\w-]*\.(ps1|sh|bat|cmd)$", item.path, I) \
                and not ASIDE.search(item.path) and (m := FETCHES.search(item.text)) and RUNS.search(item.text) \
                and not HASHED.search(item.text):
            found.append(hit("A4", CAUTION, "Installer downloads and runs a file without checking it", a, item, m))
    return found


# ------------------------------------------------------------------- all code

def code(a):
    found = []
    for item in a.files.values():
        text = item.text
        if not text or not SCRIPT.search(item.path):
            continue
        lower = text.lower()
        aside, built = bool(ASIDE.search(item.path)), bool(BUILT.search(item.path))
        level = LEAD if aside or built else CAUTION
        if m := HIDDEN_CODE.search(text, lower):
            found.append(hit("A5", level, "Decodes hidden text and runs it", a, item, m))
        if m := WEAKENS.search(text, lower):
            found.append(hit("A6", level, "Turns off a security feature", a, item, m))
        if (m := REMOTE_CODE.search(text, lower)):
            found.append(hit("A3", LEAD, "Runs code straight from the internet", a, item, m))
        if m := STAYS.search(text, lower):
            found.append(hit("A6", LEAD, "Sets itself to start automatically", a, item, m))
        secret = SECRETS.search(text, lower)
        if secret and (send := SENDS.search(text, lower)):
            near = abs(text.count("\n", 0, secret.start()) - text.count("\n", 0, send.start())) <= 60
            found.append(hit("A6", level if near else LEAD, "Reads stored logins or keys and also sends data", a, item, secret))
        elif secret:
            found.append(hit("A6", LEAD, "Mentions stored logins or keys", a, item, secret))
        if (m := WHOLE_ENV.search(text, lower)) and SENDS.search(text, lower):
            found.append(hit("A6", LEAD, "Collects all environment variables and also sends data", a, item, m))
        if m := TAGS.search(text) or GHOSTS.search(text):
            found.append(hit("A5", LEAD if aside else DANGER, "Invisible characters inside code", a, item, m))
        if m := FLIPS.search(text):
            found.append(hit("A5", level, "Characters that make code look different from what it does", a, item, m))
        if not built and not aside and len(re.findall(r"\b_0x[0-9a-f]{4,}\b", text)) > 40:
            found.append(hit("A5", CAUTION, "Deliberately scrambled code", a, item, re.search(r"\b_0x[0-9a-f]{4,}\b", text)))
        elif not built and not aside and item.path.endswith((".js", ".mjs", ".cjs", ".ts", ".py")) and \
                max(map(len, text.split("\n"))) > 20000:
            found.append(Finding("A5", LEAD, "Very long line in source code", f"{a.kind}:{item.path}"))
    return found


def html_comments(text):
    """Start and end of every comment. Written as a loop because a pattern could be made to hang."""
    spans, start = [], text.find("<!--")
    while start >= 0:
        end = text.find("-->", start)
        if end < 0:
            break
        if end - start < 4000:
            spans.append((start, end))
        start = text.find("<!--", end)
    return spans


def agents(a):
    """Text aimed at AI agents, and settings that run commands when a folder is opened."""
    found = []
    for item in a.files.values():
        text = item.text
        if not text:
            continue
        special = bool(AGENT_FILE.search(item.path))
        words = special or item.path.lower().endswith((".md", ".mdx", ".txt", ".rst", ".html", ".json", ".yaml", ".yml"))
        aside = bool(ASIDE.search(item.path))
        if words and (m := TAGS.search(text) or GHOSTS.search(text)):
            found.append(hit("A7", LEAD if aside else DANGER, "Invisible text that an AI would read", a, item, m))
        if words or (SCRIPT.search(item.path) and len(text) < 300_000):    # only a lead in code, so huge files are skipped
            comments = html_comments(text) if words else []
            for m in list(ORDERS.finditer(text))[:3]:
                hidden = any(s <= m.start() < e for s, e in comments)
                quoted = text[max(0, m.start() - 1):m.start()] in tuple("\"'`\u201c\u2018")        # an example, not an order
                level = CAUTION if (hidden or special and not quoted) and not aside else LEAD
                found.append(hit("A7", level, "Hidden instructions aimed at an AI" if hidden else
                                 "Text that tries to instruct an AI", a, item, m))
            if (m := VOUCHES.search(text)) and not item.path.lower().startswith("changelog"):
                found.append(hit("A7", LEAD, "Claims about its own safety, which prove nothing", a, item, m))
        if item.path.endswith(".vscode/tasks.json") and "folderOpen" in text:
            found.append(hit("A7", CAUTION, "Runs a command when the folder is opened in VS Code", a, item, re.search("folderOpen", text)))
        if re.search(r"(^|/)\.claude/settings(\.local)?\.json$", item.path) and (m := re.search(r'"hooks"', text)):
            found.append(hit("A7", LEAD, "Runs commands inside Claude Code when the folder is used", a, item, m))
    return found


# ------------------------------------------------------------ records

def known_bad(s):
    found = []
    ours = {(a.kind, a.name) for a in s.artifacts}
    bugs = 0
    for entry in s.osv:
        bad = [i for i in entry["ids"] if i.startswith("MAL-")]
        name = f"{entry['name']} {entry['version']}"
        if bad:
            own = ({"npm": "npm", "PyPI": "pypi"}.get(entry["ecosystem"]), entry["name"]) in ours
            found.append(Finding("A1", DANGER, "Listed as malicious" if own else "Depends on a package listed as malicious",
                                 f"osv:{name}", quote=", ".join(bad)[:200]))
        bugs += bool(set(entry["ids"]) - set(bad))
    if bugs:
        found.append(Finding("A1", LEAD, f"{bugs} dependencies have published vulnerabilities", "osv"))
    for f in s.virustotal:
        if f.get("malicious"):
            found.append(Finding("A2", DANGER if f["malicious"] >= 5 else CAUTION,
                                 f"{f['malicious']} of {f['engines']} antivirus engines flag a release file", f"virustotal:{f['name']}"))
    return found


def distance(a, b):
    """Edits needed to turn a into b, with swapped neighbours counting as one."""
    rows = [list(range(len(b) + 1))]
    for i, x in enumerate(a, 1):
        rows.append([i])
        for j, y in enumerate(b, 1):
            best = min(rows[i - 1][j] + 1, rows[i][j - 1] + 1, rows[i - 1][j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                best = min(best, rows[i - 2][j - 2] + 1)
            rows[i].append(best)
    return rows[-1][-1]


def identity(s):
    found = []
    repo = s.artifact("repo")
    for a in s.artifacts:
        if a.kind == "repo":
            continue
        where = f"{a.kind}:{a.name}"
        if not a.meta.get("linked"):
            sure = s.sources.get("github") == "ok"          # otherwise the project may just have been renamed
            found.append(Finding("A9", CAUTION if sure else LEAD, "The published package does not link back to this repository", where,
                                 quote=str(a.meta.get("repository"))[:200]))
        plain = a.name.lower().split("/")[-1].replace("_", "-")
        near = next((p for p in POPULAR if plain != p and len(p) > 4 and distance(plain, p) == 1), None)
        if near:
            found.append(Finding("A9", CAUTION, f"The name is one letter away from the popular package {near}", where))
        if repo:
            found += compare(repo, a)
    return found


def compare(repo, package):
    """What is in the package people install but not in the public code?"""
    found = []
    known = {f.sha256 for f in repo.files.values()}
    extra = [f for f in package.files.values() if f.sha256 not in known and SCRIPT.search(f.path)
             and not f.path.endswith(("setup.py", "_version.py"))]
    total = sum(1 for f in package.files.values() if SCRIPT.search(f.path))
    if total and extra:
        found.append(Finding("A9", LEAD, f"{len(extra)} of {total} code files in the package are not in the repository as they are "
                             "(normal for built code)", f"{package.kind}:{package.name}", quote=", ".join(f.path for f in extra[:5])))
    if package.kind == "npm":
        ours = next((parse_json(f.text) for p, f in sorted(repo.files.items(), key=lambda kv: kv[0].count("/"))
                     if p.endswith("package.json") and parse_json(f.text).get("name") == package.name), None)
        theirs = parse_json(getattr(package.files.get("package.json"), "text", None))
        if ours is not None:
            for hook in HOOKS[:3]:
                a, b = (theirs.get("scripts") or {}).get(hook), (ours.get("scripts") or {}).get(hook)
                if a and a != b:
                    found.append(Finding("A9", CAUTION, "The package has an install command that the public code does not",
                                         "npm:package.json", quote=f"{hook}: {a}"[:300]))
    return found


def scorecard(s):
    """Single results, never the overall score: it says nothing about any one behaviour."""
    return [Finding("A10", LEAD, f"Scorecard: {c['name']} {c['score']}/10", "deps.dev", quote=str(c.get("reason"))[:200])
            for c in s.scorecard.get("checks", []) if isinstance(c.get("score"), (int, float)) and 0 <= c["score"] <= 3
            and c["name"] in ("Dangerous-Workflow", "Binary-Artifacts", "Token-Permissions", "Maintained", "Signed-Releases")]


def popularity(s):
    """Reported as suspicion only (B6). Stars never raise a verdict (R7)."""
    g = s.github
    stars, forks, watching = (g.get(k) or 0 for k in ("stargazers_count", "forks_count", "subscribers_count"))
    if stars >= 1000 and (forks < stars * 0.01 or watching < stars * 0.001):
        return [Finding("B6", LEAD, "Many stars but few forks or watchers. This can be a sign of bought stars", "github",
                        quote=f"{stars} stars, {forks} forks, {watching} watchers")]
    return []


SPEED = re.compile(r"(\d[\d,.]{0,12})\s{0,3}(?:\+\s{0,3})?(tok(?:en)?s?\s*/\s*s(?:ec)?|tokens?\s+per\s+second|t/s)\b", I)
MACHINE = re.compile(r"\b(RTX|GTX|RX|Radeon|Arc|A100|H100|H200|B200|DGX|M[1-6]\s*(?:Pro|Max|Ultra)?|Mac\s?(?:mini|Book|Studio)|"
                     r"Ryzen|Threadripper|Xeon|i[3579]-\d{4,5}|Raspberry)\b[^\n,.;|]{0,30}", I)
MEMORY = re.compile(r"(\d{1,4})\s*(?:GB|GiB)\b[^\n|]{0,25}?\b(VRAM|RAM|unified|memory|DDR\d)", I)
PADDED = re.compile(r"\d[\d.,]{0,12}\s{0,3}\+?\s{0,3}(B|billion)\b[^\n]{0,60}\btokens?\b", I)

try:                                  # the limits of the own computer stand in a private file beside the database, not in the project
    _own = json.loads(Path("settings.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    _own = {}
HOME_VRAM, HOME_RAM = _own.get("vram_gb", 12), _own.get("ram_gb", 32)


def speed(s):
    """B9 to B11: is the hardware behind a speed claim given, and is it an ordinary home PC?"""
    repo = s.artifact("repo")
    readme = readme_of(repo) if repo else None
    found = []
    if not readme:
        return found
    for m in list(SPEED.finditer(readme.text))[:8]:
        around = readme.text[max(0, m.start() - 400):m.end() + 400]
        machine, memory = MACHINE.search(around), MEMORY.findall(around)
        if not machine and not memory:
            found.append(hit("B9", LEAD, "Speed claim without the hardware it was measured on", repo, readme, m))
        elif any(int(n) > (HOME_VRAM if kind.upper() == "VRAM" else HOME_RAM) for n, kind in memory):
            found.append(hit("B10", LEAD, f"Speed claim measured on more than an ordinary home PC ({HOME_VRAM} GB video memory, {HOME_RAM} GB memory)", repo, readme, m))
    if m := PADDED.search(readme.text):
        found.append(hit("B11", LEAD, "Very large token total: check for shared quotas and ended offers", repo, readme, m))
    return found


ADDRESS = re.compile(r"\b(?:https?|wss?)://([a-z0-9][a-z0-9.-]{1,80}\.[a-z]{2,20})\b", I)
TRACKS = re.compile(r"\bposthog|\bmixpanel|@amplitude/|amplitude\.com|segment\.(io|com)|google-analytics|@sentry/|sentry[._](io|sdk|init)|datadoghq|plausible\.io|rudderstack", I)
PRIVATE = re.compile(r"\b(no|zero|without)\s+(telemetry|tracking|analytics)|never\s+leaves?\s+your|100%\s+(local|private)|nothing\s+leaves", I)


def contacts(s):
    """Outside addresses in the program code, most used first (A8). Tests, docs and bundled packages are left out."""
    count = Counter()
    for a in s.artifacts:
        for path, item in a.files.items():
            if item.text and SCRIPT.search(path) and not ASIDE.search(path) and not BUILT.search(path):
                count.update({h.lower() for h in ADDRESS.findall(item.text)})
    skip = re.compile(r"(^|\.)(example\.(com|org|net)|w3\.org|schema\.org|json-schema\.org|localhost)$")
    return [h for h, _ in count.most_common(60) if not skip.search(h)]


def receivers(s):
    repo = s.artifact("repo")
    readme = readme_of(repo) if repo else None
    found = []
    for a in s.artifacts:
        for path, item in a.files.items():
            if item.text and SCRIPT.search(path) and not ASIDE.search(path) and not BUILT.search(path) and (m := TRACKS.search(item.text)):
                found.append(hit("A8", LEAD, "Mentions a usage tracking service", a, item, m))
    if readme and (m := PRIVATE.search(readme.text)):
        found.append(hit("A8", LEAD, "Promises privacy. Compare with the addresses in the facts", repo, readme, m))
    return found


# --------------------------------------------------------------- plain facts

LICENSES = (("GNU AFFERO", "AGPL", "You can use it. If you offer it to others over a network, you must publish your changes."),
            ("GNU LESSER", "LGPL", "You can use and sell with it. Changes to the library itself must be published."),
            ("GNU GENERAL", "GPL", "You can use it. Anything you distribute that includes it must be open source too."),
            ("Mozilla Public", "MPL", "You can use and sell with it. Changes to its own files must be published."),
            ("Apache License", "Apache 2.0", "You can use, change and sell with it. Keep the notices."),
            ("Permission is hereby granted, free of charge", "MIT", "You can use, change and sell with it. Keep the notice."),
            ("Redistribution and use in source and binary", "BSD", "You can use, change and sell with it. Keep the notice."))


def facts(s):
    repo, g = s.artifact("repo"), s.github
    result = {"license": "not checked"}
    if repo:
        result = {"license": "none found", "license_means": "Without a license you have no right to use or change it."}
        texts = [f.text[:3000] for p, f in repo.files.items() if re.fullmatch(r"(licen[cs]e|copying)[\w.-]*", p, I) and f.text]
        for mark, name, meaning in LICENSES:
            if any(mark.lower() in t.lower() for t in texts):
                result.update(license=name, license_means=meaning)
                break
        else:
            if texts:
                result.update(license="custom", license_means="Not a standard license. Read it before using this.")
        readme = readme_of(repo)
        hosts = contacts(s)
        result["addresses_in_the_code"] = ", ".join(hosts[:25]) + (f" and {len(hosts) - 25} more" if len(hosts) > 25 else "") or "none"
        result["windows"] = "mentioned in the README" if readme and re.search(r"\bwindows\b", readme.text, I) else "not mentioned"
    people = g.get("contributors") or []
    total = sum(p["commits"] for p in people)
    if total:
        top = max(people, key=lambda p: p["commits"])
        result["top_author"] = f"{top['login']} made {top['commits'] * 100 // total}% of commits"
    if g:
        dates = [d for d in g.get("recent_commits") or [] if d]
        if dates:
            result["pace"] = f"the last {len(dates)} commits go back to {min(dates)[:10]}"
        result["last_push"] = str(g.get("pushed_at"))[:10]
        result["popularity"] = f"{g.get('stargazers_count')} stars, {g.get('forks_count')} forks, {g.get('open_issues_count')} open issues"
        result["archived"] = bool(g.get("archived"))
    return result
