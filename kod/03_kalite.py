# -*- coding: utf-8 -*-
"""Kalite kontrolleri (madde 7): atama dengesi, oran kaymasi, telemetri kaybi,
yenilik/primacy etkisi ve deney uygunlugu."""
import pathlib, json
import pandas as pd, numpy as np
from scipy import stats

OUT = pathlib.Path("cikti")
d = pd.read_pickle(OUT / "ham.pkl")
son = pd.read_pickle(OUT / "son.pkl")
HZ = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
S = {}

DENGESIZ = {(r["deney"], r["varyant"]) for r in HZ["atama"]["dengesiz_tasarim"]}

# ================================================================= 1) SRM — iki ayri test
# Metrik 1 her treatment icin tam; atama kontrolu bunun uzerinden yapilir.
m1 = d[d.metric_id == 1].copy()

kayit = []
for (e, v), g in m1.groupby(["experiment_id", "variant_id"]):
    g = g.sort_values("time_since_start")
    nc, nt = float(g.count_c.iloc[-1]), float(g.count_t.iloc[-1])
    tot = nc + nt
    # (a) 50/50 varsayimiyla
    z50 = (nt - tot / 2) / np.sqrt(tot / 4)
    p50 = 2 * stats.norm.sf(abs(z50))
    # (b) tasarimdan bagimsiz: oran zaman icinde sabit mi?
    dc = np.diff(np.r_[0.0, g.count_c.to_numpy()])
    dt = np.diff(np.r_[0.0, g.count_t.to_numpy()])
    ok = (dc + dt) > 0
    dc, dt = dc[ok], dt[ok]
    if len(dc) >= 3 and dc.sum() > 0 and dt.sum() > 0:
        tab = np.vstack([dc, dt])
        tab = tab[:, tab.sum(axis=0) > 0]
        try:
            khi, pdrift, dof, _ = stats.chi2_contingency(tab + 1e-9)
        except Exception:
            khi, pdrift, dof = np.nan, np.nan, np.nan
    else:
        khi, pdrift, dof = np.nan, np.nan, np.nan
    kayit.append({"deney": e, "varyant": int(v), "nc": nc, "nt": nt, "toplam": tot,
                  "pay": nt / tot, "p50": float(p50), "drift_khi": float(khi) if khi == khi else None,
                  "drift_p": float(pdrift) if pdrift == pdrift else None,
                  "drift_df": int(dof) if dof == dof else None,
                  "adim": int(len(dc)), "sure": float(g.time_since_start.iloc[-1]),
                  "tasarim_dengesiz": (e, int(v)) in DENGESIZ})
Q = pd.DataFrame(kayit)

S["srm50"] = {"test": int(len(Q)),
              **{f"p_{str(a)}": int((Q.p50 < a).sum()) for a in (0.05, 0.01, 0.001)},
              "tasarim_dengesiz_dahil": len(DENGESIZ),
              "dengesizler_haric_p001": int(((Q.p50 < 0.001) & ~Q.tasarim_dengesiz).sum())}
S["srm_drift"] = {"test": int(Q.drift_p.notna().sum()),
                  **{f"p_{str(a)}": int((Q.drift_p < a).sum()) for a in (0.05, 0.01, 0.001)},
                  "oran_001": round(float((Q.drift_p < 0.001).mean()) * 100, 1)}
S["srm_karsilastirma"] = {
    "yalniz_50": int(((Q.p50 < 0.001) & ~(Q.drift_p < 0.001)).sum()),
    "yalniz_drift": int((~(Q.p50 < 0.001) & (Q.drift_p < 0.001)).sum()),
    "ikisi": int(((Q.p50 < 0.001) & (Q.drift_p < 0.001)).sum()),
    "hicbiri": int((~(Q.p50 < 0.001) & ~(Q.drift_p < 0.001)).sum())}

Q["gecersiz"] = Q.drift_p < 0.001
S["srm_en_kotu"] = [{"deney": r.deney, "varyant": int(r.varyant), "kontrol": int(r.nc),
                     "treatment": int(r.nt), "pay": round(float(r.pay), 4),
                     "p50": float(r.p50), "drift_p": float(r.drift_p),
                     "tasarim_dengesiz": bool(r.tasarim_dengesiz)}
                    for _, r in Q.nsmallest(8, "drift_p").iterrows()]
S["srm_tasarim_tuzagi"] = [{"deney": r["deney"], "varyant": r["varyant"], "pay": r["pay"],
                            "p50": float(Q[(Q.deney == r["deney"]) & (Q.varyant == r["varyant"])].p50.iloc[0]),
                            "drift_p": float(Q[(Q.deney == r["deney"]) & (Q.varyant == r["varyant"])].drift_p.iloc[0])}
                           for r in HZ["atama"]["dengesiz_tasarim"]]

# ================================================================= 2) TELEMETRI / SICRAMA
# Araliga dusen kullanici sayisi beklenenden cok mu sapiyor? Yarim gunluk olculen deneylerde
# gece/gunduz artimlari dogal olarak farklidir; bu yuzden her artim, AYNI FAZDAKI (ayni ondalik
# kisma sahip zaman adimlarindaki) artimlarin medyaniyla kiyaslanir. Ilk iki ve son aralik,
# deneyin acilis/kapanis kirpilmasi yuzunden disarida birakilir.
anom = []
for (e, v), g in m1.groupby(["experiment_id", "variant_id"]):
    g = g.sort_values("time_since_start")
    t_ = g.time_since_start.to_numpy()
    if len(g) < 10:
        continue
    faz = np.round(t_[1:] % 1, 2)
    for kol, ad in (("count_c", "kontrol"), ("count_t", "treatment")):
        art = np.diff(g[kol].to_numpy())
        ic = np.zeros(len(art), bool); ic[2:-1] = True
        for f in np.unique(faz):
            m_ = (faz == f) & ic
            if m_.sum() < 4:
                continue
            med = np.median(art[m_])
            if med <= 0:
                continue
            for i in np.where(m_)[0]:
                o = art[i] / med
                if o > 5 or o < 0.2:
                    anom.append({"deney": e, "varyant": int(v), "kol": ad,
                                 "gun": float(t_[i + 1]), "artim": float(art[i]),
                                 "beklenen": float(med), "kat": round(float(o), 2)})
A = pd.DataFrame(anom)
S["telemetri"] = {
    "yontem": "Her artım, aynı fazdaki (aynı saat diliminden gelen) artımların medyanıyla "
              "kıyaslandı; 5 katından büyük veya beşte birinden küçük olanlar işaretlendi. "
              "İlk iki ve son aralık dışarıda bırakıldı.",
    "uyari": "Bunlar 'telemetri kaybı' olarak kanıtlanamaz. time_since_start yalnızca deneyin "
             "başından geçen günü verir; takvim tarihi anonimleştirme sırasında silinmiştir. "
             "Bu yüzden haftanın günü etkisi (hafta sonu düşüşü) ile veri kaybı birbirinden "
             "AYIRT EDİLEMEZ. İşaretlenen noktalar bir uyarı listesidir, bir teşhis değil.",
    "anomali": len(A),
    "etkilenen_treatment": int(A.groupby(["deney", "varyant"]).ngroups) if len(A) else 0,
    "treatment_toplam": int(m1.groupby(["experiment_id", "variant_id"]).ngroups),
    "cokus": int((A.kat < 0.2).sum()) if len(A) else 0,
    "sicrama": int((A.kat > 5).sum()) if len(A) else 0,
    "en_buyuk": (A.reindex((A.kat - 1).abs().nlargest(6).index)[
        ["deney", "varyant", "kol", "gun", "kat"]].to_dict("records") if len(A) else [])}

# datasheet'in isaret ettigi deney: 162a38, metrik 1, ~38. gun
g = d[(d.experiment_id == "162a38") & (d.metric_id == 1)].sort_values("time_since_start")
fark = (g.mean_t - g.mean_c) / g.mean_c * 100
S["ornek_162a38"] = {"deney": "162a38", "sure": float(g.time_since_start.max()),
                     "nokta": int(len(g)),
                     "seri": [{"gun": float(a), "rel": round(float(b), 3)} for a, b in zip(g.time_since_start, fark)],
                     "en_uc_gun": float(g.time_since_start.iloc[int(np.argmax(np.abs(fark.to_numpy())))]),
                     "en_uc_rel": round(float(fark.abs().max()), 2),
                     "son_rel": round(float(fark.iloc[-1]), 3),
                     "not": "Datasheet bu deneyin 1 numaralı metriğinde, başlangıçtan 38 gün sonra alınan "
                            "treatment ortalamasında bir sıçrama olduğunu ve bunun telemetri kaybından "
                            "kaynaklanabileceğini söylüyor."}

# ================================================================= 3) YENILIK / PRIMACY
# Gozlenen etki zaman icinde sistematik kayiyor mu? Kumulatif etkinin zamana gore egimi.
tr = []
for (e, v, m), g in d.groupby(["experiment_id", "variant_id", "metric_id"]):
    g = g.sort_values("time_since_start")
    if len(g) < 10 or g.mean_c.abs().min() == 0:
        continue
    rel = ((g.mean_t - g.mean_c) / g.mean_c * 100).to_numpy()
    t = g.time_since_start.to_numpy()
    if not np.isfinite(rel).all():
        continue
    yari = len(g) // 2
    ilk, sonr = rel[:yari].mean(), rel[yari:].mean()
    sp = stats.spearmanr(t, rel)
    r_ = g.iloc[-1]
    se = np.sqrt(r_.variance_c / r_.count_c + r_.variance_t / r_.count_t) if r_.variance_c == r_.variance_c else np.nan
    anl = bool(abs(r_.mean_t - r_.mean_c) > 1.96 * se) if se == se and se > 0 else False
    tr.append({"deney": e, "varyant": int(v), "metrik": int(m), "nokta": len(g),
               "ilk_yari": float(ilk), "son_yari": float(sonr), "kayma": float(sonr - ilk),
               "rho": float(sp.statistic), "rho_p": float(sp.pvalue),
               "son_rel": float(rel[-1]), "anlamli": anl})
TR = pd.DataFrame(tr)
S["kayma"] = {
    "seri": int(len(TR)),
    "guclu_kayma": int((TR.rho.abs() > 0.8).sum()),
    "guclu_oran": round(float((TR.rho.abs() > 0.8).mean()) * 100, 1),
    "azalan": int((TR.rho < -0.8).sum()), "artan": int((TR.rho > 0.8).sum()),
    "isaret_degistiren": int(((np.sign(TR.ilk_yari) != np.sign(TR.son_yari)) & TR.anlamli).sum()),
    "anlamli_seri": int(TR.anlamli.sum()),
    "guclu_kayma_anlamli": int(((TR.rho.abs() > 0.8) & TR.anlamli).sum()),
    "en_buyuk": [{"deney": r.deney, "varyant": int(r.varyant), "metrik": int(r.metrik),
                  "ilk_yari": round(float(r.ilk_yari), 2), "son_yari": round(float(r.son_yari), 2),
                  "rho": round(float(r.rho), 3)}
                 for _, r in TR.reindex(TR.kayma.abs().nlargest(6).index).iterrows()],
}
g = d[(d.experiment_id == "54a85a") & (d.metric_id == 1)].sort_values(["variant_id", "time_since_start"])
S["ornek_54a85a"] = {"deney": "54a85a", "varyant": sorted(int(x) for x in g.variant_id.unique()),
                     "seri": [{"varyant": int(v), "gun": float(a), "rel": round(float(b), 3)}
                              for v, a, b in zip(g.variant_id, g.time_since_start,
                                                 (g.mean_t - g.mean_c) / g.mean_c * 100)],
                     "not": "Datasheet bu deney için treatment ortalamalarının kontrolden daha hızlı "
                            "arttığını, bunun bir primacy (alışma) etkisine işaret edebileceğini söylüyor."}

# ================================================================= 4) DENEY UYGUNLUGU
uyg = []
sure_h = d.groupby("experiment_id").time_since_start.max()
tam_eksik_tr = {tuple(x) for x in HZ["eksik"]["tam_eksik_treatment"]}
for _, r in Q.iterrows():
    sorun = []
    if r.gecersiz:
        sorun.append("Atama oranı kayması")
    if r.sure < 7:
        sorun.append("7 günden kısa")
    if r.toplam < 1e5:
        sorun.append("Örneklem 100 binin altında")
    if (r.deney, r.varyant) in tam_eksik_tr:
        sorun.append("Varyans eksik (metrik 2–4)")
    if r.adim < 7:
        sorun.append("7'den az ölçüm noktası")
    uyg.append({"deney": r.deney, "varyant": int(r.varyant), "sorun": sorun,
                "sure": float(r.sure), "toplam": float(r.toplam)})
U = pd.DataFrame(uyg)
U["sorunlu"] = U.sorun.apply(len) > 0
S["uygunluk"] = {
    "treatment": int(len(U)), "sorunlu": int(U.sorunlu.sum()),
    "temiz": int((~U.sorunlu).sum()),
    "dagilim": {k: int(sum(1 for s in U.sorun if k in s))
                for k in ["Atama oranı kayması", "7 günden kısa", "Örneklem 100 binin altında",
                          "Varyans eksik (metrik 2–4)", "7'den az ölçüm noktası"]},
    "liste": [{"deney": r.deney, "varyant": int(r.varyant), "sure": round(r.sure, 1),
               "toplam": int(r.toplam), "sorun": ", ".join(r.sorun)}
              for _, r in U[U.sorunlu].sort_values("deney").iterrows()],
}

Q.to_pickle(OUT / "kalite.pkl")
TR.to_pickle(OUT / "kayma.pkl")
json.dump(S, open(OUT / "kalite.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("SRM — 50/50 varsayimiyla:", {k: v for k, v in S["srm50"].items()})
print("SRM — oran kaymasi testi :", S["srm_drift"])
print("iki testin ortusmesi (p<0.001):", S["srm_karsilastirma"])
print("\ntasarimi dengesiz 4 treatment iki teste nasil tepki veriyor:")
for r in S["srm_tasarim_tuzagi"]:
    print(f"  {r['deney']} v{r['varyant']} pay %{r['pay']*100:.1f}: 50/50 p={r['p50']:.2e}  drift p={r['drift_p']:.3f}")
print(f"\ntelemetri anomalisi: {S['telemetri']['anomali']} nokta, "
      f"{S['telemetri']['etkilenen_treatment']} treatment ({S['telemetri']['cokus']} cokus, "
      f"{S['telemetri']['sicrama']} sicrama)")
print(f"162a38: en uc sapma {S['ornek_162a38']['en_uc_rel']}% ({S['ornek_162a38']['en_uc_gun']}. gun), "
      f"son {S['ornek_162a38']['son_rel']}%")
print(f"\nzaman kaymasi: {S['kayma']['guclu_kayma']}/{S['kayma']['seri']} seride |rho|>0.8 "
      f"(%{S['kayma']['guclu_oran']}), isaret degistiren {S['kayma']['isaret_degistiren']}")
print(f"\nuygunluk: {S['uygunluk']['sorunlu']}/{S['uygunluk']['treatment']} treatment en az bir sorunlu")
print(" ", S["uygunluk"]["dagilim"])
