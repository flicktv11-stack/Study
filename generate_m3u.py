import json
import sys
import requests

SUBDOMAIN = "new." + "biologychamp.co.in"
INDEX_URL = f"https://{SUBDOMAIN}/study/study01.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": f"https://{SUBDOMAIN}/"
}

def fetch_json(url):
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    return resp.json()

def extract_lectures(node, default_subject=""):
    results = []
    if isinstance(node, dict):
        subj = str(node.get("subject") or node.get("chapter") or default_subject).strip()
        link = str(node.get("link") or node.get("url") or node.get("videoUrl") or "").strip()
        title = str(node.get("title") or node.get("name") or "").strip()
        poster = str(node.get("poster") or node.get("image") or "").strip()

        if link.startswith("http") and title:
            results.append((title, link, subj, poster))
        else:
            for v in node.values():
                results.extend(extract_lectures(v, subj))
    elif isinstance(node, list):
        for item in node:
            results.extend(extract_lectures(item, default_subject))
    return results

def main():
    print(f"Fetching: {INDEX_URL}")
    try:
        index_data = fetch_json(INDEX_URL)
    except Exception as e:
        print(f"ERROR fetching index: {e}")
        sys.exit(1)

    m3u_lines = ["#EXTM3U"]
    count = 0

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
                for title, link, subject, poster in lectures:
                    logo = poster if poster else batch_logo
                    group = f"{sec_name} - {batch_name}".replace('"', "'")
                    full_title = f"[{subject}] {title}" if subject else title
                    full_title = full_title.replace(",", " ").replace("\n", " ")

                    m3u_lines.append(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group}",{full_title}')
                    m3u_lines.append(link)
                    count += 1
            except Exception as e:
                print(f"Skipping {batch_name}: {e}")

    print(f"Success! Total lectures added: {count}")
    with open("playlist.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(m3u_lines))

if __name__ == "__main__":
    main()
