#!/usr/bin/env python3
"""Render the job-radar concept video (sample data, not real output).

Usage:
    python docs/demo/render_concept.py                 # full render -> docs/demo/
    python docs/demo/render_concept.py --still 4 6.0   # one frame of scene 4 at t=6.0s -> /tmp/still.png

Needs Pillow and ffmpeg. Each scene is piped straight into its own .mp4, then the
scenes are joined without re-encoding, and a GIF is made for the README.
"""
from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 30
OUT = Path(__file__).resolve().parent

# ---------- look ----------
BG = (15, 17, 23)
CARD = (26, 29, 39)
CARD2 = (33, 37, 50)
LINE = (52, 57, 74)
FG = (230, 232, 238)
MUTED = (139, 144, 160)
BLUE = (91, 141, 239)
GREEN = (62, 207, 142)
AMBER = (245, 165, 36)
RED = (239, 99, 99)

FONT_DIR = "/usr/share/fonts/opentype/inter"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
_cache: dict = {}


def font(size: int, weight: str = "Regular", mono: bool = False):
    key = (size, weight, mono)
    if key not in _cache:
        path = MONO if mono else f"{FONT_DIR}/Inter-{weight}.otf"
        _cache[key] = ImageFont.truetype(path, size)
    return _cache[key]


# ---------- motion helpers ----------
def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def ease(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def appear(t, start, dur=0.45):
    return ease((t - start) / dur)


def mix(c, bg, a):
    """Colour c faded towards bg; a=1 is full colour."""
    return tuple(int(bg[i] + (c[i] - bg[i]) * a) for i in range(3))


class Frame:
    def __init__(self, t, duration):
        self.t = t
        self.duration = duration
        self.img = Image.new("RGB", (W, H), BG)
        self.d = ImageDraw.Draw(self.img)

    def text(self, xy, s, size=24, weight="Regular", color=FG, a=1.0, bg=BG, mono=False, anchor="la", dy=True):
        x, y = xy
        if dy:
            y += (1 - a) * 14
        self.d.text((x, y), s, font=font(size, weight, mono), fill=mix(color, bg, a), anchor=anchor)

    def box(self, rect, fill=CARD, a=1.0, outline=None, r=14, width=2, bg=BG):
        x0, y0, x1, y1 = rect
        self.d.rounded_rectangle(
            (x0, y0 + (1 - a) * 14, x1, y1 + (1 - a) * 14),
            radius=r,
            fill=mix(fill, bg, a),
            outline=mix(outline, bg, a) if outline else None,
            width=width,
        )

    def heading(self, label, a=1.0):
        self.text((64, 52), label, 30, "Bold", FG, a)

    def badge(self):
        s = "CONCEPT PREVIEW · SAMPLE DATA"
        f = font(15, "SemiBold")
        w = self.d.textlength(s, font=f)
        x1, y0 = W - 40, 34
        self.d.rounded_rectangle((x1 - w - 28, y0, x1, y0 + 32), radius=16, outline=AMBER, width=2)
        self.d.text((x1 - w - 14, y0 + 8), s, font=f, fill=AMBER)

    def finish(self, fade=0.35):
        """Dip from/to background at both ends of a scene, then draw the badge on top."""
        a = min(clamp(self.t / fade), clamp((self.duration - self.t) / fade))
        img = self.img
        if a < 1:
            img = Image.blend(Image.new("RGB", (W, H), BG), img, a)
            self.img, self.d = img, ImageDraw.Draw(img)
        self.badge()
        return self.img


def arrow(fr: Frame, p0, p1, a=1.0, color=LINE, dot_t=None):
    fr.d.line((p0, p1), fill=mix(color, BG, a), width=3)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    tip = [
        p1,
        (p1[0] - 14 * math.cos(ang - 0.45), p1[1] - 14 * math.sin(ang - 0.45)),
        (p1[0] - 14 * math.cos(ang + 0.45), p1[1] - 14 * math.sin(ang + 0.45)),
    ]
    fr.d.polygon(tip, fill=mix(color, BG, a))
    if dot_t is not None and a >= 1:
        for k in range(3):
            u = (dot_t + k / 3) % 1
            x = p0[0] + (p1[0] - p0[0]) * u
            y = p0[1] + (p1[1] - p0[1]) * u
            fr.d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=BLUE)


# ---------- scenes ----------
def scene_title(t, dur):
    fr = Frame(t, dur)
    a = appear(t, 0.2, 0.7)
    fr.text((W / 2, 300), "job-radar", 88, "Bold", FG, a, anchor="mm")
    b = appear(t, 0.8, 0.6)
    fr.text((W / 2, 385), "Every evening: new jobs, scored against what your vault proves.", 28, "Regular", MUTED, b, anchor="mm")
    c = appear(t, 1.5, 0.6)
    fr.text((W / 2, 440), "Seek · Prosple · GradConnection · company career sites  →  one email at 9pm", 20, "Medium", BLUE, c, anchor="mm")
    return fr.finish()


def scene_inputs(t, dur):
    fr = Frame(t, dur)
    fr.heading("1 · Inputs", appear(t, 0.1))

    # Left: job sources
    a = appear(t, 0.3)
    fr.box((64, 120, 600, 640), CARD, a)
    fr.text((92, 146), "Job sources", 24, "SemiBold", FG, a, bg=CARD)
    fr.text((92, 180), "fetched daily by GitHub Actions", 17, "Regular", MUTED, a, bg=CARD)
    rows = [
        ("Seek · Jobstreet · JobsDB", "Australia · Singapore · Hong Kong"),
        ("Prosple", "internships and graduate programs"),
        ("GradConnection", "internships and graduate programs"),
        ("Company career sites", "Greenhouse · Lever · Ashby · Workday · custom"),
        ("config/companies.yaml", "your list of firms — you edit it"),
    ]
    for i, (name, sub) in enumerate(rows):
        r = appear(t, 0.8 + i * 0.45)
        y = 226 + i * 80
        fr.box((88, y, 576, y + 64), CARD2, r, bg=CARD, r=10)
        fr.text((110, y + 11), name, 21, "SemiBold", BLUE if i == 4 else FG, r, bg=CARD2)
        fr.text((110, y + 38), sub, 16, "Regular", MUTED, r, bg=CARD2)

    # Right: vault note
    v = appear(t, 1.2)
    fr.box((640, 120, 1216, 640), CARD, v)
    fr.text((668, 146), "Your Obsidian vault", 24, "SemiBold", FG, v, bg=CARD)
    fr.text((668, 180), "private GitHub repo · structured per VAULT_GUIDE.md", 17, "Regular", MUTED, v, bg=CARD)
    fr.text((668, 222), "projects/Limit Order Book.md", 17, "Medium", BLUE, v, bg=CARD)
    code = [
        ("---", MUTED),
        ("type: project", FG),
        ("status: building", FG),
        ('skills_built: ["[[C++]]"]', GREEN),
        ('skills_studied: ["[[Linux]]"]', AMBER),
        ("metrics:", FG),
        ('  - "1M orders/s on one core"', FG),
        ("---", MUTED),
        ("Body: your story, any format.", MUTED),
    ]
    fr.box((664, 252, 1192, 560), BG, v, bg=CARD, r=10)
    for i, (line, col) in enumerate(code):
        c = appear(t, 1.8 + i * 0.25, 0.3)
        fr.text((688, 272 + i * 30), line, 19, mono=True, color=col, a=c, bg=BG, dy=False)
    n = appear(t, 4.4)
    fr.text((668, 584), "Facts the scorer counts live in the frontmatter.", 18, "Medium", FG, n, bg=CARD)
    return fr.finish()


def scene_flow(t, dur):
    fr = Frame(t, dur)
    fr.heading("2 · Daily dataflow (Hanoi time)", appear(t, 0.1))
    stages = [
        ("20:00", "GitHub Actions", ["fetch every source", "validate against job schema", "drop duplicates"], "data/jobs/2026-12-05.jsonl"),
        ("20:35", "Claude scheduled task", ["read new jobs + vault", "extract what each job asks for", "score → Apply / Stretch / Skip"], "reports/2026-12-05.md"),
        ("20:50", "GitHub Actions", ["new report committed", "send it by email", ""], "→ your inbox"),
    ]
    xs = [64, 474, 884]
    for i, (time, who, lines, out) in enumerate(stages):
        a = appear(t, 0.4 + i * 0.9)
        x = xs[i]
        fr.box((x, 150, x + 332, 430), CARD, a, outline=BLUE if i == 1 else None)
        fr.text((x + 24, 172), time, 34, "Bold", BLUE, a, bg=CARD)
        fr.text((x + 24, 220), who, 22, "SemiBold", FG, a, bg=CARD)
        for j, ln in enumerate(lines):
            fr.text((x + 24, 266 + j * 30), ("• " + ln) if ln else "", 18, "Regular", MUTED, a, bg=CARD)
        fr.box((x + 20, 372, x + 312, 410), BG, a, bg=CARD, r=8)
        fr.text((x + 34, 381), out, 16, mono=True, color=GREEN if i < 2 else FG, a=a, bg=BG)

    dot = (t * 0.7) % 1
    arrow(fr, (396, 290), (470, 290), appear(t, 1.2), dot_t=dot)
    arrow(fr, (806, 290), (880, 290), appear(t, 2.1), dot_t=dot)

    # Vault feeding the scorer
    v = appear(t, 2.6)
    fr.box((474, 520, 806, 584), CARD2, v)
    fr.text((640, 552), "your vault repo", 20, "SemiBold", FG, v, bg=CARD2, anchor="mm")
    arrow(fr, (640, 516), (640, 436), v, color=BLUE, dot_t=1 - dot)

    # Funnel numbers (sample)
    f = appear(t, 3.6)
    def count(n, start):
        return int(n * ease((t - start) / 1.2))
    s = f"{count(412, 3.6)} fetched   →   {count(63, 4.2)} pass hard filters   →   {count(20, 4.8)} scored in depth"
    fr.text((64, 640), s, 22, "Medium", FG, f)
    fr.text((64, 674), "filters: region, dates you are free, role type", 16, "Regular", MUTED, f)
    return fr.finish()


def scene_record(t, dur):
    fr = Frame(t, dur)
    fr.heading("3 · One job, after fetching and scoring", appear(t, 0.1))

    a = appear(t, 0.3)
    fr.box((64, 120, 640, 650), CARD, a)
    fr.text((92, 144), "data/jobs/2026-12-05.jsonl  (one record)", 17, "Medium", MUTED, a, bg=CARD)
    js = [
        ('{', FG),
        ('  "id": "greenhouse:example-trading:4821",', FG),
        ('  "company": "Example Trading",', FG),
        ('  "title": "Software Engineer Intern",', FG),
        ('  "location": {"city": "Sydney", "country": "AU"},', FG),
        ('  "role_type": "internship",', FG),
        ('  "season": "2027-winter",', FG),
        ('  "deadline": "2027-03-15",', FG),
        ('  "requirements": {', FG),
        ('    "must_have": ["C++", "Linux", "DSA"],', BLUE),
        ('    "nice_to_have": ["Python", "Networking"]', BLUE),
        ('  },', FG),
        ('  "score": {"value": 61, "tier": "stretch"}', AMBER),
        ('}', FG),
    ]
    for i, (ln, col) in enumerate(js):
        c = appear(t, 0.6 + i * 0.12, 0.25)
        fr.text((92, 184 + i * 31), ln, 17, mono=True, color=col, a=c, bg=CARD, dy=False)

    b = appear(t, 2.4)
    fr.box((680, 120, 1216, 650), CARD, b)
    fr.text((708, 144), "How the tier is decided", 22, "SemiBold", FG, b, bg=CARD)
    fr.text((708, 176), "counts only at level built or higher", 16, "Regular", MUTED, b, bg=CARD)
    rows = [
        ("must", "C++", "built", True),
        ("must", "Linux", "studied", False),
        ("must", "DSA", "built", True),
        ("nice", "Python", "deep", True),
        ("nice", "Networking", "—", False),
    ]
    for i, (kind, skill, lvl, ok) in enumerate(rows):
        r = appear(t, 2.8 + i * 0.3)
        y = 214 + i * 52
        fr.text((708, y), kind, 16, "Medium", MUTED, r, bg=CARD)
        fr.text((770, y - 2), skill, 21, "SemiBold", FG, r, bg=CARD)
        fr.text((950, y), lvl, 18, "Regular", MUTED, r, bg=CARD)
        fr.text((1150, y - 4), "✓" if ok else "✗", 24, "Bold", GREEN if ok else RED, r, bg=CARD)
    m = appear(t, 4.6)
    fr.d.line((708, 482, 1188, 482), fill=mix(LINE, CARD, m), width=2)
    fr.text((708, 498), "Must-haves: 2 of 3   (Linux missing)", 19, "Medium", FG, m, bg=CARD)
    fr.text((708, 532), "Coverage: 3 of 5 = 60%", 19, "Medium", FG, m, bg=CARD)
    s = appear(t, 5.4)
    fr.box((708, 566, 1188, 634), (60, 46, 20), s, bg=CARD, r=10)
    fr.text((728, 576), "→ STRETCH", 21, "Bold", AMBER, s, bg=(60, 46, 20))
    fr.text((728, 606), "Apply now needs every must-have and ≥ 70% coverage", 15, "Regular", FG, s, bg=(60, 46, 20))
    return fr.finish()


def scene_email(t, dur):
    fr = Frame(t, dur)
    fr.heading("4 · What lands in your inbox at 9pm", appear(t, 0.1))
    a = appear(t, 0.3)
    fr.box((64, 112, 1216, 680), CARD, a)
    fr.d.line((64, 196, 1216, 196), fill=mix(LINE, BG, a), width=2)
    fr.text((92, 128), "From: job-radar   ·   Sat 5 Dec 2026, 20:50", 16, "Regular", MUTED, a, bg=CARD)
    fr.text((92, 154), "job-radar · 3 apply now · 2 stretch · 15 skipped · 412 new postings", 22, "SemiBold", FG, a, bg=CARD)

    def section(y, title, col, start):
        s = appear(t, start)
        fr.text((92, y), title, 15, "Bold", col, s, bg=CARD)
        return s

    section(214, "APPLY NOW", GREEN, 0.8)
    apply_rows = [
        ("88", "Example Quant — Software Engineer Intern", "Singapore · closes 10 Jan"),
        ("81", "Example AI Lab — ML Engineering Intern", "Sydney · closes 31 Jan"),
        ("77", "Example Cloud — Software Engineer Intern", "Hong Kong · closes 15 Feb"),
    ]
    for i, (sc, name, meta) in enumerate(apply_rows):
        r = appear(t, 1.1 + i * 0.35)
        y = 242 + i * 58
        fr.box((88, y, 740, y + 48), CARD2, r, bg=CARD, r=8)
        fr.text((104, y + 11), sc, 22, "Bold", GREEN, r, bg=CARD2)
        fr.text((152, y + 6), name, 18, "SemiBold", FG, r, bg=CARD2)
        fr.text((152, y + 28), meta, 14, "Regular", MUTED, r, bg=CARD2)

    section(428, "STRETCH — with the gap and how to close it", AMBER, 2.4)
    stretch_rows = [
        ("61", "Example Trading — Software Engineer Intern", "gap: Linux (studied) · learning note targets Feb 2027 · on track"),
        ("55", "Example Robotics — Research Assistant", "gap: ROS (none) · no plan yet · one small project would close it"),
    ]
    for i, (sc, name, meta) in enumerate(stretch_rows):
        r = appear(t, 2.7 + i * 0.35)
        y = 456 + i * 58
        fr.box((88, y, 740, y + 48), CARD2, r, bg=CARD, r=8)
        fr.text((104, y + 11), sc, 22, "Bold", AMBER, r, bg=CARD2)
        fr.text((152, y + 6), name, 18, "SemiBold", FG, r, bg=CARD2)
        fr.text((152, y + 28), meta, 14, "Regular", MUTED, r, bg=CARD2)
    k = appear(t, 3.5)
    fr.text((92, 586), "SKIPPED: 15 (counted in skill demand only)", 15, "Bold", MUTED, k, bg=CARD)
    fr.text((92, 612), "Each job links to the posting and to the vault notes used as evidence.", 15, "Regular", MUTED, k, bg=CARD)

    # Skill demand
    d = appear(t, 3.9)
    fr.text((780, 214), "SKILL DEMAND IN TODAY'S POSTINGS", 15, "Bold", BLUE, d, bg=CARD)
    fr.text((780, 238), "share of postings asking · your best level", 14, "Regular", MUTED, d, bg=CARD)
    bars = [("C++", 41, "built", GREEN), ("Python", 38, "deep", GREEN), ("Linux", 22, "studied", AMBER),
            ("SQL", 18, "shipped", GREEN), ("CUDA", 12, "none", RED)]
    for i, (name, pct, lvl, col) in enumerate(bars):
        b = appear(t, 4.2 + i * 0.25)
        grow = ease((t - 4.2 - i * 0.25) / 0.9)
        y = 276 + i * 66
        fr.text((780, y), name, 18, "SemiBold", FG, b, bg=CARD)
        fr.text((1188, y), f"you: {lvl}", 15, "Medium", col, b, bg=CARD, anchor="ra")
        fr.d.rounded_rectangle((780, y + 28, 1188, y + 42), radius=7, fill=mix(CARD2, CARD, b))
        if grow > 0:
            fr.d.rounded_rectangle((780, y + 28, 780 + max(14, 408 * pct / 50 * grow), y + 42), radius=7, fill=BLUE)
        fr.text((1188, y + 46), f"{int(pct * grow)}%", 13, "Regular", MUTED, b, bg=CARD, anchor="ra", dy=False)
    return fr.finish()


def scene_end(t, dur):
    fr = Frame(t, dur)
    a = appear(t, 0.2, 0.6)
    fr.text((W / 2, 280), "Built so far: step 1 of 5", 44, "Bold", FG, a, anchor="mm")
    b = appear(t, 0.7, 0.6)
    fr.text((W / 2, 344), "vault contract · checker · templates · secrets setup", 24, "Regular", MUTED, b, anchor="mm")
    c = appear(t, 1.2, 0.6)
    fr.text((W / 2, 392), "next: job schema → fetchers → Actions + email → scoring", 24, "Medium", BLUE, c, anchor="mm")
    fr.text((W / 2, 470), "Everything shown is sample data. Company names are placeholders.", 18, "Regular", AMBER, c, anchor="mm")
    return fr.finish()


SCENES = [
    (scene_title, 3.5),
    (scene_inputs, 7.0),
    (scene_flow, 8.0),
    (scene_record, 7.5),
    (scene_email, 9.0),
    (scene_end, 3.5),
]

ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p"]


def render_scene(fn, dur, path: Path):
    tmp = path.with_name(path.stem + ".part.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *ENC, "-r", str(FPS), str(tmp)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(int(round(dur * FPS))):
        p.stdin.write(fn(i / FPS, dur).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        sys.exit(f"ffmpeg failed on {path.name}")
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", nargs=2, metavar=("SCENE", "T"), help="1-based scene number and time in seconds")
    args = ap.parse_args()

    if args.still:
        fn, dur = SCENES[int(args.still[0]) - 1]
        fn(float(args.still[1]), dur).save("/tmp/still.png")
        print("/tmp/still.png")
        return

    with tempfile.TemporaryDirectory() as td:
        parts = []
        for i, (fn, dur) in enumerate(SCENES, 1):
            part = Path(td) / f"scene{i}.mp4"
            render_scene(fn, dur, part)
            parts.append(part)
            print(f"scene {i} done")
        lst = Path(td) / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        mp4 = OUT / "job-radar-concept.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-c", "copy", "-movflags", "+faststart", str(mp4)], check=True)
        gif = OUT / "job-radar-concept.gif"
        vf = "fps=12,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf", vf, str(gif)], check=True)
        print(mp4, gif)


if __name__ == "__main__":
    main()
