"""Photos and videos of an event: links to public posts elsewhere. fbx never stores the files."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, NamedTuple
from urllib.parse import parse_qs, quote, urlencode, urlsplit

from fbx_platform.event_input import EventInputError, RowError
from fbx_platform.models import Event, EventMedia, MediaPlatform, MediaStatus

MAX_MEDIA = 2
FIELD = "media_urls"

_CODE = r"[A-Za-z0-9_-]+"
_INSTAGRAM = re.compile(rf"/(?:[A-Za-z0-9._]+/)?(p|reel|reels|tv)/({_CODE})/?")
# A post of a private account has 28 more characters in its address than a public one.
_PRIVATE_CODE_MIN = 29
_FACEBOOK_POST = re.compile(r"/[A-Za-z0-9.-]+/posts/(?:[^/]+/)?[A-Za-z0-9]+/?")
_FACEBOOK_PHOTO = re.compile(r"/[A-Za-z0-9.-]+/photos/(?:[^/]+/)?\d+/?")
_FACEBOOK_VIDEO = re.compile(r"/(?:[A-Za-z0-9.-]+/videos/(?:[^/]+/)?|reel/)\d+/?")
_FACEBOOK_QUERY = {
    "/photo": ("fbid",),
    "/photo.php": ("fbid",),
    "/permalink.php": ("story_fbid", "id"),
    "/story.php": ("story_fbid", "id"),
    "/watch": ("v",),
}
_YOUTUBE_ID = re.compile(r"[A-Za-z0-9_-]{11}")


class Post(NamedTuple):
    platform: MediaPlatform
    # Rebuilt from the parts we know, so tracking parameters and the like never get through.
    url: str
    embed_url: str


def parse_post(raw: str) -> Post | None:
    """None when it is not the address of one post on a platform we show."""
    raw = raw.strip()
    if "://" not in raw:
        raw = f"https://{raw}"
    try:
        parts = urlsplit(raw)
        host = (parts.hostname or "").lower()
    except ValueError:
        return None
    if parts.scheme not in ("http", "https"):
        return None
    host = re.sub(r"^(www|m|web|mbasic)\.", "", host)
    query = {key: values[0] for key, values in parse_qs(parts.query).items()}
    if host == "instagram.com":
        return _instagram(parts.path)
    if host == "facebook.com":
        return _facebook(parts.path, query)
    if host in ("youtube.com", "youtu.be"):
        return _youtube(host, parts.path, query)
    return None


def looks_private(url: str) -> bool:
    """A guess: Instagram does not document it, and the account can have become public since."""
    match = _INSTAGRAM.fullmatch(urlsplit(url).path)
    return match is not None and len(match.group(2)) >= _PRIVATE_CODE_MIN


def _instagram(path: str) -> Post | None:
    match = _INSTAGRAM.fullmatch(path)
    if match is None:
        return None
    kind, code = match.groups()
    url = f"https://www.instagram.com/{'reel' if kind in ('reel', 'reels') else 'p'}/{code}/"
    return Post(MediaPlatform.instagram, url, f"{url}embed/")


def _facebook(path: str, query: Mapping[str, str]) -> Post | None:
    base = path.rstrip("/")
    if _FACEBOOK_POST.fullmatch(path) or _FACEBOOK_PHOTO.fullmatch(path):
        url, plugin = f"https://www.facebook.com{base}", "post"
    elif _FACEBOOK_VIDEO.fullmatch(path):
        url, plugin = f"https://www.facebook.com{base}/", "video"
    elif base in _FACEBOOK_QUERY:
        wanted = {key: query.get(key, "") for key in _FACEBOOK_QUERY[base]}
        if not all(re.fullmatch(r"[A-Za-z0-9]+", value) for value in wanted.values()):
            return None
        url = f"https://www.facebook.com{base}{'/' if base == '/watch' else ''}?{urlencode(wanted)}"
        plugin = "video" if base == "/watch" else "post"
    else:
        return None
    embed = f"https://www.facebook.com/plugins/{plugin}.php?href={quote(url, safe='')}&show_text=false"
    return Post(MediaPlatform.facebook, url, embed)


def _youtube(host: str, path: str, query: Mapping[str, str]) -> Post | None:
    if host == "youtu.be":
        video = path.strip("/")
    elif path.rstrip("/") == "/watch":
        video = query.get("v", "")
    else:
        match = re.fullmatch(r"/(?:shorts|live|embed)/([^/]+)/?", path)
        video = match.group(1) if match else ""
    if not _YOUTUBE_ID.fullmatch(video):
        return None
    return Post(
        MediaPlatform.youtube,
        f"https://www.youtube.com/watch?v={video}",
        f"https://www.youtube-nocookie.com/embed/{video}",
    )


def set_media(event: Event, body: Mapping[str, Any], trusted: bool) -> list[str]:
    """Replace the links with `media_urls`. A body without that key changes nothing.

    Returns the new links that wait for the Admin.

    A link the event already has keeps its decision. A new one waits for the Admin, unless the
    Admin is the one adding it (`trusted`).
    """
    raw = body.get(FIELD)
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(item, str) for item in raw):
        raise _error("Send a list of links")
    links = [item for item in raw if item.strip()]
    posts: dict[str, Post] = {}
    for link in links:
        post = parse_post(link)
        if post is None:
            raise _error(f"Not a link to a public Instagram, Facebook or YouTube post: {link[:200]}")
        posts[post.url] = post
    if len(posts) > MAX_MEDIA:
        raise _error(f"Use at most {MAX_MEDIA} links")

    current = {media.url: media for media in event.media}
    if posts.keys() - current.keys() and body.get("media_rules_accepted") is not True:
        raise _error("Accept the rules for photos first")
    kept = []
    for position, post in enumerate(posts.values()):
        media = current.get(post.url) or EventMedia(
            url=post.url,
            platform=post.platform,
            embed_url=post.embed_url,
            status=MediaStatus.approved if trusted else MediaStatus.pending,
        )
        media.position = position
        kept.append(media)
    event.media = kept
    return [] if trusted else [url for url in posts if url not in current]


def _error(message: str) -> EventInputError:
    return EventInputError([RowError(row=None, field=FIELD, message=message)])
