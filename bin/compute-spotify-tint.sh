#!/bin/bash
# Reads the pywal accent color and computes a CSS filter (grayscale + sepia +
# hue-rotate + saturate) that tints album art / images toward that hue.
# Writes ~/.config/spicetify/Themes/Pywal/tint.css, which user.css @imports.

python3 - << 'PYEOF'
import json, os, colorsys

colors_path = os.path.expanduser("~/.cache/wal/colors.json")
out_path = os.path.expanduser("~/.config/spicetify/Themes/Pywal/tint.css")

with open(colors_path) as f:
    data = json.load(f)

hex_color = data["colors"]["color4"].lstrip("#")
r = int(hex_color[0:2], 16) / 255
g = int(hex_color[2:4], 16) / 255
b = int(hex_color[4:6], 16) / 255

h, l, s = colorsys.rgb_to_hls(r, g, b)
hue_deg = round(h * 360)

# sepia() lands around a ~30deg hue baseline; rotate from there to the target hue
rotate = (hue_deg - 30) % 360

css = f""".main-image-image,
.main-trackList-rowImage,
.cover-art-image,
.main-entityHeader-imageContainer img,
.main-card-imageContainer img {{
    filter: grayscale(1) sepia(1) saturate(3) hue-rotate({rotate}deg) brightness(0.9);
}}
"""

with open(out_path, "w") as f:
    f.write(css)

print(f"tint.css written, hue-rotate({rotate}deg)")
PYEOF
