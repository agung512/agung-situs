from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
import yt_dlp

app = FastAPI(title="Download Vidio Backend API")

# Izinkan frontend (Cloudflare Pages / GitHub Pages) mengakses server ini
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_DOMAINS = (
    "instagram.com",
    "facebook.com",
    "fb.watch",
    "tiktok.com",
    "youtube.com",
    "youtu.be",
)

def is_supported_url(url: str) -> bool:
    lower = url.lower()
    return any(domain in lower for domain in ALLOWED_DOMAINS)

@app.get("/")
def home():
    return {"status": "online", "service": "Download Vidio Backend"}

@app.get("/info")
def get_video_info(url: str = Query(..., description="URL video publik")):
    if not is_supported_url(url):
        raise HTTPException(status_code=400, detail="Platform tidak didukung.")

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        formats_out = []
        seen_heights = set()

        # Ambil pilihan resolusi video MP4 yang memiliki audio+video langsung
        for f in info.get("formats", []):
            ext = f.get("ext")
            vcodec = f.get("vcodec")
            acodec = f.get("acodec")
            height = f.get("height")
            direct_url = f.get("url")

            if ext == "mp4" and vcodec != "none" and acodec != "none" and height and direct_url:
                if height not in seen_heights:
                    seen_heights.add(height)
                    formats_out.append({
                        "quality": f"{height}p MP4",
                        "label": f"Video {height}p (MP4 • Siap Putar)",
                        "download_url": direct_url,
                        "height": height
                    })

        # Urutkan dari resolusi tertinggi ke terendah
        formats_out.sort(key=lambda x: x["height"], reverse=True)

        # Fallback jika format gabungan tidak terdeteksi (misal beberapa video TikTok/IG)
        if not formats_out and info.get("url"):
            formats_out.append({
                "quality": "HD MP4",
                "label": "Video Kualitas Asli (MP4)",
                "download_url": info.get("url"),
                "height": 720
            })

        # Tambahkan opsi Audio saja (M4A/MP3) jika tersedia
        for f in info.get("formats", []):
            if f.get("vcodec") == "none" and f.get("acodec") != "none" and f.get("url"):
                formats_out.append({
                    "quality": "Audio",
                    "label": f"Audio Saja ({f.get('ext', 'm4a').upper()})",
                    "download_url": f.get("url"),
                    "height": 0
                })
                break

        return {
            "title": info.get("title", "Video Siap Diunduh"),
            "thumbnail": info.get("thumbnail", ""),
            "extractor": info.get("extractor_key", "Video"),
            "formats": formats_out
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal membaca tautan: {str(e)}")
