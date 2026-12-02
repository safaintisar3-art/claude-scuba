"""1280x720 thumbnail: the scene's still frame with big, readable text."""
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = "/usr/share/fonts/opentype/inter/"
src, out = sys.argv[1], sys.argv[2]

img = Image.open(src).convert("RGB").resize((1280, 720), Image.LANCZOS)
# darken the right side a little so the text pops
shade = Image.new("L", img.size, 0)
d = ImageDraw.Draw(shade)
for x in range(1280):
    d.line([(x, 0), (x, 720)], fill=int(150 * max(0, (x - 380) / 900) ** 0.8))
img = Image.composite(Image.new("RGB", img.size, (6, 6, 14)), img, shade)

big = ImageFont.truetype(FONT_DIR + "InterDisplay-Black.otf", 168)
mid = ImageFont.truetype(FONT_DIR + "InterDisplay-Black.otf", 150)
small = ImageFont.truetype(FONT_DIR + "Inter-SemiBold.otf", 44)

lines = [("10 HOURS", big, (255, 255, 255), 150),
         ("RAIN", mid, (255, 196, 120), 330),
         ("on a window  •  sleep & study", small, (225, 230, 245), 515)]

# soft shadow layer
shadow = Image.new("L", img.size, 0)
sd = ImageDraw.Draw(shadow)
for text, font, _, y in lines:
    w = sd.textlength(text, font=font)
    sd.text((1230 - w + 6, y + 8), text, font=font, fill=210)
shadow = shadow.filter(ImageFilter.GaussianBlur(14))
img = Image.composite(Image.new("RGB", img.size, (0, 0, 0)), img, shadow)

draw = ImageDraw.Draw(img)
for text, font, color, y in lines:
    w = draw.textlength(text, font=font)
    draw.text((1230 - w, y), text, font=font, fill=color)
img.save(out, quality=92)
print("wrote", out)
