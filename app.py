"""SHAHNAWAZ API - public-media metadata/link resolver.
Only use URLs and media you own or are authorized to access.
"""
from __future__ import annotations

import os
import re
import time
from collections import defaultdict, deque
from urllib.parse import urlparse

import yt_dlp
from flask import Flask, jsonify, request
from flask_cors import CORS

APP_NAME = "SHAHNAWAZ API"
DEVELOPER = os.getenv("DEVELOPER_NAME", "Shahnawaz")
OWNER = os.getenv("OWNER_USERNAME", "@Shahnawazzz_1")
CHANNEL = os.getenv("MAIN_CHANNEL", "Not configured")

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": os.getenv("CORS_ORIGINS", "*").split(",")}})
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

PLATFORMS = {
    "instagram": {"domains": ("instagram.com", "instagr.am"), "path": "/instagram"},
    "facebook": {"domains": ("facebook.com", "fb.watch", "fb.com"), "path": "/facebook"},
    "pinterest": {"domains": ("pinterest.com", "pin.it"), "path": "/pinterest"},
    "youtube": {"domains": ("youtube.com", "youtu.be", "youtube-nocookie.com"), "path": "/youtube"},
    "snapchat": {"domains": ("snapchat.com", "t.snapchat.com"), "path": "/snapchat"},
}

# Lightweight per-process limit. Render may run multiple instances, so this is a
# basic abuse guard, not a distributed rate limiter.
_hits: dict[str, deque] = defaultdict(deque)
RATE_LIMIT = int(os.getenv("RATE_LIMIT_PER_MINUTE", "20"))


def _error(message: str, status: int = 400):
    return jsonify({"status": "error", "api": APP_NAME, "message": message}), status


def _check_rate_limit():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    now = time.time()
    q = _hits[ip]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        return False
    q.append(now)
    return True


def _get_url():
    data = request.get_json(silent=True) or request.values
    return str(data.get("video") or data.get("url") or "").strip()


def _host_matches(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


def _validate_url(url: str, platform: str) -> str | None:
    if not url or len(url) > 2048:
        return "A valid media URL is required in the 'video' parameter."
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if parsed.scheme != "https" or not host or parsed.username or parsed.password:
            return "Only normal HTTPS links are accepted."
        # Reject local/private hosts and accept only the selected platform domain.
        if not any(_host_matches(host, d) for d in PLATFORMS[platform]["domains"]):
            return f"This URL is not a recognized {platform.title()} URL."
        if re.match(r"^(localhost|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)", host):
            return "Private network URLs are not allowed."
    except Exception:
        return "Invalid URL."
    return None


def _extract(url: str, platform: str):
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
        "socket_timeout": 18,
        "retries": 1,
        "extractor_retries": 1,
        "ignoreerrors": False,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        if not info:
            return _error("No media information was returned. The post may be unavailable or unsupported.", 422)
        formats = []
        seen = set()
        for item in info.get("formats") or []:
            direct = item.get("url")
            if not direct or direct in seen:
                continue
            seen.add(direct)
            formats.append({
                "quality": item.get("format_note") or item.get("resolution") or item.get("height") or "Original",
                "ext": item.get("ext"),
                "has_video": item.get("vcodec") != "none",
                "has_audio": item.get("acodec") != "none",
                "url": direct,
            })
        # Some extractors expose a single URL instead of a formats array.
        if not formats and info.get("url"):
            formats.append({"quality": "Original", "ext": info.get("ext"), "has_video": True, "has_audio": True, "url": info["url"]})
        result = {
            "status": "success",
            "api": APP_NAME,
            "platform": platform.title(),
            "media": {
                "title": info.get("title") or "Untitled media",
                "uploader": info.get("uploader") or info.get("channel") or "Unknown",
                "duration_seconds": info.get("duration"),
                "thumbnail": info.get("thumbnail"),
                "webpage_url": info.get("webpage_url") or url,
                "formats": formats[:30],
            },
            "notice": "Use only media you own or are authorized to access. Direct links may expire.",
            "developer": DEVELOPER,
            "owner": OWNER,
            "main_channel": CHANNEL,
        }
        if not formats:
            result["notice"] += " No direct media URL was provided by the platform extractor."
        return jsonify(result)
    except yt_dlp.utils.DownloadError as exc:
        # Do not leak request headers, cookies, or internal traceback details.
        return _error("Could not access this public media URL. It may be private, restricted, removed, or unsupported by the current extractor.", 422)
    except Exception:
        app.logger.exception("Media extraction failed for %s", platform)
        return _error("Media extraction failed. Please retry later.", 502)


def _endpoint(platform: str):
    if not _check_rate_limit():
        return _error("Rate limit reached. Please wait one minute and try again.", 429)
    url = _get_url()
    problem = _validate_url(url, platform)
    if problem:
        return _error(problem)
    return _extract(url, platform)


@app.get("/")
def index():
    return jsonify({
        "status": "online",
        "name": APP_NAME,
        "description": "Public-media metadata and direct-link resolver API",
        "developer": DEVELOPER,
        "owner": OWNER,
        "main_channel": CHANNEL,
        "endpoints": {
            "health": "GET /health",
            "instagram": "GET|POST /instagram?video=HTTPS_URL",
            "facebook": "GET|POST /facebook?video=HTTPS_URL",
            "pinterest": "GET|POST /pinterest?video=HTTPS_URL",
            "youtube": "GET|POST /youtube?video=HTTPS_URL",
            "snapchat": "GET|POST /snapchat?video=HTTPS_URL",
        },
        "usage": "Send the public post URL using the 'video' or 'url' parameter.",
        "access": "public",
        "disclaimer": "No private-content, login, paywall, or access-control bypass is provided.",
    })


@app.get("/health")
def health():
    return jsonify({"status": "ok", "api": APP_NAME})


@app.route("/instagram", methods=["GET", "POST"])
def instagram(): return _endpoint("instagram")

@app.route("/facebook", methods=["GET", "POST"])
def facebook(): return _endpoint("facebook")

@app.route("/pinterest", methods=["GET", "POST"])
def pinterest(): return _endpoint("pinterest")

@app.route("/youtube", methods=["GET", "POST"])
def youtube(): return _endpoint("youtube")

@app.route("/snapchat", methods=["GET", "POST"])
def snapchat(): return _endpoint("snapchat")


@app.errorhandler(404)
def not_found(_): return _error("Endpoint not found. Visit / to see available endpoints.", 404)


@app.errorhandler(413)
def too_large(_): return _error("Request body is too large.", 413)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
