import json
import time
from pathlib import Path
import requests
from ytmusicapi import YTMusic

BASE_DIR = Path(__file__).resolve().parent
API_URL = "https://rss.marketingtools.apple.com/api/v2/id/music/most-played/50/songs.json"
CACHE_FILE = BASE_DIR / "apple_top100_id_cache.json"
BROWSER_AUTH_FILE = BASE_DIR / "browser.json"

CACHE_DURATION = 3 * 3600  # 3 jam
PLAYLIST_NAME = "Top 100 Songs Indonesia (Apple Music)"
PLAYLIST_DESCRIPTION = "Top 100 lagu populer di Indonesia dari Apple Music RSS"


def get_top_songs_cached():
    if CACHE_FILE.exists():
        file_age = time.time() - CACHE_FILE.stat().st_mtime
        if file_age < CACHE_DURATION:
            print(f"Mengambil daftar lagu dari cache")
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                cached_data = json.load(f)
            return cached_data.get("feed", {}).get("results", [])

    print("Mengambil daftar lagu terbaru dari Apple Music RSS...")
    response = requests.get(API_URL, timeout=30)
    response.raise_for_status()
    data = response.json()

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return data.get("feed", {}).get("results", [])


def get_or_create_playlist(yt, nama_playlist, deskripsi=""):
    daftar_playlist = yt.get_library_playlists(limit=100)
    for playlist in daftar_playlist:
        if playlist.get("title") == nama_playlist:
            return playlist["playlistId"]

    return yt.create_playlist(nama_playlist, deskripsi)


def main():
    if not BROWSER_AUTH_FILE.exists():
        print(f"File '{BROWSER_AUTH_FILE}' tidak ditemukan.")
        print("Buat dulu file browser.json menggunakan 'ytmusicapi browser' lalu letakkan di folder yang sama dengan main.py.")
        return

    songs = get_top_songs_cached()
    if not songs:
        print("Daftar lagu kosong atau gagal dimuat.")
        return

    yt = YTMusic(str(BROWSER_AUTH_FILE))
    playlist_id = get_or_create_playlist(yt, PLAYLIST_NAME, PLAYLIST_DESCRIPTION)

    for rank, song in enumerate(songs, start=1):
        title = song.get("name", "").strip()
        artist = song.get("artistName", "").strip()
        query = f"{title} {artist}".strip()

        if not query:
            continue

        try:
            results = yt.search(query, filter="songs", limit=1)
            if not results or "videoId" not in results[0]:
                print(f"[{rank}/50] Tidak ditemukan di YT Music: {query}")
                continue

            video_id = results[0]["videoId"]
            yt.add_playlist_items(playlist_id, [video_id], duplicates=False)
            print(f"[{rank}/100] Ditambahkan: {query}")
            time.sleep(0.3)  # jeda singkat agar tidak terlalu agresif
        except Exception as e:
            print(f"[{rank}/100] Error pada '{query}': {e}")

    print("Selesai!")


if __name__ == "__main__":
    main()