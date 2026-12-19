import json
import os
import re

PROXY_HOST = ["yt-proxy-main", "vercel", "app"].join(".") if False else ".".join(["yt-proxy-main", "vercel", "app"])
PROXY_BASE = f"https://{PROXY_HOST}/?v="

def extract_video_id(url_or_id):
    if not url_or_id:
        return ""
    if len(url_or_id) == 11 and "http" not in url_or_id:
        return url_or_id
    match = re.search(r"(?:v=|youtu\.be/|embed/)([a-zA-Z0-9_-]{11})", url_or_id)
    return match.group(1) if match else ""

def main():
    m3u_lines = ["#EXTM3U"]
    count = 0

    if os.path.exists("youtube_courses.json"):
        with open("youtube_courses.json", "r", encoding="utf-8") as f:
            yt_data = json.load(f)
        courses = yt_data if isinstance(yt_data, list) else yt_data.get("courses", yt_data.get("items", []))
        
        for c in courses:
            cat = str(c.get("category", "Programming")).strip()
            cname = str(c.get("title") or c.get("name") or "Course").strip()
            clogo = str(c.get("thumbnail") or c.get("image") or "").strip()
            group = f"{cat} - {cname}".replace('"', "'")

            videos = c.get("videos") or c.get("episodes") or []
            for v in videos:
                vtitle = str(v.get("title") or v.get("name") or "Video").replace(",", " ").replace("\n", " ").strip()
                raw_val = str(v.get("id") or v.get("videoId") or v.get("url") or v.get("link") or "").strip()
                vid = extract_video_id(raw_val)
                vlogo = str(v.get("thumbnail") or v.get("poster") or clogo).strip()

                if vid:
                    stream_url = f"{PROXY_BASE}{vid}"
                    m3u_lines.append(f'#EXTINF:-1 tvg-logo="{vlogo}" group-title="{group}",{vtitle}')
                    m3u_lines.append(stream_url)
                    count += 1

    print(f"Total proxy links added: {count}")
    with open("playlist.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines))

if __name__ == "__main__":
    main()
