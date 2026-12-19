import json
import os
import time
import datetime
import feedparser
from google import genai

# 1. Fetch trending science & India engineering/curiosity news (free RSS)
RSS_URL = "https://news.google.com/rss/search?q=science+OR+ISRO+OR+space+OR+engineering+India&hl=en-IN&gl=IN&ceid=IN:en"
feed = feedparser.parse(RSS_URL)

status_path = "status.json"
if os.path.exists(status_path):
    with open(status_path, "r", encoding="utf-8") as f:
        data = json.load(f)
else:
    data = {"history": [], "logs": []}

past_topics = {item.get("source_title", "") for item in data.get("history", [])}

selected_entry = None
for entry in feed.entries[:15]:
    if entry.title not in past_topics:
        selected_entry = entry
        break

if not selected_entry and feed.entries:
    selected_entry = feed.entries[0]

topic_headline = selected_entry.title if selected_entry else "How underwater cables carry the internet"
topic_source = selected_entry.source.title if selected_entry and hasattr(selected_entry, "source") else "Google News India"

# 2. Call free Gemini API with auto-retry & fallback to write 3-language scripts
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

prompt = f"""
You are a creative YouTube Shorts scriptwriter for a unique science & curiosity channel (local-to-global micro-mysteries).

Trending headline: "{topic_headline}"

Return ONLY valid JSON with these exact keys (no markdown fences, no extra commentary):
{{
  "title": "Short catchy YouTube Shorts title in English (max 65 chars)",
  "hook": "Opening 3-second curiosity hook in English",
  "script_en": "Full 30-40 second narration script in simple, punchy English",
  "script_hi": "Full 30-40 second narration script in natural Hindi written in Devanagari script (देवनागरी लिपि)",
  "script_te": "Full 30-40 second narration script in natural Telugu written in Telugu script (తెలుగు లిపి)",
  "visual_ideas": ["scene 1 visual", "scene 2 visual", "scene 3 visual", "scene 4 visual"]
}}
"""

response = None
used_model = None
for model_name in ["gemini-3.8-flash", "gemini-2.5-flash"]:
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            used_model = model_name
            break
        except Exception as e:
            print(f"{model_name} attempt {attempt + 1} failed: {e}")
            time.sleep(5 * (attempt + 1))
    if response is not None:
        break

if response is None:
    raise RuntimeError("All Gemini models temporarily unavailable. Please re-run.")

raw_text = response.text.strip()
if raw_text.startswith("```"):
    parts = raw_text.split("```")
    raw_text = parts[1].replace("json", "", 1).strip()

script_obj = json.loads(raw_text)

# 3. Update status.json
now_ist = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%d %b %Y, %I:%M %p IST")

history = data.get("history", [])
history.insert(0, {
    "date": now_ist,
    "topic": script_obj.get("title", topic_headline),
    "source_title": topic_headline,
    "language": "HI + EN + TE",
    "status": "READY"
})

status_payload = {
    "last_updated": now_ist,
    "active_stage": "Scripts Ready (HI/EN/TE)",
    "agents": [
        {"id": 1, "name": "Trend Scout", "desc": "Fetches trending science/India news via RSS", "status": "DONE"},
        {"id": 2, "name": "Script Writer", "desc": "Generates Hindi, English & Telugu JSON scripts", "status": "DONE"},
        {"id": 3, "name": "Voiceover AI", "desc": "Converts HI/EN/TE scripts to MP3 audio", "status": "IDLE"},
        {"id": 4, "name": "Visual Engine", "desc": "Creates 9:16 scene visuals & motion", "status": "IDLE"},
        {"id": 5, "name": "Video Builder", "desc": "Assembles MP4 + subtitles via FFmpeg", "status": "IDLE"},
        {"id": 6, "name": "Publisher", "desc": "Uploads Shorts/Reels & logs history", "status": "IDLE"}
    ],
    "latest_topic": {
        "title": script_obj.get("title", topic_headline),
        "hook": script_obj.get("hook", ""),
        "source": topic_source
    },
    "latest_script": script_obj,
    "logs": [
        {"msg": f"Agent 01 fetched headline: {topic_headline}", "level": "info"},
        {"msg": f"Agent 02 generated Hindi, English & Telugu scripts via {used_model}", "level": "ok"},
        {"msg": "Dashboard status.json updated automatically", "level": "ok"}
    ],
    "history": history[:20]
}

with open(status_path, "w", encoding="utf-8") as f:
    json.dump(status_payload, f, indent=2, ensure_ascii=False)

print(f"SUCCESS: status.json updated with HI/EN/TE scripts using {used_model}.")
