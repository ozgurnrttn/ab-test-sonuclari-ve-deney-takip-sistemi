# -*- coding: utf-8 -*-
"""Cevrimdisi calisan gomulu SVG grafikler. Renkler CSS degiskeninden, yedegi koyu tema."""
import json, pathlib
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
HZ = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
KL = json.load(open(OUT / "kalite.json", encoding="utf-8"))
AN = json.load(open(OUT / "analiz.json", encoding="utf-8"))
PK = json.load(open(OUT / "peeking.json", encoding="utf-8"))
KR = json.load(open(OUT / "karar.json", encoding="utf-8"))
R = pd.read_pickle(OUT / "sonuc.pkl")
Q = pd.read_pickle(OUT / "kalite.pkl")
P = pd.read_pickle(OUT / "peeking.pkl")
G_ = pd.read_pickle(OUT / "gunluk.pkl")
son = pd.read_pickle(OUT / "son.pkl")

AC = "var(--ch-a,#8b5cf6)"; AC2 = "var(--ch-b,#22d3ee)"; AC3 = "var(--ch-c,#f472b6)"
WARN = "var(--ch-w,#fbbf24)"; YES = "var(--ch-g,#34d399)"; GRID = "var(--ch-grid,#2a2738)"
TXT = "var(--ch-tx,#b2bed6)"; TXT2 = "var(--ch-tx2,#8793ad)"; NOTR = "#4b5878"
W = 730

def svg(w, h, ic, aria):
    return (f'<svg class="grafik" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{aria}" '
            f'xmlns="http://www.w3.org/2000/svg" font-family="Inter, system-ui, sans-serif">{ic}</svg>')

def yazi(x, y, t, boy=10, renk=None, hiza="start", kalin=False, dondur=None):
    r = renk or TXT2
    d = f' transform="rotate({dondur},{x:.1f},{y:.1f})"' if dondur else ""
    a = ' font-weight="600"' if kalin else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{boy}" fill="{r}" text-anchor="{hiza}"{a}{d}>{t}</text>'

def izgara(x0, x1, y0, y1, n, enb, enk=0, bicim="{:.0f}", birim="", onek=""):
    p = []
    for i in range(n + 1):
        v = enk + (enb - enk) * i / n
        y = y1 - (y1 - y0) * i / n
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x0 - 6, y + 3.2, onek + bicim.format(v).replace(",", " ").replace(".", ",") + birim,
                      9, TXT2, "end"))
    return "".join(p)

def tr(x, ond=0):
    return f"{x:,.{ond}f}".replace(",", " ").replace(".", ",")

def kutu(x, y, w, h, renk, rx=3, op=None):
    o = f' opacity="{op}"' if op is not None else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0.1):.1f}" height="{max(h,0.1):.1f}" rx="{rx}" fill="{renk}"{o}/>'

def lejant(ogeler, x, y, bosluk=150):
    p = []
    for i, (ad, renk) in enumerate(ogeler):
        cx = x + i * bosluk
        p.append(kutu(cx, y - 9, 11, 11, renk, 2.5))
        p.append(yazi(cx + 16, y, ad, 10, TXT))
    return "".join(p)

G = {}
MR = {1: AC, 2: AC2, 3: AC3, 4: WARN}

# ---------------------------------------------------------------- 1) metrik tipi kaniti
def g_metrik():
    x0, x1, y0, y1 = 58, 700, 28, 270
    s = son[son.variance_c.notna()]
    xa, xb = 0.0, 1.0
    ya, yb = 0.0, 0.27
    p = [izgara(x0, x1, y0, y1, 3, yb, ya, "{:.2f}")]
    for i in range(0, 6):
        x = x0 + (x1 - x0) * i / 5
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y1 + 14, tr(i / 5, 1), 9, TXT2, "middle"))
    # p(1-p) egrisi
    pts = " ".join(f"{x0+(x1-x0)*q:.1f},{y1-(y1-y0)*(q*(1-q))/yb:.1f}" for q in np.linspace(0, 1, 101))
    p.append(f'<polyline points="{pts}" fill="none" stroke="{WARN}" stroke-width="1.6" stroke-dasharray="5 4"/>')
    p.append(yazi(x0 + (x1 - x0) * 0.5, y1 - (y1 - y0) * 0.25 / yb - 8, "σ² = p(1−p) eğrisi", 9.5, WARN, "middle"))
    for m in (1, 2, 3, 4):
        g = s[(s.metric_id == m) & (s.mean_c <= 1) & (s.variance_c <= yb)]
        for _, r in g.iterrows():
            cx = x0 + (x1 - x0) * (r.mean_c - xa) / (xb - xa)
            cy = y1 - (y1 - y0) * (r.variance_c - ya) / (yb - ya)
            p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{3.4 if m==1 else 2.6}" '
                     f'fill="{MR[m]}" opacity="{0.95 if m==1 else 0.6}"/>')
    p.append(yazi(x0, y1 + 32, "Yatay: kontrol kolunun ortalaması · dikey: varyansı · "
                  "yalnızca 0–1 aralığına düşen seriler", 9, TXT2))
    p.append(lejant([(f"Metrik {m}", MR[m]) for m in (1, 2, 3, 4)], x0, y1 + 50, 92))
    return svg(W, y1 + 62, "".join(p), "Metrik tipi: ortalama-varyans iliskisi")
G["metrik"] = g_metrik()

# ---------------------------------------------------------------- 2) SRM: iki test
def g_srm():
    x0, x1, y0, y1 = 70, 690, 28, 280
    q = Q.dropna(subset=["drift_p"]).copy()
    def L(v): return np.log10(np.maximum(v, 1e-16))
    xa, xb, ya, yb = -16.5, 0.3, -16.5, 0.3
    p = []
    for v in (0, -2, -4, -8, -12, -16):
        y = y1 - (y1 - y0) * (v - ya) / (yb - ya)
        x = x0 + (x1 - x0) * (v - xa) / (xb - xa)
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x0 - 6, y + 3.2, "10" if v == 0 else f"10{str(v).replace('-','⁻')}", 9, TXT2, "end"))
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y1 + 14, "1" if v == 0 else f"10{str(v).replace('-','⁻')}", 9, TXT2, "middle"))
    for v, renk, et in ((-3, AC3, "p = 0,001"),):
        x = x0 + (x1 - x0) * (v - xa) / (xb - xa)
        y = y1 - (y1 - y0) * (v - ya) / (yb - ya)
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{renk}" stroke-width="1.2" stroke-dasharray="4 3"/>')
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{renk}" stroke-width="1.2" stroke-dasharray="4 3"/>')
    etiket = []
    for _, r in q.iterrows():
        cx = x0 + (x1 - x0) * (max(L(r.p50), xa) - xa) / (xb - xa)
        cy = y1 - (y1 - y0) * (max(L(r.drift_p), ya) - ya) / (yb - ya)
        de = bool(r.tasarim_dengesiz)
        p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{5 if de else 3.2}" '
                 f'fill="{WARN if de else (AC3 if r.drift_p < 0.001 else AC)}" '
                 f'opacity="{1 if de else 0.75}"/>')
        if de:
            etiket.append((cx, cy, f"{r.deney} · %{r.pay*100:.0f}"))
    etiket.sort(key=lambda e: e[1])
    onceki = -99
    for cx, cy, t in etiket:
        ey = max(cy + 3, onceki + 13); onceki = ey
        p.append(f'<line x1="{cx+7:.1f}" y1="{cy:.1f}" x2="{cx+13:.1f}" y2="{ey-3:.1f}" '
                 f'stroke="{WARN}" stroke-width="1"/>')
        p.append(yazi(cx + 16, ey, t, 8.5, WARN, "start", True))
    p.append(yazi(x0, y1 + 32, "Yatay: 50/50 varsayımıyla SRM p-değeri · dikey: oran kayması testinin p-değeri "
                  "(ikisi de log ölçek)", 9, TXT2))
    p.append(yazi(x0, y1 + 48, "Sol alt köşe: iki testin de alarm verdiği · sol üst: yalnızca 50/50 testinin "
                  "alarm verdiği (tasarım gereği dengesiz olanlar dahil)", 9, TXT2))
    p.append(lejant([("Tasarımı dengesiz", WARN), ("Oran kayması var", AC3), ("Temiz", AC)], x0, y1 + 68, 150))
    return svg(W, y1 + 80, "".join(p), "Iki SRM testinin karsilastirmasi")
G["srm"] = g_srm()

# ---------------------------------------------------------------- 3) etki + guven araligi
def g_etki():
    x0, x1, y0 = 54, 660, 26
    b = R[R.metric_id == 1].sort_values("rel").reset_index(drop=True)
    n = len(b); sh = 4.0; y1 = y0 + n * sh
    lo, hi = -6, 6
    def X(v): return x0 + (x1 - x0) * (min(max(v, lo), hi) - lo) / (hi - lo)
    p = []
    for v in (-6, -4, -2, 0, 2, 4, 6):
        x = X(v)
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{GRID if v else TXT2}" stroke-width="{1.4 if v==0 else 1}"/>')
        p.append(yazi(x, y1 + 14, f"{v:+d}%".replace("+0%", "0"), 9, TXT2, "middle"))
    for v, renk in ((-1, WARN), (1, WARN)):
        x = X(v)
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{renk}" stroke-width="1.1" stroke-dasharray="4 3"/>')
    for i, r in b.iterrows():
        cy = y0 + sh * i + sh / 2
        anl = bool(r.bh)
        renk = (YES if r.rel > 0 else AC3) if anl else NOTR
        p.append(f'<line x1="{X(r.rel_alt):.1f}" y1="{cy:.1f}" x2="{X(r.rel_ust):.1f}" y2="{cy:.1f}" '
                 f'stroke="{renk}" stroke-width="{2.1 if anl else 1.2}" opacity="{0.95 if anl else 0.45}"/>')
        p.append(f'<circle cx="{X(r.rel):.1f}" cy="{cy:.1f}" r="{2.1 if anl else 1.5}" fill="{renk}"/>')
    p.append(yazi(x1 + 8, y0 + 10, "↑ en büyük", 9, TXT2))
    p.append(yazi(x0, y1 + 32, "Birincil metrikteki 99 treatment, bağıl etkiye göre sıralı. Çubuk: %95 güven "
                  "aralığı. Sarı çizgiler %±1 pratik eşiği.", 9, TXT2))
    p.append(lejant([("BH sonrası anlamlı, pozitif", YES), ("BH sonrası anlamlı, negatif", AC3),
                     ("Anlamsız", NOTR)], x0, y1 + 50, 200))
    return svg(W, y1 + 62, "".join(p), "Etki buyuklugu ve guven araliklari")
G["etki"] = g_etki()

# ---------------------------------------------------------------- 4) anlamlilik x pratik onem
def g_kadran():
    x0, x1, y0, y1 = 62, 700, 28, 290
    d = R.copy()
    d["lp"] = -np.log10(np.maximum(d.p, 1e-30))
    xa, xb, ya, yb = 0, 4.0, 0, 16
    p = [izgara(x0, x1, y0, y1, 4, yb, ya)]
    for v in np.arange(0, 4.1, 0.5):
        x = x0 + (x1 - x0) * v / xb
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{GRID}" stroke-width="1"/>')
        if v % 1 == 0:
            p.append(yazi(x, y1 + 14, f"{v:.0f}%", 9, TXT2, "middle"))
    ya05 = y1 - (y1 - y0) * (-np.log10(0.05)) / yb
    p.append(f'<line x1="{x0}" y1="{ya05:.1f}" x2="{x1}" y2="{ya05:.1f}" stroke="{AC2}" stroke-width="1.3" stroke-dasharray="5 4"/>')
    p.append(yazi(x1 - 2, ya05 - 5, "p = 0,05", 9, AC2, "end"))
    xp = x0 + (x1 - x0) * 1.0 / xb
    p.append(f'<line x1="{xp:.1f}" y1="{y0}" x2="{xp:.1f}" y2="{y1}" stroke="{WARN}" stroke-width="1.3" stroke-dasharray="5 4"/>')
    p.append(yazi(xp + 5, y0 + 12, "pratik eşik %1", 9, WARN))
    for _, r in d.iterrows():
        cx = x0 + (x1 - x0) * min(abs(r.rel), xb) / xb
        cy = y1 - (y1 - y0) * min(r.lp, yb) / yb
        p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.7" fill="{MR[int(r.metric_id)]}" opacity="0.62"/>')
    t = AN["test"]
    p.append(yazi(x0 + 8, y0 + 14, f"anlamlı ama küçük: {t['anlamli_ama_pratik_degil']}", 10, TXT, "start", True))
    p.append(yazi(x1 - 8, y0 + 14, f"anlamlı ve büyük: {t['ikisi']}", 10, TXT, "end", True))
    p.append(yazi(x1 - 8, y1 - 8, f"büyük ama anlamsız: {t['pratik_ama_anlamli_degil']}", 10, TXT, "end", True))
    p.append(yazi(x0, y1 + 32, "Yatay: mutlak bağıl etki · dikey: −log₁₀(p). Dört metriğin 381 testi.", 9, TXT2))
    p.append(lejant([(f"Metrik {m}", MR[m]) for m in (1, 2, 3, 4)], x0, y1 + 50, 92))
    return svg(W, y1 + 62, "".join(p), "Istatistiksel anlamlilik ve pratik onem")
G["kadran"] = g_kadran()

# ---------------------------------------------------------------- 5) coklu karsilastirma
def g_coklu():
    x0, x1, y0, y1 = 58, 700, 28, 230
    pv = np.sort(R.p.to_numpy())
    n = len(pv)
    p = []
    ken = np.arange(0, 1.0001, 0.05)
    hist, _ = np.histogram(pv, bins=ken)
    enb = hist.max() * 1.1
    p.append(izgara(x0, x1, y0, y1, 4, enb))
    gw = (x1 - x0) / len(hist)
    for i, h in enumerate(hist):
        cx = x0 + gw * i
        p.append(kutu(cx + 1, y1 - (y1 - y0) * h / enb, gw - 2.5,
                      (y1 - y0) * h / enb, AC if i == 0 else NOTR, 1.5))
    bek = n / len(hist)
    yb_ = y1 - (y1 - y0) * bek / enb
    p.append(f'<line x1="{x0}" y1="{yb_:.1f}" x2="{x1}" y2="{yb_:.1f}" stroke="{WARN}" stroke-width="1.3" stroke-dasharray="5 4"/>')
    p.append(yazi(x1 - 2, yb_ - 5, f"etki yoksa beklenen: {tr(bek,0)}", 9, WARN, "end"))
    for i in range(0, 6):
        x = x0 + (x1 - x0) * i / 5
        p.append(yazi(x, y1 + 14, tr(i / 5, 1), 9, TXT2, "middle"))
    c = AN["coklu"]
    p.append(yazi(x0, y1 + 34, f"İlk kutu (p &lt; 0,05): {c['naif']} test. Tüm hipotezler boş olsaydı "
                  f"bu kutuda ~{tr(c['beklenen_yanlis_naif'],0)} test beklenirdi.", 9.5, TXT))
    bar = [("Düzeltmesiz", c["naif"], AC), ("Benjamini-Hochberg", c["bh"], AC2), ("Bonferroni", c["bonferroni"], AC3)]
    by = y1 + 58
    bx = 112
    for i, (ad, v, renk) in enumerate(bar):
        yy = by + i * 24
        g = (x1 - bx - 8) * v / c["naif"] * 0.72
        p.append(yazi(bx - 8, yy + 11, ad, 9.5, TXT, "end"))
        p.append(kutu(bx, yy, g, 15, renk, 3))
        p.append(yazi(bx + 6 + g, yy + 11, f"{v} anlamlı", 9.5, TXT))
    return svg(W, by + 3 * 24 + 10, "".join(p), "p-degeri dagilimi ve coklu karsilastirma")
G["coklu"] = g_coklu()

# ---------------------------------------------------------------- 6) peeking: uc kural
def g_peeking():
    x0, x1, y0, y1 = 150, 690, 30, 170
    k = PK["kural"]; n = PK["kapsam"]["seri"]
    bar = [("A · Sabit ufuk", k["A_sabit_ufuk"]["anlamli"], AC, "yalnızca son noktada bak"),
           ("B · Peeking", k["B_peeking"]["anlamli"], AC3, "her noktada bak, ilk p&lt;0,05'te dur"),
           ("C · Güven dizisi", k["C_guven_dizisi"]["anlamli"], YES, "her noktada bak, hata korunur")]
    p = []
    enb = max(v for _, v, _, _ in bar) * 1.18
    sh = 44
    for i, (ad, v, renk, alt) in enumerate(bar):
        yy = y0 + i * sh
        p.append(yazi(x0 - 10, yy + 13, ad, 11, TXT, "end", True))
        p.append(yazi(x0 - 10, yy + 27, alt, 8.5, TXT2, "end"))
        w = (x1 - x0) * v / enb
        p.append(kutu(x0, yy, w, 24, renk, 3))
        p.append(yazi(x0 + w + 8, yy + 16, f"{v} / {n} seri  (%{v/n*100:.1f})", 10, TXT, "start", True))
    s = PK["sisme"]
    p.append(yazi(x0 - 10, y1 + 24, "Peeking'in bedeli", 10.5, WARN, "end", True))
    p.append(yazi(x0, y1 + 24, f"B'nin yakaladığı {k['B_peeking']['anlamli']} serinin "
                  f"{s['yanlis_durdurma']}'si ({s['yanlis_oran']}%) sonunda anlamsız çıkıyor.", 10, TXT))
    p.append(yazi(x0, y1 + 42, f"C'de aynı sayı {PK['cs_karsilastirma']['cs_yanlis_durdurma']} "
                  f"({PK['cs_karsilastirma']['cs_yanlis_oran']}%) — bedeli, sonunda anlamlı çıkan "
                  f"{PK['cs_karsilastirma']['cs_kacirdigi']} seriyi kaçırmak.", 10, TXT))
    return svg(W, y1 + 56, "".join(p), "Uc durdurma kuralinin karsilastirmasi")
G["peeking"] = g_peeking()

# ---------------------------------------------------------------- 7) ornek seri
def g_ornek():
    x0, x1, y0, y1 = 62, 700, 30, 250
    o = PK["ornek_seri"]; pts = o["nokta"]
    t = [q["gun"] for q in pts]
    # olcek GA'ya gore kuruldu; guven dizisi ilk gunlerde grafigin disina tasiyor (kirpiliyor)
    lo = min(min(q["ga_alt"] for q in pts), -1) * 1.1
    hi = max(max(q["ga_ust"] for q in pts), 1) * 1.6
    def X(v): return x0 + (x1 - x0) * (v - t[0]) / (t[-1] - t[0])
    def Y(v): return y1 - (y1 - y0) * (min(max(v, lo), hi) - lo) / (hi - lo)
    p = [izgara(x0, x1, y0, y1, 4, hi, lo, "{:+.0f}", "%")]
    p.append(f'<line x1="{x0}" y1="{Y(0):.1f}" x2="{x1}" y2="{Y(0):.1f}" stroke="{TXT2}" stroke-width="1.3"/>')
    # CS bandi
    up = " ".join(f"{X(q['gun']):.1f},{Y(q['cs_ust']):.1f}" for q in pts)
    dn = " ".join(f"{X(q['gun']):.1f},{Y(q['cs_alt']):.1f}" for q in reversed(pts))
    p.append(f'<polygon points="{up} {dn}" fill="{YES}" opacity="0.13"/>')
    up2 = " ".join(f"{X(q['gun']):.1f},{Y(q['ga_ust']):.1f}" for q in pts)
    dn2 = " ".join(f"{X(q['gun']):.1f},{Y(q['ga_alt']):.1f}" for q in reversed(pts))
    p.append(f'<polygon points="{up2} {dn2}" fill="{AC3}" opacity="0.2"/>')
    ln = " ".join(f"{X(q['gun']):.1f},{Y(q['rel']):.1f}" for q in pts)
    p.append(f'<polyline points="{ln}" fill="none" stroke="{AC}" stroke-width="2.2"/>')
    ilk = next((q for q in pts if q["p"] < 0.05), None)
    for q in pts:
        anl = q["p"] < 0.05
        p.append(f'<circle cx="{X(q["gun"]):.1f}" cy="{Y(q["rel"]):.1f}" r="{3.4 if anl else 2.4}" '
                 f'fill="{AC3 if anl else AC}"/>')
    if ilk:
        p.append(f'<line x1="{X(ilk["gun"]):.1f}" y1="{y0}" x2="{X(ilk["gun"]):.1f}" y2="{y1}" '
                 f'stroke="{AC3}" stroke-width="1.2" stroke-dasharray="4 3"/>')
        p.append(yazi(X(ilk["gun"]) + 6, y0 + 13, f"peeking burada durdururdu ({ilk['gun']:.0f}. gün, "
                      f"{ilk['rel']:+.2f}%)", 9.5, AC3))
    p.append(yazi(X(t[-1]) - 6, Y(pts[-1]["rel"]) - 10, f"gerçek sonuç {pts[-1]['rel']:+.2f}%", 9.5, TXT, "end", True))
    for i in range(0, 5):
        x = x0 + (x1 - x0) * i / 4
        p.append(yazi(x, y1 + 14, f"{t[0] + (t[-1]-t[0])*i/4:.0f}. gün", 9, TXT2,
                      "start" if i == 0 else ("end" if i == 4 else "middle")))
    p.append(yazi(x0, y1 + 32, f"Deney {o['deney']}, varyant {o['varyant']}, metrik {o['metrik']}. "
                  "Pembe bant: sabit ufuk için %95 güven aralığı (her gün bakılırsa geçersiz).", 9, TXT2))
    p.append(yazi(x0, y1 + 46, "Yeşil bant: her an geçerli güven dizisi; ilk günlerde o kadar geniş ki "
                  "grafiğin dışına taşıyor ve burada kırpıldı —", 9, TXT2))
    p.append(yazi(x0, y1 + 60, "asıl noktası da bu: o anda hiçbir şey bilinmiyordu.", 9, TXT2))
    return svg(W, y1 + 72, "".join(p), "Ornek deneyde peeking tuzagi")
G["ornek"] = g_ornek()

# ---------------------------------------------------------------- 8) ilk anlamlilik gunu
def g_ilk():
    x0, x1, y0, y1 = 58, 700, 28, 190
    d = PK["ilk_anlamlilik"]["dagilim"]
    enb = max(x["adet"] for x in d) * 1.15
    gw = (x1 - x0) / len(d)
    p = [izgara(x0, x1, y0, y1, 4, enb)]
    for i, x in enumerate(d):
        cx = x0 + gw * i
        h = (y1 - y0) * x["adet"] / enb
        p.append(kutu(cx + 8, y1 - h, gw - 16, h, AC3, 3))
        p.append(yazi(cx + gw / 2, y1 - h - 7, str(x["adet"]), 10, TXT, "middle", True))
        p.append(yazi(cx + gw / 2, y1 + 16, x["bant"], 9.5, TXT, "middle"))
    p.append(yazi(x0, y1 + 36, f"Peeking kuralıyla durdurulan {PK['kural']['B_peeking']['anlamli']} serinin "
                  f"ilk 'anlamlı' anı. Medyan {tr(PK['ilk_anlamlilik']['medyan_gun'],1)}. gün; "
                  f"deneylerin medyan süresi {tr(PK['tasarruf']['medyan_sure'],0)} gün.", 9, TXT2))
    return svg(W, y1 + 48, "".join(p), "Ilk anlamlilik gunu dagilimi")
G["ilk"] = g_ilk()

# ---------------------------------------------------------------- 9) guc egrisi
def g_guc():
    x0, x1, y0, y1 = 70, 700, 28, 250
    t = pd.DataFrame(AN["guc_tablo"])
    hed = sorted(t.hedef_rel.unique())
    lo, hi = 3.5, 8.3   # log10 n
    p = []
    for v in range(4, 9):
        y = y1 - (y1 - y0) * (v - lo) / (hi - lo)
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        et = {4: "10 bin", 5: "100 bin", 6: "1 mn", 7: "10 mn", 8: "100 mn"}[v]
        p.append(yazi(x0 - 6, y + 3.2, et, 9, TXT2, "end"))
    gw = (x1 - x0) / len(hed)
    for i, h in enumerate(hed):
        p.append(yazi(x0 + gw * i + gw / 2, y1 + 15, f"%{tr(h,1)}", 10, TXT, "middle", True))
    for m in (1, 2, 3, 4):
        s = t[t.metrik == m].sort_values("hedef_rel")
        pts = " ".join(f"{x0+gw*i+gw/2:.1f},{y1-(y1-y0)*(np.log10(v)-lo)/(hi-lo):.1f}"
                       for i, v in enumerate(s.n_kol))
        p.append(f'<polyline points="{pts}" fill="none" stroke="{MR[m]}" stroke-width="2"/>')
        for i, v in enumerate(s.n_kol):
            p.append(f'<circle cx="{x0+gw*i+gw/2:.1f}" cy="{y1-(y1-y0)*(np.log10(v)-lo)/(hi-lo):.1f}" '
                     f'r="3.2" fill="{MR[m]}"/>')
    goz = float(R[R.metric_id == 1].count_c.median())
    yg = y1 - (y1 - y0) * (np.log10(goz) - lo) / (hi - lo)
    p.append(f'<line x1="{x0}" y1="{yg:.1f}" x2="{x1}" y2="{yg:.1f}" stroke="{WARN}" stroke-width="1.4" stroke-dasharray="6 4"/>')
    p.append(yazi(x1 - 2, yg - 6, f"gözlenen medyan n = {tr(goz/1e6,1)} mn/kol", 9.5, WARN, "end"))
    p.append(yazi(x0, y1 + 34, "Yatay: hedeflenen bağıl etki · dikey: %80 güç için kol başına gereken "
                  "örneklem (log ölçek). Gözlenen varyanslarla hesaplandı.", 9, TXT2))
    p.append(lejant([(f"Metrik {m}", MR[m]) for m in (1, 2, 3, 4)], x0, y1 + 52, 92))
    return svg(W, y1 + 64, "".join(p), "Orneklem buyuklugu ve guc")
G["guc"] = g_guc()

# ---------------------------------------------------------------- 10) MDE vs gozlenen etki
def g_mde():
    x0, x1, y0, y1 = 62, 700, 28, 270
    d = R.copy()
    lo, hi = -1.1, 1.0   # log10
    def L(v): return np.log10(np.maximum(v, 0.05))
    p = []
    for v in (-1, -0.5, 0, 0.5, 1):
        et = {-1: "0,1%", -0.5: "0,3%", 0: "1%", 0.5: "3%", 1: "10%"}[v]
        y = y1 - (y1 - y0) * (v - lo) / (hi - lo)
        x = x0 + (x1 - x0) * (v - lo) / (hi - lo)
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x0 - 6, y + 3.2, et, 9, TXT2, "end"))
        p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y1 + 14, et, 9, TXT2, "middle"))
    p.append(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y0}" stroke="{TXT2}" stroke-width="1.2" stroke-dasharray="5 4"/>')
    p.append(yazi(x1 - 6, y0 + 22, "etki = MDE", 9, TXT2, "end"))
    for _, r in d.iterrows():
        cx = x0 + (x1 - x0) * (min(max(L(abs(r.rel)), lo), hi) - lo) / (hi - lo)
        cy = y1 - (y1 - y0) * (min(max(L(r.mde_rel), lo), hi) - lo) / (hi - lo)
        p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.7" fill="{MR[int(r.metric_id)]}" opacity="0.6"/>')
    p.append(yazi(x0, y1 + 32, "Yatay: gözlenen mutlak bağıl etki · dikey: deneyin saptayabileceği en küçük "
                  "etki (MDE, %80 güç). Çizginin altı: etki MDE'den büyük.", 9, TXT2))
    p.append(lejant([(f"Metrik {m}", MR[m]) for m in (1, 2, 3, 4)], x0, y1 + 50, 92))
    return svg(W, y1 + 62, "".join(p), "Gozlenen etki ve saptanabilir en kucuk etki")
G["mde"] = g_mde()

# ---------------------------------------------------------------- 11) segmentler
def g_segment():
    x0, x1, y0 = 150, 660, 34
    bloklar = AN["segment"]
    p = []
    yy = y0
    for blk in bloklar:
        p.append(yazi(x0 - 10, yy, blk["ad"], 10.5, TXT, "end", True))
        for r in blk["satir"]:
            w = (x1 - x0) * r["anlamli_oran"] / 60
            p.append(yazi(x0 - 10, yy + 15, str(r["segment"]), 9.5, TXT2, "end"))
            p.append(kutu(x0, yy + 5, (x1 - x0) * r["treatment"] / 70, 13, NOTR, 2.5, 0.35))
            p.append(kutu(x0, yy + 5, max(w, 1), 13, AC2, 2.5))
            p.append(yazi(x0 + max((x1 - x0) * r["treatment"] / 70, w) + 8, yy + 15,
                          f"{r['anlamli']}/{r['treatment']} anlamlı · MDE %{tr(r['mde_medyan'],2)}", 9, TXT2))
            yy += 20
        yy += 14
    p.append(yazi(0, yy, "Soluk çubuk: treatment sayısı · renkli: anlamlı oranı", 9, TXT2))
    return svg(W, yy + 14, "".join(p), "Deney duzeyi segmentler")
G["segment"] = g_segment()

# ---------------------------------------------------------------- 12) karar dagilimi
def g_karar():
    x0, x1, y0 = 162, 660, 30
    d = [x for x in KR["karar_dagilim"] if x["adet"] > 0]
    RENK = {"Uygula": YES, "Geri al": AC3, "Koruyucu çatışması": WARN, "Etki küçük": AC2,
            "Etkisiz": AC, "Sonuçsuz": NOTR, "Veri yetersiz": WARN, "Geçersiz": AC3}
    enb = max(x["adet"] for x in d) * 1.14
    sh = 26; y1 = y0 + len(d) * sh
    p = []
    for i, x in enumerate(d):
        yy = y0 + sh * i
        p.append(yazi(x0 - 10, yy + 15, x["karar"], 10.5, TXT, "end", True))
        w = (x1 - x0) * x["adet"] / enb
        p.append(kutu(x0, yy + 3, w, 17, RENK[x["karar"]], 3))
        p.append(yazi(x0 + w + 8, yy + 15, f"{x['adet']} treatment (%{tr(x['oran'],1)})", 9.5, TXT))
    o = KR["karar_ozet"]
    p.append(yazi(x0 - 10, y1 + 22, "Aksiyon alınabilir", 10, YES, "end", True))
    p.append(yazi(x0, y1 + 22, f"{o['aksiyon_alinabilir']} / {o['treatment']} treatment "
                  f"(%{o['aksiyon_alinabilir']/o['treatment']*100:.1f})", 10, TXT))
    p.append(yazi(x0 - 10, y1 + 40, "Hiç okunamayan", 10, WARN, "end", True))
    p.append(yazi(x0, y1 + 40, f"{o['okunamaz']} treatment — geçersiz atama veya eksik veri", 10, TXT))
    p.append(yazi(x0 - 10, y1 + 58, "Bilgilendirici boş", 10, AC, "end", True))
    p.append(yazi(x0, y1 + 58, f"{o['bilgilendirici_bos']} treatment — %1'lik etkiyi görecek güç vardı, "
                  "etki yoktu", 10, TXT))
    return svg(W, y1 + 72, "".join(p), "Karar dagilimi")
G["karar"] = g_karar()

# ---------------------------------------------------------------- 13) zaman kaymasi ornekleri
def g_kayma():
    x0, x1, y0, y1 = 62, 700, 30, 230
    o1 = KL["ornek_162a38"]["seri"]
    s2 = KL["ornek_54a85a"]["seri"]
    t_max = max(max(q["gun"] for q in o1), max(q["gun"] for q in s2))
    vals = [q["rel"] for q in o1] + [q["rel"] for q in s2]
    lo, hi = min(min(vals) * 1.15, -0.5), max(max(vals) * 1.15, 0.5)
    def X(v): return x0 + (x1 - x0) * v / t_max
    def Y(v): return y1 - (y1 - y0) * (min(max(v, lo), hi) - lo) / (hi - lo)
    p = [izgara(x0, x1, y0, y1, 4, hi, lo, "{:+.1f}", "%")]
    p.append(f'<line x1="{x0}" y1="{Y(0):.1f}" x2="{x1}" y2="{Y(0):.1f}" stroke="{TXT2}" stroke-width="1.2"/>')
    ln = " ".join(f"{X(q['gun']):.1f},{Y(q['rel']):.1f}" for q in o1)
    p.append(f'<polyline points="{ln}" fill="none" stroke="{WARN}" stroke-width="2.1"/>')
    uc = max(o1, key=lambda q: abs(q["rel"]))
    p.append(f'<circle cx="{X(uc["gun"]):.1f}" cy="{Y(uc["rel"]):.1f}" r="4.4" fill="{WARN}"/>')
    p.append(yazi(X(uc["gun"]) + 8, Y(uc["rel"]) + 3, f"162a38 · {uc['gun']:.0f}. günde sıçrama "
                  f"({uc['rel']:+.2f}%)", 9.5, WARN, "start", True))
    uc = []
    for v, renk in zip(sorted({q["varyant"] for q in s2}), (AC, AC2, AC3)):
        g = [q for q in s2 if q["varyant"] == v]
        ln = " ".join(f"{X(q['gun']):.1f},{Y(q['rel']):.1f}" for q in g)
        p.append(f'<polyline points="{ln}" fill="none" stroke="{renk}" stroke-width="1.8" opacity="0.9"/>')
        uc.append((X(g[-1]["gun"]), Y(g[-1]["rel"]), f"54a85a v{v}", renk))
    uc.sort(key=lambda e: e[1]); onc = -99
    for ex, ey_, t, renk in uc:
        ey_ = max(ey_ + 3, onc + 12); onc = ey_
        p.append(yazi(ex - 6, ey_, t, 9, renk, "end"))
    for i in range(0, 5):
        x = x0 + (x1 - x0) * i / 4
        p.append(yazi(x, y1 + 14, f"{t_max*i/4:.0f}. gün", 9, TXT2,
                      "start" if i == 0 else ("end" if i == 4 else "middle")))
    p.append(yazi(x0, y1 + 32, "Birincil metrikte kümülatif bağıl etki. Datasheet'in veri kalitesi örneği "
                  "olarak gösterdiği iki deney.", 9, TXT2))
    return svg(W, y1 + 44, "".join(p), "Zaman icinde kayma ornekleri")
G["kayma"] = g_kayma()

json.dump(G, open(OUT / "grafik.json", "w", encoding="utf-8"), ensure_ascii=False)
print(f"{len(G)} grafik: {', '.join(G)}")
print("toplam", sum(len(v) for v in G.values()), "karakter")
