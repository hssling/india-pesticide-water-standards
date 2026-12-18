"""Phase 2 Task 3: open-access PDFs are fetched only from public addresses."""
import socket
import urllib.error
import urllib.request

import pytest

from pws.lit import safeget


def resolver(ip):
    def resolve(host, *args, **kwargs):
        return [(socket.AF_INET6 if ":" in ip else socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 0))]
    return resolve


def failing_resolver(host, *args, **kwargs):
    raise socket.gaierror("no such host")


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.1.2.3", "192.168.0.5", "172.16.4.4", "169.254.169.254", "0.0.0.0",
                                "224.0.0.1", "::1", "fc00::1", "fe80::1"])
def test_private_hosts_refused(ip):
    assert safeget.is_public_url("https://publisher.example/paper.pdf", resolve=resolver(ip)) is False


def test_public_host_allowed():
    assert safeget.is_public_url("https://publisher.example/paper.pdf", resolve=resolver("93.184.216.34")) is True


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://x.example/a.pdf", "javascript:alert(1)", "//x/a.pdf", ""])
def test_other_schemes_refused(url):
    assert safeget.is_public_url(url, resolve=resolver("93.184.216.34")) is False


def test_unresolvable_host_refused():
    assert safeget.is_public_url("https://nowhere.example/a.pdf", resolve=failing_resolver) is False


def test_any_private_address_among_several_refuses():
    def mixed(host, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0)),
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.1", 0))]
    assert safeget.is_public_url("https://x.example/a.pdf", resolve=mixed) is False


def test_redirect_to_private_refused():
    handler = safeget.PublicRedirectHandler(resolve=resolver("10.0.0.1"))
    req = urllib.request.Request("https://publisher.example/a.pdf")
    with pytest.raises(urllib.error.URLError):
        handler.redirect_request(req, None, 302, "Found", {}, "http://internal.example/x")


def test_redirect_to_public_followed():
    handler = safeget.PublicRedirectHandler(resolve=resolver("93.184.216.34"))
    req = urllib.request.Request("https://publisher.example/a.pdf")
    new = handler.redirect_request(req, None, 302, "Found", {}, "https://cdn.example/a.pdf")
    assert new.full_url == "https://cdn.example/a.pdf"


class _Resp:
    def __init__(self, data):
        self.data = data

    def read(self, n=-1):
        return self.data if n < 0 else self.data[:n]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_size_cap():
    opener = lambda req, timeout=None: _Resp(b"x" * 11)  # noqa: E731
    with pytest.raises(ValueError):
        safeget.get_bytes("https://p.example/a.pdf", opener=opener, resolve=resolver("93.184.216.34"), max_bytes=10)
    assert safeget.get_bytes("https://p.example/a.pdf", opener=opener, resolve=resolver("93.184.216.34"),
                             max_bytes=11) == b"x" * 11


def test_get_bytes_refuses_before_any_request():
    called = []
    opener = lambda req, timeout=None: called.append(req) or _Resp(b"")  # noqa: E731
    with pytest.raises(urllib.error.URLError):
        safeget.get_bytes("http://169.254.169.254/latest", opener=opener, resolve=resolver("169.254.169.254"))
    assert called == []


# Security review (18 Dec 2026): a host can resolve to a public address when checked and a private one when connected
# (DNS rebinding). The address actually connected to is checked as well.
@pytest.mark.parametrize("peer", ["10.0.0.7", "127.0.0.1", "169.254.169.254", "::1"])
def test_connected_peer_must_be_public(peer):
    class Sock:
        closed = False

        def getpeername(self):
            return (peer, 443)

        def close(self):
            self.closed = True

    sock = Sock()
    with pytest.raises(urllib.error.URLError):
        safeget.assert_public_peer(sock)
    assert sock.closed


def test_connected_public_peer_passes():
    class Sock:
        def getpeername(self):
            return ("93.184.216.34", 443)

    safeget.assert_public_peer(Sock())


def test_default_opener_checks_the_peer():
    opener = safeget.build_opener()
    kinds = {type(h).__name__ for h in opener.handlers}
    assert {"PublicHTTPHandler", "PublicHTTPSHandler", "PublicRedirectHandler"} <= kinds
