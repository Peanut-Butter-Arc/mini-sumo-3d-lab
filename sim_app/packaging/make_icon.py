#!/usr/bin/env python3
"""Generates a crisp multi-resolution Windows .ico for Mini-Sumo 3D Lab."""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "app.ico"
OUT.parent.mkdir(parents=True, exist_ok=True)

S = 256
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# Rounded obsidian badge
d.rounded_rectangle([12, 12, S - 12, S - 12], radius=54, fill=(14, 20, 29, 255), outline=(20, 184, 166, 255), width=10)
# Subtle Dohyo ring arc
d.arc([34, 34, S - 34, S - 34], start=20, end=160, fill=(241, 245, 249, 175), width=8)
# Top-down silhouette of Mini-Sumo robot with orange blade & teal silicone tires
d.rounded_rectangle([42, 76, 74, 178], radius=10, fill=(20, 184, 166, 255))    # left tire
d.rounded_rectangle([S - 74, 76, S - 42, 178], radius=10, fill=(20, 184, 166, 255))  # right tire
d.rounded_rectangle([68, 72, S - 68, 182], radius=18, fill=(44, 52, 64, 255), outline=(148, 163, 184, 255), width=4)  # chassis
# Teal PCB center glow
d.rounded_rectangle([92, 108, S - 92, 164], radius=8, fill=(15, 118, 110, 255))
# Championship orange wedge blade at front
d.polygon([(64, 72), (S - 64, 72), (S - 50, 44), (50, 44)], fill=(249, 115, 22, 255))
# Metallic razor edge strip
d.rectangle([50, 40, S - 50, 48], fill=(226, 232, 240, 255))

img.save(str(OUT), format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(f"Generated {OUT} ({OUT.stat().st_size} bytes)")
