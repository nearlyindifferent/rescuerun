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
               for f in ("walk_sheet.webp", "poses_sheet.webp", "crate.webp"))


def _load(name):
    return Image.open(os.path.join(INPUT_DIR, name)).convert("RGB")


def cut_out(im, near_white=236, hole_rule=None):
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
    return out, len(walk), canvas_h / BITMAP_RES


def crate_costumes(width=46, size=56):
    """Pulsing crate frames with a soft glow (and the burst is still the SVG star)."""
    def hole(area, cx, cy, shape):          # the see-through hole in the carrying handle
        return area > 2000 and cy < shape[0] * 0.30
    crate = cut_out(_load("crate.webp"), hole_rule=hole)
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


if __name__ == "__main__":
    rc, n, h = runner_costumes()
    print("runner costumes:", [c[0] for c in rc], "walk frames:", n, "canvas height (stage px):", h)
    cf, c = crate_costumes()
    print("crate frames:", list(cf))
