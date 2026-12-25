"""python cong_cu/anh_xem_nhanh.py xuat/_stills xuat/test01_contact_sheet.jpg"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
files = sorted(src.glob("f*.png"))
images = [Image.open(f).convert("RGB") for f in files]
w, h = images[0].size
gap, head = 12, 44
cols = min(5, len(images))
rows = -(-len(images) // cols)
sheet = Image.new("RGB", (cols * (w + gap) + gap, rows * (h + head) + gap), (34, 32, 28))
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype("arial.ttf", 30)
for i, (f, im) in enumerate(zip(files, images)):
    x, y = gap + (i % cols) * (w + gap), (i // cols) * (h + head)
    sheet.paste(im, (x, y + head))
    draw.text((x + 6, y + 6), f.stem, fill=(240, 230, 210), font=font)
sheet.save(dst, quality=92)
print("SHEET", dst, sheet.size)
