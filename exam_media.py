"""Verified, pre-generated original exam media; never synthesize on a web request."""
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re
import time

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "content" / "exams" / "media.json"

def script_hash(paper):
    return hashlib.sha256(json.dumps(paper["listening"], ensure_ascii=False,
        sort_keys=True, separators=(",", ":")).encode()).hexdigest()

@lru_cache(maxsize=1)
def manifest():
    try:
        value = json.loads(MANIFEST.read_text(encoding="utf-8"))
        return value if value.get("schema") in (1, 2) else {}
    except (OSError, ValueError):
        return {}

def media_root():
    return Path(os.environ.get("LEXI_EXAM_MEDIA_ROOT", str(ROOT / "exam-media")))

def versioned_paper(paper):
    """Add current audio revisions to a public copy, never to a frozen attempt."""
    from copy import deepcopy
    result = deepcopy(paper)
    for task in result["listening"]:
        audio_id = task.get("audioId")
        if task.get("kind") == "pictures":
            audio_id = audio_id or paper["id"] + "-pictures"
        revision = manifest().get("audio", {}).get(str(audio_id) + ".mp3", {}).get("sha256")
        if isinstance(revision, str) and re.fullmatch(r"[a-f0-9]{64}", revision):
            task["audioVersion"] = revision
    return result

def _verify(path, size, mtime, expected):
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected
    except OSError:
        return False

def asset(kind, name):
    if kind not in ("audio", "images") or not isinstance(name, str):
        return None
    pattern = r"a1-(?:0[1-9]|1[0-9]|20)-(?:dialogue|profiles|pictures|picture-[1-5])\.mp3" if kind == "audio" else r"(?:daily|city|leisure|home)\.png"
    if not re.fullmatch(pattern, name):
        return None
    info = manifest().get(kind, {}).get(name)
    if not isinstance(info, dict):
        return None
    base = (media_root() / kind).resolve()
    path = media_root() / kind / name
    try:
        if path.resolve().parent != base or not path.is_file():
            return None
        stat = path.stat()
        if stat.st_size != info.get("bytes") or not re.fullmatch(r"[a-f0-9]{64}", info.get("sha256", "")):
            return None
        if not _verify(str(path), stat.st_size, stat.st_mtime_ns, info["sha256"]):
            return None
    except (OSError, ValueError):
        return None
    return path, info

def paper_ready(paper):
    value = manifest()
    version = paper.get("version", 1)
    expected = value.get("papers", {}).get(paper["id"])
    # A frozen v1 attempt keeps its original exact listening hash. Publishing
    # a v2 paper must never silently authorize a different v1 payload.
    if isinstance(expected, dict):
        expected = expected.get(str(version))
    elif version != 1:
        expected = None
    if not isinstance(expected, str) or expected != script_hash(paper):
        return False
    for task in paper["listening"][:2]:
        if not asset("audio", task["audioId"] + ".mp3"):
            return False
    picture = paper["listening"][2]
    if not asset("images", picture["atlas"] + ".png"):
        return False
    if version >= 2 or value.get("schema") == 2:
        # The public v1 adapter also uses the combined track; the frozen paper
        # itself is not changed and legacy source clips remain addressable.
        audio_id = picture.get("audioId", paper["id"] + "-pictures")
        if not asset("audio", audio_id + ".mp3"):
            return False
    if version == 1:
        return all(asset("audio", q["audioId"] + ".mp3") for q in picture["questions"])
    return True

@lru_cache(maxsize=4)
def _status_cached(root, epoch):
    value = manifest()
    return {"audio": sum(bool(asset("audio", name)) for name in value.get("audio", {})),
            "images": sum(bool(asset("images", name)) for name in value.get("images", {})),
            "expectedAudio": len(value.get("audio", {})), "expectedImages": len(value.get("images", {})),
            "synthetic": True}

def status():
    return dict(_status_cached(str(media_root()), int(time.monotonic() // 5)))

def serve(handler, route, head=False):
    kind = "audio" if route.startswith("/exam-media/") else "images"
    prefix = "/exam-media/" if kind == "audio" else "/exam-assets/"
    found = asset(kind, route[len(prefix):])
    if not found:
        handler.send_response(404)
        handler.send_header("Content-Length", "0")
        handler.send_header("Cache-Control", "no-store")
        handler.end_headers()
        return
    path, info = found
    size = info["bytes"]
    start, end, code = 0, size - 1, 200
    requested = handler.headers.get("Range")
    if requested:
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", requested)
        valid = bool(match and (match[1] or match[2]))
        if valid:
            if not match[1]:
                start = max(0, size - int(match[2]))
            else:
                start = int(match[1])
                if match[2]:
                    end = min(end, int(match[2]))
            valid = 0 <= start <= end < size
        if not valid:
            handler.send_response(416)
            handler.send_header("Content-Range", f"bytes */{size}")
            handler.send_header("Content-Length", "0")
            handler.end_headers()
            return
        code = 206
    handler.send_response(code)
    handler.send_header("Content-Type", "audio/mpeg" if kind == "audio" else "image/png")
    handler.send_header("Content-Length", str(end - start + 1))
    handler.send_header("Accept-Ranges", "bytes")
    handler.send_header("ETag", '"' + info["sha256"] + '"')
    handler.send_header("Cache-Control", "public, max-age=3600")
    handler.send_header("X-Content-Type-Options", "nosniff")
    if code == 206:
        handler.send_header("Content-Range", f"bytes {start}-{end}/{size}")
    handler.end_headers()
    if not head:
        try:
            with path.open("rb") as stream:
                stream.seek(start)
                remaining = end - start + 1
                while remaining:
                    data = stream.read(min(65536, remaining))
                    if not data:
                        break
                    handler.wfile.write(data)
                    remaining -= len(data)
        except (BrokenPipeError, ConnectionResetError):
            pass
