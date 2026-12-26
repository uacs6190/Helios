"""Reads .tar.gz, .zip and .whl files in memory. Nothing is ever written to disk (R1)."""
import gzip
import hashlib
import io
import re
import tarfile
import zipfile

from .model import File

CODE = re.compile(r"\.(py|pyw|pth|js|mjs|cjs|jsx|ts|mts|cts|tsx|sh|bash|zsh|ps1|psm1|bat|cmd|vbs|rb|pl|php|"
                  r"lua|go|rs|c|h|cc|cpp|hpp|cs|java|kt|swift|m|mm|json|ya?ml|toml|md|mdc|txt|cfg|ini|html?)$", re.I)


# A very large file that contains none of these can neither run commands nor use the network.
ABLE = re.compile(rb"system\s*\(|popen|exec|spawn|socket|https?:|eval|base64|\.ssh|child_process|subprocess|"
                  rb"Invoke-|WebClient|dlopen|LoadLibrary|\\x[0-9a-f]{2}\\x[0-9a-f]{2}\\x[0-9a-f]{2}", re.I)


class LimitExceeded(Exception):
    pass


class _Counting(io.RawIOBase):
    """Stops a decompression bomb: raises as soon as too much has been unpacked."""

    def __init__(self, stream, limit):
        self.stream, self.left = stream, limit

    def readable(self):
        return True

    def read(self, size=-1):
        size = 1 << 20 if size is None or size < 0 else min(size, 1 << 20)
        data = self.stream.read(size)
        self.left -= len(data)
        if self.left < 0:
            raise LimitExceeded("the archive unpacks to more than the limit")
        return data


def read_archive(data, limits):
    """Return (files, problems, unread, commit). Raises LimitExceeded or ValueError."""
    if data[:2] == b"\x1f\x8b":
        return _read_tar(data, limits)
    if data[:4] == b"PK\x03\x04":
        return _read_zip(data, limits)
    raise ValueError("unknown archive type")


class _Reader:
    def __init__(self, limits):
        self.limits = limits
        self.files, self.problems, self.unread, self.seen = {}, [], [], {}
        self.count = 0

    def name(self, raw):
        """Check a path. Suspicious ones are reported and never used."""
        self.count += 1
        if self.count > self.limits.files:
            raise LimitExceeded(f"more than {self.limits.files:,} files")
        path = raw.replace("\\", "/")
        if (path.startswith("/") or re.match(r"[A-Za-z]:", path) or ".." in path.split("/")
                or "\0" in path or len(path) > self.limits.path_length):
            self.problems.append(f"path tries to leave the folder or is malformed: {path[:120]!r}")
            return None
        other = self.seen.setdefault(path.lower(), path)
        if other != path or path in self.files:
            self.problems.append(f"two entries use the same name: {path[:120]!r}")
        return path

    def add(self, path, size, stream):
        """Hash everything, keep the text of files small enough to check."""
        digest, chunks, kept, total = hashlib.sha256(), [], 0, 0
        able, tail = False, b""
        while chunk := stream.read(1 << 20):
            total += len(chunk)
            digest.update(chunk)
            if kept > self.limits.text_file and not able:
                able = bool(ABLE.search(tail + chunk))
                tail = chunk[-40:]
            if kept <= self.limits.text_file:
                chunks.append(chunk)
                kept += len(chunk)
        body = b"".join(chunks)
        text = None
        if b"\0" not in body[:8000]:
            if total <= self.limits.text_file:
                text = body.decode("utf-8", "replace")
            elif CODE.search(path) and (able or ABLE.search(body)):
                self.unread.append(path)
        self.files[path] = File(path, total, digest.hexdigest(), text)


def _strip_top(files, unread):
    """GitHub and npm archives put everything in one top folder. Remove it."""
    tops = {p.split("/", 1)[0] for p in files}
    if len(tops) != 1 or any("/" not in p for p in files):
        return files, unread
    result = {}
    for path, item in files.items():
        item.path = path.split("/", 1)[1]
        result[item.path] = item
    return result, [p.split("/", 1)[1] for p in unread]


def _read_tar(data, limits):
    reader = _Reader(limits)
    stream = _Counting(gzip.GzipFile(fileobj=io.BytesIO(data)), limits.unpacked)
    try:
        with tarfile.open(fileobj=stream, mode="r|") as tar:
            commit = tar.pax_headers.get("comment", "")
            for member in tar:
                path = reader.name(member.name)
                if path is None:
                    continue
                if member.issym() or member.islnk():
                    target = member.linkname.replace("\\", "/")
                    if target.startswith("/") or ".." in target.split("/"):
                        inside = path.count("/") - 1 >= target.split("/").count("..")
                        if target.startswith("/") or not inside:
                            reader.problems.append(f"link points outside the folder: {path[:120]!r}")
                elif member.isfile():
                    reader.add(path, member.size, tar.extractfile(member))
                elif not member.isdir():
                    reader.problems.append(f"special file in the archive: {path[:120]!r}")
            commit = commit or tar.pax_headers.get("comment", "")
    except (tarfile.TarError, EOFError, OSError, gzip.BadGzipFile) as error:
        raise ValueError(f"the archive is damaged ({type(error).__name__})") from None
    commit = commit if re.fullmatch(r"[0-9a-f]{40}", commit) else ""
    files, unread = _strip_top(reader.files, reader.unread)
    return files, reader.problems, unread, commit


def _read_zip(data, limits):
    reader = _Reader(limits)
    left = limits.unpacked
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for info in archive.infolist():
                path = reader.name(info.filename)
                if path is None or info.is_dir():
                    continue
                if info.flag_bits & 1:
                    reader.problems.append(f"password-protected file: {path[:120]!r}")
                    reader.unread.append(path)
                    continue
                stream = _Counting(archive.open(info), left)
                reader.add(path, info.file_size, stream)
                left = stream.left
    except (zipfile.BadZipFile, EOFError, OSError, NotImplementedError, RuntimeError) as error:
        raise ValueError(f"the archive is damaged ({type(error).__name__})") from None
    return reader.files, reader.problems, reader.unread, ""
