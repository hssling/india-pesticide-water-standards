"""Download open-access PDFs only from public internet addresses (study 32 Phase 2).

OpenAlex lists open PDFs at any publisher's host, so a fixed list of hosts would refuse legitimate papers. The risk in
fetching a URL taken from a third-party record is being sent to this machine's own network (loopback, a private range,
a cloud metadata address). Every URL, and every redirect, is therefore resolved and refused if any address it resolves to
is not a public one. Only http and https are fetched, and a reply is capped in size. Because a host can resolve to one
address when checked and another when connected (DNS rebinding), the address the socket actually connected to is checked
too, before any byte of the request is sent, on every hop.
"""
import http.client
import ipaddress
import socket
import urllib.error
import urllib.request
from urllib.parse import urlparse

MAX_BYTES = 50_000_000
AGENT = {"User-Agent": "nexus-studies-fulltext/1.0"}  # no contact details go to outside services


def is_public_url(url: str, resolve=socket.getaddrinfo) -> bool:
    """True only for an http(s) URL whose host resolves, and resolves only to public addresses."""
    try:
        parts = urlparse(url)
    except ValueError:
        return False
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    try:
        infos = resolve(parts.hostname, parts.port or (443 if parts.scheme == "https" else 80))
    except (socket.gaierror, UnicodeError, OSError):
        return False
    if not infos:
        return False
    return all(_is_public_ip(info[4][0]) for info in infos)


def _is_public_ip(text: str) -> bool:
    try:
        address = ipaddress.ip_address(str(text).split("%", 1)[0])
    except ValueError:
        return False
    return address.is_global and not address.is_multicast


def assert_public_peer(sock) -> None:
    """Close the socket and raise URLError unless the address it is connected to is public."""
    peer = sock.getpeername()[0]
    if not _is_public_ip(peer):
        sock.close()
        raise urllib.error.URLError(f"connected to a non-public address, refused: {peer}")


class _PublicHTTPConnection(http.client.HTTPConnection):
    def connect(self):
        super().connect()
        assert_public_peer(self.sock)


class _PublicHTTPSConnection(http.client.HTTPSConnection):
    def connect(self):
        super().connect()          # TCP and TLS; the peer is the TCP peer either way
        assert_public_peer(self.sock)


class PublicHTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_PublicHTTPConnection, req)


class PublicHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_PublicHTTPSConnection, req)


class PublicRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to a public address."""

    def __init__(self, resolve=socket.getaddrinfo):
        super().__init__()
        self.resolve = resolve

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not is_public_url(newurl, resolve=self.resolve):
            raise urllib.error.URLError(f"redirect to a non-public address refused: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def build_opener(resolve=socket.getaddrinfo):
    """An opener that checks every redirect target and every connected peer."""
    return urllib.request.build_opener(PublicHTTPHandler(), PublicHTTPSHandler(), PublicRedirectHandler(resolve=resolve))


def get_bytes(url, opener=None, resolve=socket.getaddrinfo, max_bytes=MAX_BYTES, timeout=120) -> bytes:
    """The body of url, refused before any request if the address is not public, and refused if larger than max_bytes."""
    if not is_public_url(url, resolve=resolve):
        raise urllib.error.URLError(f"non-public address refused: {url}")
    if opener is None:
        opener = build_opener(resolve=resolve).open
    request = urllib.request.Request(url, headers=AGENT)
    with opener(request, timeout=timeout) as response:
        data = response.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError(f"reply larger than {max_bytes} bytes refused: {url}")
    return data
