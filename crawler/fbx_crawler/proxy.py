from __future__ import annotations

import socket
from urllib.parse import urlsplit

import httpx

USER_AGENT = "fbx-crawler/0.1"
_REMOTE_DNS_SCHEMES = ("socks5h", "http", "https")


class ProxyError(Exception):
    pass


def proxied_client(proxy_url: str | None, timeout: float = 30.0) -> httpx.Client:
    if not proxy_url:
        raise ProxyError("PROXY_URL is not set")
    url = urlsplit(proxy_url)
    if url.scheme not in _REMOTE_DNS_SCHEMES:
        raise ProxyError("PROXY_URL must use socks5h://, http:// or https:// so DNS resolves at the proxy")
    try:
        port = url.port
    except ValueError:
        port = None
    if not url.hostname or port is None:
        raise ProxyError("PROXY_URL needs a host and a port")
    try:
        socket.create_connection((url.hostname, port), timeout=5.0).close()
    except OSError:
        raise ProxyError("PROXY_URL is unreachable") from None
    return httpx.Client(proxy=proxy_url, trust_env=False, timeout=timeout, headers={"User-Agent": USER_AGENT})
