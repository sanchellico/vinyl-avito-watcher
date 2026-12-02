#!/usr/bin/env python3
"""Remove moba.ru watermark overlay from JCID product photos, then rembg to white."""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from rembg import remove
from simple_lama_inpainting import SimpleLama

IN_DIR = Path("/Users/mac/Projects/vinyl-avito-watcher/tmp/moba-full/in")
OUT_DIR = Path("/Users/mac/Projects/vinyl-avito-watcher/tmp/moba-full/deep")
TEMPL = Path("/Users/mac/Projects/vinyl-avito-watcher/tmp/moba-samples/templ2.png")


def amp_residual(bgr: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    blur = cv2.GaussianBlur(gray, (101, 101), 0)
    return np.clip(np.abs(gray - blur) * 12, 0, 255).astype(np.uint8)


def build_mask(bgr: np.ndarray, templ: np.ndarray) -> np.ndarray:
    h, w = bgr.shape[:2]
    res = amp_residual(bgr)
    mask = np.zeros((h, w), np.uint8)

    # Core band where moba logo almost always sits
    mask[int(h * 0.34) : int(h * 0.64), int(w * 0.10) : int(w * 0.90)] = 255

    best = None  # (score, x, y, tw, th, t)
    for scale in np.linspace(0.55, 1.4, 18):
        tw, th = int(templ.shape[1] * scale), int(templ.shape[0] * scale)
        if th < 40 or tw < 100 or th >= h or tw >= w:
            continue
        t = cv2.resize(templ, (tw, th))
        y0, y1 = int(h * 0.22), int(h * 0.78)
        x0, x1 = int(w * 0.05), int(w * 0.95)
        roi = res[y0:y1, x0:x1]
        if roi.shape[0] <= th or roi.shape[1] <= tw:
            continue
        r = cv2.matchTemplate(roi, t, cv2.TM_CCOEFF_NORMED)
        _, maxv, _, maxl = cv2.minMaxLoc(r)
        if best is None or maxv > best[0]:
            best = (maxv, maxl[0] + x0, maxl[1] + y0, tw, th, t)

    # Energy-based center placement if template match is weak
    energy_best = None
    for scale in np.linspace(0.7, 1.25, 10):
        tw, th = int(templ.shape[1] * scale), int(templ.shape[0] * scale)
        t = cv2.resize(templ, (tw, th))
        x = (w - tw) // 2
        for yoff in range(-55, 60, 10):
            y = (h - th) // 2 + yoff
            if y < 0 or y + th > h:
                continue
            m = t > 0
            energy = float(res[y : y + th, x : x + tw][m].mean()) if m.any() else 0
            if energy_best is None or energy > energy_best[0]:
                energy_best = (energy, x, y, tw, th, t)

    use = best
    if energy_best is not None and (best is None or best[0] < 0.32):
        use = (0.33, *energy_best[1:])

    if use is not None:
        _, x, y, tw, th, t = use
        pad = 22
        mask[
            max(0, y - pad) : min(h, y + th + pad),
            max(0, x - pad) : min(w, x + tw + pad),
        ] = 255
        m2 = np.zeros_like(mask)
        m2[y : y + th, x : x + tw] = t
        mask = cv2.bitwise_or(
            mask,
            cv2.dilate(m2, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)), 2),
        )

    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    lum = rgb.mean(2)
    chroma = rgb.max(2).astype(int) - rgb.min(2).astype(int)
    band = np.zeros((h, w), bool)
    band[int(h * 0.28) : int(h * 0.72), int(w * 0.08) : int(w * 0.92)] = True
    mask[(lum > 195) & (lum < 252) & (chroma < 18) & band] = 255

    mask = cv2.GaussianBlur(mask, (25, 25), 0)
    _, mask = cv2.threshold(mask, 32, 255, cv2.THRESH_BINARY)
    return mask


def process_one(src: Path, dst: Path, lama: SimpleLama) -> None:
    bgr = cv2.imread(str(src))
    if bgr is None:
        raise RuntimeError(f"cannot read {src}")
    mask = build_mask(bgr, templ)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    out = lama(Image.fromarray(rgb), Image.fromarray(mask))
    out_rgb = np.array(out.convert("RGB"))

    # Second pass if watermark residual still strong in center
    bgr2 = cv2.cvtColor(out_rgb, cv2.COLOR_RGB2BGR)
    res2 = amp_residual(bgr2)
    h, w = res2.shape
    energy = float(res2[int(h * 0.38) : int(h * 0.60), int(w * 0.18) : int(w * 0.82)].mean())
    if energy > 16:
        mask2 = np.zeros((h, w), np.uint8)
        mask2[int(h * 0.36) : int(h * 0.62), int(w * 0.14) : int(w * 0.86)] = 255
        mask2 = cv2.GaussianBlur(mask2, (31, 31), 0)
        _, mask2 = cv2.threshold(mask2, 28, 255, cv2.THRESH_BINARY)
        out = lama(Image.fromarray(out_rgb), Image.fromarray(mask2))
        out_rgb = np.array(out.convert("RGB"))

    cut = remove(Image.fromarray(out_rgb).convert("RGBA"))
    bg = Image.new("RGBA", cut.size, (255, 255, 255, 255))
    comp = np.array(Image.alpha_composite(bg, cut).convert("RGB"))
    alpha = np.array(cut.split()[-1])
    comp[alpha < 28] = 255
    lum = comp.mean(2)
    chroma = comp.max(2) - comp.min(2)
    comp[(lum > 225) & (chroma < 14) & (alpha < 210)] = 255
    Image.fromarray(comp).save(dst, quality=93)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    global templ
    templ = cv2.imread(str(TEMPL), 0)
    if templ is None:
        raise SystemExit(f"missing template {TEMPL}")
    _, templ = cv2.threshold(templ, 40, 255, cv2.THRESH_BINARY)

    files = sorted(IN_DIR.glob("jcid-moba-*.jpg"))
    if not files:
        raise SystemExit(f"no inputs in {IN_DIR}")

    only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    lama = SimpleLama(device=torch.device("cpu"))
    done = 0
    for i, f in enumerate(files, 1):
        if only and f.name not in only and f.stem not in only:
            continue
        dst = OUT_DIR / f.name
        print(f"{i}/{len(files)} {f.name}", flush=True)
        process_one(f, dst, lama)
        done += 1
        print(f"  saved {dst.name}", flush=True)
    print(f"DONE processed={done} total_out={len(list(OUT_DIR.glob('*.jpg')))}")


if __name__ == "__main__":
    main()
