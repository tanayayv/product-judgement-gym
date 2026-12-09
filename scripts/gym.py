#!/usr/bin/env python3
"""Product Judgement Gym: collect recent AI conversations from curated feeds, Hacker News,
arXiv and X (public posts without login; full search with the user's authorization),
then deliver the finished briefing by email or chat.

Standard library only (Python 3.9+). Prints a compact digest for an AI agent to analyse.

Commands:
  doctor                 Check Python, network, X and delivery configuration (never prints secrets).
  fetch [options]        Collect items from the reporting window.
  x-read URL [URL ...]   Read specific public X posts (no login) to verify what they say.
  deliver --file F --via CHANNEL   Send a finished briefing (email, telegram, slack, discord, teams, webhook).
  x-login                Authorize X via OAuth 2.0 (PKCE) in the user's browser (optional upgrade).
  x-logout               Delete the locally stored X user token.
"""
from __future__ import annotations

import argparse
import base64
import concurrent.futures as cf
import datetime as dt
import email.utils
import gzip
import hashlib
import html
import http.server
import json
import os
import re
import secrets
import smtplib
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
from email.message import EmailMessage
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = SKILL_DIR / "assets" / "sources.json"
HOME = Path(os.environ.get("PJG_HOME", Path.home() / ".product-judgement-gym"))
TOKEN_FILE = HOME / "x_token.json"
STATE_FILE = HOME / "state.json"
USER_AGENT = "Mozilla/5.0 (compatible; product-judgement-gym/1.0; +https://agentskills.io)"
TIMEOUT = 25
MAX_BYTES = 6_000_000
X_API = "https://api.x.com/2"
X_AUTHORIZE = "https://x.com/i/oauth2/authorize"
X_TOKEN = "https://api.x.com/2/oauth2/token"
X_SCOPES = "tweet.read users.read list.read offline.access"
DEFAULT_REDIRECT = "http://127.0.0.1:8765/callback"

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


# --------------------------------------------------------------------------- utilities

def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def iso(d: dt.datetime | None) -> str | None:
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if d else None


def parse_date(text: str | None) -> dt.datetime | None:
    if not text:
        return None
    text = text.strip()
    try:
        d = email.utils.parsedate_to_datetime(text)
        if d is not None:
            return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError, IndexError):
        pass
    try:
        d = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def clean_text(raw: str | None, limit: int = 320) -> str:
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = re.sub(r"\s+", " ", html.unescape(text)).strip()
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def http_get(url: str, headers: dict | None = None) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip", **(headers or {})})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        body = resp.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("response too large")
        if resp.headers.get("Content-Encoding") == "gzip" or body[:2] == b"\x1f\x8b":
            body = gzip.decompress(body)
        return body


def http_json(url: str, headers: dict | None = None, data: dict | None = None, method: str | None = None) -> dict:
    payload = urllib.parse.urlencode(data).encode() if data is not None else None
    hdrs = {"User-Agent": USER_AGENT, **(headers or {})}
    if payload is not None:
        hdrs["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=payload, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = re.sub(r"\s+", " ", exc.read().decode("utf-8", "replace"))[:300]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from None


def load_config(path: str | None) -> dict:
    candidates = [Path(path)] if path else [HOME / "sources.json", DEFAULT_CONFIG]
    for candidate in candidates:
        if candidate.is_file():
            with candidate.open(encoding="utf-8") as fh:
                cfg = json.load(fh)
            cfg["_path"] = str(candidate)
            return cfg
    raise SystemExit(f"No source configuration found (looked in: {', '.join(map(str, candidates))}).")


def keyword_matcher(keywords: list[str]):
    parts = [re.escape(k.lower()) for k in keywords]
    pattern = re.compile(r"(?<![a-z0-9])(" + "|".join(parts) + r")(?![a-z0-9])", re.IGNORECASE)
    return lambda text: bool(pattern.search(text or ""))


def write_private(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh)


# --------------------------------------------------------------------------- feeds

def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def child_text(node: ET.Element, *names: str) -> str | None:
    for child in node:
        if local(child.tag) in names and (child.text or "").strip():
            return child.text
    return None


def parse_feed(body: bytes) -> list[dict]:
    root = ET.fromstring(body)
    entries = []
    for node in root.iter():
        name = local(node.tag)
        if name not in ("item", "entry"):
            continue
        link = None
        for child in node:
            if local(child.tag) == "link":
                href = child.attrib.get("href")
                if href and child.attrib.get("rel", "alternate") == "alternate":
                    link = href
                    break
                if not href and (child.text or "").strip():
                    link = child.text.strip()
                    break
        if not link:
            guid = child_text(node, "guid", "id")
            link = guid.strip() if guid and guid.strip().startswith("http") else None
        entries.append({
            "title": clean_text(child_text(node, "title"), 220),
            "url": link,
            "published": parse_date(child_text(node, "pubdate", "published", "updated", "date", "issued")),
            "summary": clean_text(child_text(node, "description", "summary", "content", "encoded")),
            "raw": " ".join((c.text or "") for c in node if local(c.tag) in ("description", "summary", "content", "encoded"))[:200_000],
        })
    return entries


def fetch_feed(feed: dict, since: dt.datetime, is_ai) -> tuple[list[dict], dict]:
    status = {"source": feed["name"], "kind": feed.get("kind", "news"), "ok": False, "items": 0, "note": ""}
    try:
        entries = parse_feed(http_get(feed["url"]))
    except Exception as exc:  # noqa: BLE001 - report every source failure, never hide it
        status["note"] = str(exc)[:160]
        return [], status
    items, undated = [], 0
    for e in entries:
        if not e["url"] or not e["title"]:
            continue
        if e["published"] is None:
            undated += 1
            continue
        if e["published"] < since:
            continue
        if feed.get("filter_ai") and not is_ai(f"{e['title']} {e['summary']}"):
            continue
        items.append({**e, "source": feed["name"], "kind": feed.get("kind", "news"), "channel": "feed"})
    status.update(ok=True, items=len(items), note=f"{undated} undated entries skipped" if undated else "")
    return items, status


def fetch_hn(cfg: dict, since: dt.datetime, is_ai) -> tuple[list[dict], dict]:
    status = {"source": "Hacker News", "kind": "community", "ok": False, "items": 0, "note": ""}
    params = urllib.parse.urlencode({
        "tags": "story",
        "numericFilters": f"created_at_i>{int(since.timestamp())},points>={cfg.get('min_points', 80)}",
        "hitsPerPage": 300,
    })
    try:
        data = http_json(f"https://hn.algolia.com/api/v1/search?{params}")
    except Exception as exc:  # noqa: BLE001
        status["note"] = str(exc)[:160]
        return [], status
    hits = [h for h in data.get("hits", []) if is_ai(h.get("title", ""))]
    hits.sort(key=lambda h: h.get("points") or 0, reverse=True)
    items = []
    for h in hits[: cfg.get("max_items", 25)]:
        discussion = f"https://news.ycombinator.com/item?id={h['objectID']}"
        items.append({
            "title": clean_text(h.get("title"), 220),
            "url": h.get("url") or discussion,
            "discussion_url": discussion,
            "published": parse_date(h.get("created_at")),
            "summary": f"{h.get('points', 0)} points, {h.get('num_comments', 0)} comments on Hacker News",
            "engagement": {"points": h.get("points"), "comments": h.get("num_comments")},
            "source": "Hacker News", "kind": "community", "channel": "hn",
        })
    status.update(ok=True, items=len(items))
    return items, status


def fetch_arxiv(cfg: dict, since: dt.datetime, is_ai) -> tuple[list[dict], dict]:
    status = {"source": "arXiv (" + ", ".join(cfg.get("categories", [])) + ")", "kind": "research", "ok": False, "items": 0, "note": ""}
    query = " OR ".join(f"cat:{c}" for c in cfg.get("categories", ["cs.CY"]))
    params = urllib.parse.urlencode({
        "search_query": query, "sortBy": "submittedDate", "sortOrder": "descending",
        "max_results": cfg.get("max_results", 80),
    })
    try:
        entries = parse_feed(http_get(f"https://export.arxiv.org/api/query?{params}"))
    except Exception as exc:  # noqa: BLE001
        status["note"] = str(exc)[:160]
        return [], status
    items = []
    for e in entries:
        if not e["published"] or e["published"] < since or not e["url"]:
            continue
        if cfg.get("filter_ai", True) and not is_ai(f"{e['title']} {e['summary']}"):
            continue
        items.append({**e, "source": "arXiv", "kind": "research", "channel": "arxiv",
                      "note": "Preprint: not peer reviewed."})
    status.update(ok=True, items=len(items))
    return items, status


# --------------------------------------------------------------------------- X

def x_credentials() -> tuple[str | None, str]:
    """Return (access_token, mode). Prefers a user token from x-login, then an app bearer token."""
    if TOKEN_FILE.is_file():
        token = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
        expires = parse_date(token.get("expires_at"))
        if expires and expires - now_utc() < dt.timedelta(minutes=2):
            if token.get("refresh_token") and os.environ.get("X_CLIENT_ID"):
                token = x_refresh(token)
            else:
                token = None
        if token:
            return token["access_token"], "user"
    bearer = os.environ.get("X_BEARER_TOKEN")
    if bearer:
        return bearer, "app"
    return None, "none"


def x_token_request(data: dict) -> dict:
    client_id = os.environ.get("X_CLIENT_ID")
    secret = os.environ.get("X_CLIENT_SECRET")
    headers = {}
    if secret:
        basic = base64.b64encode(f"{client_id}:{secret}".encode()).decode()
        headers["Authorization"] = f"Basic {basic}"
    else:
        data["client_id"] = client_id
    return http_json(X_TOKEN, headers=headers, data=data, method="POST")


def store_token(resp: dict, previous: dict | None = None) -> dict:
    token = {
        "access_token": resp["access_token"],
        "refresh_token": resp.get("refresh_token") or (previous or {}).get("refresh_token"),
        "scope": resp.get("scope"),
        "expires_at": iso(now_utc() + dt.timedelta(seconds=int(resp.get("expires_in", 7200)))),
    }
    write_private(TOKEN_FILE, token)
    return token


def x_refresh(token: dict) -> dict | None:
    try:
        resp = x_token_request({"grant_type": "refresh_token", "refresh_token": token["refresh_token"]})
    except RuntimeError as exc:
        print(f"[x] Token refresh failed ({exc}). Run x-login again.", file=sys.stderr)
        return None
    return store_token(resp, token)


def x_get(path: str, token: str, params: dict) -> dict:
    return http_json(f"{X_API}{path}?{urllib.parse.urlencode(params)}", headers={"Authorization": f"Bearer {token}"})


X_FIELDS = {
    "tweet.fields": "created_at,public_metrics,author_id,conversation_id,lang",
    "expansions": "author_id",
    "user.fields": "username,name",
}


def x_items(data: dict, label: str) -> list[dict]:
    users = {u["id"]: u for u in data.get("includes", {}).get("users", [])}
    items = []
    for post in data.get("data", []) or []:
        user = users.get(post.get("author_id"), {})
        handle = user.get("username", "i")
        metrics = post.get("public_metrics", {})
        items.append({
            "title": clean_text(post.get("text"), 280),
            "url": f"https://x.com/{handle}/status/{post['id']}",
            "published": parse_date(post.get("created_at")),
            "summary": f"@{handle} ({user.get('name', '')}) via {label}",
            "engagement": {k: metrics.get(k) for k in ("like_count", "repost_count", "reply_count", "quote_count")},
            "source": "X", "kind": "conversation", "channel": "x",
            "author": f"@{handle}",
        })
    return items


def chunk_accounts(handles: list[str], limit: int = 480) -> list[str]:
    queries, current = [], []
    for h in handles:
        candidate = current + [f"from:{h.lstrip('@')}"]
        if len(" OR ".join(candidate)) + 32 > limit and current:
            queries.append(current)
            candidate = [f"from:{h.lstrip('@')}"]
        current = candidate
    if current:
        queries.append(current)
    return ["(" + " OR ".join(q) + ") -is:retweet" for q in queries]


def fetch_x(cfg: dict, since: dt.datetime, max_posts: int) -> tuple[list[dict], dict]:
    status = {"source": "X", "kind": "conversation", "ok": False, "items": 0, "note": ""}
    if max_posts <= 0:
        status["note"] = "skipped (X disabled for this run)"
        return [], status
    token, mode = x_credentials()
    if not token:
        status["note"] = "not authorized: see references/x-setup.md (x-login or X_BEARER_TOKEN)"
        return [], status
    earliest = now_utc() - dt.timedelta(days=7) + dt.timedelta(minutes=5)
    start = max(since, earliest)
    budget = max_posts
    items: list[dict] = []
    notes, errors = [], []
    if since < earliest:
        notes.append("X recent search only covers the last 7 days")

    def take(fetcher, label):
        nonlocal budget
        if budget < 10:  # X requires max_results >= 10; stop rather than overspend
            return
        try:
            data = fetcher(min(100, budget))
        except RuntimeError as exc:
            errors.append(f"{label}: {str(exc)[:140]}")
            return
        new = [i for i in x_items(data, label) if i["published"] and i["published"] >= since]
        budget -= len(data.get("data", []) or [])
        items.extend(new)

    searches = list(cfg.get("queries", [])) + chunk_accounts(cfg.get("accounts", []))
    sort_order = cfg.get("sort_order", "relevancy")
    for q in searches:
        if budget <= 0:
            break
        take(lambda n, q=q: x_get("/tweets/search/recent", token, {
            "query": q, "max_results": n, "start_time": iso(start), "sort_order": sort_order, **X_FIELDS}),
            f"search: {q[:60]}")
    for list_id in cfg.get("list_ids", []):
        if budget <= 0:
            break
        take(lambda n, lid=list_id: x_get(f"/lists/{lid}/tweets", token, {"max_results": n, **X_FIELDS}), f"list {list_id}")
    if cfg.get("include_home_timeline") and budget > 0:
        if mode != "user":
            notes.append("home timeline needs x-login (user authorization)")
        else:
            try:
                me = x_get("/users/me", token, {})["data"]["id"]
                take(lambda n: x_get(f"/users/{me}/timelines/reverse_chronological", token, {
                    "max_results": n, "start_time": iso(start), "exclude": "retweets", **X_FIELDS}), "home timeline")
            except (RuntimeError, KeyError) as exc:
                errors.append(f"home timeline: {str(exc)[:140]}")
    used = max_posts - budget
    price = cfg.get("price_per_post_usd", 0.005)
    notes.insert(0, f"auth={mode}; {used} posts read (est. ${used * price:.2f} at ${price}/post)")
    status.update(ok=not errors or bool(items), items=len(items), note="; ".join(notes + errors))
    return items, status


def x_login(args) -> None:
    client_id = os.environ.get("X_CLIENT_ID")
    if not client_id:
        raise SystemExit("Set X_CLIENT_ID (and X_CLIENT_SECRET for confidential apps) first. See references/x-setup.md.")
    redirect = os.environ.get("X_REDIRECT_URI", DEFAULT_REDIRECT)
    parsed = urllib.parse.urlparse(redirect)
    if parsed.hostname not in ("127.0.0.1", "localhost") or not parsed.port:
        raise SystemExit("X_REDIRECT_URI must be a loopback URL with a port, e.g. http://127.0.0.1:8765/callback")
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    state = secrets.token_urlsafe(24)
    url = X_AUTHORIZE + "?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": client_id, "redirect_uri": redirect, "scope": X_SCOPES,
        "state": state, "code_challenge": challenge, "code_challenge_method": "S256",
    })
    result: dict = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if urllib.parse.urlparse(self.path).path != parsed.path:
                self.send_response(404)
                self.end_headers()
                return
            result.update({k: v[0] for k, v in query.items()})
            ok = "code" in result and result.get("state") == state
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            msg = "X is connected. You can close this tab and return to your agent." if ok else "Authorization failed. Return to your agent."
            self.wfile.write(f"<html><body style='font-family:sans-serif'><h2>{msg}</h2></body></html>".encode())

        def log_message(self, *_):
            pass

    server = http.server.HTTPServer((parsed.hostname, parsed.port), Handler)
    server.timeout = 1
    print("Open this URL to authorize read-only access to X:\n")
    print(url + "\n", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    deadline = now_utc() + dt.timedelta(seconds=args.timeout)
    while not result and now_utc() < deadline:
        server.handle_request()
    server.server_close()
    if not result:
        raise SystemExit("Timed out waiting for X authorization.")
    if result.get("state") != state:
        raise SystemExit("State mismatch: authorization rejected for safety. Run x-login again.")
    if "code" not in result:
        raise SystemExit(f"X returned an error: {result.get('error', 'unknown')}")
    resp = x_token_request({"grant_type": "authorization_code", "code": result["code"],
                            "redirect_uri": redirect, "code_verifier": verifier})
    store_token(resp)
    try:
        me = x_get("/users/me", resp["access_token"], {})["data"]
        print(f"Connected to X as @{me['username']}. Token stored at {TOKEN_FILE} (readable only by you).")
    except RuntimeError:
        print(f"Connected to X. Token stored at {TOKEN_FILE}.")


def x_logout(_args) -> None:
    if TOKEN_FILE.exists():
        TOKEN_FILE.unlink()
        print("Local X token deleted. To fully revoke access, remove the app under X Settings > Security > Connected apps.")
    else:
        print("No local X token found.")


# --------------------------------------------------------------------------- public X (no login)

X_STATUS_RE = re.compile(r"https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status(?:es)?/(\d{5,25})", re.I)
X_RESERVED = {"i", "home", "search", "intent", "share", "hashtag", "explore"}


def x_links(text: str) -> dict[str, str]:
    """Map post id -> canonical URL for every X post link in text."""
    found = {}
    for user, post_id in X_STATUS_RE.findall(text or ""):
        if user.lower() not in X_RESERVED:
            found.setdefault(post_id, f"https://x.com/{user}/status/{post_id}")
    return found


def x_oembed(url: str) -> dict:
    """Read one public post via X's official oEmbed endpoint (no login). Raises RuntimeError if unavailable."""
    query = urllib.parse.urlencode({"url": url, "omit_script": "1", "dnt": "true"})
    data = http_json(f"https://publish.twitter.com/oembed?{query}")
    markup = data.get("html", "")
    para = re.search(r"<p[^>]*>(.*?)</p>", markup, re.S)
    text = clean_text(re.sub(r"<br\s*/?>", " / ", para.group(1)) if para else "", 600)
    dates = re.findall(r"<a href=\"[^\"]*status[^\"]*\">([^<]+)</a>", markup)
    posted = None
    if dates:
        try:
            posted = dt.datetime.strptime(dates[-1].strip(), "%B %d, %Y").replace(tzinfo=dt.timezone.utc)
        except ValueError:
            posted = None
    handle = (data.get("author_url") or "").rstrip("/").rsplit("/", 1)[-1]
    return {"text": text, "author": data.get("author_name", ""), "handle": f"@{handle}" if handle else "",
            "url": data.get("url") or url, "posted": posted}


def fetch_x_public(items: list[dict], groups: list[list[dict]], cfg: dict, since: dt.datetime) -> tuple[list[dict], dict]:
    status = {"source": "X (public)", "kind": "conversation", "ok": False, "items": 0, "note": ""}
    if not cfg.get("enabled", True):
        status["note"] = "disabled in config"
        return [], status
    cited: dict[str, dict] = {}

    def cite(text: str, item: dict) -> None:
        for post_id, url in x_links(text).items():
            entry = cited.setdefault(post_id, {"url": url, "found_in": []})
            ref = f"{item['source']}: {item['title'][:90]}"
            if ref not in entry["found_in"]:
                entry["found_in"].append(ref)

    for it in items:
        cite(f"{it.get('url', '')} {it.get('raw', '')}", it)

    # Journalists embed the posts that matter: scan article pages, prioritising multi-source stories.
    ranked = sorted(groups, key=lambda g: len({i["source"] for i in g}), reverse=True)
    articles = [i for g in ranked for i in g if i.get("channel") == "feed" and i["kind"] in ("news", "analysis", "society")]
    articles = articles[: cfg.get("max_articles", 15)]

    def scan(item: dict) -> None:
        try:
            cite(http_get(item["url"]).decode("utf-8", "replace"), item)
        except Exception:  # noqa: BLE001 - an unreadable article only reduces coverage
            pass

    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(scan, articles))

    order = sorted(cited.values(), key=lambda c: len(c["found_in"]), reverse=True)[: cfg.get("max_posts", 30)]

    def read(entry: dict):
        try:
            return entry, x_oembed(entry["url"])
        except RuntimeError:
            return entry, None

    posts, unavailable = [], 0
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        for entry, post in pool.map(read, order):
            if not post or not post["text"]:
                unavailable += 1
                continue
            older = post["posted"] and post["posted"].date() < since.date()
            posts.append({
                "title": post["text"], "url": post["url"], "published": post["posted"],
                "summary": f"{post['handle']} ({post['author']}); cited by: " + " | ".join(entry["found_in"][:3]),
                "source": "X (public)", "kind": "conversation", "channel": "x-public", "author": post["handle"],
                "cited_by": len(entry["found_in"]),
                "note": "posted before the window; cited in current coverage" if older else "",
            })
    status.update(ok=True, items=len(posts), note=(
        f"no login; {len(cited)} post links found in {len(articles)} articles and all feed items; "
        f"{len(posts)} read" + (f", {unavailable} unavailable (deleted, protected or restricted)" if unavailable else "")
        + ". Partial: only posts that coverage links to; no trends, replies or unlinked posts."))
    return posts, status


def x_read(args) -> None:
    for url in args.urls:
        try:
            post = x_oembed(url)
        except RuntimeError as exc:
            print(f"- {url}: unavailable ({str(exc).split(':')[0]}). It may be deleted, protected or age-restricted.")
            continue
        when = post["posted"].strftime("%Y-%m-%d") if post["posted"] else "date unknown"
        print(f"- {post['handle']} ({post['author']}), {when}: \"{post['text']}\"\n  {post['url']}")


# --------------------------------------------------------------------------- clustering & output

STOP = set("""a an the and or but of to in on for with from by at as is are was were be been this that these those it its
into about after over new how why what who will can could may might than more most just now says said say your you our
their his her they them we not have has had do does did via vs amid ahead""".split())
GENERIC = set("""model models agent agents launches launch launched raises raised startup company companies users user tool
tools data use using uses tech help helps build builds update updates open source google openai anthropic microsoft meta
nvidia apple amazon claude gemini chatgpt gpt copilot new year week today report people world team teams says americans seed led series valuation funding round million billion a16z""".split())


def tokens(title: str) -> set[str]:
    title = re.sub(r"\s*\([^()]*\)\s*$", "", title)  # drop trailing "(Author/Outlet)" credits
    return {w for w in re.findall(r"[a-z0-9][a-z0-9.+-]{2,}", title.lower()) if w not in STOP}


def normalize_url(url: str) -> str:
    p = urllib.parse.urlparse(url)
    query = urllib.parse.urlencode([(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not k.lower().startswith("utm_")])
    return urllib.parse.urlunparse((p.scheme, p.netloc.lower().removeprefix("www."), p.path.rstrip("/"), "", query, ""))


def cluster(items: list[dict]) -> list[list[dict]]:
    seen, unique = set(), []
    for it in sorted(items, key=lambda i: i["published"] or now_utc(), reverse=True):
        key = normalize_url(it["url"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(it)
    toks = [tokens(it["title"]) for it in unique]
    df: dict[str, int] = {}
    for tk in toks:
        for t in tk:
            df[t] = df.get(t, 0) + 1
    rare_cutoff = max(8, len(unique) // 15)
    groups: list[tuple[set[str], list[dict]]] = []
    for it, tk in zip(unique, toks):
        best, best_score = None, 0
        for seed, members in groups:
            if members[0]["source"] == it["source"]:
                continue
            shared = tk & seed
            distinctive = sum(1 for t in shared if t not in GENERIC and df[t] <= rare_cutoff)
            smaller = max(1, min(len(tk - GENERIC), len(seed - GENERIC)))
            if distinctive >= 2 and distinctive / smaller >= 0.2:
                score = distinctive * 2 + len(shared)
                if score > best_score:
                    best, best_score = members, score
        if best is not None:
            best.append(it)
        else:
            groups.append((set(tk), [it]))
    return [members for _, members in groups]


def fmt_item(it: dict) -> str:
    if it["published"]:
        when = it["published"].strftime("%b %d" if it.get("channel") == "x-public" else "%b %d %H:%MZ")
    else:
        when = "undated"
    extra = f" · [discussion]({it['discussion_url']})" if it.get("discussion_url") else ""
    note = f" _{it['note']}_" if it.get("note") else ""
    summary = f"\n    {it['summary']}" if it.get("summary") else ""
    return f"- [{it['title']}]({it['url']}) — {it['source']} ({it['kind']}), {when}{extra}{note}{summary}"


def render_markdown(window: tuple[dt.datetime, dt.datetime], statuses: list[dict], groups: list[list[dict]],
                    per_kind: int, x_posts: list[dict]) -> str:
    start, end = window
    lines = [f"# Signals: {iso(start)} → {iso(end)}", "",
             "_Window filters by publication date. Items about older events need a new development to count._", ""]
    non_x = [s for s in statuses if not s["source"].startswith("X")]
    ok = [s for s in non_x if s["ok"]]
    feeds = sum(1 for s in non_x if s["source"] not in ("Hacker News",) and not s["source"].startswith("arXiv"))
    lines.append(f"**Coverage:** {len(ok)}/{len(non_x)} non-X sources reachable ({feeds} feeds + Hacker News + arXiv), "
                 f"{sum(s['items'] for s in non_x)} items in window.")
    api = next((s for s in statuses if s["source"] == "X"), None)
    public = next((s for s in statuses if s["source"] == "X (public)"), None)
    if api and api["ok"] and api["items"]:
        lines.append(f"**X:** COVERED via API — {api['note']}")
    elif public and public["ok"] and public["items"]:
        lines.append(f"**X:** PARTIAL — public posts only — {public['note']}")
    else:
        reasons = "; ".join(s["note"] for s in (api, public) if s and s["note"])
        lines.append(f"**X:** NOT COVERED — {reasons or 'no X sources ran'}")
    if api and api["note"] and not (api["ok"] and api["items"]) and "skipped" not in api["note"] and "not authorized" not in api["note"]:
        lines.append(f"**X API:** {api['note']}")
    unavailable = [s for s in non_x if not s["ok"]]
    lines.append("**Unavailable:** " + ("; ".join(f"{s['source']} ({s['note'] or 'error'})" for s in unavailable) if unavailable else "none"))
    lines.append("")
    converging = sorted([g for g in groups if len({i["source"] for i in g}) >= 2],
                        key=lambda g: len({i["source"] for i in g}), reverse=True)
    if converging:
        lines += ["## Converging stories (covered by 2+ sources)", ""]
        for g in converging[:15]:
            srcs = sorted({i["source"] for i in g})
            lines.append(f"### {g[0]['title']}  \n_{len(srcs)} sources: {', '.join(srcs)}_")
            lines += [fmt_item(i) for i in g[:6]]
            lines.append("")
    if x_posts:
        lines += ["## X posts cited in current coverage (public, no login)", "",
                  "_Ranked by how many articles or feed items link to them. Read through X's public embed endpoint._", ""]
        ranked_posts = sorted(x_posts, key=lambda p: (p.get("cited_by", 0), not p.get("note"),
                                                       p["published"] or dt.datetime.min.replace(tzinfo=dt.timezone.utc)), reverse=True)
        lines += [fmt_item(i) for i in ranked_posts[:per_kind * 2]]
        lines.append("")
    singles = [g[0] for g in groups if len({i["source"] for i in g}) < 2]
    order = ["conversation", "news", "lab", "analysis", "society", "research", "community", "policy"]
    for kind in order + sorted({i["kind"] for i in singles} - set(order)):
        bucket = [i for i in singles if i["kind"] == kind]
        if not bucket:
            continue
        if kind == "conversation":
            bucket.sort(key=lambda i: sum(v or 0 for v in i.get("engagement", {}).values()), reverse=True)
        lines += [f"## {kind.title()} ({len(bucket)})", ""]
        lines += [fmt_item(i) for i in bucket[:per_kind]]
        if len(bucket) > per_kind:
            lines.append(f"- …{len(bucket) - per_kind} more (use --format json: its clusters list every item)")
        lines.append("")
    lines.append("_Feed summaries are publisher text, not verified facts. Open sources before making claims._")
    return "\n".join(lines)


# --------------------------------------------------------------------------- delivery

def http_post_json(url: str, payload: dict) -> None:
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            resp.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')[:200]}") from None


def chunks(text: str, size: int) -> list[str]:
    parts, current = [], ""
    for para in text.split("\n\n"):
        while len(para) > size:
            parts.append(para[:size])
            para = para[size:]
        if len(current) + len(para) + 2 > size and current:
            parts.append(current)
            current = para
        else:
            current = f"{current}\n\n{para}" if current else para
    if current:
        parts.append(current)
    return parts


def md_to_html(md: str) -> str:
    def inline(s: str) -> str:
        s = html.escape(s)
        s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        return re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)

    out, in_list = [], False
    for line in md.splitlines():
        heading = re.match(r"^(#{1,4})\s+(.*)", line)
        bullet = re.match(r"^\s*[-*]\s+(.*)", line)
        if bullet:
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(bullet.group(1))}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    if in_list:
        out.append("</ul>")
    body = "\n".join(out)
    return (f"<html><body style=\"font-family:Georgia,serif;max-width:680px;margin:auto;line-height:1.5\">"
            f"{body}</body></html>")


def env(name: str, required: bool = True, default: str | None = None) -> str | None:
    value = os.environ.get(name, default)
    if required and not value:
        raise SystemExit(f"Missing environment variable {name}. See references/delivery.md.")
    return value


CHANNEL_ENV = {
    "email": ["SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "EMAIL_TO"],
    "telegram": ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"],
    "slack": ["SLACK_WEBHOOK_URL"],
    "discord": ["DISCORD_WEBHOOK_URL"],
    "teams": ["TEAMS_WEBHOOK_URL"],
    "webhook": ["WEBHOOK_URL"],
}


def cmd_deliver(args) -> None:
    text = Path(args.file).read_text(encoding="utf-8").strip() if args.file else sys.stdin.read().strip()
    if not text:
        raise SystemExit("Nothing to deliver: the briefing is empty.")
    first = next((l.lstrip("# ").strip() for l in text.splitlines() if l.strip()), "")
    subject = args.subject or first[:120] or f"Product Judgement Gym: {now_utc():%Y-%m-%d}"
    for var in CHANNEL_ENV[args.via]:
        env(var)
    if args.dry_run:
        print(f"[dry run] would send {len(text)} characters via {args.via} with subject: {subject}")
        return
    if args.via == "email":
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = env("EMAIL_FROM", required=False) or env("SMTP_USER")
        msg["To"] = env("EMAIL_TO")
        msg.set_content(text)
        msg.add_alternative(md_to_html(text), subtype="html")
        port = int(env("SMTP_PORT", required=False, default="587"))
        context = ssl.create_default_context()
        if port == 465:
            server = smtplib.SMTP_SSL(env("SMTP_HOST"), port, context=context, timeout=TIMEOUT)
        else:
            server = smtplib.SMTP(env("SMTP_HOST"), port, timeout=TIMEOUT)
            server.starttls(context=context)
        with server:
            server.login(env("SMTP_USER"), env("SMTP_PASSWORD"))
            server.send_message(msg)
    elif args.via == "telegram":
        url = f"https://api.telegram.org/bot{env('TELEGRAM_BOT_TOKEN')}/sendMessage"
        for part in chunks(text, 4000):
            http_post_json(url, {"chat_id": env("TELEGRAM_CHAT_ID"), "text": part, "disable_web_page_preview": True})
    elif args.via == "slack":
        for part in chunks(text, 3500):
            http_post_json(env("SLACK_WEBHOOK_URL"), {"text": part})
    elif args.via == "discord":
        for part in chunks(text, 1900):
            http_post_json(env("DISCORD_WEBHOOK_URL"), {"content": part})
    elif args.via == "teams":
        for part in chunks(text, 20000):
            http_post_json(env("TEAMS_WEBHOOK_URL"), {"type": "message", "attachments": [{
                "contentType": "application/vnd.microsoft.card.adaptive",
                "content": {"type": "AdaptiveCard", "version": "1.4",
                            "body": [{"type": "TextBlock", "text": part, "wrap": True}]}}]})
    elif args.via == "webhook":
        http_post_json(env("WEBHOOK_URL"), {"subject": subject, "markdown": text, "html": md_to_html(text)})
    print(f"Delivered via {args.via} ({len(text)} characters): {subject}")


# --------------------------------------------------------------------------- commands

def cmd_fetch(args) -> None:
    cfg = load_config(args.config)
    end = now_utc()
    hours = args.hours
    if args.since_last and STATE_FILE.is_file():
        last = parse_date(json.loads(STATE_FILE.read_text(encoding="utf-8")).get("last_fetch"))
        if last:
            hours = min(168, max(1, (end - last).total_seconds() / 3600))
    since = end - dt.timedelta(hours=hours)
    is_ai = keyword_matcher(cfg.get("ai_keywords", ["ai"]))
    feeds = cfg.get("feeds", [])
    if args.only:
        wanted = {k.strip() for k in args.only.split(",")}
        feeds = [f for f in feeds if f["id"] in wanted or f.get("kind") in wanted]
    jobs = [lambda f=f: fetch_feed(f, since, is_ai) for f in feeds]
    if cfg.get("hacker_news", {}).get("enabled", True) and not args.only:
        jobs.append(lambda: fetch_hn(cfg["hacker_news"], since, is_ai))
    if cfg.get("arxiv", {}).get("enabled", True) and not args.only:
        jobs.append(lambda: fetch_arxiv(cfg["arxiv"], since, is_ai))
    x_cfg = cfg.get("x", {})
    x_max = args.x_max_posts if args.x_max_posts is not None else x_cfg.get("max_posts", 60)
    if args.no_x or args.no_x_api:
        x_max = 0
    jobs.append(lambda: fetch_x(x_cfg, since, x_max))
    items, statuses = [], []
    with cf.ThreadPoolExecutor(max_workers=10) as pool:
        for got, status in pool.map(lambda job: job(), jobs):
            items.extend(got)
            statuses.append(status)
    if args.topic:
        topic = keyword_matcher([t.strip() for t in args.topic.split(",") if t.strip()])
        items = [i for i in items if topic(f"{i['title']} {i.get('summary', '')}")]
    groups = cluster([i for i in items if i["channel"] != "x"])
    groups += [[i] for i in items if i["channel"] == "x"]
    x_posts: list[dict] = []
    if args.no_x:
        statuses.append({"source": "X (public)", "kind": "conversation", "ok": False, "items": 0, "note": "skipped (--no-x)"})
    else:
        x_posts, x_status = fetch_x_public(items, groups, cfg.get("x_public", {}), since)
        statuses.append(x_status)
    if args.format == "json":
        def plain(i: dict) -> dict:
            return {**{k: v for k, v in i.items() if k != "raw"}, "published": iso(i["published"])}
        out = json.dumps({
            "window": {"start": iso(since), "end": iso(end)},
            "coverage": statuses,
            "clusters": [[plain(i) for i in g] for g in groups],
            "x_public_posts": [plain(p) for p in x_posts],
        }, ensure_ascii=False, indent=1)
    else:
        out = render_markdown((since, end), statuses, groups, args.per_kind, x_posts)
    if args.out:
        Path(args.out).write_text(out, encoding="utf-8")
        print(f"Wrote {args.out} ({len(items)} items, {len(groups)} clusters, {len(x_posts)} public X posts).")
    else:
        print(out)
    if args.save_state:
        write_private(STATE_FILE, {"last_fetch": iso(end)})


def cmd_doctor(args) -> None:
    print(f"Python {sys.version.split()[0]} (needs 3.9+): {'OK' if sys.version_info >= (3, 9) else 'TOO OLD'}")
    cfg = load_config(args.config)
    print(f"Config: {cfg['_path']} ({len(cfg.get('feeds', []))} feeds)")
    try:
        http_get("https://hn.algolia.com/api/v1/search?tags=story&hitsPerPage=1")
        print("Network: OK")
    except Exception as exc:  # noqa: BLE001
        print(f"Network: FAILED ({exc}). The agent must fall back to its own web tools.")
    try:
        x_oembed("https://x.com/XDevelopers/status/1861111969639481848")
        print("X public posts (no login): OK. Posts linked from coverage are read automatically.")
    except RuntimeError as exc:
        print(f"X public posts (no login): FAILED ({exc})")
    token, mode = x_credentials()
    if mode == "user":
        try:
            me = x_get("/users/me", token, {})["data"]
            print(f"X API (optional, paid): authorized as @{me['username']} (search, lists, home timeline)")
        except RuntimeError as exc:
            print(f"X API (optional, paid): user token present but rejected ({exc}). Run x-login again.")
    elif mode == "app":
        print("X API (optional, paid): app bearer token found (X_BEARER_TOKEN); search and public lists")
    else:
        print("X API (optional, paid): not authorized. Public posts still work; see references/x-setup.md to add search.")
    for channel, names in CHANNEL_ENV.items():
        missing = [n for n in names if not os.environ.get(n)]
        print(f"Delivery {channel}: {'configured' if not missing else 'not configured (missing ' + ', '.join(missing) + ')'}")
    print(f"Local data directory: {HOME}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", help="Path to a sources.json (default: ~/.product-judgement-gym/sources.json, then assets/sources.json)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check environment, X access and delivery configuration")

    f = sub.add_parser("fetch", help="Collect recent items")
    f.add_argument("--hours", type=float, default=72, help="Reporting window in hours (default 72)")
    f.add_argument("--since-last", action="store_true", help="Window = since the last --save-state run (max 7 days)")
    f.add_argument("--save-state", action="store_true", help="Record this run's end time for --since-last")
    f.add_argument("--topic", help="Comma-separated keywords to keep, e.g. 'agents,education'")
    f.add_argument("--only", help="Comma-separated feed ids or kinds to include (skips HN/arXiv)")
    f.add_argument("--no-x", action="store_true", help="Skip all X (public posts and API) for this run")
    f.add_argument("--no-x-api", action="store_true", help="Skip the paid X API but keep public posts")
    f.add_argument("--x-max-posts", type=int, help="Cap on X API posts read this run (billed by X)")
    f.add_argument("--format", choices=["md", "json"], default="md")
    f.add_argument("--per-kind", type=int, default=12, help="Max single-source items per category in markdown")
    f.add_argument("--out", help="Write to a file instead of stdout")

    xr = sub.add_parser("x-read", help="Read specific public X posts without login")
    xr.add_argument("urls", nargs="+")

    d = sub.add_parser("deliver", help="Send a finished briefing")
    d.add_argument("--via", required=True, choices=sorted(CHANNEL_ENV))
    d.add_argument("--file", help="Markdown file to send (default: stdin)")
    d.add_argument("--subject", help="Subject/title (default: first line of the briefing)")
    d.add_argument("--dry-run", action="store_true", help="Check configuration without sending")

    login = sub.add_parser("x-login", help="Authorize the paid X API in the browser (OAuth 2.0 PKCE)")
    login.add_argument("--timeout", type=int, default=300)
    login.add_argument("--no-browser", action="store_true", help="Print the URL without opening a browser")
    sub.add_parser("x-logout", help="Delete the local X token")

    args = parser.parse_args()
    {"doctor": cmd_doctor, "fetch": cmd_fetch, "x-read": x_read, "deliver": cmd_deliver,
     "x-login": x_login, "x-logout": x_logout}[args.command](args)

if __name__ == "__main__":
    main()
