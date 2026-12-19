import json
import os
import textwrap
import datetime
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
os.makedirs("scenes", exist_ok=True)

with open("status.json", "r", encoding="utf-8") as f:
    data = json.load(f)

topic = data.get("latest_topic", {})
script = data.get("latest_script", {})
title = topic.get("title", "Daily Science Mystery")
hook = topic.get("hook", "")
visual_ideas = script.get("visual_ideas", [])

# Pick 4 clean scene cards: Hook + up to 3 visual cues
slides = [
    ("THE QUESTION", title, hook),
    ("SCENE 01", title, visual_ideas[0] if len(visual_ideas) > 0 else "Breaking down the science behind this mystery."),
    ("SCENE 02", title, visual_ideas[1] if len(visual_ideas) > 1 else "Hidden engineering details most people miss."),
    ("SCENE 03", title, visual_ideas[2] if len(visual_ideas) > 2 else "Follow AgentForFuture for daily science & tech."),
]

PALETTES = [
    ((10, 15, 30), (22, 42, 74), (56, 189, 248)),
    ((15, 12, 30), (42, 24, 68), (167, 139, 250)),
    ((10, 22, 26), (18, 52, 58), (34, 197, 94)),
    ((22, 14, 18), (58, 28, 36), (245, 158, 11)),
]

def load_font(size):
    for path in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

font_badge = load_font(38)
font_title = load_font(62)
font_body = load_font(46)
font_brand = load_font(32)

generated = []
for idx, (label, heading, body_text) in enumerate(slides, start=1):
    top_rgb, bot_rgb, accent = PALETTES[(idx - 1) % len(PALETTES)]
    img = Image.new("RGB", (W, H), top_rgb)
    draw = ImageDraw.Draw(img)

    # Vertical gradient background
    for y in range(H):
        ratio = y / H
        r = int(top_rgb[0] + (bot_rgb[0] - top_rgb[0]) * ratio)
        g = int(top_rgb[1] + (bot_rgb[1] - top_rgb[1]) * ratio)
        b = int(top_rgb[2] + (bot_rgb[2] - top_rgb[2]) * ratio)
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # Subtle framing card
    draw.rounded_rectangle([70, 260, W - 70, H - 260], radius=40, outline=accent, width=6)
    draw.rounded_rectangle([120, 330, 460, 405], radius=20, fill=accent)
    draw.text((150, 345), label, font=font_badge, fill=(8, 12, 22))

    # Title
    y_cursor = 480
    for line in textwrap.wrap(heading, width=22)[:4]:
        draw.text((120, y_cursor), line, font=font_title, fill=(245, 248, 255))
        y_cursor += 82

    # Divider
    y_cursor += 30
    draw.line([(120, y_cursor), (W - 120, y_cursor)], fill=accent, width=4)
    y_cursor += 60

    # Body cue
    for line in textwrap.wrap(body_text, width=28)[:8]:
        draw.text((120, y_cursor), line, font=font_body, fill=(205, 220, 242))
        y_cursor += 66

    # Progress dots + brand footer
    dot_y = H - 340
    for d in range(len(slides)):
        x = 120 + d * 42
        color = accent if d == idx - 1 else (70, 85, 110)
        draw.ellipse([x, dot_y, x + 22, dot_y + 22], fill=color)
    draw.text((120, H - 210), "@AgentForFuture • Science & Curiosity", font=font_brand, fill=(148, 163, 184))

    out_path = f"scenes/scene_{idx}.png"
    img.save(out_path)
    generated.append(out_path)

now_ist = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%d %b %Y, %I:%M %p IST")
data["last_updated"] = now_ist
data["active_stage"] = "Visuals Ready (Agent 04 Done)"

for agent in data.get("agents", []):
    if agent["id"] == 4:
        agent["status"] = "DONE"

data.setdefault("logs", []).append({
    "msg": f"Agent 04 created {len(generated)} vertical 1080x1920 scenes",
    "level": "ok"
})

with open("status.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("SUCCESS:", generated)
