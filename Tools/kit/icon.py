"""The icon of the game: the last streetcar of line 6 coming out of the night, as a poster of 1931 would have it."""
import io, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from .project import DEPS, ROOT, write_if_new

N = 1024      # Drawn four times as large as it is kept.
GOLD, DEEP, NIGHT, RED, DARK, CREAM, LIT = (214, 172, 92), (9, 12, 22), (30, 44, 74), (138, 28, 24), (74, 14, 14), (226, 208, 168), (255, 214, 130)

def picture():
    y, x = np.mgrid[0:N, 0:N] / N; far = np.hypot(x - 0.5, y - 0.60); angle = np.arctan2(y - 0.60, x - 0.5)
    rays = (np.floor((angle / math.pi + 1) * 14) % 2)[..., None] * 0.16; sky = np.array(DEEP) + (np.array(NIGHT) - np.array(DEEP)) * np.clip(1.35 - far * 1.5, 0, 1)[..., None] * (1 + rays * 2.4); glow = np.exp(-(far / 0.30) ** 2)[..., None]; sky = sky + np.array((120, 82, 34)) * glow * 0.75
    im = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).convert('RGB'); d = ImageDraw.Draw(im); p = lambda *v: [c * N for c in v]
    # Houses to both sides, black against the light, and a window here and there.
    rng = np.random.default_rng(6)
    for side in (0, 1):
        for x0, x1, top in ((0.0, 0.10, 0.30), (0.10, 0.17, 0.42), (0.17, 0.235, 0.50)):
            a, b = (x0, x1) if side == 0 else (1 - x1, 1 - x0); d.rectangle(p(a, top + side * 0.05, b, 1.0), (7, 8, 14))
            for wx in np.arange(a + 0.02, b - 0.02, 0.032):
                for wy in np.arange(top + 0.09, 0.80, 0.055):
                    if rng.random() < 0.34: d.rectangle(p(wx, wy, wx + 0.014, wy + 0.026), (206, 150, 70))
    d.polygon(p(0.0, 1.0, 0.0, 0.93, 0.36, 0.83, 0.64, 0.83, 1.0, 0.93, 1.0, 1.0), (13, 14, 20))
    for s in (-1, 1): d.polygon(p(0.5 + s * 0.135, 0.83, 0.5 + s * 0.155, 0.83, 0.5 + s * 0.275, 1.0, 0.5 + s * 0.225, 1.0), GOLD)      # The rails.
    d.line(p(0.5, 0.21, 0.565, 0.02), (18, 18, 22), round(N * 0.014)); d.line(p(0.0, 0.028, 1.0, 0.012), (120, 100, 66), round(N * 0.006))
    # The car, from before it.
    d.rounded_rectangle(p(0.262, 0.185, 0.738, 0.30), round(N * 0.05), (44, 42, 44)); d.rounded_rectangle(p(0.25, 0.235, 0.75, 0.80), round(N * 0.035), DARK); d.rounded_rectangle(p(0.262, 0.245, 0.738, 0.79), round(N * 0.03), RED)
    d.rectangle(p(0.262, 0.335, 0.738, 0.545), CREAM)
    d.rounded_rectangle(p(0.375, 0.255, 0.625, 0.322), round(N * 0.012), (16, 16, 18), GOLD, round(N * 0.006))
    for a, b in ((0.283, 0.405), (0.425, 0.575), (0.595, 0.717)):      # Its windows; the light inside is brighter above.
        d.rectangle(p(a - 0.006, 0.349, b + 0.006, 0.531), (60, 30, 20)); box = [round(v * N) for v in (a, 0.355, b, 0.525)]; h, w = box[3] - box[1], box[2] - box[0]; t = np.linspace(0, 1, h)[:, None, None]
        im.paste(Image.fromarray(np.broadcast_to(np.array(LIT) * (1 - t) + np.array((176, 106, 44)) * t, (h, w, 3)).astype(np.uint8)), box[:2])
    d.ellipse(p(0.485, 0.408, 0.535, 0.47), (28, 22, 24)); d.polygon(p(0.448, 0.525, 0.468, 0.468, 0.552, 0.468, 0.572, 0.525), (28, 22, 24)); d.rectangle(p(0.476, 0.395, 0.544, 0.418), (28, 22, 24))      # The motorman, in his cap.
    d.rectangle(p(0.262, 0.553, 0.738, 0.565), GOLD); d.rectangle(p(0.262, 0.745, 0.738, 0.757), GOLD); d.rounded_rectangle(p(0.235, 0.79, 0.765, 0.835), round(N * 0.012), (24, 24, 28)); d.polygon(p(0.30, 0.835, 0.70, 0.835, 0.66, 0.885, 0.34, 0.885), (18, 18, 22))
    d.ellipse(p(0.415, 0.57, 0.585, 0.74), GOLD); d.ellipse(p(0.43, 0.585, 0.57, 0.725), (255, 246, 214))
    font = ImageFont.truetype(str(DEPS / 'fonts-ofl' / 'Limelight-Regular.ttf'), round(N * 0.066)); d.text((N * 0.5, N * 0.2885), 'LAST TRAM', LIT, ImageFont.truetype(str(DEPS / 'fonts-ofl' / 'Limelight-Regular.ttf'), round(N * 0.04)), anchor='mm')
    light = Image.new('RGB', (N, N)); ImageDraw.Draw(light).ellipse(p(0.36, 0.515, 0.64, 0.795), (255, 214, 130)); light = light.filter(ImageFilter.GaussianBlur(N * 0.075))      # What the lamp does to whoever looks into it.
    a = np.asarray(im, float); a = 255 - (255 - a) * (255 - np.asarray(light, float) * 0.62) / 255; im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im); d.rounded_rectangle(p(0.012, 0.012, 0.988, 0.988), round(N * 0.15), None, GOLD, round(N * 0.022)); mask = Image.new('L', (N, N)); ImageDraw.Draw(mask).rounded_rectangle(p(0.004, 0.004, 0.996, 0.996), round(N * 0.158), 255); im.putalpha(mask)
    return im.resize((256, 256), Image.LANCZOS)

def make():
    out = io.BytesIO(); picture().save(out, 'PNG', optimize=True); write_if_new(ROOT / 'Icon.png', out.getvalue())
