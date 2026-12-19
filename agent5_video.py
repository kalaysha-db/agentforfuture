import json
import os
import subprocess
import datetime

with open("status.json", "r", encoding="utf-8") as f:
    data = json.load(f)

raw_clips = sorted(f"clips/{f}" for f in os.listdir("clips") if f.endswith(".mp4"))
if not raw_clips:
    raise FileNotFoundError("No video clips found in clips/")

os.makedirs("segments", exist_ok=True)
for f in os.listdir("segments"):
    os.remove(os.path.join("segments", f))

def get_duration(path):
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        path
    ]
    return float(subprocess.check_output(cmd, text=True).strip())

# Normalize every clip to 1080x1920, 30fps, 4 seconds, no audio
SEG_LEN = 4.0
norm_clips = []
for idx, src in enumerate(raw_clips, start=1):
    out_seg = f"segments/seg_{idx}.mp4"
    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-i", src,
        "-t", f"{SEG_LEN}",
        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p",
        "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "25",
        out_seg
    ]
    subprocess.run(cmd, check=True)
    norm_clips.append(out_seg)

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

    duration = get_duration(audio_file)
    list_file = "concat_list.txt"
    total_time = 0.0
    i = 0
    with open(list_file, "w", encoding="utf-8") as lf:
        while total_time < duration + 1.0:
            seg = norm_clips[i % len(norm_clips)]
            lf.write(f"file '{os.path.abspath(seg)}'\n")
            total_time += SEG_LEN
            i += 1

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", list_file,
        "-i", audio_file,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "25",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        video_file
    ]
    subprocess.run(cmd, check=True)
    rendered.append(video_file)
    print(f"RENDERED: {video_file} ({duration:.1f}s)")

now_ist = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%d %b %Y, %I:%M %p IST")
data["last_updated"] = now_ist
data["active_stage"] = f"Live B-Roll Videos Ready ({len(rendered)}/3)"

for agent in data.get("agents", []):
    if agent["id"] == 5:
        agent["status"] = "DONE" if rendered else "ERROR"

data.setdefault("logs", []).append({
    "msg": f"Agent 05 rendered lively B-roll MP4s: {', '.join(rendered)}",
    "level": "ok" if rendered else "warn"
})

with open("status.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("SUCCESS:", rendered)
