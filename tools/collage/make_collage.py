"""Content System 3 — Vanessa Finds outfit collage builder.

usage: python3 make_collage.py outfit.json out_dir

outfit.json:
{
  "id": "VF101",
  "title": "Casual Winter Mom Outfit",      # Pinterest headline
  "keyword": "VF101",                        # IG comment keyword (optional)
  "worn": "path/to/vanessa5_render.jpg",
  "items": [ {"slot": "layer", "img": "vest.png"}, ... ]   # transparent cutouts
}
Slots: layer, top, bottom, shoes, bag, earrings, necklace, bracelets
Outputs: <id>_ig.jpg (1080x1350, 4:5) and <id>_pin.jpg (1000x1500, 2:3)
"""
import json, sys, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = HERE
LINEN = (239, 232, 221)
CHARCOAL = (58, 58, 58)
CREAM = (244, 239, 230)
SERIF = "/usr/share/fonts/truetype/google-fonts/ofl/cardo/Cardo-Regular.ttf"
SANS = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"

# Slot boxes as fractions of the flat-lay panel: (x0, y0, x1, y1)
SLOTS = {
    "layer":     (0.03, 0.02, 0.50, 0.43),
    "top":       (0.53, 0.02, 0.97, 0.36),
    "bottom":    (0.55, 0.36, 0.97, 0.80),
    "earrings":  (0.07, 0.445, 0.27, 0.495),
    "necklace":  (0.31, 0.44, 0.53, 0.56),
    "bracelets": (0.33, 0.575, 0.53, 0.66),
    "bag":       (0.02, 0.51, 0.31, 0.79),
    "shoes":     (0.03, 0.79, 0.58, 0.985),
}


def linen(w, h, seed=7):
    """Soft woven-linen texture."""
    random.seed(seed)
    img = Image.new("RGB", (w, h), LINEN)
    px = img.load()
    noise = Image.effect_noise((w, h), 10).convert("L")
    n = noise.load()
    for y in range(h):
        row = -3 if y % 3 == 0 else 0
        for x in range(w):
            col = -2 if x % 3 == 0 else 0
            d = (n[x, y] - 128) // 12 + row + col
            r, g, b = LINEN
            px[x, y] = (r + d, g + d, b + d)
    return img.filter(ImageFilter.GaussianBlur(0.4))


def clean(im):
    """Firm up the alpha and drop stray specks (bits of neighbouring products, haze)."""
    import numpy as np
    from scipy import ndimage
    a = np.asarray(im.getchannel("A"))
    m = a > 70
    lab, n = ndimage.label(m)
    if n > 1:
        sizes = ndimage.sum(m, lab, range(1, n + 1))
        keep = [i + 1 for i, v in enumerate(sizes) if v >= sizes.max() * 0.08]
        m = np.isin(lab, keep)
    al = Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.8))
    im.putalpha(al)
    return im.crop(al.getbbox())


def place(canvas, item_path, box):
    im = clean(Image.open(item_path).convert("RGBA"))
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    s = min(bw / im.width, bh / im.height)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    px, py = x0 + (bw - im.width) // 2, y0 + (bh - im.height) // 2
    # soft contact shadow
    sh = Image.new("RGBA", im.size, (60, 45, 30, 0))
    sh.putalpha(im.getchannel("A").point(lambda v: v * 0.28))
    sh = sh.filter(ImageFilter.GaussianBlur(max(3, int(min(im.size) * 0.03))))
    canvas.alpha_composite(sh, (px + 4, py + 7))
    canvas.alpha_composite(im, (px, py))


def cover(img, w, h, focus_y=0.35):
    s = max(w / img.width, h / img.height)
    img = img.resize((int(img.width * s) + 1, int(img.height * s) + 1), Image.LANCZOS)
    left = (img.width - w) // 2
    top = int((img.height - h) * focus_y)
    return img.crop((left, top, left + w, top + h))


def logo_card(width):
    lg = Image.open(os.path.join(ASSETS, "logo_dark.png")).convert("RGBA")
    h = int(lg.height * width / lg.width)
    lg = lg.resize((width, h), Image.LANCZOS)
    mask = Image.new("L", lg.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, h - 1), radius=int(width * 0.06), fill=255)
    lg.putalpha(mask)
    return lg


def spaced(draw, xy, text, font, fill, tracking, anchor_center=True):
    widths = [draw.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x, y = xy
    if anchor_center:
        x -= total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + tracking


def build(o, W, H, header=0, footer=0):
    canvas = Image.new("RGBA", (W, H), CREAM + (255,))
    body_top, body_h = header, H - header - footer
    LW = int(W * 0.56)
    canvas.paste(linen(LW, body_h), (0, body_top))
    worn = cover(Image.open(o["worn"]).convert("RGB"), W - LW, body_h)
    canvas.paste(worn, (LW, body_top))
    d = ImageDraw.Draw(canvas)
    d.line([(LW, body_top), (LW, body_top + body_h)], fill=CREAM, width=6)
    pad = int(LW * 0.03)
    for it in o["items"]:
        fx0, fy0, fx1, fy1 = SLOTS[it["slot"]]
        box = (int(pad + fx0 * (LW - 2 * pad)), int(body_top + pad + fy0 * (body_h - 2 * pad)),
               int(pad + fx1 * (LW - 2 * pad)), int(body_top + pad + fy1 * (body_h - 2 * pad)))
        place(canvas, it["img"], box)
    ink = Image.open(os.path.join(ASSETS, "logo_ink.png")).convert("RGBA")
    lw = int(LW * 0.40); ink = ink.resize((lw, int(ink.height * lw / ink.width)), Image.LANCZOS)
    canvas.alpha_composite(ink, (LW - lw - int(LW * 0.04), body_top + body_h - ink.height - int(LW * 0.05)))
    if header:
        title = o["title"].upper(); size = int(header * 0.40)
        while True:  # shrink until the tracked title fits with margins
            f = ImageFont.truetype(SERIF, size); tr = size * 0.15
            if sum(d.textlength(c, font=f) for c in title) + tr * (len(title) - 1) <= W * 0.9 or size < 20:
                break
            size -= 2
        spaced(d, (W / 2, header * 0.50 - size * 0.95), title, f, CHARCOAL, tr)
        f2 = ImageFont.truetype(SANS, int(header * 0.15)); f2.set_variation_by_name("Medium")
        spaced(d, (W / 2, header * 0.72), "AMAZON FINDS  ·  SHOP THE LOOK", f2, (140, 120, 100), int(header * 0.035))
    if footer:
        d.rectangle((0, H - footer, W, H), fill=CHARCOAL)
        f = ImageFont.truetype(SANS, int(footer * 0.34)); f.set_variation_by_name("Medium")
        spaced(d, (W / 2, H - footer * 0.68), f'COMMENT "{o["keyword"]}" FOR EVERY LINK', f, CREAM, int(footer * 0.05))
    return canvas.convert("RGB")


if __name__ == "__main__":
    o = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    build(o, 1080, 1350).save(f"{out}/{o['id']}_ig.jpg", quality=93)
    build(o, 1000, 1500, header=150).save(f"{out}/{o['id']}_pin.jpg", quality=93)
    print("done")
