#!/usr/bin/env python3
"""Generate an animated, weather-reactive README banner for Nanjing.

The banner communicates atmosphere only; it intentionally shows no forecast
or numeric weather information.
"""
from __future__ import annotations

import json
import math
import random
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LAT, LON = 32.0603, 118.7969  # Nanjing, China
WIDTH, HEIGHT = 1000, 260
FRAMES = 24
OUT = Path("assets/weather-scene.gif")

def get_weather():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}"
        "&current=temperature_2m,weather_code,is_day"
        "&timezone=Asia%2FShanghai"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "CodeTanvir-Profile/1.0"})
    with urllib.request.urlopen(req, timeout=20) as response:
        current = json.loads(response.read().decode())["current"]
    return int(current["weather_code"]), float(current["temperature_2m"]), int(current["is_day"])

def scene_for(code: int, temp: float, is_day: int) -> str:
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99):
        return "rain"
    if code in (45, 48):
        return "fog"
    if temp >= 30 and is_day:
        return "heat"
    if not is_day:
        return "night"
    if temp <= 3:
        return "cold"
    return "clear"

PALETTES = {
    "snow":  ((12, 20, 34), (31, 48, 67), (225, 237, 247), (241, 102, 117)),
    "rain":  ((10, 19, 31), (24, 39, 57), (113, 169, 193), (241, 102, 117)),
    "fog":   ((28, 31, 43), (63, 68, 79), (194, 198, 203), (221, 126, 135)),
    "heat":  ((39, 17, 25), (94, 39, 35), (255, 190, 105), (255, 111, 91)),
    "cold":  ((13, 23, 39), (37, 52, 69), (176, 205, 224), (241, 102, 117)),
    "night": ((7, 11, 24), (24, 26, 48), (202, 207, 230), (169, 124, 210)),
    "clear": ((20, 23, 43), (69, 36, 57), (255, 199, 119), (241, 102, 117)),
}

def lerp(a, b, t):
    return tuple(int(a[i] * (1-t) + b[i] * t) for i in range(3))

def font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()

def draw_city(draw, frame, base):
    # Minimal layered skyline, with a recognizable modern/ancient silhouette.
    buildings = [
        (0, 185, 90, 260), (65, 160, 150, 260), (130, 194, 220, 260),
        (210, 145, 280, 260), (270, 178, 355, 260), (345, 125, 420, 260),
        (410, 178, 500, 260), (490, 155, 570, 260), (560, 185, 650, 260),
        (640, 138, 720, 260), (710, 175, 800, 260), (790, 145, 875, 260),
        (865, 180, 1000, 260),
    ]
    for i, (x1, y1, x2, y2) in enumerate(buildings):
        shift = int(math.sin(frame / FRAMES * math.tau + i) * 2)
        draw.rectangle((x1, y1 + shift, x2, y2), fill=base)
        if i in (3, 7, 11):
            draw.polygon([(x1, y1+shift), ((x1+x2)//2, y1-18+shift), (x2, y1+shift)], fill=base)
        for wx in range(x1 + 12, x2 - 7, 20):
            for wy in range(y1 + 18, y2 - 12, 23):
                if (wx + wy + i) % 3:
                    draw.rectangle((wx, wy, wx+4, wy+7), fill=(177, 111, 93))
    # Nanjing-inspired city wall / roofline accent.
    draw.rectangle((0, 244, WIDTH, 260), fill=(10, 12, 20))

def render(scene):
    top, bottom, accent, glow = PALETTES[scene]
    random.seed(23)
    particles = []
    for _ in range(105):
        particles.append((random.randint(0, WIDTH), random.randint(-HEIGHT, HEIGHT),
                          random.uniform(0.7, 2.4), random.uniform(1.0, 4.0)))
    frames = []
    for f in range(FRAMES):
        img = Image.new("RGB", (WIDTH, HEIGHT))
        px = img.load()
        for y in range(HEIGHT):
            c = lerp(top, bottom, y / HEIGHT)
            for x in range(WIDTH):
                px[x, y] = c
        d = ImageDraw.Draw(img, "RGBA")

        # Soft animated atmospheric glow.
        gx = 760 + int(math.sin(f / FRAMES * math.tau) * 18)
        gy = 65 + int(math.cos(f / FRAMES * math.tau) * 5)
        for radius in range(105, 8, -8):
            alpha = max(2, int(22 * (1 - radius / 115)))
            d.ellipse((gx-radius, gy-radius, gx+radius, gy+radius), fill=(*glow, alpha))

        if scene in ("clear", "heat", "cold"):
            d.ellipse((gx-28, gy-28, gx+28, gy+28), fill=(*accent, 235))
            for k in range(8):
                a = k * math.pi / 4 + f * 0.025
                x1, y1 = gx + math.cos(a)*42, gy + math.sin(a)*42
                x2, y2 = gx + math.cos(a)*56, gy + math.sin(a)*56
                d.line((x1, y1, x2, y2), fill=(*accent, 155), width=3)
        elif scene == "night":
            for i in range(38):
                x = (i * 83 + 19) % WIDTH
                y = (i * 47 + 17) % 145
                twinkle = 130 + int(100 * abs(math.sin(f * .18 + i)))
                d.ellipse((x, y, x+2, y+2), fill=(220, 225, 245, twinkle))
            d.ellipse((gx-22, gy-22, gx+22, gy+22), fill=(218, 220, 237, 235))
        elif scene == "fog":
            for i in range(5):
                y = 55 + i*28 + int(math.sin(f*.25+i)*5)
                d.rounded_rectangle((-40, y, 1040, y+13), radius=8, fill=(220, 224, 230, 28))

        draw_city(d, f, (15, 17, 28))

        if scene in ("snow", "cold"):
            for i, (x, y, r, speed) in enumerate(particles):
                xx = (x + int(math.sin(f*.18+i)*12)) % WIDTH
                yy = (y + int(f*speed*1.5)) % HEIGHT
                d.ellipse((xx, yy, xx+r*2, yy+r*2), fill=(235, 244, 250, 205))
        elif scene == "rain":
            for i in range(90):
                x = (i*113 + f*9) % WIDTH
                y = (i*37 + f*17) % HEIGHT
                d.line((x, y, x-5, y+15), fill=(133, 183, 207, 125), width=2)
        elif scene == "heat":
            for i in range(8):
                x = 70 + i*125
                y = 170 + int(math.sin(f*.35+i)*8)
                d.arc((x, y-25, x+45, y+25), 195, 345, fill=(255, 183, 116, 90), width=3)

        # Typography panel
        d.rounded_rectangle((42, 38, 570, 145), radius=18, fill=(7, 10, 18, 105), outline=(255,255,255,25), width=1)
        d.text((68, 55), "CODETANVIR", font=font(16), fill=(241, 102, 117, 255))
        d.text((66, 82), "Curious by nature.", font=font(32), fill=(247, 245, 246, 255))
        d.text((68, 123), "Learning how the world behind the screen works.", font=font(13), fill=(199, 202, 211, 255))

        # Small animated accent line
        progress = (f / (FRAMES-1))
        d.rounded_rectangle((68, 160, 68 + int(260*progress), 163), radius=2, fill=(*glow, 220))
        frames.append(img)
    return frames

def main():
    code, temp, is_day = get_weather()
    scene = scene_for(code, temp, is_day)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames = render(scene)
    frames[0].save(
        OUT, save_all=True, append_images=frames[1:],
        duration=95, loop=0, optimize=True, disposal=2
    )
    print(f"Generated {OUT} for scene: {scene}")

if __name__ == "__main__":
    main()
