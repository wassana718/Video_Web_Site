"""
SnapGrab Backend — Flask + yt-dlp
===================================
Supports: YouTube, Instagram, TikTok, Twitter/X, Facebook, Pinterest, Reddit
Features: 4K video download, MP3 audio extraction, multiple formats

Run: python app.py
Requires: pip install flask flask-cors yt-dlp
System:   ffmpeg must be installed (for audio extraction)
          deno recommended (for YouTube support)
"""

import os
import re
import sys
import json
import tempfile
import shutil
import threading
from pathlib import Path
import io
from urllib.parse import quote_plus
from flask import Flask, request, jsonify, send_file, after_this_request
from flask_cors import CORS

# ─── Path Setup: Ensure deno is available for yt-dlp ─────────────────────────
_deno_paths = [
    os.path.expanduser("~/.deno/bin"),
    os.path.expanduser("~/.local/bin"),
    "/usr/local/bin",
]
for _p in _deno_paths:
    if _p not in os.environ.get("PATH", ""):
        os.environ["PATH"] = _p + os.pathsep + os.environ.get("PATH", "")

app = Flask(__name__)
CORS(app, origins="*")  # Allow all origins for development

# ─── Configuration ───────────────────────────────────────────────────────────
DOWNLOAD_DIR = os.path.join(tempfile.gettempdir(), "snapgrab_downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Quality -> yt-dlp format mapping
QUALITY_MAP = {
    "2160": "bv*[height<=2160]+ba/b[height<=2160]/bv*[height<=1440]+ba/b[height<=1440]/bv*+ba/b",
    "1080": "bv*[height<=1080]+ba/b[height<=1080]/bv*[height<=720]+ba/b[height<=720]/bv*+ba/b",
    "720":  "bv*[height<=720]+ba/b[height<=720]/bv*[height<=480]+ba/b[height<=480]/bv*+ba/b",
    "480":  "bv*[height<=480]+ba/b[height<=480]/bv*+ba/b",
    "best": "bv*+ba/b",
    "audio": "ba/b",
}

# Audio extraction defaults
AUDIO_FORMAT = "mp3"
AUDIO_QUALITY = "192"

# ─── Helpers ─────────────────────────────────────────────────────────────────

def detect_platform(url):
    """Detect platform from URL."""
    u = url.lower()
    if "instagram.com" in u:       return "instagram"
    if "tiktok.com" in u:          return "tiktok"
    if "twitter.com" in u or "x.com" in u: return "twitter"
    if "youtube.com" in u or "youtu.be" in u: return "youtube"
    if "facebook.com" in u or "fb.watch" in u: return "facebook"
    if "pinterest.com" in u or "pin.it" in u: return "pinterest"
    if "reddit.com" in u:          return "reddit"
    return "unknown"


def get_ffmpeg_path():
    """Locate FFmpeg in PATH or fallback to a known Windows install location."""
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        return ffmpeg_path
    fallback = os.path.expanduser(
        r"C:\Users\prajw\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin\ffmpeg.exe"
    )
    return fallback if os.path.exists(fallback) else None


def get_base_opts():
    """Base yt-dlp options shared across all operations."""
    opts = {
        "quiet": True,
        "no_warnings": True,
        "nocheckcertificate": True,
        "noplaylist": True,  # Disable playlist downloads
        "prefer_ffmpeg": True,  # Force use of FFmpeg for merging when available
        "http_headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        },
    }
    ffmpeg_location = get_ffmpeg_path()
    if ffmpeg_location:
        opts["ffmpeg_location"] = ffmpeg_location
    return opts


def get_ydl_opts(platform, quality, fmt, is_audio=False):
    """Build yt-dlp options based on platform, quality, and format."""
    opts = get_base_opts()
    ffmpeg_location = get_ffmpeg_path()

    # Platform-specific headers to bypass restrictions
    if platform == "tiktok":
        opts.setdefault("http_headers", {})
        opts["http_headers"].update({
            "Referer": "https://www.tiktok.com/",
            "Accept-Language": "en-US,en;q=0.9",
        })
    elif platform == "instagram":
        opts.setdefault("http_headers", {})
        opts["http_headers"].update({
            "Referer": "https://www.instagram.com/",
            "Accept-Language": "en-US,en;q=0.9",
        })
    elif platform == "facebook" or platform == "fb.watch":
        opts.setdefault("http_headers", {})
        opts["http_headers"].update({
            "Referer": "https://www.facebook.com/",
            "Accept-Language": "en-US,en;q=0.9",
        })
    elif platform == "twitter" or platform == "x.com":
        opts.setdefault("http_headers", {})
        opts["http_headers"].update({
            "Referer": "https://twitter.com/",
            "Accept-Language": "en-US,en;q=0.9",
        })
    elif platform == "pinterest" or platform == "pin.it":
        opts.setdefault("http_headers", {})
        opts["http_headers"].update({
            "Referer": "https://www.pinterest.com/",
            "Accept-Language": "en-US,en;q=0.9",
        })
    elif platform == "youtube" or platform == "youtu.be":
        opts.setdefault("http_headers", {})
        opts["http_headers"].update({
            "Accept-Language": "en-US,en;q=0.9",
        })

    if is_audio:
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": AUDIO_FORMAT,
            "preferredquality": AUDIO_QUALITY,
        }]
    else:
        if ffmpeg_location:
            if quality == "2160":
                opts["format"] = "bestvideo[height<=2160]+bestaudio/best[height<=2160]/best"
            elif quality == "1080":
                opts["format"] = "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best"
            elif quality == "720":
                opts["format"] = "bestvideo[height<=720]+bestaudio/best[height<=720]/best"
            elif quality == "480":
                opts["format"] = "bestvideo[height<=480]+bestaudio/best[height<=480]/best"
            else:  # best
                opts["format"] = "bestvideo+bestaudio/best"

            opts["merge_output_format"] = fmt if fmt in ("mp4", "webm") else "mp4"
        else:
            if quality == "2160":
                opts["format"] = "best[height<=2160]/best"
            elif quality == "1080":
                opts["format"] = "best[height<=1080]/best"
            elif quality == "720":
                opts["format"] = "best[height<=720]/best"
            elif quality == "480":
                opts["format"] = "best[height<=480]/best"
            else:
                opts["format"] = "best"

    return opts


def format_duration(seconds):
    """Format seconds into MM:SS or HH:MM:SS."""
    if not seconds:
        return ""
    try:
        s = int(float(seconds))
        if s >= 3600:
            return f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"
        return f"{s // 60}:{s % 60:02d}"
    except (ValueError, TypeError):
        return ""


def safe_filename(name, max_len=80):
    """Make a string safe for use as a filename."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name)
    name = re.sub(r'_+', '_', name).strip('_ ')
    return name[:max_len] if len(name) > max_len else name


def classify_error(err_msg):
    """Classify yt-dlp error into a user-friendly message and HTTP status code."""
    msg = err_msg.lower()
    if "sign in" in msg or "bot" in msg or "captcha" in msg:
        return "Platform requires verification. Try: 1) Open the video in your browser 2) Use --cookies-from-browser option 3) Or try a different video.", 403
    if "not available" in msg or "private" in msg or "removed" in msg:
        return "This video is not available. It may be private, deleted, or region-locked.", 404
    if "age" in msg and "restrict" in msg:
        return "Age-restricted content cannot be downloaded without browser cookies.", 403
    if "live" in msg and ("stream" in msg or "premiere" in msg):
        return "Live streams cannot be downloaded until they finish.", 400
    if "playlist" in msg and "empty" in msg:
        return "This playlist/carousel is empty or has no accessible media.", 404
# ─── API Routes ──────────────────────────────────────────────────────────────

@app.route("/", methods=["GET"])
def index():
    """Serve the main HTML page."""
    return send_file("index.html")

@app.route("/style.css", methods=["GET"])
def style():
    """Serve the CSS file."""
    return send_file("style.css")

@app.route("/script.js", methods=["GET"])
def script():
    """Serve the JavaScript file."""
    return send_file("script.js")

@app.route("/public/<path:filename>", methods=["GET"])
def serve_public(filename):
    """Serve static files from the public folder."""
    public_dir = os.path.join(os.getcwd(), "public")
    file_path = os.path.join(public_dir, filename)
    # Security: prevent directory traversal attacks
    if not os.path.abspath(file_path).startswith(os.path.abspath(public_dir)):
        return jsonify({"error": "Access denied"}), 403
    if not os.path.exists(file_path):
        return jsonify({"error": "File not found"}), 404
    return send_file(file_path)

@app.route("/api/status", methods=["GET"])
def status():
    """Check if the server is running and ffmpeg is available."""
    ffmpeg_ok = get_ffmpeg_path() is not None
    deno_ok = shutil.which("deno") is not None
    return jsonify({
        "server": "running",
        "ffmpeg": ffmpeg_ok,
        "deno": deno_ok,
        "version": "2.1.0"
    })


@app.route("/api/grab", methods=["POST"])
def grab():
    """
    Fetch media info from a URL (no download).
    Returns list of media items with thumbnails and download URLs.
    """
    try:
        data = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "Invalid JSON body"}), 400

    url = data.get("url", "").strip()
    platform = data.get("platform", "auto")
    quality = data.get("quality", "hd")
    fmt = data.get("format", "mp4")

    if not url:
        return jsonify({"error": "No URL provided"}), 400

    is_audio = quality == "audio" or fmt == "mp3"

    # Auto-detect platform if not specified
    if platform == "auto":
        platform = detect_platform(url)

    try:
        import yt_dlp
    except ImportError:
        return jsonify({"error": "yt-dlp not installed. Run: pip install yt-dlp"}), 500

    # Get media info without downloading
    info_opts = get_base_opts()
    info_opts["extract_flat"] = False

    try:
        with yt_dlp.YoutubeDL(info_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as e:
        msg, code = classify_error(str(e))
        return jsonify({"error": msg}), code
    except Exception as e:
        return jsonify({"error": f"Error fetching info: {str(e)[:200]}"}), 500

    # If yt-dlp returns a playlist, use the first entry for preview/download.
    if isinstance(info, dict) and info.get("_type") == "playlist":
        entries = info.get("entries") or []
        if entries:
            info = entries[0]

    media_items = []
    title = info.get("title", "Untitled")
    first_item = _build_media_item(info, 0, is_audio)
    
    # Proxy thumbnails through server to avoid CORS or blocked image requests for all platforms
    if first_item.get("thumbnail"):
        host = request.host_url.rstrip('/')
        orig = first_item.get('thumbnail')
        first_item["thumbnail_original"] = orig
        
        # Get platform-specific referer header
        referer_map = {
            "instagram": "https://www.instagram.com/",
            "tiktok": "https://www.tiktok.com/",
            "facebook": "https://www.facebook.com/",
            "twitter": "https://twitter.com/",
            "pinterest": "https://www.pinterest.com/",
            "youtube": "https://www.youtube.com/",
            "reddit": "https://www.reddit.com/",
        }
        referer = referer_map.get(platform, "")
        referer_param = f"&referer={quote_plus(referer)}" if referer else ""
        
        # Create proxied thumbnail URL
        first_item["thumbnail"] = f"{host}/api/preview?url={quote_plus(orig)}{referer_param}"
    
    media_items.append(first_item)

    if not media_items:
        return jsonify({"error": "No media found. Make sure the post is public."}), 404

    return jsonify({
        "title": title,
        "platform": platform,
        "thumbnail": first_item.get("thumbnail", ""),
        "thumbnail_original": first_item.get("thumbnail_original", ""),
        "duration": first_item.get("duration", ""),
        "media": media_items
    })


def _build_media_item(entry, index, is_audio):
    """Build a media item dict from yt-dlp entry info."""
    # Get best thumbnail
    thumbnails = entry.get("thumbnails", [])
    thumb_url = ""
    if thumbnails:
        best = max(thumbnails, key=lambda t: t.get("width", 0) or 0)
        thumb_url = best.get("url", "")
    if not thumb_url:
        thumb_url = entry.get("thumbnail", "") or entry.get("url", f"https://picsum.photos/seed/m{index}/400/530.jpg")

    # Get duration
    duration = format_duration(entry.get("duration"))

    # Detect image entries
    ext = (entry.get("ext") or "").lower()
    image_exts = {"jpg", "jpeg", "png", "webp", "gif", "bmp", "tiff", "heic"}
    if ext in image_exts or entry.get("mediatype") == "photo":
        media_type = "image"
    elif entry.get("vcodec") != "none" or entry.get("height"):
        media_type = "video"
    elif entry.get("acodec") != "none":
        media_type = "audio"
    else:
        media_type = "video"

    webpage_url = entry.get("webpage_url") or entry.get("original_url", "")
    download_url = entry.get("url") if media_type == "image" else (webpage_url or entry.get("url", ""))

    return {
        "type": media_type,
        "title": entry.get("title", f"Media {index + 1}"),
        "thumbnail": thumb_url,
        "thumbnail_original": thumb_url,
        "duration": duration,
        "download_url": download_url,
        "webpage_url": webpage_url,
    }


@app.route("/api/preview", methods=["GET"])
def preview_image():
    """Fetch an external image and stream it to the client (small proxy).

    Query params:
    - url: remote image URL (required)
    - referer: optional Referer header to send
    """
    url = request.args.get("url", "")
    referer = request.args.get("referer", "")
    app.logger.info(f"/api/preview called from {request.remote_addr} host={request.host} url={url[:80]}... referer={referer}")
    if not url or not url.startswith(("http://", "https://")):
        return jsonify({"error": "Invalid image URL"}), 400

    # Enhanced headers for Instagram and other restricted sources
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "image/*,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1"
    }
    if referer:
        headers["Referer"] = referer

    # Try requests first with allow_redirects, fallback to urllib
    try:
        import requests
        r = requests.get(url, headers=headers, timeout=10, allow_redirects=True)
        r.raise_for_status()
        content = r.content
        ctype = r.headers.get("Content-Type", "image/jpeg")
        app.logger.info(f"/api/preview requests: status={r.status_code} content-type={ctype} size={len(content)}")
    except Exception as e:
        app.logger.warning(f"requests failed fetching preview: {str(e)[:100]}")
        try:
            from urllib.request import Request, urlopen
            req = Request(url, headers=headers)
            with urlopen(req, timeout=10) as resp:
                content = resp.read()
                ctype = resp.headers.get("Content-Type", "image/jpeg")
                app.logger.info(f"/api/preview urllib: content-type={ctype} size={len(content)}")
        except Exception as e2:
            app.logger.exception(f"urllib failed fetching preview: {str(e2)[:100]}")
            return jsonify({"error": f"Failed to fetch image: {str(e2)[:200]}"}), 500

    # Safety limit: 10 MB
    if len(content) > 10 * 1024 * 1024:
        return jsonify({"error": "Image too large"}), 400

    app.logger.info(f"/api/preview returning image {len(content)} bytes")
    return send_file(io.BytesIO(content), mimetype=ctype)


@app.route("/api/download", methods=["POST"])
def download():
    """
    Download a media file with the specified quality/format.
    Streams the file back to the client.
    """
    try:
        data = request.get_json(force=True)
    except Exception:
        return jsonify({"error": "Invalid JSON body"}), 400

    url = data.get("url", "").strip()
    quality = data.get("quality", "hd")
    fmt = data.get("format", "mp4")
    platform = data.get("platform", "")

    if not url:
        return jsonify({"error": "No URL provided"}), 400

    is_audio = quality == "audio" or fmt == "mp3"

    try:
        import yt_dlp
    except ImportError:
        return jsonify({"error": "yt-dlp not installed. Run: pip install yt-dlp"}), 500

    # Check ffmpeg for audio extraction
    ffmpeg_path = get_ffmpeg_path()
    if is_audio and ffmpeg_path is None:
        return jsonify({"error": "FFmpeg not found! Audio extraction requires FFmpeg. Install: https://ffmpeg.org"}), 500

    # Create unique temp directory for this download
    download_id = f"sg_{os.getpid()}_{id(threading.current_thread())}_{os.urandom(4).hex()}"
    temp_dir = os.path.join(DOWNLOAD_DIR, download_id)
    os.makedirs(temp_dir, exist_ok=True)

    try:
        # Build yt-dlp options
        ydl_opts = get_ydl_opts(platform or "auto", quality, fmt, is_audio)
        out_template = os.path.join(temp_dir, "output.%(ext)s")
        ydl_opts["outtmpl"] = out_template

        # Download the file
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        # Find the downloaded file
        downloaded_files = os.listdir(temp_dir)
        if not downloaded_files:
            return jsonify({"error": "Download completed but file not found"}), 500

        # Get the actual file (yt-dlp may change extension, e.g., .webm -> .mp3)
        actual_file = None
        for f in downloaded_files:
            fp = os.path.join(temp_dir, f)
            if os.path.isfile(fp) and os.path.getsize(fp) > 0:
                actual_file = fp
                break

        if not actual_file:
            return jsonify({"error": "Downloaded file is empty or missing"}), 500

        # Determine filename for the response
        filename = os.path.basename(actual_file)
        actual_ext = os.path.splitext(filename)[1].lower()
        if is_audio and not filename.endswith(".mp3"):
            filename = os.path.splitext(filename)[0] + ".mp3"
        elif not is_audio:
            if actual_ext in (".mp4", ".webm", ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tiff", ".heic"):
                filename = filename
            elif fmt in ("mp4", "webm"):
                filename = os.path.splitext(filename)[0] + "." + fmt
            else:
                filename = os.path.splitext(filename)[0] + ".mp4"

        safe_name = safe_filename(filename)

        if is_audio:
            mimetype = "audio/mpeg"
        elif actual_ext in (".jpg", ".jpeg"):
            mimetype = "image/jpeg"
        elif actual_ext == ".png":
            mimetype = "image/png"
        elif actual_ext == ".gif":
            mimetype = "image/gif"
        elif actual_ext == ".webp":
            mimetype = "image/webp"
        elif actual_ext == ".bmp":
            mimetype = "image/bmp"
        elif actual_ext in (".tiff", ".tif"):
            mimetype = "image/tiff"
        elif actual_ext == ".heic":
            mimetype = "image/heic"
        elif filename.endswith(".webm"):
            mimetype = "video/webm"
        else:
            mimetype = "video/mp4"

        # Send file and schedule cleanup
        @after_this_request
        def cleanup(response):
            try:
                shutil.rmtree(temp_dir, ignore_errors=True)
            except Exception:
                pass
            return response

        return send_file(
            actual_file,
            as_attachment=True,
            download_name=safe_name,
            mimetype=mimetype
        )

    except yt_dlp.utils.DownloadError as e:
        shutil.rmtree(temp_dir, ignore_errors=True)
        msg, code = classify_error(str(e))
        return jsonify({"error": msg}), code
    except Exception as e:
        shutil.rmtree(temp_dir, ignore_errors=True)
        return jsonify({"error": f"Unexpected server error: {str(e)[:200]}"}), 500
# ─── Main ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 55)
    print("   SnapGrab Server v2.1 — Flask + yt-dlp")
    print("=" * 55)

    # Check dependencies
    ffmpeg_path = get_ffmpeg_path()
    ffmpeg_ok = ffmpeg_path is not None
    deno_ok = shutil.which("deno") is not None
    try:
        import yt_dlp
        print(f"   [OK] yt-dlp version: {yt_dlp.version.__version__}")
    except ImportError:
        print("   [!!] yt-dlp NOT installed! Run: pip install yt-dlp")

    print(f"   [{'OK' if ffmpeg_ok else '!!'}] FFmpeg: {'available' if ffmpeg_ok else 'NOT FOUND (audio extraction fails!)'}")
    print(f"   [{'OK' if deno_ok else '--'}] Deno: {'available (YouTube works better)' if deno_ok else 'not found (YouTube may fail without it)'}")
    print(f"   [--] Download temp dir: {DOWNLOAD_DIR}")
    print("=" * 55)
    print("   Server: http://localhost:5000")
    print("   Press Ctrl+C to stop")
    print("=" * 55)

    app.run(host="0.0.0.0", port=5000, debug=False)