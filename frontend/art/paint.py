"""Rebuild the night landscape and the stellar dial textures (numpy + Pillow)."""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).parents[1] / 'public'
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(317)
W, H = 2560, 1600


def noise(nx, ny):
    data = rng.normal(0, 1, (ny, nx)).astype('float32')
    return np.asarray(Image.fromarray(data).resize((W, H), Image.Resampling.BICUBIC))


def cloud(nx, ny, levels=8, fall=.65):
    return sum(noise(nx*2**i, ny*2**i)*fall**i for i in range(levels))


def tint(light, color):
    return light[..., None]*np.array(color, dtype='float32')


def finish(canvas, name):
    canvas += tint(rng.normal(0, 2.6, (H, W)).astype('float32'), (1, 1, 1))
    im = Image.fromarray(np.uint8(np.clip(canvas, 0, 255)))
    im.save(OUT / (name+'.webp'), quality=92, method=6)
    im.thumbnail((920, 575))
    im.save(Path(__file__).parent / (name+'.jpg'), quality=92)


def stars(canvas, density):
    for i in range(density):
        cx, cy = rng.integers(0, W), rng.integers(0, H)
        power = rng.random()**6
        if i % 143 == 0:
            power = 2
        s = int(2 + power*10)
        if cx < s or cy < s or cx+s >= W or cy+s >= H:
            continue
        y, x = np.mgrid[-s:s+1, -s:s+1]
        r = x*x + y*y
        intensity = (.09 + .85*power) * np.exp(-r/(.38+power*1.35))
        intensity += .19*power*np.exp(-r/(3+s*s*.22))
        if power > 1:
            intensity += .6*np.exp(-abs(x*y)*.34 - np.sqrt(r)*.2)
        rgb = (255, 204, 131) if rng.random() < .58 else (161, 210, 255)
        canvas[cy-s:cy+s+1, cx-s:cx+s+1] += tint(intensity, rgb)


def pine(draw, x, y, h, color):
    bend = rng.uniform(-.27, .27)*h
    draw.line((x, y, x+bend*.5, y-h*.64, x+bend, y-h), color, max(1, int(h*.04)))
    for i in range(int(h*.44)):
        t = rng.uniform(.22, 1)
        xx, yy = x + bend*t**1.5, y-h*t
        length = h*(1.1-t)**.67*rng.uniform(.08, .34)*rng.choice([-1, 1])
        end = yy+rng.uniform(-.03, .09)*h
        draw.line((xx, yy, xx+length, end), color, 1)
        for j in range(int(abs(length))):
            k = rng.random()
            a, b = xx + length*k, yy*(1-k) + end*k
            draw.line((a, b, a+length*.12, b-h*rng.uniform(.006, .062)), color)


def landscape():
    y, x = np.mgrid[:H, :W].astype('float32')
    x /= W
    y /= H
    side = abs(x-.5)*2
    veil = cloud(6, 5)
    dust = cloud(12, 10)
    plane = y-.71+.48*side**1.6 + .048*veil
    sky = tint(np.ones_like(y), (4, 10, 24))
    sky += tint(np.exp(-((y-.47)/.43)**2)*(.9+.18*veil), (6, 17, 32))
    sky += tint(np.exp(-(plane/.14)**2)*np.maximum(0, .82+dust*.45), (9, 23, 35))
    sky += tint(np.exp(-(plane/.04)**2)*np.maximum(0, .6+veil*.4), (14, 18, 20))
    sky += tint(np.exp(-((y-.78+.2*side)/.23)**2)*side, (26, 55, 72))
    stars(sky, 6100)
    haze = cloud(6, 30, 7)
    # Aerial perspective: successive ridges lose their blue wash and gain detail.
    for i, (base, rise, scale, ink) in enumerate([
        (.82, .39, .065, (25, 47, 66)), (.89, .4, .086, (16, 35, 52)),
        (.93, .36, .073, (10, 26, 42)), (.99, .30, .058, (6, 18, 33)),
        (1.06, .21, .04, (4, 11, 23))
    ]):
        relief = cloud(12+i*2, 1, 8, .59)[0]
        crest = base-rise*side[0]**1.8+scale*relief*(.27+.73*side[0])
        delta = y-crest
        grain = cloud(55, 6, 6, .73)
        face = np.maximum(0, .55 + .48*grain + .34*veil)
        rock = tint(np.ones_like(y), ink)
        rock += tint(face*np.exp(-np.maximum(0, delta)*13), (12, 20, 24))
        rock += tint(face**2*np.exp(-np.maximum(0, delta)*80), (18, 17, 13))
        sky = np.where((delta > 0)[..., None], rock, sky)
        if i >= 2:
            trees = Image.new('L', (W, H))
            draw = ImageDraw.Draw(trees)
            for p in rng.integers(0, W, 500):
                if crest[p] > 1.02:
                    continue
                pine(draw, p, crest[p]*H+4, rng.uniform(7, 14)*(i-1)**1.55, 255)
            sky[np.asarray(trees) > 0] = ink
        if i < 4:
            fog = np.exp(-((y-base-.065+rise*side**1.8-.027*haze)/.072)**2)
            sky += tint(fog * np.maximum(.04, .73+.36*haze+.2*veil), (29, 49, 59))
    sky *= (.97-.31*(1-side)**3-.24*y**9)[..., None]
    finish(sky, 'mountains')


def galaxy():
    global W, H
    W = H = 1152
    y, x = np.mgrid[-H//2:H//2, -W//2:W//2].astype('float32')/(W/2)
    r = np.sqrt(x*x+y*y)
    field = cloud(5, 5)
    dust = cloud(10, 10, 7, .75)
    wave = np.cos(np.arctan2(y, x)*2 + r*10 + .48*field)
    nebula = np.maximum(0, .65+.43*dust+.31*field)*(.65+.38*wave)
    sky = tint(np.ones_like(x), (3, 13, 29))
    sky += tint(nebula, (8, 36, 62))
    sky += tint(np.maximum(0, wave)**4*np.maximum(.18, .64+field*.33), (29, 26, 24))
    sky += tint(np.exp(-r*4), (171, 115, 50))
    stars(sky, 6200)
    finish(sky, 'galaxy')


if __name__ == '__main__':
    landscape()
    galaxy()
