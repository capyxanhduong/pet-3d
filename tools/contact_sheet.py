"""python tools/contact_sheet.py out/_stills out/test01_contact_sheet.jpg"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
files = sorted(src.glob("f*.png"))
images = [Image.open(f).convert("RGB") for f in files]
w, h = images[0].size
gap, head = 12, 44
sheet = Image.new("RGB", (len(images) * (w + gap) + gap, h + head + gap), (34, 32, 28))
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype("arial.ttf", 30)
for i, (f, im) in enumerate(zip(files, images)):
    x = gap + i * (w + gap)
    sheet.paste(im, (x, head))
    draw.text((x + 6, 6), f.stem, fill=(240, 230, 210), font=font)
sheet.save(dst, quality=92)
print("SHEET", dst, sheet.size)
