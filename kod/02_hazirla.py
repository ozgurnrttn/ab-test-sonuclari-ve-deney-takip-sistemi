# -*- coding: utf-8 -*-
"""Veri hazirlama ve sema. Her karar burada alinir, cikti/hazirlik.json'a yazilir.

KARAR 1 - Analiz birimi: (deney, varyant, metrik) uclusu = bir "seri". Bir seri, deneyin
  basindan sonuna kumulatif olcumlerin zaman serisidir. Karar birimi ise (deney, varyant)
  ciftidir; 78 deneyde 99 treatment kolu var.

KARAR 2 - Olcumler KUMULATIFtir (396 serinin 396'sinda count monoton artiyor). Bu yuzden
  "son nokta" nihai sonuctur; ara noktalar ayni deneyin ayni kullanicilarini tekrar sayar,
  bagimsiz gozlem degildir. Peeking analizi tam olarak bu yuzden mumkun.

KARAR 3 - Metrik tipleri veriden tanindi, adlari veride YOK. Metrik 1'in varyansi tam olarak
  p(1-p); yani ikili (donusum tipi) bir metrik. Metrik 2-4 ikili degil. Hangi metrigin is
  anlaminda "birincil" oldugu veride yazmiyor; bu secim 03'te acikca analitik tercih olarak
  yapilir.

KARAR 4 - Varyansi eksik seriler test edilmez, 0 veya ortalama ile doldurulmaz. Datasheet
  "5 treatment" diyor; veride 5 treatment TUM metrik 2-4 olcumlerinde eksik, 7 treatment daha
  KISMEN eksik. Ikisi ayri ayri raporlanir.

KARAR 5 - Atama orani 50/50 varsayilmaz. 4 treatmentte tasarim bilerek dengesiz
  (%3, %46, %67, %89). SRM testi bu yuzden iki ayri bicimde yapilir: (a) 50/50 varsayimiyla,
  (b) tasarimdan bagimsiz "oran zaman icinde sabit mi" testiyle. Rapor (b)'yi esas alir.

KARAR 6 - Cok kollu deneylerde kontrol kolu paylasilir (17 deneyde 2-4 treatment ayni kontrole
  karsi). Bu, ayni kontrolun birden cok teste girmesi demektir; coklu karsilastirma bolumunde
  not edilir.

KARAR 7 - variant_id deneyler arasinda tekrar eder ve tek basina bir treatmenti tanimlamaz
  (datasheet'in acik uyarisi). Anahtar her zaman (experiment_id, variant_id) ciftidir.
"""
import sys, pathlib, json
import pandas as pd, numpy as np

V, OUT = pathlib.Path(sys.argv[1]), pathlib.Path("cikti")
OUT.mkdir(exist_ok=True)
K = {}

d = pd.read_csv(V / "asos_digital_experiments_dataset.csv")
d = d.sort_values(["experiment_id", "variant_id", "metric_id", "time_since_start"]).reset_index(drop=True)

K["ham"] = {
    "satir": len(d), "deney": int(d.experiment_id.nunique()),
    "treatment": int(d.groupby(["experiment_id", "variant_id"]).ngroups),
    "seri": int(d.groupby(["experiment_id", "variant_id", "metric_id"]).ngroups),
    "metrik": int(d.metric_id.nunique()),
    "donem": "2019-2020", "lisans": "CC BY 4.0",
}

# ---------------------------------------------------------------- KARAR 1-2 seri yapisi
sr = d.groupby(["experiment_id", "variant_id", "metric_id"])
K["seri"] = {
    "anlik_min": int(sr.size().min()), "anlik_medyan": float(sr.size().median()),
    "anlik_max": int(sr.size().max()),
    "kumulatif_seri": int(sr.count_c.apply(lambda s: bool((s.diff().dropna() >= -1e-9).all())).sum()),
}
sure = d.groupby("experiment_id").time_since_start.max()
adim = d.groupby("experiment_id").time_since_start.apply(
    lambda s: float(np.median(np.diff(sorted(s.unique())))) if s.nunique() > 1 else np.nan)
K["sure"] = {"min": float(sure.min()), "medyan": float(sure.median()), "max": float(sure.max()),
             "ort": round(float(sure.mean()), 1),
             "bir_hafta_alti": int((sure < 7).sum()), "dort_hafta_ustu": int((sure >= 28).sum()),
             "yarim_gunluk_deney": int((adim <= 0.6).sum()), "gunluk_deney": int((adim > 0.6).sum())}
kol = d.groupby("experiment_id").variant_id.nunique()
K["kol"] = {"dagilim": {int(k): int(v) for k, v in kol.value_counts().sort_index().items()},
            "cok_kollu_deney": int((kol > 1).sum()), "cok_kollu_treatment": int(kol[kol > 1].sum())}

# ---------------------------------------------------------------- KARAR 3 metrik tipleri
son = d.groupby(["experiment_id", "variant_id", "metric_id"]).tail(1).copy()
K["metrik_tip"] = []
for m in sorted(d.metric_id.unique()):
    s = son[(son.metric_id == m) & son.variance_c.notna()]
    rel = ((s.variance_c - s.mean_c * (1 - s.mean_c)).abs() / s.variance_c).median()
    K["metrik_tip"].append({
        "metrik": int(m), "seri": int((son.metric_id == m).sum()),
        "testlenebilir": int(len(s)),
        "ort_min": float(s.mean_c.min()), "ort_medyan": float(s.mean_c.median()), "ort_max": float(s.mean_c.max()),
        "var_medyan": float(s.variance_c.median()),
        "ikili_sapma": round(float(rel), 5),
        "tip": "İkili (0/1)" if rel < 0.01 else ("Sayım / oran" if s.mean_c.max() < 10 else "Sürekli, geniş ölçekli"),
        "degisim_katsayisi": round(float((np.sqrt(s.variance_c) / s.mean_c).median()), 2)})

# ---------------------------------------------------------------- KARAR 4 eksik varyans
eks = d[d.variance_c.isna() | d.variance_t.isna()]
tam_eksik, kismi = [], []
for (e, v, m), g in d.groupby(["experiment_id", "variant_id", "metric_id"]):
    if g.variance_c.isna().all() or g.variance_t.isna().all():
        tam_eksik.append((e, int(v), int(m), len(g)))
    elif g.variance_c.isna().any() or g.variance_t.isna().any():
        kismi.append((e, int(v), int(m), int((g.variance_c.isna() | g.variance_t.isna()).sum()), len(g)))
K["eksik"] = {
    "satir": int(len(eks)), "satir_oran": round(len(eks) / len(d) * 100, 2),
    "etkilenen_metrik": sorted(int(x) for x in eks.metric_id.unique()),
    "tam_eksik_seri": len(tam_eksik),
    "tam_eksik_treatment": sorted({(e, v) for e, v, _, _ in tam_eksik}),
    "kismi_eksik_seri": len(kismi),
    "kismi_eksik_treatment": sorted({(e, v) for e, v, _, _, _ in kismi}),
    "datasheet_iddiasi": "5 out of 99 treatments",
    "not": "Tüm ölçümlerde eksik olan treatment sayısı datasheet'le birebir uyuşuyor; "
           "kısmen eksik olanlar datasheet'te anılmıyor.",
}

# ---------------------------------------------------------------- KARAR 5 atama orani
s1 = son[son.metric_id == 1].copy()
s1["pay"] = s1.count_t / (s1.count_c + s1.count_t)
dengesiz = s1[(s1.pay < 0.49) | (s1.pay > 0.51)]
K["atama"] = {
    "treatment": int(len(s1)),
    "pay_medyan": round(float(s1.pay.median()), 4),
    "dengeli_tasarim": int(len(s1) - len(dengesiz)),
    "dengesiz_tasarim": [{"deney": r.experiment_id, "varyant": int(r.variant_id),
                          "kontrol": int(r.count_c), "treatment": int(r.count_t),
                          "pay": round(float(r.pay), 4)}
                         for _, r in dengesiz.sort_values("pay").iterrows()],
    "not": "Tasarlanan atama oranı veri setinde kayıtlı değil; buradaki paylar gözlenen son "
           "noktadan hesaplandı. Dört treatmentte tasarım açıkça 50/50 değil.",
}

# ---------------------------------------------------------------- orneklem buyuklugu
K["orneklem"] = {
    "kontrol_medyan": float(s1.count_c.median()), "kontrol_min": float(s1.count_c.min()),
    "kontrol_max": float(s1.count_c.max()),
    "treatment_medyan": float(s1.count_t.median()),
    "toplam_medyan": float((s1.count_c + s1.count_t).median()),
    "yuz_bin_alti": int(((s1.count_c + s1.count_t) < 1e5).sum()),
    "on_milyon_ustu": int(((s1.count_c + s1.count_t) > 1e7).sum()),
}

# ---------------------------------------------------------------- sema (madde 5)
K["sema"] = [
    ("experiment_id", "Metin", "Deneyi benzersiz tanımlar (6 karakterlik anonim kimlik).",
     f"{K['ham']['deney']} deney"),
    ("variant_id", "Tamsayı", "Deney içindeki treatment kolu. <strong>Tek başına treatment'ı "
     "tanımlamaz</strong> — aynı variant_id farklı deneylerde görülür (datasheet'in uyarısı).",
     "0 – 4"),
    ("metric_id", "Tamsayı", "Karar metriği kimliği. Metriğin ne olduğu veride yazmıyor; tipi "
     "varyans yapısından çıkarıldı.", "1 – 4"),
    ("time_since_start", "Ondalık", "Deneyin başlangıcından geçen gün. Yarım günlük veya günlük "
     "adımlarla.", f"0,5 – {K['sure']['max']:.0f} gün"),
    ("count_c", "Tamsayı", "Kontrol kolundaki <strong>kümülatif</strong> kullanıcı sayısı.",
     f"medyan {K['orneklem']['kontrol_medyan']:,.0f}"),
    ("count_t", "Tamsayı", "Treatment kolundaki kümülatif kullanıcı sayısı.",
     f"medyan {K['orneklem']['treatment_medyan']:,.0f}"),
    ("mean_c", "Ondalık", "Kontrol kolunun o ana kadarki örneklem ortalaması.", "metriğe göre değişir"),
    ("mean_t", "Ondalık", "Treatment kolunun örneklem ortalaması.", "metriğe göre değişir"),
    ("variance_c", "Ondalık", "Kontrol kolunun örneklem varyansı. Güven aralığı ve p-değeri "
     "bundan hesaplanır.", f"{K['eksik']['satir']} satırda eksik"),
    ("variance_t", "Ondalık", "Treatment kolunun örneklem varyansı.", f"{K['eksik']['satir']} satırda eksik"),
]
K["sema_yok"] = [
    ("Kullanıcı kimliği", "Veri kullanıcı düzeyinde değil, kol düzeyinde toplulaştırılmış. "
     "Tekrar eden kullanıcı kontrolü yapılamaz."),
    ("Atama tarihi / takvim tarihi", "Yalnızca deney başlangıcından geçen gün var. Deneylerin "
     "takvimde ne zaman çalıştığı kasıtlı olarak silinmiş (anonimleştirme)."),
    ("Segment alanı", "Datasheet açık: alt popülasyon tanımlanmıyor. Kullanıcı segmenti "
     "kırılımı yapılamaz; rapor bunun yerine deney düzeyinde segmentasyon kullanır."),
    ("Metrik adı ve yönü", "Metriklerin iş anlamı ve 'artması iyi mi' bilgisi yok. Birincil / "
     "koruyucu ataması bu raporun analitik tercihidir."),
    ("Tasarlanan atama oranı", "Deneyin hedeflediği kol oranı kayıtlı değil; yalnızca gözlenen "
     "sayımlar var."),
    ("Örneklem büyüklüğü planı / durdurma kuralı", "Deneyin önceden belirlenmiş süresi veya "
     "hedef örneklemi yok. Datasheet verinin erken durdurma olmadan toplandığını söylüyor."),
    ("Deney adı, hipotez, karar kaydı", "Hepsi anonimleştirme sırasında kaldırılmış. Bu raporun "
     "ürettiği deney günlüğü, kayıttan okunmuş değil, veriden <em>yeniden kurulmuş</em> bir günlüktür."),
]

d.to_pickle(OUT / "ham.pkl")
son.to_pickle(OUT / "son.pkl")
json.dump(K, open(OUT / "hazirlik.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(f"{K['ham']['satir']:,} satir | {K['ham']['deney']} deney | {K['ham']['treatment']} treatment | "
      f"{K['ham']['seri']} seri")
print(f"sure: medyan {K['sure']['medyan']} gun (min {K['sure']['min']}, max {K['sure']['max']}) | "
      f"{K['sure']['bir_hafta_alti']} deney 7 gunden kisa")
print(f"kol: {K['kol']['dagilim']} | cok kollu {K['kol']['cok_kollu_deney']} deney")
print(f"orneklem: medyan {K['orneklem']['toplam_medyan']:,.0f} kullanici/treatment")
print("\nmetrik tipleri:")
for m in K["metrik_tip"]:
    print(f"  metrik {m['metrik']}: {m['tip']:24s} ort medyan {m['ort_medyan']:>9.4f}  "
          f"CV {m['degisim_katsayisi']:>6}  ikili sapma {m['ikili_sapma']}")
print(f"\neksik varyans: {K['eksik']['satir']} satir | tam eksik {K['eksik']['tam_eksik_seri']} seri "
      f"({len(K['eksik']['tam_eksik_treatment'])} treatment) | kismi {K['eksik']['kismi_eksik_seri']} seri "
      f"({len(K['eksik']['kismi_eksik_treatment'])} treatment)")
print(f"atama: {K['atama']['dengeli_tasarim']}/{K['atama']['treatment']} dengeli; dengesiz olanlar:")
for r in K["atama"]["dengesiz_tasarim"]:
    print(f"   {r['deney']} v{r['varyant']}: %{r['pay']*100:.1f} treatment")
