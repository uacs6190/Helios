"""The shared data types. Everything here is plain data."""
from dataclasses import dataclass, field

DANGER, CAUTION, LEAD = "danger", "caution", "lead"   # a lead never changes a verdict by itself

DANGEROUS, CAUTIOUS, NO_SIGNS, UNKNOWN = (
    "Dangerous", "Caution", "No warning signs found", "Cannot tell")
BACKED, PARTLY, HYPE = "Backed by evidence", "Partly backed", "Mostly hype"
LOOK, WATCH, SKIP = "Look closer", "Watch", "Skip"


@dataclass(frozen=True)
class Limits:
    """Ceilings for one run (R12). Hitting one makes the result incomplete, never clean."""
    download: int = 600_000_000         # compressed bytes per archive
    unpacked: int = 4_000_000_000        # bytes after decompression, per archive
    files: int = 60_000
    text_file: int = 5_000_000          # larger text files are listed as unread
    path_length: int = 400
    requests: int = 450
    evidence_chars: int = 160_000       # what the judge is given
    judge_seconds: int = 600


@dataclass
class File:
    path: str
    size: int
    sha256: str
    text: str | None = None             # None: binary, or not read


@dataclass
class Artifact:
    """Something that was read: the repository, or a package people actually install."""
    kind: str                           # repo, npm, pypi
    name: str
    version: str                        # commit for a repo
    url: str
    sha256: str
    files: dict[str, File] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)      # suspicious archive structure
    unread: list[str] = field(default_factory=list)        # code that could not be read
    meta: dict = field(default_factory=dict)


@dataclass
class Finding:
    check: str
    level: str
    title: str
    where: str = ""                     # artifact:path
    line: int = 0
    quote: str = ""
    by: str = "script"


@dataclass
class Review:
    url: str
    title: str
    label: str                          # tested it, repeats the README, has something to sell, unclear
    quote: str
    verified: bool = False              # Helios itself found the quote on the page


@dataclass
class Subject:
    """All evidence about one tool."""
    name: str
    repo: str = ""                      # owner/name, empty for a closed product
    artifacts: list[Artifact] = field(default_factory=list)
    github: dict = field(default_factory=dict)
    releases: list[dict] = field(default_factory=list)
    scorecard: dict = field(default_factory=dict)
    osv: list[dict] = field(default_factory=list)
    virustotal: list[dict] = field(default_factory=list)
    discussions: list[dict] = field(default_factory=list)
    issues: list[dict] = field(default_factory=list)
    reviews: list[Review] = field(default_factory=list)
    dependencies: list[tuple] = field(default_factory=list)   # (ecosystem, name, version)
    sources: dict[str, str] = field(default_factory=dict)     # source -> "ok" or why not
    hosts: list[str] = field(default_factory=list)            # outside addresses in the code

    def artifact(self, kind):
        return next((a for a in self.artifacts if a.kind == kind), None)
