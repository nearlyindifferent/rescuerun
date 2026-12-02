"""Turns AI-generated sprite sheets (white background) into Scratch bitmap costumes.

Input  (folder art_input/):  walk_sheet.webp   one row of walk-cycle frames
                             poses_sheet.webp  one row: idle, jump, fall, cheer, oops
                             crate.webp        one emergency-supply crate
Output: PNG costumes with a transparent background, every frame the same scale,
        the feet on the bottom edge and the body centred on the rotation point.

The cut-out only removes white that is connected to the picture's edge, so white
that is *inside* the artwork (the cross on the backpack, the cross on the crate)
is kept.
"""
import io
import os

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(HERE, "..", "art_input")
POSE_NAMES = ["idle", "jump", "fall", "cheer", "oops"]
BITMAP_RES = 2                       # costumes are stored at 2x for sharpness


def available():
    return all(os.path.exists(os.path.join(INPUT_DIR, f))
               for f in ("walk_sheet.webp", "poses_sheet.webp", "crate.webp",
                         "background.webp", "swim_sheet.webp", "splash_sheet.webp"))


def _load(name):
    return Image.open(os.path.join(INPUT_DIR, name)).convert("RGB")


def cut_out(im, near_white=236, hole_rule=None, dark_ring_min_area=None):
    """RGB image on white -> RGBA with the white background removed."""
    a = np.asarray(im).astype(int)
    white = (a.min(axis=2) >= near_white)
    labels, n = ndimage.label(white)
    edge = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    bg = np.isin(labels, edge[edge > 0])
    if hole_rule is not None:                      # enclosed white pockets that should be see-through
        for i in range(1, n + 1):
            if i in edge:
                continue
            comp = labels == i
            ys, xs = np.nonzero(comp)
            if hole_rule(comp.sum(), xs.mean(), ys.mean(), a.shape):
                bg |= comp
    if dark_ring_min_area:                         # bubbles, handle holes: white pockets ringed by a dark outline
        lum = a.mean(axis=2)
        for i in range(1, n + 1):
            if i in edge:
                continue
            comp = labels == i
            if comp.sum() < dark_ring_min_area:
                continue
            ring = ndimage.binary_dilation(comp, iterations=4) & ~ndimage.binary_dilation(comp, iterations=1)
            if np.median(lum[ring]) < 95:
                bg |= comp
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    # soften the edge by one pixel so there is no white halo
    alpha_img = Image.fromarray(alpha).filter(__import__("PIL.ImageFilter", fromlist=["x"]).MinFilter(3))
    alpha_img = alpha_img.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(0.7))
    out = Image.fromarray(np.asarray(im).astype(np.uint8)).convert("RGBA")
    out.putalpha(alpha_img)
    return out


def _bbox(rgba):
    return rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()


def split_row(rgba, expected=None, min_gap=6):
    """Cut a one-row sheet into frames wherever there is an empty column band."""
    a = np.asarray(rgba.getchannel("A")) > 40
    cols = a.any(axis=0)
    spans, start = [], None
    for x, c in enumerate(cols):
        if c and start is None:
            start = x
        if not c and start is not None:
            spans.append([start, x]); start = None
    if start is not None:
        spans.append([start, len(cols)])
    merged = []
    for s in spans:                                # merge pieces separated by tiny gaps (a detached hand)
        if merged and s[0] - merged[-1][1] < min_gap:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    if expected and len(merged) != expected:
        raise ValueError("found %d frames, expected %d" % (len(merged), expected))
    frames = []
    for x0, x1 in merged:
        f = rgba.crop((x0, 0, x1, rgba.height))
        bb = _bbox(f)
        frames.append(f.crop(bb))
    return frames


def _helmet_stats(frame):
    """Centre x and width of the yellow hard hat (used to scale and align frames consistently)."""
    a = np.asarray(frame).astype(int)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    yellow = (r > 220) & (g > 170) & (b < 90) & (al > 200)
    ys, xs = np.nonzero(yellow)
    return xs.mean(), xs.max() - xs.min() + 1


def _place(frame, scale, anchor_x_src, canvas_w, canvas_h, anchor_x_dst):
    """Scale a frame and paste it on a canvas: feet on the bottom edge, anchor at anchor_x_dst."""
    w, h = frame.size
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    f = frame.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    ox = int(round(anchor_x_dst - anchor_x_src * scale))
    canvas.alpha_composite(f, (ox, canvas_h - nh))
    return canvas


def _png(im):
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def runner_costumes(target_height=75):
    """-> (list of (name, png bytes, rotation_x, rotation_y), n_walk_frames).  Sizes are bitmap px (2x)."""
    walk = split_row(cut_out(_load("walk_sheet.webp")))
    poses = split_row(cut_out(_load("poses_sheet.webp")), expected=len(POSE_NAMES))
    # one scale per sheet: the standing/walking figure is `target_height` stage px tall
    walk_h = float(np.median([f.height for f in walk]))
    s_walk = target_height * BITMAP_RES / walk_h
    helmet_walk = float(np.median([_helmet_stats(f)[1] for f in walk]))
    helmet_pose = float(np.median([_helmet_stats(f)[1] for f in poses]))
    s_pose = s_walk * helmet_walk / helmet_pose        # same character size in both sheets
    canvas_w = int(max(max(f.width * s_walk for f in walk), max(f.width * s_pose for f in poses)) + 8)
    canvas_h = int(max(max(f.height * s_walk for f in walk), max(f.height * s_pose for f in poses)) + 2)
    cx = canvas_w // 2
    out = []
    for name, f in zip(POSE_NAMES, poses):
        c = _place(f, s_pose, _helmet_stats(f)[0], canvas_w, canvas_h, cx)
        out.append((name, _png(c), cx, canvas_h))
    for i, f in enumerate(walk):
        c = _place(f, s_walk, _helmet_stats(f)[0], canvas_w, canvas_h, cx)
        out.append(("walk %d" % (i + 1), _png(c), cx, canvas_h))
    return out, len(walk), canvas_h / BITMAP_RES, (helmet_walk, s_walk)


def crate_costumes(width=46, size=56):
    """Pulsing crate frames with a soft glow (and the burst is still the SVG star)."""
    crate = cut_out(_load("crate.webp"), dark_ring_min_area=1500)     # the hole in the carrying handle
    crate = crate.crop(_bbox(crate))
    px = size * BITMAP_RES
    frames = {}
    for i, (glow, sc) in enumerate([(0.30, 1.0), (0.50, 1.04), (0.65, 1.08), (0.50, 1.04)]):
        w = width * BITMAP_RES * sc
        h = w * crate.height / crate.width
        c = crate.resize((round(w), round(h)), Image.LANCZOS)
        canvas = Image.new("RGBA", (px, px), (0, 0, 0, 0))
        yy, xx = np.mgrid[0:px, 0:px]
        d = np.hypot(xx - px / 2, yy - px / 2) / (22 * BITMAP_RES)       # glow radius = 22 stage px
        a = np.clip((1 - d) / 0.55, 0, 1) * glow * 255
        halo = np.zeros((px, px, 4), np.uint8)
        halo[..., 0], halo[..., 1], halo[..., 2], halo[..., 3] = 255, 246, 168, a.astype(np.uint8)
        canvas.alpha_composite(Image.fromarray(halo, "RGBA"))
        canvas.alpha_composite(c, (round(px / 2 - w / 2), round(px / 2 - h / 2)))
        frames["supply %d" % (i + 1)] = _png(canvas)
    return frames, px / 2


def swim_costumes(walk_frames, helmet_walk, s_walk, anchor_below_surface):
    """8 swimming frames.  The rotation centre is `anchor_below_surface` stage px BELOW the water line
    drawn in the picture, so a runner floating at (Water Level - that) shows its water line on the surface."""
    frames = split_row(cut_out(_load("swim_sheet.webp"), dark_ring_min_area=100), expected=8)
    helmet = float(np.median([_helmet_stats(f)[1] for f in frames]))
    s = s_walk * helmet_walk / helmet
    canvas_w = int(max(f.width for f in frames) * s + 8)
    canvas_h = int(max(f.height for f in frames) * s + 2)
    cx = canvas_w // 2
    surface_from_bottom = 38 * s                   # the water line in the picture is ~38 source px above the bottom
    cy = canvas_h - surface_from_bottom + anchor_below_surface * BITMAP_RES
    out = []
    for i, f in enumerate(frames):
        c = _place(f, s, _helmet_stats(f)[0], canvas_w, canvas_h, cx)
        out.append(("swim %d" % (i + 1), _png(c), cx, cy))
    return out


def splash_costumes(max_width=60):
    """8 splash frames, widest one `max_width` stage px; rotation centre = the middle of the ripple."""
    frames = split_row(cut_out(_load("splash_sheet.webp")), expected=8)
    s = max_width * BITMAP_RES / max(f.width for f in frames)
    canvas_w = int(max(f.width for f in frames) * s + 4)
    canvas_h = int(max(f.height for f in frames) * s + 2)
    cx = canvas_w // 2
    out = []
    for i, f in enumerate(frames):
        nw, nh = round(f.width * s), round(f.height * s)
        c = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        c.alpha_composite(f.resize((nw, nh), Image.LANCZOS), (int(round(cx - nw / 2)), canvas_h - nh))
        out.append(("splash %d" % (i + 1), _png(c), cx, canvas_h - 10 * BITMAP_RES))
    return out


def backdrop_png(platforms, ground_y=-115):
    """The village picture scaled to the 480x360 stage (at 2x) with wooden decks drawn exactly where
    the scripts let the runner stand.  Roofs are part of the picture, so no deck is drawn for them."""
    from PIL import ImageDraw
    W, H = 480 * BITMAP_RES, 360 * BITMAP_RES
    bg = _load("background.webp").resize((W, H), Image.LANCZOS).convert("RGBA")
    k = 4                                          # supersample the drawing for smooth edges
    over = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    X = lambda x: (x + 240) * BITMAP_RES * k
    Y = lambda y: (180 - y) * BITMAP_RES * k
    line = 3 * BITMAP_RES * k / 2                  # outline width ~3 stage px
    for name, l, r, top in platforms:
        if "roof" in name.lower():
            continue
        x0, x1, y0, y1 = X(l), X(r), Y(top), Y(top - 11)
        for bx in (x0 + (x1 - x0) * 0.18, x0 + (x1 - x0) * 0.82):          # brackets under the deck
            tri = [(bx - 9 * BITMAP_RES * k, y1), (bx + 9 * BITMAP_RES * k, y1), (bx, y1 + 20 * BITMAP_RES * k)]
            d.polygon(tri, fill="#7a4b22", outline="#2a170a", width=int(line))
        d.rounded_rectangle([x0, y0, x1, y1], radius=4 * BITMAP_RES * k, fill="#c98b4a", outline="#2a170a", width=int(line))
        d.rounded_rectangle([x0 + line, y0 + line * 0.9, x1 - line, y0 + line * 0.9 + 3.5 * BITMAP_RES * k], radius=2 * BITMAP_RES * k, fill="#efc084")
        for px in np.linspace(x0, x1, 5)[1:-1]:                              # plank seams
            d.line([px, y0 + line + 4 * BITMAP_RES * k, px, y1 - line * 0.6], fill="#8a5a2c", width=int(line * 0.5))
    over = over.resize((W, H), Image.LANCZOS)
    bg.alpha_composite(over)
    return _png(bg.convert("RGB")), W // 2, H // 2


if __name__ == "__main__":
    rc, n, h, _ = runner_costumes()
    print("runner costumes:", [c[0] for c in rc], "walk frames:", n, "canvas height (stage px):", h)
    cf, c = crate_costumes()
    print("crate frames:", list(cf))
