from __future__ import annotations

import re
import socket
from urllib.parse import unquote, urlsplit

import httpx

USER_AGENT = "fbx-crawler/0.1"
_REMOTE_DNS_SCHEMES = ("socks5h", "http", "https")
_USERINFO = re.compile(r"(?i)\b([a-z][a-z0-9+.-]*://)[^/\s@\"']+@")
REDACTED = "***"


def redact(text: str, proxy_url: str | None) -> str:
    """Remove URL credentials, and the proxy's password and userinfo wherever they appear on their own."""
    text = _USERINFO.sub(rf"\1{REDACTED}@", text)
    if not proxy_url:
        return text
    try:
        secrets = {urlsplit(proxy_url).password}
    except ValueError:
        secrets = set()
    if "@" in proxy_url:
        secrets.add(proxy_url.rsplit("@", 1)[0].split("://", 1)[-1])
    for secret in sorted({s for raw in secrets if raw for s in (raw, unquote(raw))}, key=len, reverse=True):
        text = text.replace(secret, REDACTED)
    return text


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
