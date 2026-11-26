"""Cut out product images: model mask + original pixels, alpha firmed up.
usage: cutout.py <model> <out_dir> <img> [crop boxes as name=x0,y0,x1,y1 ...]
Without boxes, the whole image is one product (normal case: an Amazon listing photo)."""
import sys, os
from PIL import Image, ImageFilter
from rembg import remove, new_session
model, outdir, path = sys.argv[1:4]
src = Image.open(path).convert("RGB")
boxes = dict((a.split("=")[0], tuple(map(int, a.split("=")[1].split(",")))) for a in sys.argv[4:]) or {os.path.splitext(os.path.basename(path))[0]: (0,0)+src.size}
s = new_session(model); os.makedirs(outdir, exist_ok=True)
for k, b in boxes.items():
    c = src.crop(b)
    m = remove(c, session=s, only_mask=True).convert("L")
    m = m.point(lambda v: 255 if v > 60 else 0).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1))
    c = c.convert("RGBA"); c.putalpha(m)
    c.crop(m.getbbox()).save(f"{outdir}/{k}.png")
