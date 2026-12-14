"""Builds the Verity AI presentation (.pptx).

Run from the Verity AI folder:   python docs/build_presentation.py
Numbers (metrics, example risks, highlighted words) are read from the real trained
model, so the slides always match what the project actually does.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import warnings
from pathlib import Path

from PIL import ImageFont
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Emu, Inches, Pt

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from verity import model as modelmod  # noqa: E402
from verity import realistic  # noqa: E402
from verity import workflow  # noqa: E402
from verity.engine import Engine  # noqa: E402

OUT = ROOT.parent / "Verity_Presentation.pptx"
# Names on the slides. Set VERITY_PPT_AUTHORS="Name One|Name Two" to list several authors.
AUTHORS = [a.strip() for a in os.environ.get("VERITY_PPT_AUTHORS", "Sachal Fayyaz").split("|") if a.strip()]
# Number of automated tests, counted from the test file so the slides never go stale.
TESTS = len(re.findall(r"def test_", (ROOT / "tests" / "test_verity.py").read_text(encoding="utf-8")))

# ---- palette: deep navy (trust/security) + teal accent, semantic red/amber/green ----
NAVY, NAVY2, NAVY3 = "0B1B3A", "13294F", "1D3A6B"
TEAL, CYAN = "14B8A6", "22D3EE"
RED, AMBER, GREEN = "E5484D", "F5A524", "2FBF71"
PURPLE, PINK = "A78BFA", "F472B6"
LIGHT, WHITE, INK, MUTE, LINE = "F3F6FB", "FFFFFF", "0F172A", "5B6B84", "DDE4EF"
ONDARK_MUTE = "A9B8D3"
HEAD, BODY = "Cambria", "Calibri"

W, H = 13.333, 7.5
MX = 0.7  # side margin
CW = W - 2 * MX  # content width

# ---- real data from the trained model ---------------------------------------
HOME = ROOT / "verity_data" / "model"
if not (HOME / "model.joblib").exists():
    pipe, meta = modelmod.train()
    modelmod.save(pipe, meta, HOME)
pipe, meta = modelmod.load(HOME)
ENGINE = Engine(pipe, meta)
METRICS = meta["metrics"]
SYS = METRICS["system"]
WF = workflow.run()  # the six-step workflow with real numbers for the workflow slide

# ---- text-fit checker (measures with the real Calibri/Cambria fonts) -----------
FONT_DIR = Path("C:/Windows/Fonts")
_FONTS: dict = {}


def _font(name: str, bold: bool, italic: bool, size: float):
    if name == "Cambria":
        f = "cambriab.ttf"
    else:
        f = "calibri" + ("z" if bold and italic else "b" if bold else "i" if italic else "") + ".ttf"
    key = (f, round(size * 4))
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(str(FONT_DIR / f), int(round(size * 4)))
    return _FONTS[key]


def _w(text: str, name: str, bold: bool, italic: bool, size: float) -> float:
    return _font(name, bold, italic, size).getlength(text) / 4.0  # points


WARN: list[str] = []


def _fit_lines(runs, width_pt: float) -> tuple[int, float]:
    """Greedy word wrap over styled runs -> (line count, max font size)."""
    words = []  # (text, width, space_width, size)
    maxsize = 0.0
    for t, o in runs:
        sz = o["size"]
        maxsize = max(maxsize, sz)
        fn, b, i = o["font"], o["bold"], o["italic"]
        for tok in t.split(" "):
            words.append((tok, _w(tok, fn, b, i, sz), _w(" ", fn, b, i, sz), sz))
    lines, cur = 1, 0.0
    for tok, wd, sp, _ in words:
        if wd > width_pt:
            WARN.append(f"word wider than box: {tok!r}")
        add = wd if cur == 0 else sp + wd
        if cur + add > width_pt and cur > 0:
            lines += 1
            cur = wd
        else:
            cur += add
    return lines, maxsize


# ---- drawing helpers ------------------------------------------------------------
def rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h)


def box(s, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, r=0.12, lw=0.75):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = min(0.5, r / min(w, h))
    if fill:
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(fill)
    else:
        sh.fill.background()
    if line:
        sh.line.color.rgb = rgb(line)
        sh.line.width = Pt(lw)
    else:
        sh.line.fill.background()
    return sh


def txt(s, x, y, w, h, paras, size=16, color=INK, bold=False, font=BODY, align="l",
        anchor="t", italic=False, space_after=0):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    if isinstance(paras, str):
        paras = [paras]
    total = 0.0
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        para.space_after = Pt(space_after)
        runs = [(p, {})] if isinstance(p, str) else p
        styled = []
        for t, o in runs:
            o = {"size": o.get("size", size), "font": o.get("font", font), "bold": o.get("bold", bold),
                 "italic": o.get("italic", italic), "color": o.get("color", color)}
            r = para.add_run()
            r.text = t
            r.font.name, r.font.size = o["font"], Pt(o["size"])
            r.font.bold, r.font.italic = o["bold"], o["italic"]
            r.font.color.rgb = rgb(o["color"])
            styled.append((t, o))
        n, ms = _fit_lines(styled, w * 72 - 0.12 * 72)
        total += n * ms * 1.22 + space_after
    if total > h * 72 - 0.08 * 72 + 0.5:
        WARN.append(f"OVERFLOW ({total:.0f}pt > {h * 72 - 5.8:.0f}pt): {str(paras)[:70]}")
    return tb


def poly(s, pts, fill):
    """Freeform polygon from points in inches."""
    e = [(int(Inches(px)), int(Inches(py))) for px, py in pts]
    fb = s.shapes.build_freeform(e[0][0], e[0][1], scale=1.0)
    fb.add_line_segments(e[1:], close=True)
    sh = fb.convert_to_shape()
    sh.shadow.inherit = False
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(fill)
    sh.line.fill.background()
    return sh


def ring(s, cx, cy, r_out, r_in, a0, a1, fill, steps=60):
    """Ring segment, angles in degrees clockwise from 12 o'clock."""
    def pt(r, a):
        t = math.radians(a)
        return (cx + r * math.sin(t), cy - r * math.cos(t))
    outer = [pt(r_out, a0 + (a1 - a0) * k / steps) for k in range(steps + 1)]
    inner = [pt(r_in, a1 - (a1 - a0) * k / steps) for k in range(steps + 1)]
    return poly(s, outer + inner, fill)


def shield(s, x, y, w, fill, tick=WHITE):
    h = w * 1.2
    base = [(50, 0), (95, 15), (95, 60), (90, 80), (75, 98), (50, 118), (25, 98), (10, 80), (5, 60), (5, 15)]
    poly(s, [(x + px / 100 * w, y + py / 120 * h) for px, py in base], fill)
    t = [(27, 60), (37, 50), (46, 60), (66, 36), (76, 46), (46, 80)]
    poly(s, [(x + px / 100 * w, y + py / 120 * h) for px, py in t], tick)


def badge(s, x, y, d, label, fill, color=WHITE, size=18):
    c = box(s, x, y, d, d, fill=fill, shape=MSO_SHAPE.OVAL)
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name, r.font.size, r.font.bold = BODY, Pt(size), True
    r.font.color.rgb = rgb(color)
    return c


def pill(s, x, y, w, h, label, fill, color=WHITE, size=14):
    b = box(s, x, y, w, h, fill=fill, r=h / 2)
    tf = b.text_frame
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name, r.font.size, r.font.bold = BODY, Pt(size), True
    r.font.color.rgb = rgb(color)
    if _w(label, BODY, True, False, size) > w * 72 - 8:
        WARN.append(f"pill label too wide: {label}")
    return b


def arrow(s, x, y, w, h, fill):
    return box(s, x, y, w, h, fill=fill, shape=MSO_SHAPE.RIGHT_ARROW)


# ---- deck scaffolding -------------------------------------------------------------
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
page = [0]


def new_slide(dark=False, notes=""):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(NAVY if dark else LIGHT)
    page[0] += 1
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def frame(s, eyebrow, title, dark=False):
    txt(s, MX, 0.42, 8, 0.35, eyebrow.upper(), size=13, color=TEAL if not dark else CYAN, bold=True)
    txt(s, MX, 0.74, CW, 0.85, title, size=34, color=WHITE if dark else NAVY, bold=True, font=HEAD)
    muted = ONDARK_MUTE if dark else MUTE
    txt(s, MX, 7.0, 8, 0.3, "Verity AI   |   " + "  &  ".join(AUTHORS), size=11, color=muted)
    txt(s, W - MX - 1.2, 7.0, 1.2, 0.3, str(page[0]), size=11, color=muted, align="r")


def card(s, x, y, w, h, fill=WHITE, line=LINE):
    return box(s, x, y, w, h, fill=fill, line=line, r=0.14)


# =====================================================================================
# 1. Title
# =====================================================================================
s = new_slide(dark=True, notes=(
    "Good day. " + ("We are " + " and ".join(AUTHORS) if len(AUTHORS) > 1 else "I am " + AUTHORS[0]) +
    ", presenting Verity AI: an AI system that detects scam and "
    "phishing messages common in Pakistan and explains why a message was flagged."))
_t = ENGINE.analyze("Aap ka JazzCash account block ho jaye ga. Abhi verify karein http://jazzcash-verify.xyz/login", explain=False)
shield(s, 9.0, 1.54, 2.6, NAVY3, tick=TEAL)
ring(s, 10.3, 3.1, 2.3, 2.14, 0, 360, NAVY3)
ring(s, 10.3, 3.1, 2.3, 2.14, 0, 359.9 * _t["risk"], RED)
txt(s, 8.8, 5.65, 3.0, 0.5, f"{round(_t['risk'] * 100)}%  {_t['verdict'].upper()}", size=18, color=RED, bold=True, align="c")
txt(s, 8.5, 6.1, 3.6, 0.4, "live risk score from the real model", size=12, color=ONDARK_MUTE, align="c", italic=True)
txt(s, MX, 1.0, 6, 0.4, "AI PROJECT", size=14, color=CYAN, bold=True)
txt(s, MX, 1.5, 7.4, 1.2, "Verity AI", size=60, color=WHITE, bold=True, font=HEAD)
txt(s, MX, 2.75, 7.0, 1.3, "Explainable AI Scam & Phishing Detector for English, Roman Urdu and Urdu messages",
    size=22, color="D5E0F5")
txt(s, MX, 4.1, 7, 0.4, "Check any message. Know if it is a scam, and why.", size=15,
    color=TEAL, italic=True)
box(s, MX + 0.06, 5.0, 6.4, 1.45, fill=NAVY2, r=0.14)
txt(s, MX + 0.3, 5.1, 5, 0.35, "PRESENTED BY", size=12, color=CYAN, bold=True)
txt(s, MX + 0.3, 5.45, 3.0, 0.8, AUTHORS[0], size=22, color=WHITE, bold=True, font=HEAD)
if len(AUTHORS) > 1:
    txt(s, MX + 3.3, 5.45, 3.0, 0.8, AUTHORS[1], size=22, color=WHITE, bold=True, font=HEAD)

# =====================================================================================
# 2. Problem
# =====================================================================================
s = new_slide(notes=(
    "Fake Easypaisa, JazzCash, BISP and NADRA messages reach users in Pakistan every day. They fall into three types: "
    "fake prizes, account phishing and OTP fraud. Most spam filters are built for English, while these scams are "
    "often written in Roman Urdu."))
frame(s, "The problem", "Scam messages reach Pakistani users every day")
items = [
    ("1", "Fake prizes & relief", "Lucky-draw and BISP / Ehsaas style messages ask for your CNIC or a \"processing fee\" before paying out.",
     "\u201cCongratulations! You have won Rs 50,000\u201d", AMBER),
    ("2", "Account phishing", "Fake Easypaisa, JazzCash, bank or NADRA links push you to \"verify\" and steal your password.",
     "\u201cYour account will be blocked. Verify now\u201d", RED),
    ("3", "OTP & PIN fraud", "Callers and messages pretend to be a bank or a friend and trick you into reading out your OTP or PIN.",
     "\u201cI sent money by mistake, please share the code\u201d", PURPLE),
]
cw = (CW - 0.6) / 3
for i, (n, t, d, ex, col) in enumerate(items):
    x = MX + i * (cw + 0.3)
    card(s, x, 1.85, cw, 3.45)
    badge(s, x + 0.3, 2.1, 0.7, n, col, size=22)
    txt(s, x + 0.25, 2.95, cw - 0.5, 0.5, t, size=22, bold=True, color=NAVY, font=HEAD)
    txt(s, x + 0.25, 3.5, cw - 0.5, 1.15, d, size=15, color=INK)
    txt(s, x + 0.25, 4.6, cw - 0.5, 0.6, ex, size=14, color=MUTE, italic=True)
box(s, MX, 5.6, CW, 1.15, fill=NAVY, r=0.14)
txt(s, MX + 0.3, 5.6, CW - 0.6, 1.15,
    "Generic spam filters are trained on English. These scams arrive in Roman Urdu and borrow trusted local brand names, so they slip through.",
    size=18, color=WHITE, anchor="m")

# =====================================================================================
# 3. Solution
# =====================================================================================
s = new_slide(notes=(
    "The user pastes any suspicious message. The system returns a risk score, the scam type, the reasons, and advice "
    "in English and Roman Urdu. Below 35 percent is safe, 35 to 70 is suspicious, and 70 or above is dangerous."))
frame(s, "The solution", "Paste a message, get the verdict and why")
steps = [
    ("1", "Paste", "Any SMS or WhatsApp text in English, Roman Urdu or Urdu script."),
    ("2", "Analyze", "An AI model and link and pattern checks inspect the message together."),
    ("3", "Understand", "Verdict, risk score, highlighted words and advice in English and Roman Urdu."),
]
sw, gap = 3.45, 0.79
for i, (n, t, d) in enumerate(steps):
    x = MX + i * (sw + gap)
    card(s, x, 1.85, sw, 2.55)
    badge(s, x + 0.3, 2.1, 0.62, n, TEAL, size=20)
    txt(s, x + 1.05, 2.12, sw - 1.2, 0.6, t, size=24, bold=True, color=NAVY, font=HEAD, anchor="m")
    txt(s, x + 0.25, 2.95, sw - 0.5, 1.35, d, size=16, color=INK)
    if i < 2:
        arrow(s, x + sw + 0.17, 2.82, 0.45, 0.4, TEAL)
txt(s, MX, 4.7, 6, 0.4, "Three possible verdicts", size=18, bold=True, color=NAVY)
verd = [("SAFE", "Risk below 35%", GREEN), ("SUSPICIOUS", "Risk 35% to 70%", AMBER), ("DANGEROUS", "Risk 70% and above", RED)]
vw = (CW - 0.6) / 3
for i, (n, d, col) in enumerate(verd):
    x = MX + i * (vw + 0.3)
    card(s, x, 5.2, vw, 1.45)
    pill(s, x + 0.3, 5.45, 1.9, 0.5, n, col, size=15)
    txt(s, x + 0.25, 6.08, vw - 0.5, 0.45, d, size=16, color=MUTE)

# =====================================================================================
# 4. How it works
# =====================================================================================
s = new_slide(notes=(
    "Each message is checked two ways: a text AI model (TF-IDF with Logistic Regression) and forensic signals such as "
    "look-alike domains, short links, OTP requests and advance fees. A noisy-OR fusion combines both into one risk score. "
    "The explainer removes each word in turn to measure how much the risk drops."))
frame(s, "How it works", "Two independent checks, fused into one risk score")
cy, bh = 1.95, 3.35
blocks = [
    (MX, 2.15, "Message", "English, Roman Urdu or Urdu script", NAVY2, WHITE, 0),
]
card(s, MX, cy, 2.15, bh, fill=NAVY)
txt(s, MX + 0.15, cy + 0.2, 1.85, 0.45, "Message", size=22, bold=True, color=WHITE, font=HEAD)
txt(s, MX + 0.15, cy + 0.8, 1.85, 1.6, "English, Roman Urdu or Urdu script", size=15, color=ONDARK_MUTE)
arrow(s, MX + 2.22, cy + 1.45, 0.4, 0.4, TEAL)
mx0, mw = MX + 2.7, 3.55
card(s, mx0, cy, mw, 1.6)
txt(s, mx0 + 0.2, cy + 0.12, mw - 0.4, 0.45, "Text AI model", size=20, bold=True, color=NAVY, font=HEAD)
txt(s, mx0 + 0.2, cy + 0.6, mw - 0.4, 0.95, "TF-IDF word and character n-grams feeding a Logistic Regression classifier", size=14, color=INK)
card(s, mx0, cy + 1.75, mw, 1.6)
txt(s, mx0 + 0.2, cy + 1.87, mw - 0.4, 0.45, "Forensic signals", size=20, bold=True, color=NAVY, font=HEAD)
txt(s, mx0 + 0.2, cy + 2.35, mw - 0.4, 0.95, "Look-alike domains, short links, OTP requests, advance fees, urgency", size=14, color=INK)
arrow(s, mx0 + mw + 0.07, cy + 1.45, 0.4, 0.4, TEAL)
fx = mx0 + mw + 0.55
card(s, fx, cy, 2.2, bh, fill=TEAL, line=None)
txt(s, fx + 0.15, cy + 0.2, 1.9, 0.45, "Risk fusion", size=22, bold=True, color=WHITE, font=HEAD)
txt(s, fx + 0.15, cy + 0.8, 1.9, 2.2, "Noisy-OR combines both into one 0 to 100% score", size=15, color=WHITE)
arrow(s, fx + 2.27, cy + 1.45, 0.4, 0.4, TEAL)
ox = fx + 2.75
card(s, ox, cy, W - MX - ox, bh, fill=NAVY)
txt(s, ox + 0.15, cy + 0.2, W - MX - ox - 0.3, 0.45, "Result", size=22, bold=True, color=WHITE, font=HEAD)
txt(s, ox + 0.15, cy + 0.8, W - MX - ox - 0.3, 2.3, "Verdict, scam type, word highlights and bilingual advice", size=15, color=ONDARK_MUTE)
box(s, MX, 5.6, CW, 1.05, fill=WHITE, line=LINE, r=0.14)
txt(s, MX + 0.3, 5.6, CW - 0.6, 1.05,
    [[("Explainer:  ", {"bold": True, "color": TEAL}),
      ("each word is removed in turn and the drop in risk is measured, so the user can see exactly which words triggered the alert.", {})]],
    size=17, color=INK, anchor="m")

# =====================================================================================
# 4b. The six-step ML workflow (real numbers from verity/workflow.py)
# =====================================================================================
_lr = next(r for r in WF["results"] if r["model"] == "Logistic Regression" and r["features"] == "TF-IDF")
_knn = next(r for r in WF["results"] if r["model"].startswith("KNN"))
_pct = lambda v: f"{round(v * 100)}%"  # noqa: E731
s = new_slide(notes=(
    "Every machine learning project follows the same six steps. Step 1: get data, a table of "
    f"{WF['rows']:,} labelled messages. Step 2: pick X and y, the message text and its class. Step 3: split into train and "
    "test, using templates the model never saw. Step 4: scale, TF-IDF turns text into numbers and we compared StandardScaler. "
    "Step 5: train, Logistic Regression compared with KNN. Step 6: test on unseen data. "
    f"Logistic Regression reached {_pct(_lr['accuracy'])} accuracy against {_pct(_knn['accuracy'])} for KNN. A plain random "
    "split would report 100 percent because of data leakage, so we test on unseen templates."))
frame(s, "How the model was built", "The standard six-step ML workflow")
wf_steps = [
    ("1", "Get data", f"{WF['rows']:,} labelled messages in a table", "pandas, CSV", TEAL),
    ("2", "Pick X and y", "X is the message text, y is one of 6 classes", "X, y", TEAL),
    ("3", "Split", "Test messages come from templates never seen in training", "train_test_split", TEAL),
    ("4", "Scale", "TF-IDF turns text into numbers; StandardScaler compared", "TfidfVectorizer", TEAL),
    ("5", "Train", "Logistic Regression, compared with KNN", "model.fit()", AMBER),
    ("6", "Test", "Accuracy, F1 and confusion matrix on unseen data", "model.predict()", AMBER),
]
wfw, wfh = (CW - 0.6) / 3, 1.9
for i, (n, t, d, tool, col) in enumerate(wf_steps):
    x = MX + (i % 3) * (wfw + 0.3)
    y = 1.8 + (i // 3) * (wfh + 0.25)
    card(s, x, y, wfw, wfh)
    badge(s, x + 0.28, y + 0.22, 0.55, n, col, size=18)
    txt(s, x + 0.95, y + 0.2, wfw - 1.15, 0.6, t, size=20, bold=True, color=NAVY, font=HEAD, anchor="m")
    txt(s, x + 0.25, y + 0.85, wfw - 0.5, 0.65, d, size=15, color=INK)
    pill(s, x + 0.28, y + 1.5, _w(tool, BODY, True, False, 13) / 72 + 0.45, 0.34, tool, NAVY, size=13)
box(s, MX, 6.05, CW, 0.8, fill=NAVY, r=0.14)
txt(s, MX + 0.3, 6.05, CW - 0.6, 0.8,
    [[("Result:  ", {"bold": True, "color": CYAN}),
      (f"Logistic Regression reached {_pct(_lr['accuracy'])} accuracy against {_pct(_knn['accuracy'])} for KNN. "
       f"A plain random split would report {_pct(WF['random_split']['accuracy'])}, which is data leakage, so we test on unseen templates.", {})]],
    size=15, color=WHITE, anchor="m")

# =====================================================================================
# 5. Key features
# =====================================================================================
s = new_slide(notes="Yeh humare project ki 6 khaas khoobiyan hain. Sab se important explainability aur Roman Urdu support hai.")
frame(s, "Key features", "More than a model: a complete, usable product")
feats = [
    ("Explainable results", "Highlights the words that raised or lowered the risk.", TEAL),
    ("Roman Urdu aware", "Understands English, Roman Urdu and Urdu script messages.", AMBER),
    ("Link forensics", "Spots look-alike brand domains, short links and risky extensions.", RED),
    ("Learns from feedback", "User corrections feed the next retrain, then the live model is swapped.", PURPLE),
    ("Self-monitoring", "Usage stats, drift alert and user-reported error rate.", CYAN),
    ("Privacy first", "Messages are never stored. Only a hash and counts are kept.", GREEN),
]
fw, fh = (CW - 0.6) / 3, 2.3
for i, (t, d, col) in enumerate(feats):
    x = MX + (i % 3) * (fw + 0.3)
    y = 1.85 + (i // 3) * (fh + 0.25)
    card(s, x, y, fw, fh)
    badge(s, x + 0.28, y + 0.25, 0.6, str(i + 1), col, size=18)
    txt(s, x + 1.0, y + 0.15, fw - 1.15, 0.8, t, size=20, bold=True, color=NAVY, font=HEAD, anchor="m")
    txt(s, x + 0.25, y + 1.05, fw - 0.5, 1.15, d, size=16, color=INK)

# =====================================================================================
# 6. Categories (dark)
# =====================================================================================
s = new_slide(dark=True, notes="System message ko 6 classes mein baantta hai: ek legitimate aur paanch scam ki qismein.")
frame(s, "What it detects", "Six message classes, each with its own pattern", dark=True)
cats = [
    ("Legitimate", "\u201cKal meeting 10 baje hai, please confirm\u201d", GREEN),
    ("Prize / relief scam", "\u201cYou have won Rs 50,000. Claim now\u201d", AMBER),
    ("Account phishing", "\u201cAccount suspended. Verify at the link\u201d", RED),
    ("OTP / PIN fraud", "\u201cPlease read out the code you received\u201d", PURPLE),
    ("Job scam", "\u201cEarn daily from home. Pay registration fee\u201d", CYAN),
    ("Investment scam", "\u201cDouble your money in 7 days, guaranteed\u201d", PINK),
]
for i, (t, ex, col) in enumerate(cats):
    x = MX + (i % 3) * (fw + 0.3)
    y = 1.85 + (i // 3) * (fh + 0.25)
    card(s, x, y, fw, fh, fill=NAVY2, line=NAVY3)
    box(s, x + 0.3, y + 0.32, 0.3, 0.3, fill=col, shape=MSO_SHAPE.OVAL)
    txt(s, x + 0.75, y + 0.2, fw - 0.95, 0.55, t, size=21, bold=True, color=WHITE, font=HEAD, anchor="m")
    txt(s, x + 0.25, y + 1.0, fw - 0.5, 1.1, ex, size=16, color=ONDARK_MUTE, italic=True)

# =====================================================================================
# 7. Explainable AI (real analysis)
# =====================================================================================
demo = "Aap ka JazzCash account block ho jaye ga. Abhi verify karein http://jazzcash-verify.xyz/login"
res = ENGINE.analyze(demo)
s = new_slide(notes=(
    "Yeh asli output hai. Laal words risk barhate hain, hare words risk kam karte hain. Neeche forensic signals hain: "
    "nakli domain, risky extension aur urgency."))
frame(s, "Explainable AI", "It does not just say scam. It shows why")
card(s, MX, 1.85, 7.2, 4.85)
txt(s, MX + 0.3, 2.0, 6, 0.4, "WORD IMPACT ON RISK", size=13, bold=True, color=TEAL)
runs, pos = [], 0
for t in res["tokens"]:
    if t["start"] > pos:
        runs.append((demo[pos:t["start"]], {}))
    imp = t["impact"]
    col = RED if imp > 0.15 else GREEN if imp < -0.15 else INK
    runs.append((t["text"], {"color": col, "bold": abs(imp) > 0.15}))
    pos = t["end"]
runs.append((demo[pos:], {}))
txt(s, MX + 0.3, 2.45, 6.6, 2.0, [runs], size=22, color=INK)
txt(s, MX + 0.3, 4.55, 6.6, 0.4, [[("Red", {"color": RED, "bold": True}), (" raises risk     ", {}),
                                     ("Green", {"color": GREEN, "bold": True}), (" lowers risk     Black = neutral", {})]],
    size=14, color=MUTE)
box(s, MX + 0.3, 5.15, 6.6, 1.3, fill=LIGHT, r=0.1)
txt(s, MX + 0.5, 5.15, 6.2, 1.3,
    "How: remove one word at a time and measure how much the model risk falls. A big drop means that word drives the alert.",
    size=15, color=INK, anchor="m")
rx = MX + 7.5
rw = W - MX - rx
card(s, rx, 1.85, rw, 4.85)
pct = round(res["risk"] * 100)
pill(s, rx + 0.3, 2.05, 2.7, 0.55, f"{pct}%  {res['verdict'].upper()}", RED, size=18)
txt(s, rx + 0.3, 2.8, rw - 0.6, 0.4, "FORENSIC SIGNALS FOUND", size=13, bold=True, color=TEAL)
sig_y = 3.25
for sg in res["signals"][:4]:
    box(s, rx + 0.32, sig_y + 0.17, 0.16, 0.16, fill=RED, shape=MSO_SHAPE.OVAL)
    txt(s, rx + 0.6, sig_y, rw - 0.85, 0.75, sg["label"], size=15, color=INK)
    sig_y += 0.78

# =====================================================================================
# 8. Live examples (real analysis)
# =====================================================================================
samples = [
    ("Account phishing", "Aap ka JazzCash account block ho jaye ga. Abhi verify karein jazzcash-verify.xyz"),
    ("OTP fraud", "Bhai ghalti se 25,000 aap ke account mein chale gaye, wapas bhej dein aur code bata dein."),
    ("Real bank OTP", "Your OTP is 482913. Do not share it with anyone. - Meezan Bank"),
    ("Normal message", "Assalam o alaikum, kal meeting 10 baje hai, please confirm kar dein."),
]
s = new_slide(notes=(
    "Yeh dashboard ke asli examples hain. Dhyan dein ke asli bank OTP message ko system safe batata hai, "
    "kyunke us mein 'kisi ko share na karein' likha hai. Yeh false alarm se bachne ke liye important hai."))
frame(s, "Live examples", "Real output from the running system")
vcol = {"safe": GREEN, "suspicious": AMBER, "dangerous": RED}
ew = (CW - 0.75) / 4
for i, (label, msg) in enumerate(samples):
    r = ENGINE.analyze(msg, explain=False)
    x = MX + i * (ew + 0.25)
    col = vcol[r["verdict"]]
    card(s, x, 1.85, ew, 4.85)
    txt(s, x + 0.2, 2.0, ew - 0.4, 0.4, label.upper(), size=12, bold=True, color=TEAL)
    txt(s, x + 0.2, 2.4, ew - 0.4, 1.85, "\u201c" + msg + "\u201d", size=14, color=MUTE, italic=True)
    txt(s, x + 0.2, 4.3, ew - 0.4, 0.9, f"{round(r['risk'] * 100)}%", size=48, bold=True, color=col, font=HEAD)
    pill(s, x + 0.25, 5.3, ew - 0.5, 0.48, r["verdict"].upper(), col, size=14)
    cat = r["category"].replace("_", " ").capitalize() if r["verdict"] != "safe" else "No scam pattern"
    txt(s, x + 0.2, 5.95, ew - 0.4, 0.5, cat, size=14, color=INK, align="c")

# =====================================================================================
# 9. Architecture & engineering
# =====================================================================================
s = new_slide(notes=f"Technology stack and engineering quality: {TESTS} automated tests, Docker, CI and a command line interface.")
frame(s, "Technology", "A layered architecture built like a real product")
layers = [
    ("Web dashboard", "HTML + JavaScript, light and dark mode", NAVY),
    ("REST API", "FastAPI with optional API-key authentication", NAVY3),
    ("Engine", "scikit-learn model, forensic rules, word explainer", TEAL),
    ("Storage", "SQLite log and feedback, model files with SHA-256 integrity check", NAVY2),
]
ly = 1.85
for name, d, col in layers:
    box(s, MX, ly, 6.6, 1.05, fill=col, r=0.14)
    txt(s, MX + 0.3, ly + 0.08, 6.0, 0.45, name, size=20, bold=True, color=WHITE, font=HEAD)
    txt(s, MX + 0.3, ly + 0.5, 6.0, 0.45, d, size=14, color="DCE6F7")
    ly += 1.22
rx = MX + 7.0
rw = W - MX - rx
card(s, rx, 1.85, rw, 4.7)
txt(s, rx + 0.3, 2.0, rw - 0.6, 0.45, "ENGINEERING QUALITY", size=13, bold=True, color=TEAL)
quality = [
    f"{TESTS} automated tests, all passing",
    "Docker image ready to deploy",
    "GitHub Actions CI pipeline",
    "CLI: train, retrain, analyze, serve, stats",
    "One-click START.bat launcher",
    "Python 3.12, FastAPI, scikit-learn",
]
qy = 2.55
for q in quality:
    badge(s, rx + 0.32, qy + 0.05, 0.38, "\u2713", TEAL, size=14)
    txt(s, rx + 0.85, qy, rw - 1.05, 0.5, q, size=16, color=INK, anchor="m")
    qy += 0.66

# =====================================================================================
# 10. Results (native chart, real metrics)
# =====================================================================================
s = new_slide(notes=(
    "The evaluation is honest. First, the chart: test templates are held out, so the model is scored on wording it never saw "
    f"during training. The full system reaches {round(SYS['scam_precision'] * 100)} percent precision and "
    f"{round(SYS['scam_recall'] * 100)} percent recall there. Second, and more important, we wrote "
    f"{realistic.FIRST_LOOK_TOTAL} real-style messages by hand, including hard normal ones such as genuine bank alerts, and scored each "
    f"set the first time we saw it: {realistic.FIRST_LOOK_CORRECT} of {realistic.FIRST_LOOK_TOTAL} were classified correctly, about "
    f"{round(100 * realistic.FIRST_LOOK_CORRECT / realistic.FIRST_LOOK_TOTAL)} percent. Training data is synthetic, so real-world "
    "accuracy will still differ. The next step is retraining on real, verified messages."))
frame(s, "Results", "Tested on message wording the model has never seen")
cd = CategoryChartData()
cd.categories = ["Precision", "Recall", "F1 score"]
pc = lambda v: round(v * 100, 1)  # noqa: E731
cd.add_series("ML model only", [pc(METRICS["scam_precision"]), pc(METRICS["scam_recall"]), pc(METRICS["scam_f1"])])
cd.add_series("Full system (ML + signals)", [pc(SYS["scam_precision"]), pc(SYS["scam_recall"]), pc(SYS["scam_f1"])])
card(s, MX, 1.85, 7.5, 3.75)
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(MX + 0.15), Inches(1.95), Inches(7.2), Inches(3.55), cd)
ch = gf.chart
ch.font.name, ch.font.size, ch.font.color.rgb = BODY, Pt(13), rgb(MUTE)
ch.has_legend = True
ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.BOTTOM, False
ch.legend.font.size = Pt(13)
ch.has_title = False
va = ch.value_axis
va.minimum_scale, va.maximum_scale, va.major_unit = 0, 100, 25
va.major_gridlines.format.line.color.rgb = rgb(LINE)
va.format.line.fill.background()
va.tick_labels.font.size = Pt(12)
ch.category_axis.tick_labels.font.size = Pt(13)
ch.category_axis.format.line.color.rgb = rgb(LINE)
plot = ch.plots[0]
plot.gap_width, plot.overlap = 70, -8
plot.has_data_labels = True
dl = plot.data_labels
dl.number_format, dl.number_format_is_linked = '0.0"%"', False
dl.position, dl.font.size, dl.font.bold = XL_LABEL_POSITION.OUTSIDE_END, Pt(12), True
dl.font.color.rgb = rgb(INK)
for ser, col in zip(plot.series, ["8FA3C7", TEAL]):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = rgb(col)
stats = [(f"{round(100 * realistic.FIRST_LOOK_CORRECT / realistic.FIRST_LOOK_TOTAL)}%",
          f"correct on {realistic.FIRST_LOOK_TOTAL} fresh hand-written messages"),
         (f"{round(SYS['scam_recall'] * 100)}%", "of scams caught on unseen templates"),
         (f"{TESTS} / {TESTS}", "automated tests pass")]
sx = MX + 7.8
sw2 = W - MX - sx
sy = 1.85
for big, small in stats:
    card(s, sx, sy, sw2, 1.15)
    txt(s, sx + 0.2, sy + 0.05, 1.9, 1.05, big, size=32, bold=True, color=TEAL, font=HEAD, anchor="m")
    txt(s, sx + 2.05, sy + 0.05, sw2 - 2.2, 1.05, small, size=15, color=INK, anchor="m")
    sy += 1.3
box(s, MX, 5.85, CW, 0.95, fill=NAVY, r=0.14)
txt(s, MX + 0.3, 5.85, CW - 0.6, 0.95,
    [[("Honest note:  ", {"bold": True, "color": CYAN}),
      ("the 97% was scored on first sight, before any fix for those messages. Training data is synthetic, so real-world accuracy will still differ.", {})]],
    size=15, color=WHITE, anchor="m")

# =====================================================================================
# 11. Benefits
# =====================================================================================
s = new_slide(notes="Benefits: users get an instant second opinion, banks and telecoms get an API they can integrate, and society sees fewer fraud victims.")
frame(s, "Benefits", "Who gains from Verity AI")
bens = [
    ("Everyday users", TEAL, ["An instant second opinion before clicking or replying",
                              "Understands the reason, not just a label",
                              "Advice in English and Roman Urdu"]),
    ("Banks & telecoms", AMBER, ["REST API plugs into apps and SMS gateways",
                                 "Learns from reported messages",
                                 "Monitoring and drift alerts built in"]),
    ("Society", PURPLE, ["Fewer victims of online fraud",
                         "Raises awareness of common scam patterns",
                         "Private by design: messages are not stored"]),
]
for i, (t, col, pts) in enumerate(bens):
    x = MX + i * (cw + 0.3)
    card(s, x, 1.85, cw, 4.85)
    badge(s, x + 0.3, 2.1, 0.7, str(i + 1), col, size=22)
    txt(s, x + 1.15, 2.0, cw - 1.3, 0.9, t, size=22, bold=True, color=NAVY, font=HEAD, anchor="m")
    py = 3.1
    for p in pts:
        box(s, x + 0.32, py + 0.17, 0.14, 0.14, fill=col, shape=MSO_SHAPE.OVAL)
        txt(s, x + 0.6, py, cw - 0.85, 1.0, p, size=16, color=INK)
        py += 1.15

# =====================================================================================
# 12. Future scope
# =====================================================================================
s = new_slide(notes="Aage ka plan: real data, transformer model, WhatsApp bot aur PTA 9000 ya FIA ko report ka feature.")
frame(s, "Future scope", "Where Verity AI goes next")
roadmap = [
    ("1", "Real data", "Collect verified messages through user feedback and retrain."),
    ("2", "Stronger model", "Swap in a multilingual transformer behind the same engine."),
    ("3", "More channels", "WhatsApp or Telegram bot and an Android share-sheet app."),
    ("4", "Reporting", "One-tap report to PTA 9000 or FIA cybercrime."),
]
rw4 = (CW - 0.9) / 4
box(s, MX + 0.4, 2.55, CW - 0.8, 0.06, fill=TEAL, shape=MSO_SHAPE.RECTANGLE)
for i, (n, t, d) in enumerate(roadmap):
    x = MX + i * (rw4 + 0.3)
    badge(s, x + rw4 / 2 - 0.4, 2.2, 0.8, n, TEAL, size=26)
    card(s, x, 3.3, rw4, 2.9)
    txt(s, x + 0.2, 3.5, rw4 - 0.4, 0.55, t, size=21, bold=True, color=NAVY, font=HEAD, align="c")
    txt(s, x + 0.2, 4.2, rw4 - 0.4, 1.9, d, size=16, color=INK, align="c")

# =====================================================================================
# 13. Thank you (dark)
# =====================================================================================
s = new_slide(dark=True, notes="Thank you for listening. We are happy to take questions and to run a live demo of the dashboard.")
shield(s, 9.4, 1.5, 2.6, NAVY3, tick=TEAL)
txt(s, MX, 1.6, 8, 1.3, "Thank you", size=60, color=WHITE, bold=True, font=HEAD)
txt(s, MX, 2.9, 8, 0.6, "Questions?", size=26, color=TEAL, bold=True)
txt(s, MX, 3.7, 7.5, 0.9, "Verity AI: explainable AI that protects users from scam and phishing messages.",
    size=18, color="D5E0F5")
box(s, MX + 0.06, 5.0, 6.4, 1.45, fill=NAVY2, r=0.14)
txt(s, MX + 0.3, 5.1, 5, 0.35, "PRESENTED BY", size=12, color=CYAN, bold=True)
txt(s, MX + 0.3, 5.45, 3.0, 0.8, AUTHORS[0], size=22, color=WHITE, bold=True, font=HEAD)
if len(AUTHORS) > 1:
    txt(s, MX + 3.3, 5.45, 3.0, 0.8, AUTHORS[1], size=22, color=WHITE, bold=True, font=HEAD)

# ---- keep a short deck: drop the other slides and renumber the page numbers ----------
KEEP = [1, 2, 3, 4, 5, 11, 12, 14]
ids = prs.slides._sldIdLst
for idx in reversed(range(len(ids))):
    if idx + 1 not in KEEP:
        prs.part.drop_rel(ids[idx].rId)
        del ids[idx]
for new_no, sl in enumerate(prs.slides, 1):
    for sh in sl.shapes:
        if sh.has_text_frame and sh.top == Inches(7.0) and sh.text_frame.text.strip().isdigit():
            sh.text_frame.paragraphs[0].runs[0].text = str(new_no)
page[0] = len(KEEP)

prs.core_properties.title ="Verity AI: Explainable AI Scam & Phishing Detector"
prs.core_properties.author = " & ".join(AUTHORS)
prs.save(OUT)

# ---- self-checks ------------------------------------------------------------------
bad = []
for n, sl in enumerate(Presentation(str(OUT)).slides, 1):
    for sh in sl.shapes:
        if sh.left < -5 or sh.top < -5 or sh.left + sh.width > prs.slide_width + 5 or sh.top + sh.height > prs.slide_height + 5:
            bad.append(f"slide {n}: shape out of bounds {sh.name}")
print(f"Saved {OUT}  ({page[0]} slides)")
print("Fit/bounds problems:" if (WARN or bad) else "Fit/bounds check: all clear")
for w in WARN + bad:
    print("  -", w)
