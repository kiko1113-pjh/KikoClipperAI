import json, os, re, shutil, subprocess, tempfile, uuid
from pathlib import Path
from typing import Optional

import requests
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, HttpUrl
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

APP_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", str(APP_DIR.parent / "outputs")))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
API_KEY = os.getenv("OPENAI_API_KEY", "")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "800"))

app = FastAPI(title="KIKO CLIPPER AI API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError((p.stderr or p.stdout)[-2500:])
    return p.stdout


def duration_of(path: Path) -> float:
    raw = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)])
    return float(raw.strip())


def transcribe(video: Path, work: Path) -> list[dict]:
    audio = work / "audio.mp3"
    run(["ffmpeg", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", str(audio)])
    if not API_KEY:
        raise HTTPException(503, "Server belum dikonfigurasi. Tambahkan OPENAI_API_KEY pada backend/.env.")
    # Whisper API accepts files up to 25 MB. Compress if needed.
    if audio.stat().st_size > 24 * 1024 * 1024:
        smaller = work / "audio-small.mp3"
        run(["ffmpeg", "-y", "-i", str(audio), "-b:a", "24k", "-ac", "1", str(smaller)])
        audio = smaller
    with audio.open("rb") as f:
        response = requests.post(
            "https://api.openai.com/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {API_KEY}"},
            data={"model": "whisper-1", "response_format": "verbose_json", "timestamp_granularities[]": "segment", "language": "id"},
            files={"file": ("audio.mp3", f, "audio/mpeg")}, timeout=600,
        )
    if not response.ok:
        raise HTTPException(502, "Transkripsi AI gagal: " + response.text[:500])
    data = response.json()
    return data.get("segments", [])


def choose_highlights(segments: list[dict], clip_seconds: int) -> list[dict]:
    if not segments:
        raise HTTPException(422, "Tidak ditemukan percakapan/audio yang bisa dianalisis pada video ini.")
    transcript = "\n".join(f"[{s.get('start',0):.1f}-{s.get('end',0):.1f}] {s.get('text','')}" for s in segments)
    prompt = f'''Pilih maksimal 5 bagian video paling menarik untuk dijadikan klip sosial media. Durasi setiap klip antara 15 dan {clip_seconds} detik. Gunakan timestamp dari transkrip, jangan mengarang isi. Utamakan cerita utuh, hook kuat, lucu/emosional/informatif, dan hindari potongan yang mulai/berakhir di tengah kalimat jika bisa. Kembalikan JSON saja: {{"clips":[{{"start":0.0,"end":45.0,"title":"Judul singkat","reason":"Alasan singkat"}}]}}. Transkrip:\n{transcript[:24000]}'''
    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json={"model": MODEL, "temperature": 0.2, "response_format": {"type": "json_object"}, "messages": [{"role": "user", "content": prompt}]}, timeout=180,
    )
    if not response.ok:
        raise HTTPException(502, "Analisis momen AI gagal: " + response.text[:500])
    try:
        clips = response.json()["choices"][0]["message"]["content"]
        clips = json.loads(clips).get("clips", [])
    except Exception:
        raise HTTPException(502, "AI mengembalikan format analisis yang tidak valid.")
    total = max(float(s.get("end", 0)) for s in segments)
    cleaned = []
    for c in clips[:5]:
        start, end = float(c.get("start", 0)), float(c.get("end", 0))
        start = max(0, min(start, total))
        end = max(start, min(end, total, start + clip_seconds))
        if end - start >= 8:
            cleaned.append({"start": start, "end": end, "title": str(c.get("title", "Klip menarik"))[:80], "reason": str(c.get("reason", ""))[:200]})
    if not cleaned:
        # Safe fallback: create a single first segment when the model's answer is unusable.
        end = min(total, clip_seconds)
        cleaned = [{"start": 0.0, "end": end, "title": "Klip pilihan", "reason": "Potongan otomatis sebagai cadangan."}]
    return cleaned


def make_srt(segments: list[dict], start: float, end: float, out: Path):
    def stamp(sec):
        ms = int(max(0, sec) * 1000); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    lines, n = [], 1
    for seg in segments:
        a, b = float(seg.get("start", 0)), float(seg.get("end", 0))
        if b <= start or a >= end: continue
        a, b = max(a, start) - start, min(b, end) - start
        text = re.sub(r"\s+", " ", str(seg.get("text", "")).strip())
        if not text: continue
        lines += [str(n), f"{stamp(a)} --> {stamp(b)}", text, ""]
        n += 1
    out.write_text("\n".join(lines), encoding="utf-8")



class YouTubeInspectRequest(BaseModel):
    youtube_url: HttpUrl
    max_duration: int = 60
    aspect_ratio: str = "9:16"
    auto_subtitle: bool = True


def validate_youtube_url(url: str) -> str:
    from urllib.parse import urlparse, parse_qs
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host not in {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "www.youtu.be"}:
        raise HTTPException(400, "Gunakan tautan youtube.com atau youtu.be.")
    video_id = ""
    if host.endswith("youtu.be"):
        video_id = parsed.path.strip("/").split("/")[0]
    elif parsed.path == "/watch":
        video_id = parse_qs(parsed.query).get("v", [""])[0]
    elif parsed.path.startswith(("/shorts/", "/embed/")):
        video_id = parsed.path.split("/")[2] if len(parsed.path.split("/")) > 2 else ""
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        raise HTTPException(400, "Format tautan YouTube tidak dikenali.")
    return video_id


@app.post("/api/youtube/inspect")
def inspect_youtube(payload: YouTubeInspectRequest):
    if payload.max_duration not in [15, 30, 45, 60, 90, 120]:
        raise HTTPException(400, "Durasi harus 15, 30, 45, 60, 90, atau 120 detik.")
    if payload.aspect_ratio not in ["9:16", "16:9", "1:1"]:
        raise HTTPException(400, "Rasio tidak didukung.")
    video_id = validate_youtube_url(str(payload.youtube_url))
    # YouTube oEmbed provides public metadata, not the underlying video bytes.
    # The official YouTube APIs do not provide a general-purpose video download endpoint.
    try:
        response = requests.get(
            "https://www.youtube.com/oembed",
            params={"url": f"https://www.youtube.com/watch?v={video_id}", "format": "json"},
            timeout=20,
        )
    except requests.RequestException:
        raise HTTPException(502, "Tidak dapat menghubungi layanan metadata YouTube. Coba lagi nanti.")
    if response.status_code == 404:
        raise HTTPException(404, "Video tidak ditemukan, privat, atau metadata tidak tersedia.")
    if not response.ok:
        raise HTTPException(502, "YouTube tidak dapat memberikan metadata untuk tautan ini.")
    metadata = response.json()
    return {
        "ok": True,
        "video_id": video_id,
        "title": metadata.get("title", "Video YouTube"),
        "author_name": metadata.get("author_name", ""),
        "thumbnail_url": metadata.get("thumbnail_url", ""),
        "processable": False,
        "message": "Tautan dan metadata video berhasil diperiksa. Pemotongan otomatis belum dapat dijalankan dari tautan YouTube saja: API resmi YouTube tidak menyediakan file video untuk diunduh. Untuk membuat klip, server perlu sumber video yang dapat diakses secara sah dari pemilik konten atau integrasi resmi yang menyediakan file media.",
    }

@app.get("/health")
def health():
    return {"ok": True, "service": "KIKO CLIPPER AI", "ai_configured": bool(API_KEY)}


@app.post("/api/clip")
async def create_clips(video: UploadFile = File(...), max_duration: int = Form(120), aspect_ratio: str = Form("9:16")):
    if max_duration not in [15, 30, 45, 60, 90, 120]:
        raise HTTPException(400, "max_duration harus 15, 30, 45, 60, 90, atau 120 detik.")
    if aspect_ratio not in ["9:16", "16:9", "1:1"]:
        raise HTTPException(400, "Rasio tidak didukung.")
    if not video.filename:
        raise HTTPException(400, "File video tidak valid.")
    job = uuid.uuid4().hex
    job_dir = OUTPUT_DIR / job
    job_dir.mkdir(parents=True)
    source = job_dir / "source-video"
    size = 0
    try:
        with source.open("wb") as dst:
            while chunk := await video.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_MB * 1024 * 1024:
                    raise HTTPException(413, f"Ukuran video melebihi {MAX_UPLOAD_MB} MB.")
                dst.write(chunk)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            total = duration_of(source)
            if total < 8:
                raise HTTPException(400, "Video terlalu pendek. Gunakan video minimal 8 detik.")
            segments = transcribe(source, work)
            clips = choose_highlights(segments, max_duration)
            results = []
            for i, clip in enumerate(clips, 1):
                out = job_dir / f"clip-{i}.mp4"
                srt = job_dir / f"clip-{i}.srt"
                make_srt(segments, clip["start"], clip["end"], srt)
                vf = {"9:16": "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", "16:9": "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080", "1:1": "scale=1080:1080:force_original_aspect_ratio=increase,crop=1080:1080"}[aspect_ratio]
                # Subtitle file path is generated by us; escape drive/colon for ffmpeg filter.
                subpath = str(srt.resolve()).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
                vf += f",subtitles='{subpath}':force_style='FontName=Arial,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=80'"
                run(["ffmpeg", "-y", "-ss", str(clip["start"]), "-i", str(source), "-t", str(clip["end"]-clip["start"]), "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)])
                results.append({"title": clip["title"], "reason": clip["reason"], "start": round(clip["start"], 1), "end": round(clip["end"], 1), "duration": round(clip["end"]-clip["start"], 1), "video_url": f"/api/files/{job}/{out.name}", "subtitle_url": f"/api/files/{job}/{srt.name}"})
        return {"job_id": job, "source_duration": round(total, 1), "clips": results}
    except HTTPException:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise
    except Exception as e:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(500, "Proses video gagal: " + str(e)[-700:])
    finally:
        await video.close()


@app.get("/api/files/{job_id}/{filename}")
def get_file(job_id: str, filename: str):
    if not re.fullmatch(r"[a-f0-9]{32}", job_id) or not re.fullmatch(r"[A-Za-z0-9._-]+", filename):
        raise HTTPException(400, "Path tidak valid.")
    path = OUTPUT_DIR / job_id / filename
    if not path.is_file() or path.parent != OUTPUT_DIR / job_id:
        raise HTTPException(404, "File tidak ditemukan.")
    return FileResponse(path, filename=filename)
