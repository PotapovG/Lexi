#!/usr/bin/env python3
"""Explicit offline Pocket synthesis for original exam scripts; no API or learner data.

The cache is bound to model/config/voice fingerprints and engine settings.
Authored first turns introduce speakers. Variant seeds are reproducible repairs
selected after audio fidelity review, not retries performed by the web service.
"""
import argparse, hashlib, json, os, re, time, wave
from pathlib import Path
PREFIX = "pocket-tts-greek-exam-v1\n"
ENGINE = "myned-ai/pocket-tts-greek"
def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
def file_hash(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for part in iter(lambda:stream.read(1024*1024),b""): result.update(part)
    return result.hexdigest()
def jobs(papers):
    for paper in papers:
        for task in paper["listening"][:2]:
            speakers = {s["id"]:s for s in task["speakers"]}
            yield task["audioId"], [(speakers[t["speaker"]]["voice"], t["text"]) for t in task["turns"]]
        for item in paper["listening"][2]["questions"]:
            yield item["audioId"], [(item["voice"],item["text"])]
def sentence_parts(text):
    parts = [p.strip() for p in re.findall(r"[^.!;?]+[.!;?]*",text) if p.strip()]
    result = []
    for part in parts:
        if result and (len(part)<16 or len(result[-1])<16): result[-1]+=" "+part
        else: result.append(part)
    return result

def spoken_text(speaker, text, renderings):
    value = renderings.get(digest(PREFIX + speaker + "\n" + text), text)
    # Prosody tuning may add pauses or syllable boundaries, but never alter
    # words, stress marks or Greek question marks. Authored text is unchanged.
    joined = re.sub(r"(?<=\w)-(?=\w)", "", value) if isinstance(value, str) else ""
    if (not isinstance(value, str) or re.findall(r"\w+", joined) != re.findall(r"\w+", text)
            or re.findall(r"[;?]", value) != re.findall(r"[;?]", text)):
        raise ValueError("speech rendering may change only pause punctuation")
    return value

def cached_clip_matches(receipt, source, variants, chunking, renderings=None):
    return (receipt.get("engine") == ENGINE and receipt.get("source") == source
            and receipt.get("variants", {}) == variants
            and receipt.get("chunking", "sentences") == chunking
            and receipt.get("renderings", {}) == (renderings or {}))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--papers",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--model-dir",required=True)
    parser.add_argument("--threads",type=int,default=2)
    parser.add_argument("--only",default="")
    parser.add_argument("--audio-ids",default="",help="Only these exact existing audio IDs")
    parser.add_argument("--chunking",choices=("sentences","turns"),default="sentences")
    parser.add_argument("--variants",default=str(Path(__file__).resolve().parents[1]/"content/exams/audio_variants.json"))
    parser.add_argument("--renderings",default=str(Path(__file__).resolve().parents[1]/"content/exams/audio_renderings.json"))
    args=parser.parse_args()
    import numpy as np
    import torch
    from pocket_tts import TTSModel
    import pocket_tts
    output=Path(args.output)
    segments_dir=output/"segments"
    wav_dir=output/"wav"
    for folder in [segments_dir,wav_dir]: folder.mkdir(parents=True,exist_ok=True)
    model_dir=Path(args.model_dir)
    fingerprint={"settings":{"temp":0.3,"samplerDecodeSteps":5,"seed":"first32bits of segment SHA256","sentences":"merge short phrases <16 chars"},
        "files":{n:file_hash(model_dir/n) for n in ("greek-local.yaml","model.safetensors","tokenizer.model","athina.wav","eleni.wav","kostas.wav")},
        "torch":torch.__version__,"numpy":np.__version__,
        "pocketModule":file_hash(Path(pocket_tts.__file__))}
    if args.chunking != "sentences": fingerprint["settings"]["chunking"] = args.chunking
    fingerprint_path=output/"engine.json"
    if fingerprint_path.exists() and json.loads(fingerprint_path.read_text())!=fingerprint:
        raise SystemExit("Engine fingerprint changed. Choose a fresh output directory; do not reuse stale audio.")
    # First use also records the verified legacy v1 cache made with these exact settings.
    if not fingerprint_path.exists(): fingerprint_path.write_text(json.dumps(fingerprint,sort_keys=True,indent=2)+"\n")
    variants_path=Path(args.variants)
    variants=json.loads(variants_path.read_text()) if variants_path.exists() else {}
    if not isinstance(variants,dict) or any(not re.fullmatch("[0-9a-f]{64}",k) or type(v)!=int or not 0<=v<=10 for k,v in variants.items()):
        raise SystemExit("invalid segment variant map")
    renderings_path=Path(args.renderings)
    renderings=json.loads(renderings_path.read_text()) if renderings_path.exists() else {}
    if not isinstance(renderings,dict) or any(not re.fullmatch("[0-9a-f]{64}",k) or not isinstance(v,str) or not v for k,v in renderings.items()):
        raise SystemExit("invalid speech rendering map")
    papers=[json.loads(p.read_text()) for p in sorted(Path(args.papers).glob("a1-*.json"))]
    if args.only: papers=[p for p in papers if p["id"] in set(args.only.split(","))]
    tasks=list(jobs(papers))
    if args.audio_ids:
        requested=set(args.audio_ids.split(","))
        if not requested <= {item[0] for item in tasks}:raise SystemExit("unknown audio ID")
        tasks=[item for item in tasks if item[0] in requested]
    parts=lambda text: [text] if args.chunking == "turns" else sentence_parts(text)
    torch.set_num_threads(args.threads)
    print(json.dumps({"phase":"loading","papers":len(papers),"audioFiles":len(tasks)}),flush=True)
    model=TTSModel.load_model(config=str(model_dir/"greek-local.yaml"),temp=0.3,sampler_decode_steps=5)
    voices={n:model.get_state_for_audio_prompt(str(model_dir/(n+".wav"))) for n in ("athina","eleni","kostas")}
    rate=model.sample_rate
    started=time.monotonic()
    complete=0
    for audio_id,segments in tasks:
        descriptor=json.dumps(segments,ensure_ascii=False,separators=(",",":"))
        stamp=digest(PREFIX+descriptor)
        used_renderings={digest(PREFIX+speaker+"\n"+part):spoken_text(speaker,part,renderings)
            for speaker,text in segments for part in parts(text)
            if spoken_text(speaker,part,renderings)!=part}
        used_variants={digest(PREFIX+speaker+"\n"+rendered):variants[digest(PREFIX+speaker+"\n"+rendered)]
            for speaker,text in segments for part in parts(text)
            for rendered in [spoken_text(speaker,part,renderings)]
            if variants.get(digest(PREFIX+speaker+"\n"+rendered),0)}
        target=wav_dir/(audio_id+".wav")
        receipt=target.with_suffix(".json")
        if target.exists() and receipt.exists():
            current=json.loads(receipt.read_text())
            if cached_clip_matches(current,stamp,used_variants,args.chunking,used_renderings):
                complete+=1; continue
        outputs=[]
        for speaker,text in segments:
            for part in parts(text):
                part=spoken_text(speaker,part,renderings)
                base_key=digest(PREFIX+speaker+"\n"+part)
                variant=variants.get(base_key,0)
                segment_key=digest(PREFIX+speaker+"\n"+part+("\nvariant:"+str(variant) if variant else ""))
                segment_path=segments_dir/(segment_key+".wav")
                if segment_path.exists():
                    with wave.open(str(segment_path)) as stream:
                        assert stream.getframerate()==rate and stream.getnchannels()==1
                        pcm=stream.readframes(stream.getnframes())
                else:
                    torch.manual_seed(int(segment_key[:8],16))
                    values=model.generate_audio(voices[speaker],part).reshape(-1).cpu().numpy()
                    if not np.isfinite(values).all() or not 3000<=values.size<=rate*90:
                        raise RuntimeError("invalid generated segment: "+segment_key)
                    pcm=(np.clip(values,-1,1)*32767).astype("<i2").tobytes()
                    temporary=segment_path.with_suffix(".tmp")
                    with wave.open(str(temporary),"wb") as stream:
                        stream.setnchannels(1);stream.setsampwidth(2);stream.setframerate(rate);stream.writeframes(pcm)
                    os.replace(temporary,segment_path);segment_path.chmod(0o644)
                outputs.extend([pcm,bytes(int(rate*0.24)*2)])
            outputs.append(bytes(int(rate*0.60)*2))
        temporary=target.with_suffix(".tmp")
        with wave.open(str(temporary),"wb") as stream:
            stream.setnchannels(1);stream.setsampwidth(2);stream.setframerate(rate);stream.writeframes(b"".join(outputs))
        os.replace(temporary,target);target.chmod(0o644)
        receipt.write_text(json.dumps({"source":stamp,"engine":ENGINE,"variants":used_variants,"chunking":args.chunking,"renderings":used_renderings,
            "seconds":sum(map(len,outputs))/2/rate})+"\n")
        complete+=1
        print(json.dumps({"phase":"generated","id":audio_id,"complete":complete,"total":len(tasks),
                         "elapsedSeconds":round(time.monotonic()-started)}),flush=True)
    print(json.dumps({"phase":"complete","audioFiles":complete,"elapsedSeconds":round(time.monotonic()-started)}),flush=True)
if __name__=="__main__": main()
