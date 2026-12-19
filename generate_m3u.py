import json
import sys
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
    print(f"Fetching index: {INDEX_URL}")
    index_data = fetch_json(INDEX_URL)
    print("Index top keys:", list(index_data.keys()) if isinstance(index_data, dict) else type(index_data))

    m3u_lines = ["#EXTM3U"]
    count = 0
    errors_shown = 0

    for section in index_data.get("sections", []):
        sec_name = str(section.get("name", "General")).strip()
        for item in section.get("items", []):
            batch_name = str(item.get("name", "Course")).strip()
            batch_logo = str(item.get("image", "")).strip()
            batch_api = str(item.get("api", "")).strip()

            if not batch_api or not batch_api.startswith("http"):
                continue

            try:
                batch_data = fetch_json(batch_api)
                lectures = extract_lectures(batch_data)
                if not lectures and errors_shown < 3:
                    print(f"0 lectures in {batch_name} ({batch_api}). Sample keys:", list(batch_data.keys()) if isinstance(batch_data, dict) else str(batch_data)[:150])
                    errors_shown += 1

                for title, link, subject, poster in lectures:
                    logo = poster if poster else batch_logo
                    group = f"{sec_name} - {batch_name}".replace('"', "'")
                    full_title = f"[{subject}] {title}" if subject else title
                    full_title = full_title.replace(",", " ").replace("\n", " ")

                    m3u_lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{full_title}')
                    m3u_lines.append(link)
                    count += 1
            except Exception as e:
                if errors_shown < 5:
                    print(f"Error on {batch_name} ({batch_api}): {e}")
                    errors_shown += 1

    print(f"Total lectures added: {count}")
    with open("playlist.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines))

if __name__ == "__main__":
    main()
