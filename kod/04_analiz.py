# -*- coding: utf-8 -*-
"""Etki buyuklugu, guven araligi ve p-degeri (madde 9) + orneklem/guc (madde 8)
+ coklu karsilastirma (madde 10) + deney duzeyi segmentler.

METRIK CERCEVESI (madde 6) — ACIK BIR ANALITIK TERCIH:
  Veri setinde metriklerin adi ve yonu yok. Metrik 1, varyansi tam olarak p(1-p) oldugu icin
  ikili (donusum tipi) bir metriktir ve 99 treatmentin hepsinde eksiksizdir. Bu raporda
  BIRINCIL METRIK olarak metrik 1 secildi; metrik 2, 3 ve 4 KORUYUCU metrik kabul edildi.
  Bu secim veriden okunmadi, ben yaptim. Baska bir atama baska bir karar tablosu uretir.

PRATIK ONEM ESIGI — IKINCI ACIK TERCIH:
  Birincil metrikte |bagil etki| >= %1 pratik olarak anlamli sayildi. ASOS'un gercek esigi
  bilinmiyor; bu sayi rapordaki her yerde "varsayim" olarak etiketlenir ve duyarliligi olculur.
"""
import pathlib, json
import pandas as pd, numpy as np
from scipy import stats

OUT = pathlib.Path("cikti")
d = pd.read_pickle(OUT / "ham.pkl")
son = pd.read_pickle(OUT / "son.pkl")
Q = pd.read_pickle(OUT / "kalite.pkl")
HZ = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
S = {}

BIRINCIL = 1
PRATIK = 1.0          # yuzde
ALFA = 0.05

# ================================================================= Welch testi
def welch(nc, mc, vc, nt, mt, vt):
    sc, st = vc / nc, vt / nt
    se = np.sqrt(sc + st)
    etki = mt - mc
    with np.errstate(divide="ignore", invalid="ignore"):
        df = (sc + st) ** 2 / (sc ** 2 / (nc - 1) + st ** 2 / (nt - 1))
        t = etki / se
        p = 2 * stats.t.sf(np.abs(t), df)
        kr = stats.t.ppf(1 - ALFA / 2, df)
    return etki, se, t, df, p, etki - kr * se, etki + kr * se

r = son[son.variance_c.notna() & son.variance_t.notna()].copy()
e, se, t, df, p, lo, hi = welch(r.count_c, r.mean_c, r.variance_c, r.count_t, r.mean_t, r.variance_t)
r["etki"], r["se"], r["t"], r["df"], r["p"], r["alt"], r["ust"] = e, se, t, df, p, lo, hi
r["rel"] = r.etki / r.mean_c * 100
r["rel_alt"] = r.alt / r.mean_c * 100
r["rel_ust"] = r.ust / r.mean_c * 100
r["anlamli"] = r.p < ALFA
r["pratik"] = r.rel.abs() >= PRATIK
# minimum saptanabilir etki (guc %80, iki yonlu %5)
r["mde"] = (stats.norm.ppf(1 - ALFA / 2) + stats.norm.ppf(0.80)) * r.se
r["mde_rel"] = r.mde / r.mean_c * 100
r = r.merge(Q[["deney", "varyant", "gecersiz", "sure", "toplam"]],
            left_on=["experiment_id", "variant_id"], right_on=["deney", "varyant"], how="left")

S["test"] = {
    "toplam_seri": int(len(son)), "testlenebilir": int(len(r)),
    "testlenemeyen": int(len(son) - len(r)),
    "anlamli": int(r.anlamli.sum()), "anlamli_oran": round(float(r.anlamli.mean()) * 100, 1),
    "pratik": int(r.pratik.sum()),
    "anlamli_ama_pratik_degil": int((r.anlamli & ~r.pratik).sum()),
    "pratik_ama_anlamli_degil": int((~r.anlamli & r.pratik).sum()),
    "ikisi": int((r.anlamli & r.pratik).sum()),
    "pratik_esik": PRATIK, "alfa": ALFA,
}

# ---------------------------------------------------------------- metrik bazinda
S["metrik_sonuc"] = []
for m in sorted(r.metric_id.unique()):
    s = r[r.metric_id == m]
    S["metrik_sonuc"].append({
        "metrik": int(m), "test": int(len(s)),
        "anlamli": int(s.anlamli.sum()), "anlamli_oran": round(float(s.anlamli.mean()) * 100, 1),
        "pozitif_anlamli": int((s.anlamli & (s.etki > 0)).sum()),
        "negatif_anlamli": int((s.anlamli & (s.etki < 0)).sum()),
        "rel_medyan": round(float(s.rel.median()), 3),
        "rel_mutlak_medyan": round(float(s.rel.abs().median()), 3),
        "mde_medyan": round(float(s.mde_rel.median()), 3),
        "ga_genislik_medyan": round(float((s.rel_ust - s.rel_alt).median()), 3)})

# ---------------------------------------------------------------- BIRINCIL metrik detayi
b = r[r.metric_id == BIRINCIL].copy()
S["birincil"] = {
    "metrik": BIRINCIL, "treatment": int(len(b)),
    "anlamli": int(b.anlamli.sum()), "anlamli_oran": round(float(b.anlamli.mean()) * 100, 1),
    "pozitif": int((b.anlamli & (b.etki > 0)).sum()), "negatif": int((b.anlamli & (b.etki < 0)).sum()),
    "rel_medyan": round(float(b.rel.median()), 3),
    "rel_p5": round(float(b.rel.quantile(0.05)), 3), "rel_p95": round(float(b.rel.quantile(0.95)), 3),
    "mde_medyan": round(float(b.mde_rel.median()), 3),
    "mde_min": round(float(b.mde_rel.min()), 4), "mde_max": round(float(b.mde_rel.max()), 3),
    "pratik_esigin_ustunde": int(b.pratik.sum()),
    "anlamli_ama_kucuk": int((b.anlamli & ~b.pratik).sum()),
}
S["pratik_duyarlilik"] = [
    {"esik": x, "pratik": int((b.rel.abs() >= x).sum()),
     "anlamli_ve_pratik": int((b.anlamli & (b.rel.abs() >= x)).sum())}
    for x in (0.25, 0.5, 1.0, 2.0, 5.0)]

# ================================================================= coklu karsilastirma (madde 10)
def bh(pv, q=0.05):
    pv = np.asarray(pv); n = len(pv); o = np.argsort(pv)
    esik = q * (np.arange(1, n + 1)) / n
    gecen = pv[o] <= esik
    k = np.where(gecen)[0].max() + 1 if gecen.any() else 0
    red = np.zeros(n, bool)
    if k:
        red[o[:k]] = True
    return red, (pv[o][k - 1] if k else 0.0)

pv = r.p.to_numpy()
red_bh, bh_esik = bh(pv, 0.05)
bonf = pv < 0.05 / len(pv)
r["bh"] = red_bh; r["bonferroni"] = bonf
S["coklu"] = {
    "test_sayisi": int(len(pv)),
    "naif": int((pv < 0.05).sum()), "naif_oran": round(float((pv < 0.05).mean()) * 100, 1),
    "bonferroni": int(bonf.sum()), "bonferroni_esik": 0.05 / len(pv),
    "bh": int(red_bh.sum()), "bh_esik": float(bh_esik),
    "beklenen_yanlis_naif": round(0.05 * len(pv), 1),
    "ayni_kontrol_tekrari": HZ["kol"]["cok_kollu_treatment"],
    "not": "17 deneyde aynı kontrol kolu birden çok treatment'a karşı test ediliyor; bu, "
           "testlerin bağımsız olmadığı anlamına gelir. Benjamini-Hochberg pozitif bağımlılık "
           "altında geçerliliğini korur, Bonferroni her koşulda geçerlidir ama muhafazakârdır.",
}
# yalnizca birincil metrikte duzeltme (4 yerine 1 metrik -> 99 test)
pvb = b.p.to_numpy()
red_b, esik_b = bh(pvb, 0.05)
S["coklu_birincil"] = {"test": len(pvb), "naif": int((pvb < 0.05).sum()),
                       "bh": int(red_b.sum()), "bonferroni": int((pvb < 0.05 / len(pvb)).sum())}

# ================================================================= orneklem ve guc (madde 8)
# Gozlenen varyansla, hedef bagil etki icin gereken kol basina n.
S["guc"] = {"formul": "n = 2·(z_{1−α/2} + z_{1−β})²·σ² / Δ²", "alfa": ALFA, "guc": 0.80}
ZA, ZB = stats.norm.ppf(1 - ALFA / 2), stats.norm.ppf(0.80)
sat = []
for m in sorted(r.metric_id.unique()):
    s = r[r.metric_id == m]
    sd2 = float(s.variance_c.median()); mu = float(s.mean_c.median())
    for hedef in (0.5, 1.0, 2.0, 5.0):
        delta = mu * hedef / 100
        n = 2 * (ZA + ZB) ** 2 * sd2 / delta ** 2
        sat.append({"metrik": int(m), "hedef_rel": hedef, "n_kol": float(n),
                    "gozlenen_n_medyan": float(s.count_c.median()),
                    "yeterli": bool(float(s.count_c.median()) >= n)})
S["guc_tablo"] = sat
S["guc_sure"] = {"gunluk_kullanici_medyan": float((b.toplam / b.sure).median()),
                 "not": "Günlük kullanıcı akışı, son noktadaki toplam örneklemin deney süresine "
                        "bölünmesiyle tahmin edildi; gerçek günlük akış dalgalanır."}
# gozlenen MDE dagilimi
S["mde_dagilim"] = [{"metrik": int(m),
                     "p25": round(float(r[r.metric_id == m].mde_rel.quantile(0.25)), 4),
                     "medyan": round(float(r[r.metric_id == m].mde_rel.median()), 4),
                     "p75": round(float(r[r.metric_id == m].mde_rel.quantile(0.75)), 4)}
                    for m in sorted(r.metric_id.unique())]

# ================================================================= deney duzeyi segmentler
b2 = b.copy()
b2["sure_bant"] = pd.cut(b2.sure, [0, 14, 28, 56, 999],
                         labels=["0–14 gün", "15–28 gün", "29–56 gün", "57+ gün"])
b2["n_bant"] = pd.cut(b2.toplam, [0, 1e6, 5e6, 2e7, 1e12],
                      labels=["<1 mn", "1–5 mn", "5–20 mn", "20 mn+"])
kol_say = d.groupby("experiment_id").variant_id.nunique()
b2["cok_kollu"] = b2.experiment_id.map(kol_say) > 1
adim = d.groupby("experiment_id").time_since_start.apply(
    lambda s: float(np.median(np.diff(sorted(s.unique())))) if s.nunique() > 1 else np.nan)
b2["olcum"] = np.where(b2.experiment_id.map(adim) <= 0.6, "Yarım günlük", "Günlük")

def seg(kol, ad):
    out = []
    for k, g in b2.groupby(kol, observed=True):
        out.append({"segment": str(k), "treatment": int(len(g)),
                    "anlamli": int(g.anlamli.sum()),
                    "anlamli_oran": round(float(g.anlamli.mean()) * 100, 1),
                    "pratik": int(g.pratik.sum()),
                    "rel_mutlak_medyan": round(float(g.rel.abs().median()), 3),
                    "mde_medyan": round(float(g.mde_rel.median()), 3),
                    "gecersiz": int(g.gecersiz.sum())})
    return {"ad": ad, "satir": out}

S["segment"] = [seg("sure_bant", "Deney süresi"), seg("n_bant", "Örneklem büyüklüğü"),
                seg("cok_kollu", "Çok kollu deney"), seg("olcum", "Ölçüm sıklığı")]
S["segment_uyari"] = (
    "Bunlar KULLANICI segmenti değil, DENEY segmentidir. Veri kullanıcı düzeyinde olmadığı için "
    "demografik veya davranışsal segment kırılımı yapılamaz. Ayrıca bu dört kırılım toplam "
    f"{sum(len(x['satir']) for x in S['segment'])} alt grup üretir; her biri ayrı bir test gibi "
    "okunursa çoklu karşılaştırma sorunu burada da geçerlidir.")

r.to_pickle(OUT / "sonuc.pkl")
json.dump(S, open(OUT / "analiz.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(f"testlenebilir seri: {S['test']['testlenebilir']}/{S['test']['toplam_seri']}")
print(f"  anlamli (p<0.05) : {S['test']['anlamli']} (%{S['test']['anlamli_oran']})")
print(f"  pratik (>=%{PRATIK}): {S['test']['pratik']}")
print(f"  anlamli AMA pratik degil: {S['test']['anlamli_ama_pratik_degil']}")
print(f"  pratik AMA anlamli degil: {S['test']['pratik_ama_anlamli_degil']}")
print("\nmetrik bazinda:")
for m in S["metrik_sonuc"]:
    print(f"  metrik {m['metrik']}: {m['anlamli']:>3}/{m['test']} anlamli (%{m['anlamli_oran']:>4}) | "
          f"|rel| medyan {m['rel_mutlak_medyan']:>6}% | MDE medyan {m['mde_medyan']:>6}%")
print(f"\nBIRINCIL metrik {BIRINCIL}: {S['birincil']['anlamli']}/{S['birincil']['treatment']} anlamli, "
      f"bunlarin {S['birincil']['anlamli_ama_kucuk']} tanesi %{PRATIK} esiginin altinda")
print(f"  MDE medyan %{S['birincil']['mde_medyan']} (min %{S['birincil']['mde_min']}, max %{S['birincil']['mde_max']})")
print("\ncoklu karsilastirma:", {k: v for k, v in S["coklu"].items() if k != "not"})
print("yalniz birincil metrikte:", S["coklu_birincil"])
print("\nguc tablosu (kol basina gereken n):")
for x in S["guc_tablo"]:
    if x["hedef_rel"] in (1.0, 5.0):
        print(f"  metrik {x['metrik']} hedef %{x['hedef_rel']}: n={x['n_kol']:,.0f}/kol | "
              f"gozlenen medyan {x['gozlenen_n_medyan']:,.0f} -> {'yeterli' if x['yeterli'] else 'YETERSIZ'}")
print("\nsegmentler:")
for sg in S["segment"]:
    print(f"  {sg['ad']}:", " | ".join(f"{x['segment']}: {x['anlamli']}/{x['treatment']}" for x in sg["satir"]))
