#!/usr/bin/env python3
"""Package verified authored exam audio, including ordered picture sequences.

No model, API credential, network or learner data is used by this packaging step.
Existing WAV receipts bind their exact authored scripts; sequence receipts bind
the five ordered WAV/MP3 hashes and the silence recipe. Previous manifest hashes
keep frozen v1 attempts compatible without weakening exact-source validation.
"""
import argparse, hashlib, json, os, re, shutil, struct, subprocess, sys, wave, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import exam_content
import exam_media
import generate_exam_audio as generator

ENCODING = ["-ar", "24000", "-ac", "1", "-codec:a", "libmp3lame", "-b:a", "96k"]
SEQUENCE_ENGINE = "sequence-of-verified-clues-v1"
GAP_SECONDS, LEAD_SECONDS, TAIL_SECONDS = 4.0, 0.75, 1.0

def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def _json_hash(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False,
        sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def _write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    temporary.chmod(0o644)
    os.replace(temporary, path)

def wav_info(path):
    with wave.open(str(path)) as stream:
        frames, rate = stream.getnframes(), stream.getframerate()
        seconds = frames / rate
        if stream.getnchannels() != 1 or stream.getsampwidth() != 2 or not 0.2 < seconds < 300:
            raise ValueError("invalid WAV: " + path.name)
        return {"seconds": seconds, "frames": frames, "rate": rate}

def check_png(path):
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("invalid PNG signature: " + path.name)
    offset, ended, dimensions = 8, False, None
    while offset < len(data):
        if offset + 12 > len(data): raise ValueError("truncated PNG: " + path.name)
        length = struct.unpack(">I", data[offset:offset+4])[0]
        kind = data[offset+4:offset+8]
        body = data[offset+8:offset+8+length]
        if offset+12+length > len(data): raise ValueError("truncated PNG chunk: " + path.name)
        checksum = struct.unpack(">I", data[offset+8+length:offset+12+length])[0]
        if zlib.crc32(kind+body) & 0xffffffff != checksum: raise ValueError("PNG checksum: " + path.name)
        if kind == b"IHDR": dimensions = struct.unpack(">II", body[:8])
        offset += length+12
        if kind == b"IEND":
            ended = offset == len(data); break
    if not ended or not dimensions or dimensions[0] != dimensions[1]*2:
        raise ValueError("atlas must be a complete 4-by-2 PNG: " + path.name)
    return dimensions

def encode_audio(media, audio_id, receipt):
    if receipt.get("engine") not in (generator.ENGINE, SEQUENCE_ENGINE):
        raise ValueError("unapproved speech engine: " + audio_id)
    wav = media / "wav" / (audio_id + ".wav")
    info = wav_info(wav)
    target = media / "audio" / (audio_id + ".mp3")
    stamp = hashlib.sha256((file_hash(wav) + json.dumps(ENCODING)).encode()).hexdigest()
    encoding_receipt = target.with_suffix(".json")
    current = json.loads(encoding_receipt.read_text()) if encoding_receipt.exists() else {}
    if not target.exists() or current.get("source") != stamp:
        temporary = target.with_suffix(".tmp.mp3")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-i", str(wav), *ENCODING, str(temporary)], check=True)
        os.replace(temporary, target)
        target.chmod(0o644)
        _write_json(encoding_receipt, {"source": stamp})
    if target.stat().st_size < 1000:
        raise ValueError("empty encoded audio: " + audio_id)
    result = {"bytes": target.stat().st_size, "sha256": file_hash(target),
              "seconds": round(info["seconds"], 3), "engine": receipt.get("engine", "unspecified")}
    if "composition" in receipt:
        result["composition"] = receipt["composition"]
    return result

def compose_picture_wave(paper, media, audio_infos):
    """Join five verified PCM clues with fixed silence, without new synthesis."""
    questions = paper["listening"][2]["questions"]
    audio_id = paper["id"] + "-pictures"
    expected_ids = [paper["id"] + "-picture-" + str(n) for n in range(1, 6)]
    if [q["audioId"] for q in questions] != expected_ids:
        raise ValueError("picture sequence must preserve clue order")
    clips, data, rate = [], [], None
    for question in questions:
        clip_id = question["audioId"]
        source = media / "wav" / (clip_id + ".wav")
        source_receipt = json.loads(source.with_suffix(".json").read_text())
        if source_receipt.get("engine") != generator.ENGINE:
            raise ValueError("unapproved picture speech engine: " + clip_id)
        segments = [(question["voice"], question["text"])]
        expected_source = generator.digest(generator.PREFIX +
            json.dumps(segments, ensure_ascii=False, separators=(",", ":")))
        if source_receipt.get("source") != expected_source:
            raise ValueError("stale picture source: " + clip_id)
        info = wav_info(source)
        if rate is None:
            rate = info["rate"]
        if info["rate"] != rate:
            raise ValueError("picture clue sample rates differ")
        encoded = audio_infos.get(clip_id + ".mp3", {})
        if not re.fullmatch(r"[a-f0-9]{64}", encoded.get("sha256", "")):
            raise ValueError("missing verified encoded source: " + clip_id)
        clips.append({"audioId": clip_id, "wavSha256": file_hash(source),
                      "mp3Sha256": encoded["sha256"]})
        with wave.open(str(source)) as stream:
            data.append(stream.readframes(stream.getnframes()))
    recipe = {"schema": 1, "clips": clips, "gapSeconds": GAP_SECONDS,
              "leadSeconds": LEAD_SECONDS, "tailSeconds": TAIL_SECONDS}
    source_hash = _json_hash({"engine": SEQUENCE_ENGINE, "composition": recipe})
    target = media / "wav" / (audio_id + ".wav")
    receipt_path = target.with_suffix(".json")
    previous = json.loads(receipt_path.read_text()) if receipt_path.exists() else {}
    if (not target.exists() or previous.get("source") != source_hash
            or previous.get("wavSha256") != file_hash(target)):
        temporary = target.with_suffix(".tmp.wav")
        def silence(seconds):
            return b"\0" * (round(rate * seconds) * 2)
        with wave.open(str(temporary), "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(rate)
            stream.writeframes(silence(LEAD_SECONDS))
            for index, frames in enumerate(data):
                if index:
                    stream.writeframes(silence(GAP_SECONDS))
                stream.writeframes(frames)
            stream.writeframes(silence(TAIL_SECONDS))
        os.replace(temporary, target)
        target.chmod(0o644)
    receipt = {"source": source_hash, "engine": SEQUENCE_ENGINE,
               "wavSha256": file_hash(target), "composition": recipe}
    _write_json(receipt_path, receipt)
    return audio_id, receipt

def version_hashes(previous, paper):
    """Carry only explicit known-version hashes; never accept a loose hash list."""
    prior = previous.get("papers", {}).get(paper["id"])
    if isinstance(prior, str):
        versions = {"1": prior}
    elif isinstance(prior, dict):
        versions = dict(prior)
    elif prior is None:
        versions = {}
    else:
        raise ValueError("invalid previous paper manifest")
    if any(version not in ("1", "2") or not isinstance(value, str) or
           not re.fullmatch(r"[a-f0-9]{64}", value)
           for version, value in versions.items()):
        raise ValueError("invalid previous paper version hashes")
    versions[str(paper["version"])] = exam_media.script_hash(paper)
    return versions

def verify_preserved(media, previous):
    for kind in ("audio", "images"):
        for name, entry in previous.get(kind, {}).items():
            if Path(name).name != name:
                raise ValueError("invalid previous asset path")
            path = media / kind / name
            if (not path.is_file() or path.stat().st_size != entry.get("bytes")
                    or file_hash(path) != entry.get("sha256")):
                raise ValueError("previous asset changed: " + name)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--media-root", required=True, help="External directory with wav/, audio/ and images/")
    parser.add_argument("--papers", default=str(Path(__file__).resolve().parents[1] / "content/exams/a1"))
    parser.add_argument("--output", default=str(Path(__file__).resolve().parents[1] / "content/exams/media.json"))
    parser.add_argument("--previous-manifest", help="Retain its exact frozen-paper version hashes")
    parser.add_argument("--preserve-existing", action="store_true",
                        help="Fail if any asset from the previous manifest changes")
    args = parser.parse_args()
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is required")
    media, output = Path(args.media_root).resolve(), Path(args.output)
    prior_path = Path(args.previous_manifest) if args.previous_manifest else output
    previous = json.loads(prior_path.read_text()) if prior_path.exists() else {}
    if previous and previous.get("schema") not in (1, 2):
        raise ValueError("invalid previous manifest schema")
    if args.preserve_existing:
        if not previous:
            raise ValueError("--preserve-existing requires a previous manifest")
        verify_preserved(media, previous)
    papers = [exam_content.validate_paper(json.loads(p.read_text()))
              for p in sorted(Path(args.papers).glob("a1-*.json"))]
    if [p["id"] for p in papers] != [f"a1-{i:02d}" for i in range(1, 21)]:
        raise SystemExit("exactly twenty papers are required")
    manifest = {"schema": 2, "audio": {}, "images": {}, "papers": {},
                "encoding": "mono MP3, 24 kHz, 96 kbit/s"}
    (media / "audio").mkdir(parents=True, exist_ok=True)
    # Keep the 140 original assets. Their exact source receipts are checked first.
    for audio_id, segments in generator.jobs(papers):
        wav = media / "wav" / (audio_id + ".wav")
        receipt = json.loads(wav.with_suffix(".json").read_text())
        if receipt.get("engine") != generator.ENGINE:
            raise ValueError("exam speech must use approved Pocket voices: " + audio_id)
        expected = generator.digest(generator.PREFIX +
            json.dumps(segments, ensure_ascii=False, separators=(",", ":")))
        if receipt.get("source") != expected:
            raise ValueError("stale source: " + audio_id)
        manifest["audio"][audio_id + ".mp3"] = encode_audio(media, audio_id, receipt)
    # Append one complete ordered picture track per paper; no clue text changes.
    for paper in papers:
        audio_id, receipt = compose_picture_wave(paper, media, manifest["audio"])
        manifest["audio"][audio_id + ".mp3"] = encode_audio(media, audio_id, receipt)
    for atlas in ("daily", "city", "leisure", "home"):
        path = media / "images" / (atlas + ".png")
        width, height = check_png(path)
        manifest["images"][path.name] = {"bytes": path.stat().st_size,
            "sha256": file_hash(path), "width": width, "height": height}
    for paper in papers:
        manifest["papers"][paper["id"]] = version_hashes(previous, paper)
    if args.preserve_existing:
        verify_preserved(media, previous)
    _write_json(output, manifest)
    print(json.dumps({"papers": len(papers), "audio": len(manifest["audio"]),
        "combinedPictureTracks": len(papers), "images": len(manifest["images"]),
        "audioMinutes": round(sum(v["seconds"] for v in manifest["audio"].values()) / 60, 1),
        "bytes": sum(v["bytes"] for group in ("audio", "images") for v in manifest[group].values()),
        "preservedExisting": args.preserve_existing}))

if __name__ == "__main__":
    main()
