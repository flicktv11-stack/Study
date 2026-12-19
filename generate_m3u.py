import json
import os
import cloudscraper

SUBDOMAIN = "new." + "biologychamp.co.in"
INDEX_URL = f"https://{SUBDOMAIN}/study/study01.json"

scraper = cloudscraper.create_scraper(
    browser={"browser": "chrome", "platform": "windows", "desktop": True}
)

HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Origin": f"https://{SUBDOMAIN}",
    "Referer": f"https://{SUBDOMAIN}/"
}

def fetch_json(url):
    resp = scraper.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    return resp.json()

def extract_lectures(node, default_subject=""):
    results = []
    if isinstance(node, dict):
        subj = str(node.get("subject") or node.get("chapter") or node.get("topic") or default_subject).strip()
        link = str(node.get("link") or node.get("url") or node.get("videoUrl") or node.get("file_url") or "").strip()
        title = str(node.get("title") or node.get("name") or node.get("lectureName") or "").strip()
        poster = str(node.get("poster") or node.get("image") or node.get("thumbnail") or "").strip()

        if link.startswith("http") and title and not link.endswith(".pdf"):
            results.append((title, link, subj, poster))
        else:
            for v in node.values():
                results.extend(extract_lectures(v, subj))
    elif isinstance(node, list):
        for item in node:
            results.extend(extract_lectures(item, default_subject))
    return results

def main():
    m3u_lines = ["#EXTM3U"]
    count = 0

    # 1. Try study01.json (skip gracefully if 404)
    try:
        print(f"Checking index: {INDEX_URL}")
        index_data = fetch_json(INDEX_URL)
        for section in index_data.get("sections", []):
            sec_name = str(section.get("name", "General")).strip()
            for item in section.get("items", []):
                batch_name = str(item.get("name", "Course")).strip()
                batch_logo = str(item.get("image", "")).strip()
                batch_api = str(item.get("api", "")).strip()
                if not batch_api.startswith("http"):
                    continue
                try:
                    batch_data = fetch_json(batch_api)
                    for title, link, subject, poster in extract_lectures(batch_data):
                        logo = poster or batch_logo
                        group = f"{sec_name} - {batch_name}".replace('"', "'")
                        full_title = (f"[{subject}] {title}" if subject else title).replace(",", " ").replace("\n", " ")
                        m3u_lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{full_title}')
                        m3u_lines.append(link)
                        count += 1
                except Exception as e:
                    print(f"Skipping batch {batch_name}: {e}")
    except Exception as e:
        print(f"study01.json unavailable ({e}), switching to youtube_courses.json...")

    # 2. Load local youtube_courses.json from repo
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
            if videos:
                for v in videos:
                    vtitle = str(v.get("title") or v.get("name") or "Video").replace(",", " ").replace("\n", " ").strip()
                    vid = str(v.get("id") or v.get("videoId") or "").strip()
                    vurl = str(v.get("url") or v.get("link") or (f"https://youtube.com{vid}" if vid else "")).strip()
                    vlogo = str(v.get("thumbnail") or v.get("poster") or clogo).strip()
                    if vurl:
                        m3u_lines.append(f'#EXTINF:-1 tvg-logo="{vlogo}" group-title="{group}",{vtitle}')
                        m3u_lines.append(vurl)
                        count += 1
            else:
                pid = str(c.get("playlistId") or c.get("id") or "").strip()
                purl = str(c.get("url") or (f"https://youtube.com{pid}" if pid else "")).strip()
                if purl:
                    m3u_lines.append(f'#EXTINF:-1 tvg-logo="{clogo}" group-title="{cat}",{cname.replace(",", " ")}')
                    m3u_lines.append(purl)
                    count += 1

    print(f"Total items added to playlist.m3u: {count}")
    with open("playlist.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines))

if __name__ == "__main__":
    main()
