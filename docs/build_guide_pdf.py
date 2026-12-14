"""Builds the Roman Urdu guide (PDF) that explains Verity AI in simple words.

Run from the project folder:   python docs/build_guide_pdf.py
Every number comes from the real trained model and the real six-step workflow run.
"""
from __future__ import annotations

import re
import sys
import warnings
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from verity import model as modelmod  # noqa: E402
from verity import realistic  # noqa: E402
from verity import workflow  # noqa: E402
from verity.engine import Engine  # noqa: E402

OUT = ROOT.parent / "Verity_Guide_Roman_Urdu.pdf"
NAVY, TEAL = colors.HexColor("#0B1B3A"), colors.HexColor("#0D9488")
INK, MUTE = colors.HexColor("#1B2438"), colors.HexColor("#5B6B84")
LINE, SOFT = colors.HexColor("#DDE4EF"), colors.HexColor("#F3F6FB")

# ---- real numbers ---------------------------------------------------------------
model_dir = ROOT / "verity_data" / "model"
pipe, meta = modelmod.ensure_model(model_dir)
ENGINE = Engine(pipe, meta)
MSG = "Aap ka JazzCash account block ho jaye ga. Abhi verify karein http://jazzcash-verify.xyz/login"
R = ENGINE.analyze(MSG)
SYS, ML = meta["metrics"]["system"], meta["metrics"]
TESTS = len(re.findall(r"def test_", (ROOT / "tests" / "test_verity.py").read_text(encoding="utf-8")))
WF = workflow.run()
_by = {(r["model"], r["features"]): r for r in WF["results"]}
LR = _by[("Logistic Regression", "TF-IDF")]
LRS = _by[("Logistic Regression", "TF-IDF + StandardScaler")]
KNN = _by[("KNN (k=5, cosine)", "TF-IDF")]
BASE = _by[("Baseline (most frequent class)", "TF-IDF")]
RAND = WF["random_split"]
pc = lambda v: f"{v * 100:.0f}%"  # noqa: E731


def S(name, **kw):
    base = dict(fontName="Helvetica", fontSize=10, leading=14.5, textColor=INK, alignment=TA_LEFT)
    base.update(kw)
    return ParagraphStyle(name, **base)


H1 = S("H1", fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=NAVY, spaceBefore=4, spaceAfter=6)
H2 = S("H2", fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=TEAL, spaceBefore=9, spaceAfter=3)
BODY = S("Body", spaceAfter=5)
SMALL = S("Small", fontSize=8.5, leading=12, textColor=MUTE)
CELL, CELLB = S("Cell", fontSize=9, leading=12.5), S("CellB", fontSize=9, leading=12.5, fontName="Helvetica-Bold", textColor=NAVY)
BUL = S("Bul", leftIndent=12, bulletIndent=2, spaceAfter=2.5)
CODE = S("Code", fontName="Courier", fontSize=8.8, leading=12, textColor=NAVY, backColor=SOFT,
         borderPadding=(5, 6, 5, 6), spaceBefore=3, spaceAfter=8)
QUOTE = S("Quote", fontName="Helvetica-Oblique", fontSize=10.5, leading=15, textColor=NAVY, backColor=SOFT,
          borderPadding=(7, 8, 7, 8), spaceBefore=6, spaceAfter=10)


def P(t, st=BODY):
    return Paragraph(t, st)


def bullets(items):
    return [Paragraph(t, BUL, bulletText="•") for t in items]


def table(rows, widths):
    data = [[Paragraph(c, CELLB if i == 0 else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.5, LINE),
                           ("BACKGROUND", (0, 0), (-1, 0), SOFT), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 6),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 6)]))
    return t


def pipeline(width=495):
    d = Drawing(width, 118)

    def box(x, y, w, h, title, sub, fill):
        d.add(Rect(x, y, w, h, rx=6, ry=6, fillColor=fill, strokeColor=None))
        d.add(String(x + w / 2, y + h - 17, title, fontName="Helvetica-Bold", fontSize=9.5, fillColor=colors.white, textAnchor="middle"))
        for i, line in enumerate(sub):
            d.add(String(x + w / 2, y + h - 31 - i * 11, line, fontName="Helvetica", fontSize=7.8,
                         fillColor=colors.HexColor("#DCE6F7"), textAnchor="middle"))

    def arrow(x1, y, x2):
        d.add(Line(x1, y, x2 - 5, y, strokeColor=MUTE, strokeWidth=1.2))
        d.add(Polygon([x2, y, x2 - 6, y + 3.5, x2 - 6, y - 3.5], fillColor=MUTE, strokeColor=None))

    box(0, 34, 70, 50, "Message", ["SMS ya WhatsApp", "3 zubanein"], NAVY)
    arrow(70, 59, 92)
    box(92, 66, 150, 46, "1. Text AI (NLP)", ["TF-IDF numbers +", "Logistic Regression"], colors.HexColor("#13294F"))
    box(92, 6, 150, 46, "2. Forensic rules", ["link, brand, OTP,", "fee, jaldi ka dabao"], colors.HexColor("#13294F"))
    arrow(242, 89, 266); arrow(242, 29, 266)
    d.add(Line(266, 29, 266, 89, strokeColor=MUTE, strokeWidth=1.2))
    arrow(266, 59, 290)
    box(290, 34, 92, 50, "3. Risk fusion", ["noisy-OR", "score 0 se 100%"], TEAL)
    arrow(382, 59, 406)
    box(406, 34, 89, 50, "4. Result", ["verdict, qism,", "words ka highlight"], NAVY)
    return d


def stripe(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, A4[1] - 12 * mm, A4[0], 12 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(20 * mm, A4[1] - 8 * mm, "Verity AI")
    canvas.setFont("Helvetica", 8.5)
    canvas.drawRightString(A4[0] - 20 * mm, A4[1] - 8 * mm, "Samajhne ki guide (Roman Urdu)")
    canvas.setFillColor(MUTE)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(20 * mm, 10 * mm, "github.com/Sachal06/verity-ai")
    canvas.drawRightString(A4[0] - 20 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


W = A4[0] - 40 * mm
story = []

# ======================= Page 1: kya hai =======================================
story += [Spacer(1, 4),
          P("Verity AI ko samjhein", S("T", fontName="Helvetica-Bold", fontSize=25, leading=29, textColor=NAVY)),
          P("Roman Urdu mein asaan guide: project kya hai, kaise kaam karta hai, aur viva mein kya bolna hai",
            S("Sub", fontSize=12, leading=16, textColor=MUTE, spaceAfter=10)),
          P("Yeh project kya hai?", H1),
          P("<b>Verity AI</b> ek aisa AI system hai jo kisi bhi SMS ya WhatsApp message ko parh kar batata hai ke wo "
            "<b>Safe, Suspicious ya Dangerous</b> hai. Sab se khaas baat yeh hai ke wo <b>wajah bhi batata hai</b>: kaun se "
            "words aur kaun se technical nishan us message ko khatarnak bana rahe hain."),
          P("Yeh kyun banaya?", H2),
          P("Pakistan mein roz fake Easypaisa, JazzCash, BISP, NADRA aur bank ke messages aate hain. Aam spam filters zyada tar "
            "English ke liye bane hote hain, jabke yeh scams aksar <b>Roman Urdu</b> mein hote hain (Urdu, English huroof mein "
            "likhi hui, jis ki koi fixed spelling nahi). Verity AI isi kami ko pura karta hai."),
          P("User ko kya milta hai?", H2)]
story += bullets([
    "<b>Verdict</b> (Safe / Suspicious / Dangerous) aur 0 se 100% tak <b>risk score</b>.",
    "<b>Scam ki qism:</b> prize scam, account phishing, OTP fraud, job scam, investment scam (ya legitimate).",
    "<b>Highlighted words:</b> laal wale words risk barhate hain, hare wale kam karte hain.",
    "<b>Technical nishan</b>, jaise nakli brand wala link.",
    "<b>Salah</b> English aur Roman Urdu mein, ke ab kya karna chahiye."])
story += [P("Poori tasveer", H2), pipeline(), Spacer(1, 4),
          P("Har message ko do alag detector dekhte hain: ek <b>text AI</b> jo examples se seekha hai, aur <b>forensic rules</b> jo "
            "link aur brand ke naam jaisi cheezein check karte hain. Dono ki raaye mil kar ek score banti hai.", SMALL)]

# ======================= Page 2: kaise kaam karta hai ============================
story += [PageBreak(), P("Kaam kaise karta hai, step by step", H1),
          P("Step 1: Text saaf karna", H2),
          P("Message ko chhote huroof mein kiya jata hai aur har digit 0 ban jata hai, taake <font face='Courier'>Rs 50,000</font> aur "
            "<font face='Courier'>Rs 25,000</font> ek jaise dikhein. Model ko <i>pattern</i> seekhna hai, khaas number nahi."),
          P("Step 2: Words ko numbers banana (yeh NLP hai)", H2),
          P("Computer words nahi samajhta, sirf numbers. <b>NLP</b> (Natural Language Processing) text ko numbers mein badalne ka "
            "tareeqa hai. Humne <b>TF-IDF</b> use kiya:")]
story += bullets([
    "<b>TF:</b> ek word is message mein kitni baar aaya.",
    "<b>IDF:</b> wo word poore dataset mein kitna <i>kam</i> milta hai. Aam words (<i>ka, hai</i>) ka wazan kam, aur khaas words "
    "(<i>verify, block</i>) ka zyada.",
    "<b>Word n-grams (1 se 2 words):</b> poore phrases pakadte hain, jaise <i>account block</i>.",
    "<b>Character n-grams (3 se 5 huroof):</b> words ke tukde pakadte hain, taake <i>verify, verifi, veriffy</i> ek jaise lagein. "
    "Roman Urdu mein spelling fixed nahi hoti, is liye yeh bohat zaroori hai."])
story += [P("Step 3: Classifier (machine learning)", H2),
          P("<b>Logistic Regression</b> ne hazaron example messages se seekha. Har class ke liye har feature ko ek wazan milta hai "
            "(jaise <i>verify</i> phishing ki taraf dhakelta hai, <i>meeting</i> legitimate ki taraf). Wazan jod kar probability banti hai. "
            "Yeh tez hai, aur ise samajhna aur check karna asaan hai."),
          P("Step 4: Forensic rules (jo AI nahi dekh sakta)", H2),
          table([["Rule", "Misaal", "Taqat"],
                 ["Nakli brand link", "<font face='Courier'>jazzcash-verify.xyz</font> JazzCash ki nakal karta hai", "55%"],
                 ["OTP / PIN maangna", "\"jo code aya hai wo bata dein\"", "45%"],
                 ["Pehle fee maangna", "\"pehle registration fee dein\"", "40%"],
                 ["Guaranteed munafa", "\"paisa double, koi risk nahi\"", "30%"],
                 ["Short link", "<font face='Courier'>bit.ly/...</font> asli manzil chupata hai", "30%"],
                 ["Khatarnak domain", "<font face='Courier'>.xyz  .top  .click</font>", "25%"]],
                [W * 0.27, W * 0.55, W * 0.18]),
          P("Rules samajhdar hain: <i>\"Kisi ko OTP na batayein\"</i> ek warning hai, request nahi, isliye ise ignore kiya jata hai.", SMALL),
          P("Step 5: Dono ki raaye jodna", H2),
          P("Dono scores <b>noisy-OR</b> formula se jurte hain. Har laal jhanda message ke safe hone ka chance kam kar deta hai:"),
          P("risk = 1 - (1 - ML risk) x (1 - jhanda 1) x (1 - jhanda 2) x ...", CODE),
          P("35% se kam <b>Safe</b>, 35% se 70% <b>Suspicious</b>, aur 70% ya zyada <b>Dangerous</b>.")]

# ======================= Page 3: asli example + explainability =====================
sig_rows = [[s["label"], f"{round(s['weight'] * 100)}%"] for s in R["signals"]]
top_up = sorted([t for t in R["tokens"] if t["impact"] > 0.15], key=lambda t: -t["impact"])[:5]
top_dn = sorted([t for t in R["tokens"] if t["impact"] < -0.15], key=lambda t: t["impact"])[:3]
story += [PageBreak(), P("Ek asli example, shuru se aakhir tak", H1),
          P("Yeh trained model ka asli output hai.", SMALL), P(f"“{MSG}”", QUOTE),
          table([["Marhala", "Kya hua", "Natija"],
                 ["Zubaan", "Zyada tar Roman Urdu words (<i>ka, ho, abhi, karein</i>)", R["language"].replace("-", " ").title()],
                 ["Text AI", "<i>block, verify, account</i> jaise words phishing se milte hain", f"{R['ml_risk'] * 100:.1f}% risk"],
                 ["Forensic rules", "; ".join(f"{a} ({b})" for a, b in sig_rows) or "koi nahi", f"{len(sig_rows)} jhande"],
                 ["Fusion", "Text AI aur rules ka noisy-OR", f"{R['risk'] * 100:.1f}% risk"],
                 ["Verdict", "70% ya zyada matlab Dangerous", f"<b>{R['verdict'].upper()}</b> ({R['category'].replace('_', ' ')})"]],
                [W * 0.17, W * 0.6, W * 0.23]),
          Spacer(1, 6), P("Wajah kaise nikalti hai (explainability)", H2),
          P("Verdict ke baad Verity AI <b>ek ek word hata kar</b> model se dobara poochta hai. Agar kisi word ke bagair khatre ka score "
            "bohat gir jaye, to wo word important tha. Is tareeqe ko <b>occlusion</b> kehte hain. Hum farq <i>log-odds</i> mein napte hain, "
            "kyunke jo model 99.9% sure ho, us ki probability ek word hatane se bohat kam hilti hai, lekin log-odds phir bhi bata dete hain "
            "ke kaun sa word zaroori hai."),
          P("Is message mein:", BODY)]
story += bullets([
    "<b>Risk barhane wale:</b> " + ", ".join(f"<i>{t['text'].strip('.,')[:28]}</i>" for t in top_up),
    "<b>Risk kam karne wale:</b> " + (", ".join(f"<i>{t['text'].strip('.,')}</i>" for t in top_dn) or "koi nahi")])
story += [P("Khud try karein", H2),
          P("pip install -r requirements.txt<br/>python -m verity train<br/>"
            "python -m verity analyze \"Aap ka account block ho jaye ga\" --explain", CODE),
          P("Dashboard ke liye <font face='Courier'>python -m verity serve</font> chalayen aur "
            "<font face='Courier'>http://localhost:8000</font> kholein. Windows par <font face='Courier'>START.bat</font> par "
            "double-click bhi kaafi hai.", BODY)]

# ======================= Page 4: sir ke 6 steps + KNN ===============================
story += [PageBreak(), P("Sir ke 6 steps aur KNN ka comparison", H1),
          P("Har ML project in 6 standard steps mein banta hai. Humne bhi yehi follow kiye, aur har step code mein alag dikhaya hai "
            "(<font face='Courier'>python -m verity workflow</font>).", BODY),
          table([["Step", "Seedhi baat", "Hamare project mein", "Tool"],
                 ["1. Get data", "Examples ka table", f"{WF['rows']:,} messages ka table (message, label, split)", "pandas, CSV"],
                 ["2. Pick X and y", "X jo model dekhe, y jo bataye", "X = message ka text, y = 6 qismon mein se ek", "X, y"],
                 ["3. Split", "Seekhne aur imtihan ke do hisse", f"Train {WF['n_train']}, test {WF['n_test']} (test ke templates alag)", "train_test_split"],
                 ["4. Scale", "Sab cheezein ek paimane par", "TF-IDF se text numbers bana; StandardScaler bhi try kiya", "TfidfVectorizer"],
                 ["5. Train", "Model ko seekhne do", "Logistic Regression, KNN aur baseline train kiye", "fit()"],
                 ["6. Test", "Unseen data par score", "Accuracy, F1, confusion matrix", "predict()"]],
                [W * 0.15, W * 0.22, W * 0.45, W * 0.18]),
          Spacer(1, 6), P("Models ka muqabla (unseen templates par)", H2),
          table([["Model", "Accuracy", "Scam F1", f"Galtiyan ({WF['n_real']} asli jaise messages)"],
                 ["Baseline (sab ko ek hi class kehna)", pc(BASE["accuracy"]), f"{BASE['scam_f1']:.2f}", "-"],
                 ["KNN (K=5)", pc(KNN["accuracy"]), f"{KNN['scam_f1']:.2f}", str(KNN.get("real_errors", "-"))],
                 ["<b>Logistic Regression (chuna gaya)</b>", f"<b>{pc(LR['accuracy'])}</b>", f"<b>{LR['scam_f1']:.2f}</b>",
                  f"<b>{LR['real_errors']}</b>"],
                 ["Logistic Regression + StandardScaler", pc(LRS["accuracy"]), f"{LRS['scam_f1']:.2f}", str(LRS["real_errors"])],
                 ["Logistic Regression, aam random split", pc(RAND["accuracy"]), f"{RAND['scam_f1']:.2f}", "-"]],
                [W * 0.46, W * 0.14, W * 0.14, W * 0.26]),
          P("KNN kya hai?", H2),
          P("KNN ka matlab <b>K-Nearest Neighbors</b>, yani \"sab se qareeb ke K padosi\". Naye mohalle mein aap apne 5 qareebi padosi "
            "dekhte hain: agar 4 shareef nikle, to jagah shareef hai. Isi tarah KNN naye message ke 5 sab se milte julte purane messages "
            "dhoondta hai, aur jis qism ke zyada hon, wahi qism de deta hai."),
          P("Is project mein <b>KNN main model nahi hai</b>, sirf comparison ke liye hai. Humne dekha ke KNN ki accuracy "
            f"{pc(KNN['accuracy'])} aur Logistic Regression ki {pc(LR['accuracy'])} hai, isliye Logistic Regression chuna. "
            "Wajah: text mein 10,000 se zyada features hote hain, aur itne features mein \"qareeb\" ka andaza kamzor ho jata hai."),
          P("Do aur khaas baatein", H2)]
story += bullets([
    f"<b>StandardScaler:</b> synthetic test par thoda behtar ({pc(LRS['accuracy'])} vs {pc(LR['accuracy'])}), lekin {WF['n_real']} hand-written asli jaise "
    f"messages par {LRS['real_errors']} galtiyan, jabke bina scaler ke {LR['real_errors']}. Isliye production mein nahi rakha: faisla us data par "
    "kiya jo product ko asal mein milega.",
    f"<b>Random split ka {pc(RAND['accuracy'])} jhoota hai:</b> same template train aur test dono mein aa jata hai (data leakage). "
    "Isliye humne test ke templates alag rakhe.",
    f"<b>Imandari ki baat:</b> Logistic Regression ko in {WF['n_real']} messages ko dekh kar behtar kiya gaya, KNN ko nahi, isliye "
    f"{LR['real_errors']} vs {KNN.get('real_errors', '-')} galtiyon ka muqabla LR ke haq mein thoda jhuka hua hai. Synthetic test par bhi LR ki accuracy "
    f"zyada hai ({pc(LR['accuracy'])} vs {pc(KNN['accuracy'])}), lekin KNN ka scam F1 thoda zyada hai ({KNN['scam_f1']:.2f} vs {LR['scam_f1']:.2f})."])

# ======================= Page 5: technology, results, viva ===========================
story += [PageBreak(), P("Technology, natije aur viva", H1), P("Kaun si technology kis kaam ke liye", H2),
          table([["Technology", "Kaam"],
                 ["Python 3.12", "Poora backend aur ML code"],
                 ["scikit-learn", "TF-IDF aur Logistic Regression (aur KNN comparison)"],
                 ["NumPy, pandas, joblib", "Numbers, data table, model save/load"],
                 ["FastAPI, Uvicorn, Pydantic", "REST API; har request ko validate karta hai"],
                 ["SQLite", "Counts aur user feedback ek chhoti file mein"],
                 ["HTML, CSS, JavaScript", "Dashboard (light/dark mode, mobile par bhi chalta hai)"],
                 ["Docker, GitHub Actions", f"Deployment aur har push par {TESTS} automatic tests"]],
                [W * 0.34, W * 0.66]),
          P("Seekhne ka loop aur safety", H2)]
story += bullets([
    "<b>Feedback loop:</b> user galat result ko correct karta hai, wo save hota hai, <i>retrain</i> use shamil karta hai, aur live model badal jata hai.",
    "<b>Privacy:</b> analyse kiye gaye messages save nahi hote, sirf hash aur counts. Text sirf tab rakha jata hai jab user khud correction bheje.",
    "<b>Security:</b> optional API key, input ki lambai ki hadd, aur model file ki integrity check (SHA-256)."])
story += [P("Natije (imandari se)", H2),
          P(f"<b>1. Synthetic test (templates alag):</b> poore system ka scam recall {pc(SYS['scam_recall'])} aur precision {pc(SYS['scam_precision'])}. "
            f"Chhe qismon ki accuracy {pc(ML['accuracy'])}."),
          P(f"<b>2. Hand-written asli jaise messages:</b> humne khud {realistic.FIRST_LOOK_TOTAL} naye messages likhe, jin mein mushkil normal messages bhi hain "
            "(asli bank alert, dost ka WiFi password poochna, ghar walon ka paise maangna). Har naya set <b>pehli dafa dekhte hi</b> napa gaya: "
            f"<b>{realistic.FIRST_LOOK_TOTAL} mein se {realistic.FIRST_LOOK_CORRECT} sahi, yani takreeban "
            f"{round(100 * realistic.FIRST_LOOK_CORRECT / realistic.FIRST_LOOK_TOTAL)}%</b>. Phir har galti dekh kar general tareeqe se theek ki gayi, "
            "jis ke baad system un sab par sahi hai. Lekin wo 100% <i>independent</i> nahi, kyunke fix unhi messages ko dekh kar kiye gaye."),
          P("<b>Limitation:</b> training data synthetic hai aur yeh chhota sample hai, isliye asli duniya mein accuracy kam ho sakti hai. "
            "Agla qadam asli, verified messages se retrain karna hai.")]
story += [P("Viva ke mumkin sawal", H2)]
qa = [
    ("Deep learning kyun nahi?", "Logistic Regression tez hai, kam data chahiye, aur samajhna asaan hai. Transformer roadmap mein hai."),
    ("Rules aur AI dono kyun?", "AI patterns seekhta hai lekin domain verify nahi kar sakta; rules naye alfaz nahi seekh sakte. Dono mil kar poora kaam karte hain."),
    ("KNN kyun nahi chuna?", f"Data se dekha: KNN {pc(KNN['accuracy'])}, Logistic Regression {pc(LR['accuracy'])}. Text ke hazaron features mein KNN kamzor hai."),
    ("Normal baat-cheet ko scam kyun nahi kehta?", "Training mein normal messages ki bohat variety rakhi (ghar, dost, asli bank alert, OTP ki warning), aur rules context dekhte hain: "
     "dost se WiFi password poochna normal hai, lekin bank ka naam ho to khatarnak."),
    ("Accuracy asli duniya mein kitni hogi?", f"{realistic.FIRST_LOOK_TOTAL} naye hand-written messages par pehli nazar mein "
     f"{round(100 * realistic.FIRST_LOOK_CORRECT / realistic.FIRST_LOOK_TOTAL)}% mila. Lekin sample chhota hai aur naye scams aate rehte hain, is liye asli duniya mein kam ho sakti hai. "
     "Behtar karne ka tareeqa asli feedback se retrain karna hai."),
]
for q, a in qa:
    story.append(KeepTogether([P(f"<b>{q}</b>", S("Q1", fontSize=10, leading=13.5, textColor=NAVY, spaceAfter=1)),
                               P(a, S("A1", fontSize=9.5, leading=13.5, spaceAfter=5))]))

doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm,
                        bottomMargin=18 * mm, title="Verity AI: Samajhne ki guide (Roman Urdu)", author="Sachal Fayyaz",
                        subject="Verity AI ki Roman Urdu guide")
doc.build(story, onFirstPage=stripe, onLaterPages=stripe)
print("Saved", OUT)
