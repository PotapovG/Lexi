#!/usr/bin/env python3
"""Encode verified authored exam WAVs and write the external-media integrity manifest.
No model, API credential, network or learner data is used by this packaging step.
"""
import argparse, hashlib, json, os, shutil, struct, subprocess, sys, wave, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import exam_media
import generate_exam_audio as generator
ENCODING = ["-ar", "24000", "-ac", "1", "-codec:a", "libmp3lame", "-b:a", "96k"]
def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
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
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--media-root", required=True, help="External directory with wav/ and images/")
    parser.add_argument("--papers", default=str(Path(__file__).resolve().parents[1]/"content/exams/a1"))
    parser.add_argument("--output", default=str(Path(__file__).resolve().parents[1]/"content/exams/media.json"))
    args = parser.parse_args()
    if not shutil.which("ffmpeg"): raise SystemExit("ffmpeg is required")
    media = Path(args.media_root).resolve()
    papers = [json.loads(p.read_text()) for p in sorted(Path(args.papers).glob("a1-*.json"))]
    expected = [f"a1-{i:02d}" for i in range(1,21)]
    if [p["id"] for p in papers] != expected: raise SystemExit("exactly twenty papers are required")
    manifest = {"schema":1, "audio":{}, "images":{}, "papers":{}, "encoding":"mono MP3, 24 kHz, 96 kbit/s"}
    (media/"audio").mkdir(parents=True, exist_ok=True)
    # Verify every source receipt before producing a publishable manifest.
    for audio_id, segments in generator.jobs(papers):
        wav = media/"wav"/(audio_id+".wav")
        receipt = json.loads(wav.with_suffix(".json").read_text())
        source = generator.digest("pocket-tts-greek-exam-v1\n"+json.dumps(segments,ensure_ascii=False,separators=(",",":")))
        if receipt.get("source") != source: raise ValueError("stale source: "+audio_id)
        with wave.open(str(wav)) as stream:
            seconds = stream.getnframes()/stream.getframerate()
            if stream.getnchannels()!=1 or stream.getsampwidth()!=2 or not 0.2<seconds<300:
                raise ValueError("invalid WAV: "+audio_id)
        target = media/"audio"/(audio_id+".mp3")
        stamp = hashlib.sha256((file_hash(wav)+json.dumps(ENCODING)).encode()).hexdigest()
        encoding_receipt = target.with_suffix(".json")
        if not target.exists() or not encoding_receipt.exists() or json.loads(encoding_receipt.read_text()).get("source")!=stamp:
            temporary = target.with_suffix(".tmp.mp3")
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(wav),*ENCODING,str(temporary)],check=True)
            os.replace(temporary,target)
            target.chmod(0o644)
            encoding_receipt.write_text(json.dumps({"source":stamp})+"\n")
        if target.stat().st_size < 1000: raise ValueError("empty encoded audio: "+audio_id)
        manifest["audio"][target.name] = {"bytes":target.stat().st_size,"sha256":file_hash(target),"seconds":round(seconds,3),"engine":receipt.get("engine","unspecified")}
    for atlas in ("daily","city","leisure","home"):
        path = media/"images"/(atlas+".png")
        width,height = check_png(path)
        manifest["images"][path.name] = {"bytes":path.stat().st_size,"sha256":file_hash(path),"width":width,"height":height}
    for paper in papers: manifest["papers"][paper["id"]] = exam_media.script_hash(paper)
    output=Path(args.output)
    temporary=output.with_suffix(".tmp")
    temporary.write_text(json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    os.replace(temporary,output)
    print(json.dumps({"papers":len(papers),"audio":len(manifest["audio"]),"images":len(manifest["images"]),
                      "audioMinutes":round(sum(v["seconds"] for v in manifest["audio"].values())/60,1),
                      "bytes":sum(v["bytes"] for group in ("audio","images") for v in manifest[group].values())}))
if __name__=="__main__": main()
