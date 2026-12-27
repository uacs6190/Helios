"""Network access. Only named hosts over HTTPS, with size and request limits."""
import ipaddress
import json
import os
import re
import socket
import urllib.error
import urllib.request
from urllib.parse import urlsplit

API_HOSTS = frozenset({
    "api.github.com", "codeload.github.com", "registry.npmjs.org", "pypi.org",
    "files.pythonhosted.org", "api.osv.dev", "api.deps.dev", "hn.algolia.com",
    "registry.modelcontextprotocol.io", "www.virustotal.com"})

# Each key goes to one host only.
KEYS = {"api.github.com": ("GITHUB_TOKEN", "Authorization", "Bearer "),
        "www.virustotal.com": ("VIRUSTOTAL_API_KEY", "x-apikey", "")}


class SourceError(Exception):
    """A source did not answer properly. The message is safe to show."""


def redact(text):
    """Remove the value of every known key from a text (R11)."""
    for name in {k[0] for k in KEYS.values()} | {"ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"}:
        value = os.environ.get(name)
        if value and len(value) >= 6:
            text = text.replace(value, f"[{name} removed]")
    return text


def check_url(url, hosts):
    try:
        parts = urlsplit(url)
        plain = parts.scheme == "https" and not parts.username and not parts.password and parts.port in (None, 443)
        host = (parts.hostname or "").lower()
    except ValueError:
        plain = False
    if not plain:
        raise SourceError("refused: only plain https addresses are allowed")
    if hosts is not None and host not in hosts:
        raise SourceError(f"refused: {host} is not on the list of allowed hosts")
    if hosts is None:
        refuse_private(host)
    return host


def refuse_private(host):
    """For review pages: never let a link reach the home network."""
    if not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", host):
        raise SourceError("refused: not a public web address")
    if urllib.request.getproxies().get("https"):
        return  # a proxy does the lookup, so a local answer would mean nothing
    try:
        found = {info[4][0] for info in socket.getaddrinfo(host, 443)}
    except OSError:
        raise SourceError(f"{host} could not be found") from None
    if not all(ipaddress.ip_address(ip.split("%")[0]).is_global for ip in found):
        raise SourceError("refused: the address points to a private network")


class _CheckedRedirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, hosts):
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        host = check_url(newurl, self.hosts)
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new and host != urlsplit(req.full_url).hostname:
            for _, header, _ in KEYS.values():
                new.remove_header(header.capitalize())
        return new


class Net:
    def __init__(self, limits):
        self.limits = limits
        self.log = []          # (host and path, result): the audit trail

    def get(self, url, *, data=None, max_bytes=None, public=False, accept="application/json"):
        hosts = None if public else API_HOSTS
        host = check_url(url, hosts)
        if len(self.log) >= self.limits.requests:
            raise SourceError("the request limit for this run was reached")
        max_bytes = max_bytes or 25_000_000
        headers = {"User-Agent": "helios/0.1", "Accept": accept}
        if data is not None:
            data = json.dumps(data).encode()
            headers["Content-Type"] = "application/json"
        if not public and host in KEYS:
            name, header, prefix = KEYS[host]
            if os.environ.get(name):
                headers[header] = prefix + os.environ[name]
        shown = host + urlsplit(url).path
        opener = urllib.request.build_opener(_CheckedRedirects(hosts))
        try:
            with opener.open(urllib.request.Request(url, data, headers), timeout=60) as reply:
                body = reply.read(max_bytes + 1)
        except urllib.error.HTTPError as error:
            self.log.append((shown, str(error.code)))
            reason = {401: "key refused", 403: "refused or rate limited", 404: "not found",
                      429: "rate limited"}.get(error.code, "error")
            raise SourceError(f"{host}: {reason} ({error.code})") from None
        except SourceError:
            self.log.append((shown, "refused"))
            raise
        except Exception as error:
            self.log.append((shown, "failed"))
            raise SourceError(f"{host}: no answer ({type(error).__name__})") from None
        self.log.append((shown, "ok"))
        if len(body) > max_bytes:
            raise SourceError(f"{host}: the answer was larger than {max_bytes:,} bytes")
        return body

    def json(self, url, **options):
        body = self.get(url, **options)
        try:
            return json.loads(body)
        except ValueError:
            raise SourceError(f"{urlsplit(url).hostname}: the answer was not valid JSON") from None
