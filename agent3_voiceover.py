import asyncio
import json
import datetime
import edge_tts

status_path = "status.json"
with open(status_path, "r", encoding="utf-8") as f:
    data = json.load(f)

script_obj = data.get("latest_script", {})

LANGUAGES = [
    ("Hindi", "script_hi", "hi-IN-MadhurNeural", "output_hindi.mp3"),
    ("English", "script_en", "en-IN-PrabhatNeural", "output_english.mp3"),
    ("Telugu", "script_te", "te-IN-MohanNeural", "output_telugu.mp3"),
]

async def generate_all():
    generated = []
    for label, key, voice, outfile in LANGUAGES:
        text = (script_obj.get(key) or "").strip()
        if not text:
            print(f"SKIP: No text found for {label} ({key})")
            continue
        print(f"Generating {label} audio -> {outfile} using {voice}")
        communicate = edge_tts.Communicate(text, voice, rate="+15%", pitch="+2Hz")
        await communicate.save(outfile)
        generated.append(outfile)
    return generated

generated_files = asyncio.run(generate_all())

now_ist = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%d %b %Y, %I:%M %p IST")
data["last_updated"] = now_ist
data["active_stage"] = f"Voiceovers Ready ({len(generated_files)}/3)"

for agent in data.get("agents", []):
    if agent["id"] == 3:
        agent["status"] = "DONE" if generated_files else "ERROR"

data.setdefault("logs", []).append({
    "msg": f"Agent 03 generated energetic voiceovers: {', '.join(generated_files)}",
    "level": "ok" if generated_files else "warn"
})

with open(status_path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("SUCCESS:", generated_files)
