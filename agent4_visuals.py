import json
import os
import re
import datetime
import requests

os.makedirs("clips", exist_ok=True)
# Clear old clips
for f in os.listdir("clips"):
    if f.endswith(".mp4"):
        os.remove(os.path.join("clips", f))

with open("status.json", "r", encoding="utf-8") as f:
    data = json.load(f)

api_key = os.environ["COVERR_API_KEY"]
headers = {"x-api-key": api_key}
base_url = "https://api.coverr.co/videos"

topic = data.get("latest_topic", {})
script = data.get("latest_script", {})
title = topic.get("title", "science technology")
visual_ideas = script.get("visual_ideas", [])

def clean_query(text):
    words = re.findall(r"[A-Za-z]+", text)
    stop = {"the", "and", "for", "with", "that", "from", "into", "this", "what", "why", "how", "are", "show", "scene", "transition", "fast", "paced", "showing", "about", "just", "over"}
    keywords = [w.lower() for w in words if len(w) > 3 and w.lower() not in stop]
    return " ".join(keywords[:3]) or "technology science"

queries = [clean_query(title)] + [clean_query(v) for v in visual_ideas[:3]] + ["technology future", "science space"]

def search_coverr(query, vertical_only=True):
    params = {
        "query": query,
        "page_size": 6,
        "urls": "true",
    }
    if vertical_only:
        params["filter"] = "is_vertical:true"
    try:
        r = requests.get(base_url, headers=headers, params=params, timeout=20)
        if r.status_code == 200:
            return r.json().get("hits", [])
        print(f"Coverr warning ({r.status_code}) for '{query}': {r.text[:150]}")
    except Exception as e:
        print(f"Coverr request error for '{query}': {e}")
    return []

downloaded = []
seen_ids = set()
TARGET_CLIPS = 6

for q in queries:
    if len(downloaded) >= TARGET_CLIPS:
        break
    hits = search_coverr(q, vertical_only=True)
    if not hits:
        hits = search_coverr(q, vertical_only=False)
    for hit in hits:
        if len(downloaded) >= TARGET_CLIPS:
            break
        vid_id = hit.get("id")
        if not vid_id or vid_id in seen_ids or hit.get("is_premium"):
            continue
        mp4_url = (hit.get("urls") or {}).get("mp4") or (hit.get("urls") or {}).get("mp4_preview")
        if not mp4_url:
            continue
        try:
            vr = requests.get(mp4_url, timeout=45)
            if vr.status_code == 200 and len(vr.content) > 50000:
                out_path = f"clips/clip_{len(downloaded)+1}.mp4"
                with open(out_path, "wb") as out:
                    out.write(vr.content)
                seen_ids.add(vid_id)
                downloaded.append(out_path)
                print(f"Downloaded {out_path} ({q})")
        except Exception as e:
            print(f"Failed downloading {vid_id}: {e}")

now_ist = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%d %b %Y, %I:%M %p IST")
data["last_updated"] = now_ist
data["active_stage"] = f"B-Roll Ready ({len(downloaded)} clips)"

for agent in data.get("agents", []):
    if agent["id"] == 4:
        agent["status"] = "DONE" if downloaded else "ERROR"

data.setdefault("logs", []).append({
    "msg": f"Agent 04 fetched {len(downloaded)} real stock clips via Coverr",
    "level": "ok" if downloaded else "warn"
})

with open("status.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

if not downloaded:
    raise RuntimeError("No clips downloaded from Coverr. Check COVERR_API_KEY and logs.")

print("SUCCESS:", downloaded)
