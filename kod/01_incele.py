# -*- coding: utf-8 -*-
"""Ham dosyanin yapisini, butunlugunu ve bosluklarini cikarir. Sonuc uretmez, rapor eder."""
import sys, pathlib
import pandas as pd, numpy as np

d = pd.read_csv(pathlib.Path(sys.argv[1]) / "asos_digital_experiments_dataset.csv")
pd.set_option("display.width", 200)

print("=== BOYUT")
print(f"  {len(d):,} satir x {d.shape[1]} sutun")
print(f"  deney    : {d.experiment_id.nunique()}")
print(f"  varyant  : {sorted(d.variant_id.unique())}")
print(f"  metrik   : {sorted(d.metric_id.unique())}")
print(f"  treatment: {d.groupby(['experiment_id','variant_id']).ngroups}")
print(f"  deney x varyant x metrik: {d.groupby(['experiment_id','variant_id','metric_id']).ngroups}")

print("\n=== EKSIK DEGER")
print(" ", d.isna().sum().to_dict())
eks = d[d.variance_c.isna() | d.variance_t.isna()]
print(f"  varyansi eksik satir: {len(eks)}")
if len(eks):
    print("  etkilenen treatment (deney, varyant):", sorted({(a, int(b)) for a, b in zip(eks.experiment_id, eks.variant_id)}))
    print("  etkilenen metrik:", sorted(eks.metric_id.unique()))
    print(f"  bu treatmentlerin toplam satiri: "
          f"{len(d.merge(eks[['experiment_id','variant_id']].drop_duplicates(), on=['experiment_id','variant_id']))}")

print("\n=== VARYANT YAPISI")
vs = d.groupby("experiment_id").variant_id.nunique().value_counts().sort_index()
print("  deney basina varyant sayisi (kontrol haric treatment kolu):", vs.to_dict())
print(f"  cok kollu (2+ treatment) deney: {int((d.groupby('experiment_id').variant_id.nunique() > 1).sum())}")

print("\n=== ZAMAN")
t = d.groupby(["experiment_id", "variant_id", "metric_id"]).time_since_start.agg(["min", "max", "size"])
print(f"  time_since_start araligi: {d.time_since_start.min()} - {d.time_since_start.max()} (gun)")
print(f"  benzersiz zaman degeri   : {d.time_since_start.nunique()}")
adim = np.diff(sorted(d.time_since_start.unique()))
print(f"  ardisik zaman farki      : min {adim.min():.2f} max {adim.max():.2f} medyan {np.median(adim):.2f}")
sure = d.groupby("experiment_id").time_since_start.max()
print(f"  deney suresi (gun)       : min {sure.min():.1f} medyan {sure.median():.1f} max {sure.max():.1f}")
print(f"  anlik goruntu / seri     : min {t['size'].min()} medyan {t['size'].median():.0f} max {t['size'].max()}")
ikili = d.groupby("experiment_id").time_since_start.apply(lambda s: np.median(np.diff(sorted(s.unique()))) if s.nunique() > 1 else np.nan)
print(f"  yarim gunluk olculen deney: {int((ikili <= 0.6).sum())} | gunluk: {int((ikili > 0.6).sum())}")

print("\n=== ORNEKLEM")
son = d.sort_values("time_since_start").groupby(["experiment_id", "variant_id", "metric_id"]).tail(1)
print(f"  son noktadaki kontrol n : medyan {son.count_c.median():,.0f} min {son.count_c.min():,.0f} max {son.count_c.max():,.0f}")
print(f"  son noktadaki treatment n: medyan {son.count_t.median():,.0f}")
# kumulatif mi?
art = d.sort_values("time_since_start").groupby(["experiment_id", "variant_id", "metric_id"]).count_c.apply(
    lambda s: bool((s.diff().dropna() >= -1e-9).all()))
print(f"  count_c monoton artan mi : {int(art.sum())}/{len(art)} seri  -> kumulatif")

print("\n=== METRIK TIPLERI (varyans ikili metrik formuluyle uyusuyor mu?)")
for m in sorted(d.metric_id.unique()):
    s = son[son.metric_id == m]
    ik = (s.variance_c - s.mean_c * (1 - s.mean_c)).abs() / s.variance_c.replace(0, np.nan)
    print(f"  metrik {m}: ortalama {s.mean_c.min():.4g} .. {s.mean_c.max():.4g} | "
          f"varyans {s.variance_c.min():.4g} .. {s.variance_c.max():.4g} | "
          f"|var - p(1-p)|/var medyan {ik.median():.4f} -> {'IKILI' if ik.median() < 0.01 else 'ikili degil'}")
    print(f"           seri sayisi {len(s)}, negatif ortalama {int((s.mean_c < 0).sum())}")

print("\n=== ORNEKLEM ORANI UYUMSUZLUGU (SRM) — son nokta, metrik 1")
s1 = son[son.metric_id == 1].copy()
tot = s1.count_c + s1.count_t
z = (s1.count_t - tot / 2) / np.sqrt(tot / 4)
from scipy import stats
p = 2 * (1 - stats.norm.cdf(np.abs(z)))
print(f"  test edilen treatment: {len(s1)}")
for esik in (0.05, 0.01, 0.001):
    print(f"    p < {esik:<6}: {int((p < esik).sum())} treatment (%{(p < esik).mean()*100:.1f})")
s1["srm_p"] = p
print("  en kotu 5:")
print(s1.nsmallest(5, "srm_p")[["experiment_id", "variant_id", "count_c", "count_t", "srm_p"]].to_string(index=False))

print("\n=== DATASHEET'TE ADI GECEN IKI DENEY")
for e in ("162a38", "54a85a"):
    v = d[d.experiment_id == e]
    print(f"  {e}: {len(v)} satir, {v.variant_id.nunique()} varyant, sure {v.time_since_start.max():.1f} gun")
