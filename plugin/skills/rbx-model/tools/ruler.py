"""Cuts a piece out of a photo and enlarges it under a ruler that counts in the photo's own pixels, for reading off a spot.

python3 -I ruler.py photo.jpg x y width height piece.png

x and y are the piece's top left corner in the photo. A whole photo is often shown to you smaller than it is, so a pixel read off it
is wrong. Needs Pillow."""
import sys
from PIL import Image, ImageDraw, ImageFont

photo, x, y, w, h, out = sys.argv[1], *map(int, sys.argv[2:6]), sys.argv[6]
zoom, pad = 1500 / max(w, h), 46
step = next(k for k in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000) if k * zoom > 45)
piece = Image.open(photo).convert('RGB').crop((x, y, x + w, y + h)).resize((round(w * zoom), round(h * zoom)), Image.Resampling.LANCZOS)
sheet = Image.new('RGB', (piece.width + pad, piece.height + pad), 'white')
sheet.paste(piece, (pad, pad))
draw, font = ImageDraw.Draw(sheet, 'RGBA'), ImageFont.load_default(15)
for first, long, across in ((x, w, True), (y, h, False)):
    for q in range(-(-first // step) * step, first + long, step):
        p = pad + (q - first) * zoom
        draw.line((p, pad - 8, p, sheet.height) if across else (pad - 8, p, sheet.width, p), fill=(0, 90, 255, 200 if q % (5 * step) == 0 else 90))
        draw.text((p, pad - 26) if across else (pad - 10, p), str(q), fill='black', font=font, anchor='mt' if across else 'rm')
sheet.save(out)
print('saved', out)
