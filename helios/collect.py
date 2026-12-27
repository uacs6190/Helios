"""Gathers evidence about one tool. A source that fails is recorded as not checked (R5)."""
import base64
import hashlib
import json
import os
import re
import tomllib
from urllib.parse import quote

from .archive import LimitExceeded, read_archive
from .model import Artifact, Subject
from .net import SourceError

MOST_LOOKUPS = 250          # dependencies whose current version is looked up
SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}")
NPM_NAME = re.compile(r"(?:@[a-z0-9~][\w.~-]*/)?[a-z0-9~][\w.~-]*", re.I)
PYPI_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")


def parse_repo(text):
    """Turn a GitHub link or owner/name into owner/name."""
    match = re.fullmatch(r"(?:https?://)?(?:www\.)?github\.com/([^/\s]+/[^/\s?#]+).*", text.strip())
    slug = (match.group(1) if match else text.strip()).removesuffix(".git")
    if not SLUG.fullmatch(slug) or slug.endswith(("/.", "/..")):
        raise ValueError(f"not a GitHub repository: {text!r}")
    return slug


def load_archive(net, limits, kind, name, version, url, expected=None):
    """Download one archive into memory, check its hash and read it."""
    data = net.get(url, max_bytes=limits.download, accept="*/*")
    if expected and not matches(data, expected):
        raise SourceError(f"{name}: the download does not match the hash the registry published")
    try:
        files, problems, unread, commit = read_archive(data, limits)
    except (LimitExceeded, ValueError) as error:
        raise SourceError(f"{name}: {error}") from None
    return Artifact(kind, name, version or commit, url, hashlib.sha256(data).hexdigest(),
                    files, problems, unread, {"commit": commit})


def matches(data, expected):
    """expected is 'sha512-<base64>' (npm) or 'sha256:<hex>' (PyPI, GitHub)."""
    if expected.startswith("sha512-"):
        return base64.b64encode(hashlib.sha512(data).digest()).decode() == expected[7:].split()[0]
    if expected.startswith("sha256:"):
        return hashlib.sha256(data).hexdigest() == expected[7:].lower()
    return False


class Collector:
    def __init__(self, net, limits):
        self.net, self.limits = net, limits

    def source(self, subject, name, action, *args):
        """Run one source. Failure is written down, never hidden."""
        try:
            result = action(subject, *args)
            subject.sources[name] = result or "ok"
        except SourceError as error:
            subject.sources[name] = str(error)
        except Exception as error:              # a changed or hostile answer must not stop the run or pass as clean
            subject.sources[name] = f"unexpected answer ({type(error).__name__})"

    def collect(self, repo):
        subject = Subject(repo.split("/")[1], repo)
        self.source(subject, "github", self.github)
        self.source(subject, "repository", self.repository)
        self.source(subject, "releases", self.releases)
        self.source(subject, "packages", self.packages)
        self.source(subject, "dependencies", self.resolve_dependencies)
        self.source(subject, "osv", self.osv)
        self.source(subject, "scorecard", self.scorecard)
        self.source(subject, "virustotal", self.virustotal)
        self.source(subject, "hackernews", self.hackernews)
        self.source(subject, "issues", self.issues)
        return subject

    # ------------------------------------------------------------- GitHub

    def github(self, s):
        info = self.net.json(f"https://api.github.com/repos/{s.repo}")
        keep = ("full_name description stargazers_count forks_count subscribers_count open_issues_count "
                "created_at pushed_at archived fork default_branch homepage").split()
        s.github = {k: info.get(k) for k in keep}
        if SLUG.fullmatch(info.get("full_name") or ""):
            s.repo = info["full_name"]          # follow a renamed project
        s.github["license"] = (info.get("license") or {}).get("spdx_id")
        head = self.net.json(f"https://api.github.com/repos/{s.repo}/commits?per_page=100")
        if isinstance(head, list) and head:
            s.github["head"] = head[0].get("sha", "")
            s.github["recent_commits"] = [((c.get("commit") or {}).get("author") or {}).get("date", "")
                                          for c in head]
        people = self.net.json(f"https://api.github.com/repos/{s.repo}/contributors?per_page=100")
        if isinstance(people, list):
            s.github["contributors"] = [{"login": p.get("login"), "commits": p.get("contributions", 0)}
                                        for p in people]

    def repository(self, s):
        ref = s.github.get("head") or "HEAD"
        artifact = load_archive(self.net, self.limits, "repo", s.repo, "",
                                f"https://codeload.github.com/{s.repo}/tar.gz/{ref}")
        if not artifact.version:
            raise SourceError("the archive does not say which commit it is")
        if s.github.get("head") and artifact.version != s.github["head"]:
            raise SourceError("the archive is a different commit from the one asked for")
        artifact.url = f"https://codeload.github.com/{s.repo}/tar.gz/{artifact.version}"
        s.artifacts.append(artifact)

    def releases(self, s):
        found = self.net.json(f"https://api.github.com/repos/{s.repo}/releases?per_page=5")
        for r in found if isinstance(found, list) else []:
            s.releases.append({
                "tag": r.get("tag_name"), "date": r.get("published_at"), "immutable": r.get("immutable"),
                "assets": [{"name": a.get("name"), "size": a.get("size"), "digest": a.get("digest")}
                           for a in r.get("assets") or []]})

    # ----------------------------------------------- what people really install

    def packages(self, s):
        """Find the npm and PyPI packages this repo publishes or tells people to install."""
        repo = s.artifact("repo")
        if repo is None:
            raise SourceError("not checked: the repository could not be read")
        npm, pypi = package_names(repo)
        failed, linked = [], 0
        for kind, names, load in (("npm", npm, self.npm), ("pypi", pypi, self.pypi)):
            for name, certain in list(names.items())[:3]:
                try:
                    linked += bool(load(s, name, certain))
                except SourceError as error:
                    if certain or "not found" not in str(error):
                        failed.append(str(error))
        if failed:
            raise SourceError("; ".join(failed))
        return "ok" if linked else "ok, no published package found"

    def npm(self, s, name, certain):
        info = self.net.json(f"https://registry.npmjs.org/{quote(name, safe='@')}")
        version = (info.get("dist-tags") or {}).get("latest", "")
        release = (info.get("versions") or {}).get(version)
        if not release:
            return False
        repo = release.get("repository") or info.get("repository") or {}
        repo = repo.get("url", "") if isinstance(repo, dict) else str(repo)
        ours = s.repo.lower() in repo.lower()
        if not ours and not certain:
            return False          # a different project that the README happens to mention
        dist = release.get("dist") or {}
        artifact = load_archive(self.net, self.limits, "npm", name, version, dist.get("tarball", ""),
                                dist.get("integrity") or "missing")
        artifact.meta.update(repository=repo, linked=ours, published=(info.get("time") or {}).get(version),
                             first=(info.get("time") or {}).get("created"),
                             attested=bool(dist.get("attestations")),
                             maintainers=[m.get("name") for m in info.get("maintainers") or []])
        s.artifacts.append(artifact)
        s.dependencies.append(("npm", name, version))
        return True

    def pypi(self, s, name, certain):
        info = self.net.json(f"https://pypi.org/pypi/{quote(name)}/json")
        about = info.get("info") or {}
        links = json.dumps([about.get("project_urls"), about.get("home_page")]).lower()
        ours = s.repo.lower() in links
        if not ours and not certain:
            return False
        files = info.get("urls") or []
        # The source archive runs code on install, the wheel is what most people get. Read both.
        chosen = [next((f for f in files if f.get("packagetype") == kind), None)
                  for kind in ("bdist_wheel", "sdist")]
        if not any(chosen):
            raise SourceError(f"{name}: PyPI lists no files for the latest version")
        for f in filter(None, chosen):
            artifact = load_archive(self.net, self.limits, "pypi", name, about.get("version", ""),
                                    f["url"], "sha256:" + (f.get("digests") or {}).get("sha256", "missing"))
            artifact.meta.update(linked=ours, repository=links, published=f.get("upload_time_iso_8601"),
                                 filename=f.get("filename"))
            s.artifacts.append(artifact)
        s.dependencies.append(("PyPI", name, about.get("version", "")))
        return True

    # ---------------------------------------------------------- dependencies

    def resolve_dependencies(self, s):
        """Exact versions from lock files, and today's version of what a package pulls in."""
        if not s.artifacts:
            raise SourceError("not checked: nothing could be read")
        found, loose, failed = set(s.dependencies), {}, 0
        for a in s.artifacts:
            exact, open_ended = dependencies(a)
            found |= exact
            if a.kind != "repo":      # what the package itself would pull in today
                loose.update(dict.fromkeys(open_ended))
        for ecosystem, name in sorted(loose)[:MOST_LOOKUPS]:
            try:
                if ecosystem == "npm":
                    version = self.net.json(f"https://registry.npmjs.org/{quote(name, safe='@')}/latest").get("version")
                else:
                    version = (self.net.json(f"https://pypi.org/pypi/{quote(name)}/json").get("info") or {}).get("version")
                found.add((ecosystem, name, version))
            except SourceError:
                failed += 1
        s.dependencies = sorted(d for d in found if d[2])
        missing = failed + max(0, len(loose) - MOST_LOOKUPS)
        if missing:
            raise SourceError(f"{missing} dependencies could not be looked up")

    def osv(self, s):
        if not s.artifacts:
            raise SourceError("not checked: nothing could be read")
        if not s.dependencies:
            return "ok, no dependencies found"
        for start in range(0, len(s.dependencies), 500):
            part = s.dependencies[start:start + 500]
            reply = self.net.json("https://api.osv.dev/v1/querybatch", data={"queries": [
                {"package": {"ecosystem": e, "name": n}, "version": v} for e, n, v in part]})
            results = reply.get("results")
            if not isinstance(results, list) or len(results) != len(part):
                raise SourceError("api.osv.dev: the answer was incomplete")
            for (ecosystem, name, version), result in zip(part, results):
                ids = [v.get("id", "") for v in (result or {}).get("vulns") or []]
                if ids:
                    s.osv.append({"ecosystem": ecosystem, "name": name, "version": version, "ids": ids})

    def scorecard(self, s):
        reply = self.net.json("https://api.deps.dev/v3/projects/" + quote(f"github.com/{s.repo.lower()}", safe=""))
        card = reply.get("scorecard")
        if not card:
            raise SourceError("api.deps.dev has no Scorecard for this project")
        s.scorecard = {"date": card.get("date"), "checks": [
            {"name": c.get("name"), "score": c.get("score"), "reason": c.get("reason")}
            for c in card.get("checks") or []]}

    def virustotal(self, s):
        """Looks up hashes of public release files. Queried hashes become part of VirusTotal's data."""
        if not os.environ.get("VIRUSTOTAL_API_KEY"):
            raise SourceError("not checked: no VirusTotal key is set")
        assets = [a for r in s.releases[:1] for a in r["assets"]
                  if a["digest"] and re.search(r"\.(exe|msi|dll|zip|gz|dmg|appimage|deb|whl)$", a["name"] or "", re.I)]
        if not assets:
            return "ok, no release files with a hash"
        for a in assets[:4]:                      # the free plan allows four a minute
            digest = a["digest"].removeprefix("sha256:")
            try:
                reply = self.net.json(f"https://www.virustotal.com/api/v3/files/{digest}")
                stats = reply["data"]["attributes"]["last_analysis_stats"]
                s.virustotal.append({"name": a["name"], "known": True, "malicious": stats.get("malicious", 0),
                                     "engines": sum(stats.values())})
            except SourceError as error:
                if "404" not in str(error):
                    raise
                s.virustotal.append({"name": a["name"], "known": False})
            except (KeyError, TypeError, AttributeError):
                raise SourceError("www.virustotal.com: unexpected answer") from None
        if len(assets) > 4:
            return f"ok, but only 4 of {len(assets)} release files were looked up"

    def issues(self, s):
        """The issues people reacted to most, open and closed (C3)."""
        reply = self.net.json("https://api.github.com/search/issues?per_page=15&sort=reactions&order=desc&q="
                              + quote(f"repo:{s.repo} is:issue"))
        s.issues = [{"title": i.get("title"), "state": i.get("state"), "reactions": (i.get("reactions") or {}).get("total_count"),
                     "comments": i.get("comments"), "opened": str(i.get("created_at"))[:10], "url": i.get("html_url")}
                    for i in reply.get("items") or []]

    def hackernews(self, s):
        reply = self.net.json("https://hn.algolia.com/api/v1/search?tags=story&hitsPerPage=10&query="
                              + quote(f'"github.com/{s.repo}"'))
        for hit in reply.get("hits") or []:
            if s.repo.lower() in str(hit.get("url") or "").lower():
                s.discussions.append({"title": hit.get("title"), "points": hit.get("points"),
                                      "comments": hit.get("num_comments"), "date": hit.get("created_at"),
                                      "url": f"https://news.ycombinator.com/item?id={hit.get('objectID')}"})


# ------------------------------------------------------------------ parsing

def package_names(repo):
    """Names of packages. True: the repo itself declares it. False: the README mentions it."""
    npm, pypi = {}, {}
    for path in sorted((p for p in repo.files if p.endswith("package.json") and "node_modules" not in p),
                       key=lambda p: p.count("/"))[:15]:
        data = parse_json(repo.files[path].text)
        name = data.get("name")
        if isinstance(name, str) and NPM_NAME.fullmatch(name) and not data.get("private"):
            npm.setdefault(name, path == "package.json")
    for path in sorted((p for p in repo.files if p.endswith("pyproject.toml")), key=lambda p: p.count("/"))[:8]:
        try:
            data = tomllib.loads(repo.files[path].text or "")
        except tomllib.TOMLDecodeError:
            continue
        name = (data.get("project") or {}).get("name") or ((data.get("tool") or {}).get("poetry") or {}).get("name")
        if isinstance(name, str) and PYPI_NAME.fullmatch(name):
            pypi.setdefault(name, path == "pyproject.toml")
    readme = readme_of(repo)
    text = readme.text if readme else ""
    for name in re.findall(r"\b(?:npm (?:i|install)|npx|pnpm (?:add|dlx)|bunx)\s+(?:-\S+\s+)*([@\w][\w./@-]*)", text):
        name = re.sub(r"(?<=.)@[\w.^~-]*$", "", name)
        if NPM_NAME.fullmatch(name):
            npm.setdefault(name, False)
    for name in re.findall(r"\b(?:pip3? install|pipx (?:install|run)|uv (?:tool install|add|pip install)|uvx)\s+"
                           r"(?:-\S+\s+)*[\"']?([A-Za-z0-9][\w.-]*)", text):
        if PYPI_NAME.fullmatch(name):
            pypi.setdefault(name, False)
    order = lambda names: dict(sorted(names.items(), key=lambda kv: not kv[1]))
    return order(npm), order(pypi)


def readme_of(artifact):
    names = sorted((p for p in artifact.files if re.fullmatch(r"readme(\.(md|rst|txt))?", p, re.I)), key=len)
    return next((artifact.files[p] for p in reversed(names) if artifact.files[p].text), None)


def parse_json(text):
    try:
        data = json.loads(text or "")
    except (ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def dependencies(artifact):
    """(exact, open-ended). exact has versions, open-ended is what a range would resolve to today."""
    exact, loose = set(), set()
    for path, item in artifact.files.items():
        base = path.rsplit("/", 1)[-1]
        if "node_modules/" in path or not item.text:
            continue
        if base == "package-lock.json":
            for where, entry in (parse_json(item.text).get("packages") or {}).items():
                if "node_modules/" in where and isinstance(entry, dict) and entry.get("version"):
                    exact.add(("npm", entry.get("name") or where.rsplit("node_modules/", 1)[1], str(entry["version"])))
        elif base == "package.json" and path == base:
            data = parse_json(item.text)
            for group in ("dependencies", "optionalDependencies"):
                for name, wanted in (data.get(group) or {}).items():
                    if NPM_NAME.fullmatch(name) and re.match(r"[\d^~><=*vx]|latest", str(wanted)):
                        loose.add(("npm", name))
        elif base.startswith("requirements") and base.endswith(".txt"):
            for name, version in re.findall(r"^([A-Za-z0-9][\w.-]*)(?:\[[^\]]*\])?==([\w.!+-]+)", item.text, re.M):
                exact.add(("PyPI", name, version))
        elif base in ("uv.lock", "poetry.lock"):
            try:
                packages = tomllib.loads(item.text).get("package") or []
            except tomllib.TOMLDecodeError:
                continue
            exact |= {("PyPI", p["name"], p["version"]) for p in packages if p.get("name") and p.get("version")}
        elif base in ("METADATA", "PKG-INFO") and artifact.kind == "pypi":
            for name, marker in re.findall(r"^Requires-Dist: ([A-Za-z0-9][\w.-]*)([^\n]*)", item.text, re.M):
                if "extra ==" not in marker:
                    loose.add(("PyPI", name))
    return exact, loose
