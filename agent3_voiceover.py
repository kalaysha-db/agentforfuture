import json
import os
import datetime
import edge_tts

status_path = "status.json"
with open(status_path, "r", encoding="utf-8") as f:
    data = json.load(f)

script_obj = data.get("latest_script", {})
text_to_speak = script_obj.get("script_30s") or data.get("latest_topic", {}).get("hook", "")

if not text_to_speak.strip():
    raise ValueError("No script text found in status.json")

# Free Microsoft Edge neural Telugu voice (use te-IN-ShrutiNeural for female)
VOICE = "te-IN-MohanNeural"
OUTPUT_MP3 = "output_voice.mp3"

edge_tts.Communicate(text_to_speak, VOICE).save_sync(OUTPUT_MP3)

now_ist = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%d %b %Y, %I:%M %p IST")
data["last_updated"] = now_ist
data["active_stage"] = "Voiceover Ready (Agent 03 Done)"

for agent in data.get("agents", []):
    if agent["id"] == 3:
        agent["status"] = "DONE"

data.setdefault("logs", []).append({
    "msg": f"Agent 03 generated MP3 voiceover ({OUTPUT_MP3}) using {VOICE}",
    "level": "ok"
})

with open(status_path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print(f"SUCCESS: Generated {OUTPUT_MP3} and updated status.json")
