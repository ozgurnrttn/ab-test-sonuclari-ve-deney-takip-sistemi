# -*- coding: utf-8 -*-
"""Erken durdurma ve peeking riski (madde 11).

Veri kumulatif oldugu icin her deneyin her ara noktasinda testi yeniden calistirabiliyoruz.
Bu, "her gun bakip anlamli olunca durdurma" davranisini GERCEK veriyle yeniden oynamayi
mumkun kiliyor — simulasyon degil, olmus deneylerin kendi zaman serisi.

Uc kural karsilastirilir:
  A) Sabit ufuk  : yalnizca son noktada bak, p < 0.05.
  B) Peeking     : her noktada bak, p < 0.05 goren ilk anda dur.
  C) Her an gecerli guven dizisi (Howard ve ark. 2021 asimptotik CS): her noktada bakmak
     serbesttir, hata orani korunur.
"""
import pathlib, json
import pandas as pd, numpy as np
from scipy import stats

OUT = pathlib.Path("cikti")
d = pd.read_pickle(OUT / "ham.pkl")
R = pd.read_pickle(OUT / "sonuc.pkl")
S = {}
ALFA = 0.05

def welch_p(nc, mc, vc, nt, mt, vt):
    sc, st = vc / nc, vt / nt
    se = np.sqrt(sc + st)
    with np.errstate(divide="ignore", invalid="ignore"):
        df = (sc + st) ** 2 / (sc ** 2 / np.maximum(nc - 1, 1) + st ** 2 / np.maximum(nt - 1, 1))
        t = (mt - mc) / se
        p = 2 * stats.t.sf(np.abs(t), df)
    return p, se, mt - mc

# ---------------------------------------------------------------- her an gecerli guven dizisi
# Yari genislik = se_t * sqrt( (2(n rho^2 + 1)/(n rho^2)) * log( sqrt(n rho^2 + 1)/alfa ) )
# rho, guven dizisinin en dar oldugu hedef orneklem n* icin ayarlanir.
def rho_sec(n_hedef, alfa=ALFA):
    a = -2 * np.log(alfa)
    return np.sqrt((a + np.log(a + 1)) / n_hedef)

def cs_kat(n, rho, alfa=ALFA):
    x = n * rho ** 2 + 1
    return np.sqrt((2 * x / (n * rho ** 2)) * np.log(np.sqrt(x) / alfa))

kayit = []
for (e, v, m), g in d.groupby(["experiment_id", "variant_id", "metric_id"]):
    g = g.sort_values("time_since_start")
    g = g[(g.count_c > 1) & (g.count_t > 1)]
    if g.variance_c.isna().any() or g.variance_t.isna().any() or len(g) < 3:
        continue
    nc, nt = g.count_c.to_numpy(), g.count_t.to_numpy()
    p, se, etki = welch_p(nc, g.mean_c.to_numpy(), g.variance_c.to_numpy(),
                          nt, g.mean_t.to_numpy(), g.variance_t.to_numpy())
    n_eff = nc + nt
    rho = rho_sec(n_eff[-1])
    yari = se * cs_kat(n_eff, rho)
    cs_anl = (np.abs(etki) > yari)
    anl = p < ALFA
    son_anl = bool(anl[-1]); son_isaret = int(np.sign(etki[-1]))
    ilk = int(np.argmax(anl)) if anl.any() else -1
    ilk_cs = int(np.argmax(cs_anl)) if cs_anl.any() else -1
    kayit.append({
        "deney": e, "varyant": int(v), "metrik": int(m), "nokta": len(g),
        "sure": float(g.time_since_start.iloc[-1]),
        "son_anlamli": son_anl, "son_isaret": son_isaret,
        "son_rel": float(etki[-1] / g.mean_c.iloc[-1] * 100),
        "hic_anlamli": bool(anl.any()), "anlamli_nokta": int(anl.sum()),
        "ilk_idx": ilk, "ilk_gun": float(g.time_since_start.iloc[ilk]) if ilk >= 0 else None,
        "ilk_isaret": int(np.sign(etki[ilk])) if ilk >= 0 else 0,
        "ilk_rel": float(etki[ilk] / g.mean_c.iloc[ilk] * 100) if ilk >= 0 else None,
        "cs_hic": bool(cs_anl.any()), "cs_son": bool(cs_anl[-1]),
        "cs_ilk_gun": float(g.time_since_start.iloc[ilk_cs]) if ilk_cs >= 0 else None,
        "tasarruf": (1 - g.time_since_start.iloc[ilk] / g.time_since_start.iloc[-1]) * 100 if ilk >= 0 else None,
    })
P = pd.DataFrame(kayit)

S["kapsam"] = {"seri": int(len(P)), "nokta_medyan": float(P.nokta.median()),
               "nokta_toplam": int(P.nokta.sum()),
               "not": "Her seride ortalama {:.0f} ara bakış mümkün.".format(P.nokta.mean())}

S["kural"] = {
    "A_sabit_ufuk": {"anlamli": int(P.son_anlamli.sum()),
                     "oran": round(float(P.son_anlamli.mean()) * 100, 1)},
    "B_peeking": {"anlamli": int(P.hic_anlamli.sum()),
                  "oran": round(float(P.hic_anlamli.mean()) * 100, 1)},
    "C_guven_dizisi": {"anlamli": int(P.cs_hic.sum()),
                       "oran": round(float(P.cs_hic.mean()) * 100, 1)},
}
S["sisme"] = {
    "mutlak": int(P.hic_anlamli.sum() - P.son_anlamli.sum()),
    "kat": round(float(P.hic_anlamli.sum() / max(P.son_anlamli.sum(), 1)), 2),
    "yanlis_durdurma": int((P.hic_anlamli & ~P.son_anlamli).sum()),
    "yanlis_oran": round(float((P.hic_anlamli & ~P.son_anlamli).sum() / max(P.hic_anlamli.sum(), 1)) * 100, 1),
    "isaret_hatasi": int((P.hic_anlamli & P.son_anlamli & (P.ilk_isaret != P.son_isaret)).sum()),
    "mesru_erken": int((P.hic_anlamli & P.son_anlamli).sum()),
}
S["cs_karsilastirma"] = {
    "cs_yanlis_durdurma": int((P.cs_hic & ~P.son_anlamli).sum()),
    "cs_yanlis_oran": round(float((P.cs_hic & ~P.son_anlamli).sum() / max(P.cs_hic.sum(), 1)) * 100, 1),
    "cs_kacirdigi": int((P.son_anlamli & ~P.cs_hic).sum()),
    "not": "Güven dizisi muhafazakârdır: hiç durmadan bakmaya izin verir ama bedeli, sonunda "
           "anlamlı çıkan bazı deneyleri hiç yakalayamamaktır.",
}
S["tasarruf"] = {
    "mesru_erken": int((P.hic_anlamli & P.son_anlamli).sum()),
    "medyan_tasarruf": round(float(P[P.hic_anlamli & P.son_anlamli].tasarruf.median()), 1),
    "medyan_ilk_gun": round(float(P[P.hic_anlamli & P.son_anlamli].ilk_gun.median()), 1),
    "medyan_sure": round(float(P[P.hic_anlamli & P.son_anlamli].sure.median()), 1),
    "cs_medyan_tasarruf": round(float(
        ((1 - P[P.cs_hic & P.son_anlamli].cs_ilk_gun / P[P.cs_hic & P.son_anlamli].sure) * 100).median()), 1),
}

# ---------------------------------------------------------------- zaman icinde "ilk anlamlilik"
h = P[P.hic_anlamli].ilk_gun
S["ilk_anlamlilik"] = {
    "medyan_gun": round(float(h.median()), 1),
    "ilk_hafta": int((h <= 7).sum()), "ilk_hafta_oran": round(float((h <= 7).mean()) * 100, 1),
    "dagilim": [{"bant": b, "adet": int(n)} for b, n in
                zip(["0–3 gün", "4–7 gün", "8–14 gün", "15–28 gün", "29+ gün"],
                    pd.cut(h, [0, 3, 7, 14, 28, 999]).value_counts().sort_index().to_numpy())],
}

# ---------------------------------------------------------------- yanlis durdurulanlarin profili
y = P[P.hic_anlamli & ~P.son_anlamli]
S["yanlis_ornek"] = [{"deney": r.deney, "varyant": int(r.varyant), "metrik": int(r.metrik),
                      "ilk_gun": round(float(r.ilk_gun), 1), "ilk_rel": round(float(r.ilk_rel), 3),
                      "sure": round(float(r.sure), 1), "son_rel": round(float(r.son_rel), 3),
                      "anlamli_nokta": int(r.anlamli_nokta)}
                     for _, r in y.reindex(y.ilk_rel.abs().nlargest(8).index).iterrows()]
S["yanlis_profil"] = {
    "medyan_ilk_rel": round(float(y.ilk_rel.abs().median()), 3),
    "medyan_son_rel": round(float(y.son_rel.abs().median()), 3),
    "medyan_anlamli_nokta": float(y.anlamli_nokta.median()),
    "tek_nokta": int((y.anlamli_nokta == 1).sum()),
}

# ---------------------------------------------------------------- ornek seri (grafik icin)
ornek = y.reindex(y.ilk_rel.abs().nlargest(1).index).iloc[0]
g = d[(d.experiment_id == ornek.deney) & (d.variant_id == ornek.varyant) &
      (d.metric_id == ornek.metrik)].sort_values("time_since_start")
g = g[(g.count_c > 1) & (g.count_t > 1)]
pp, sse, ee = welch_p(g.count_c.to_numpy(), g.mean_c.to_numpy(), g.variance_c.to_numpy(),
                      g.count_t.to_numpy(), g.mean_t.to_numpy(), g.variance_t.to_numpy())
n_eff = (g.count_c + g.count_t).to_numpy()
rho = rho_sec(n_eff[-1]); yari = sse * cs_kat(n_eff, rho)
mc = g.mean_c.to_numpy()
S["ornek_seri"] = {
    "deney": ornek.deney, "varyant": int(ornek.varyant), "metrik": int(ornek.metrik),
    "nokta": [{"gun": float(a), "rel": float(b / c * 100), "p": float(x),
               "ga_alt": float((b - 1.96 * s) / c * 100), "ga_ust": float((b + 1.96 * s) / c * 100),
               "cs_alt": float((b - w) / c * 100), "cs_ust": float((b + w) / c * 100)}
              for a, b, c, x, s, w in zip(g.time_since_start, ee, mc, pp, sse, yari)],
}

P.to_pickle(OUT / "peeking.pkl")
json.dump(S, open(OUT / "peeking.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(f"seri: {S['kapsam']['seri']}, toplam ara bakis noktasi: {S['kapsam']['nokta_toplam']:,}")
print(f"A) sabit ufuk      : {S['kural']['A_sabit_ufuk']['anlamli']:>3} anlamli (%{S['kural']['A_sabit_ufuk']['oran']})")
print(f"B) peeking         : {S['kural']['B_peeking']['anlamli']:>3} anlamli (%{S['kural']['B_peeking']['oran']})")
print(f"C) guven dizisi    : {S['kural']['C_guven_dizisi']['anlamli']:>3} anlamli (%{S['kural']['C_guven_dizisi']['oran']})")
print(f"\npeeking sismesi: +{S['sisme']['mutlak']} seri ({S['sisme']['kat']}x)")
print(f"  bunlarin {S['sisme']['yanlis_durdurma']} tanesi sonunda anlamsiz (%{S['sisme']['yanlis_oran']} yanlis durdurma)")
print(f"  isaret hatasi: {S['sisme']['isaret_hatasi']} seride erken bakis ters yonu gosteriyordu")
print(f"guven dizisiyle yanlis durdurma: {S['cs_karsilastirma']['cs_yanlis_durdurma']} "
      f"(%{S['cs_karsilastirma']['cs_yanlis_oran']}), kacirdigi {S['cs_karsilastirma']['cs_kacirdigi']} seri")
print(f"\nmesru erken durdurma: {S['tasarruf']['mesru_erken']} seri, medyan %{S['tasarruf']['medyan_tasarruf']} sure tasarrufu")
print(f"  (ilk anlamlilik medyan {S['tasarruf']['medyan_ilk_gun']}. gun, deney medyan {S['tasarruf']['medyan_sure']} gun)")
print(f"  guven dizisiyle medyan tasarruf: %{S['tasarruf']['cs_medyan_tasarruf']}")
print(f"\nilk anlamlilik dagilimi: {[(x['bant'], x['adet']) for x in S['ilk_anlamlilik']['dagilim']]}")
print(f"yanlis durdurulanlarin profili: {S['yanlis_profil']}")
print(f"ornek seri: {S['ornek_seri']['deney']} v{S['ornek_seri']['varyant']} m{S['ornek_seri']['metrik']}, "
      f"{len(S['ornek_seri']['nokta'])} nokta")
