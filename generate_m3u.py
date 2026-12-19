import urllib.request
import json

INDEX_URL = "https://biologychamp.co.in"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Referer": "https://biologychamp.co.in"
}

def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def main():
    index_data = fetch_json(INDEX_URL)
    m3u_lines = ["#EXTM3U"]

    for section in index_data.get("sections", []):
        sec_name = section.get("name", "General").strip()
        for item in section.get("items", []):
            batch_name = item.get("name", "Course").strip()
            batch_logo = item.get("image", "").strip()
            batch_api = item.get("api", "").strip()

            if not batch_api or not batch_api.startswith("http"):
                continue

            try:
                batch_data = fetch_json(batch_api)
                lectures = batch_data.get("lectures", [])
                for lec in lectures:
                    title = lec.get("title", "Lecture").strip()
                    link = lec.get("link", "").strip()
                    subject = lec.get("subject", "").strip()
                    poster = lec.get("poster", "").strip() or batch_logo

                    if link and (".m3u8" in link or ".mp4" in link or "http" in link):
                        group = f"{sec_name} - {batch_name}"
                        full_title = f"[{subject}] {title}" if subject else title
                        full_title = full_title.replace(",", " ")
                        group = group.replace('"', "'")
                        
                        m3u_lines.append(f'#EXTINF:-1 tvg-logo="{poster}" group-title="{group}",{full_title}')
                        m3u_lines.append(link)
            except Exception as e:
                print(f"Skipping {batch_name}: {e}")

    with open("playlist.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines))

if __name__ == "__main__":
    main()
