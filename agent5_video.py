import json
import os
import subprocess
import datetime

with open("status.json", "r", encoding="utf-8") as f:
    data = json.load(f)

scenes = sorted(f"scenes/{f}" for f in os.listdir("scenes") if f.endswith(".png"))
if not scenes:
    raise FileNotFoundError("No scene images found in scenes/")

def get_audio_duration(audio_path):
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        audio_path
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)

AUDIO_TARGETS = [
    ("Hindi", "output_hindi.mp3", "video_hindi.mp4"),
    ("English", "output_english.mp3", "video_english.mp4"),
    ("Telugu", "output_telugu.mp3", "video_telugu.mp4"),
]

rendered = []
for label, audio_file, video_file in AUDIO_TARGETS:
    if not os.path.exists(audio_file):
        print(f"SKIP: {audio_file} not found")
        continue

    duration = get_audio_duration(audio_file)
    per_scene = max(duration / len(scenes), 1.5)

    # Create FFmpeg concat list matching the exact audio duration
    list_file = "concat_list.txt"
    with open(list_file, "w", encoding="utf-8") as lf:
        for img in scenes:
            lf.write(f"file '{os.path.abspath(img)}'\n")
            lf.write(f"duration {per_scene:.2f}\n")
        lf.write(f"file '{os.path.abspath(scenes[-1])}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", list_file,
        "-i", audio_file,
        "-vf", "scale=1080:1920,format=yuv420p",
        "-r", "30",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        video_file
    ]
    subprocess.run(cmd, check=True)
    rendered.append(video_file)
    print(f"RENDERED: {video_file} ({duration:.1f}s)")

now_ist = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%d %b %Y, %I:%M %p IST")
data["last_updated"] = now_ist
data["active_stage"] = f"Videos Ready ({len(rendered)}/3)"

for agent in data.get("agents", []):
    if agent["id"] == 5:
        agent["status"] = "DONE" if rendered else "ERROR"

data.setdefault("logs", []).append({
    "msg": f"Agent 05 rendered MP4 videos: {', '.join(rendered)}",
    "level": "ok" if rendered else "warn"
})

with open("status.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("SUCCESS:", rendered)
