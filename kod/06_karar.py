# -*- coding: utf-8 -*-
"""Karar tablosu ve deney gunlugu (madde 12).

KARAR KURALI — once gecerlilik, sonra etki, sonra buyukluk:
  1. Atama orani kayiyorsa  -> GECERSIZ. Hicbir sonuc okunmaz.
  2. Deney uygunluk esiklerini gecmiyorsa -> VERI YETERSIZ.
  3. Birincil metrik BH duzeltmesinden sonra anlamli ve |bagil etki| >= %1  -> UYGULA / GERI AL
     (isarete gore). Ama bir koruyucu metrik ters yonde ve anlamli hareket ediyorsa
     -> KORUYUCU CATISMASI.
  4. Birincil anlamli ama etki esigin altinda -> ETKI KUCUK.
  5. Birincil anlamsiz ve MDE < esik (yani %1'lik bir etkiyi gorebilecek guc vardi)
     -> ETKISIZ (bilgilendirici bos sonuc).
  6. Birincil anlamsiz ve MDE >= esik -> SONUCSUZ (guc yetersiz).

Metriklerin YONU bilinmiyor (hangi metrikte artmak iyidir, veride yazmiyor). Bu yuzden
"koruyucu catismasi" yon varsayimi yapmadan tanimlandi: birincil ve koruyucu metrik
BIRBIRININ TERSI yonde ve ikisi de anlamli hareket ediyorsa catisma sayilir.
"""
import pathlib, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
R = pd.read_pickle(OUT / "sonuc.pkl")
Q = pd.read_pickle(OUT / "kalite.pkl")
P = pd.read_pickle(OUT / "peeking.pkl")
AN = json.load(open(OUT / "analiz.json", encoding="utf-8"))
KL = json.load(open(OUT / "kalite.json", encoding="utf-8"))
S = {}

BIRINCIL, PRATIK = 1, 1.0
uyg = {(x["deney"], x["varyant"]): x["sorun"] for x in KL["uygunluk"]["liste"]}
gecersiz = {(x["deney"], x["varyant"]) for x in KL["uygunluk"]["liste"]
            if "Atama oranı kayması" in x["sorun"]}

b = R[R.metric_id == BIRINCIL].set_index(["experiment_id", "variant_id"])
kor = R[R.metric_id != BIRINCIL]
pk = P.set_index(["deney", "varyant", "metrik"])

kayit = []
for (e, v), rb in b.iterrows():
    k = kor[(kor.experiment_id == e) & (kor.variant_id == v)]
    kor_anl = k[k.bh]
    ters = kor_anl[np.sign(kor_anl.etki) != np.sign(rb.etki)]
    sorun = uyg.get((e, v), [])

    if (e, v) in gecersiz:
        karar, guven = "Geçersiz", "—"
        aksiyon = "Atama mekanizması incelenmeli; deney yeniden kurulup tekrarlanmalı."
        ogrenim = "Sonuç okunmadı: kollar karşılaştırılabilir değil."
    elif sorun:
        karar, guven = "Veri yetersiz", "Düşük"
        aksiyon = "Eksik kayıt veya süre tamamlanmadan karar verilmemeli."
        ogrenim = "Deney altyapısı sorunu; metrik sonucu değil veri sorunu."
    elif rb.bh and rb.pratik:
        if len(ters):
            karar, guven = "Koruyucu çatışması", "Orta"
            aksiyon = (f"Birincil metrik {rb.rel:+.2f}% hareket ederken "
                       f"{len(ters)} koruyucu metrik ters yönde anlamlı. Ödünleşim kararı "
                       "ürün sahibine ait; tek başına istatistik karar vermez.")
            ogrenim = "Tek metrikle karar verilseydi yanlış yöne gidilebilirdi."
        else:
            karar = "Uygula" if rb.etki > 0 else "Geri al"
            guven = "Yüksek" if rb.bonferroni else "Orta"
            aksiyon = "Kademeli yayına alınıp etki canlıda doğrulanmalı."
            ogrenim = f"Birincil metrikte {rb.rel:+.2f}% (GA {rb.rel_alt:+.2f}% … {rb.rel_ust:+.2f}%)."
    elif rb.bh:
        karar, guven = "Etki küçük", "Orta"
        aksiyon = ("İstatistiksel olarak gerçek ama pratik eşiğin altında. Uygulama maliyeti "
                   "bu büyüklüğe değiyorsa uygulanır.")
        ogrenim = f"{rb.rel:+.3f}% — %{PRATIK} eşiğinin altında; anlamlılık büyüklük değildir."
    elif rb.mde_rel < PRATIK:
        karar, guven = "Etkisiz", "Yüksek"
        aksiyon = "Fikir kapatılmalı; aynı hipotez için yeni varyasyon denenmeli."
        ogrenim = (f"Bilgilendirici boş sonuç: deney %{rb.mde_rel:.2f} büyüklüğünde bir etkiyi "
                   f"görebilecek güçteydi, görmedi.")
    else:
        karar, guven = "Sonuçsuz", "Düşük"
        aksiyon = (f"Güç yetersiz: %{PRATIK} etkiyi görmek için gereken örnekleme ulaşılmamış "
                   f"(MDE %{rb.mde_rel:.2f}). Süre uzatılmalı veya fikir bırakılmalı.")
        ogrenim = "Sonuç yokluğu, etki yokluğu değildir."

    pr = pk.loc[(e, v, BIRINCIL)] if (e, v, BIRINCIL) in pk.index else None
    kayit.append({
        "deney": e, "varyant": int(v), "karar": karar, "guven": guven,
        "rel": round(float(rb.rel), 3), "alt": round(float(rb.rel_alt), 3),
        "ust": round(float(rb.rel_ust), 3), "p": float(rb.p),
        "bh": bool(rb.bh), "bonferroni": bool(rb.bonferroni),
        "mde": round(float(rb.mde_rel), 3),
        "n": int(rb.count_c + rb.count_t), "sure": round(float(rb.sure), 1),
        "koruyucu_anlamli": int(len(kor_anl)), "koruyucu_ters": int(len(ters)),
        "sorun": ", ".join(sorun) if sorun else "",
        "peeking_erken": (None if pr is None or not bool(pr.hic_anlamli) else round(float(pr.ilk_gun), 1)),
        "peeking_yanlis": (None if pr is None else bool(pr.hic_anlamli and not pr.son_anlamli)),
        "aksiyon": aksiyon, "ogrenim": ogrenim,
    })
G = pd.DataFrame(kayit)

SIRA = ["Uygula", "Geri al", "Koruyucu çatışması", "Etki küçük", "Etkisiz", "Sonuçsuz",
        "Veri yetersiz", "Geçersiz"]
S["karar_dagilim"] = [{"karar": k, "adet": int((G.karar == k).sum()),
                       "oran": round(float((G.karar == k).mean()) * 100, 1)} for k in SIRA]
S["karar_ozet"] = {
    "treatment": int(len(G)), "deney": int(G.deney.nunique()),
    "aksiyon_alinabilir": int(G.karar.isin(["Uygula", "Geri al"]).sum()),
    "okunamaz": int(G.karar.isin(["Geçersiz", "Veri yetersiz"]).sum()),
    "bilgilendirici_bos": int((G.karar == "Etkisiz").sum()),
    "gucsuz": int((G.karar == "Sonuçsuz").sum()),
    "peeking_tuzagina_dusecek": int(G.peeking_yanlis.fillna(False).sum()),
}
S["guven_dagilim"] = {k: int((G.guven == k).sum()) for k in ["Yüksek", "Orta", "Düşük", "—"]}

# gunluk: en dikkat cekici 14 kayit (her karar turunden en az bir ornek)
sec = []
for k in SIRA:
    alt = G[G.karar == k]
    if len(alt):
        sec += list(alt.reindex(alt.rel.abs().nlargest(min(3, len(alt))).index).index)
S["gunluk"] = G.loc[sorted(set(sec))].sort_values(
    "karar", key=lambda s: s.map({k: i for i, k in enumerate(SIRA)})).to_dict("records")

# karar x guven capraz tablosu
S["karar_guven"] = [{"karar": k, **{g: int(((G.karar == k) & (G.guven == g)).sum())
                                    for g in ["Yüksek", "Orta", "Düşük", "—"]}} for k in SIRA]

G.to_pickle(OUT / "gunluk.pkl")
json.dump(S, open(OUT / "karar.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(f"{S['karar_ozet']['treatment']} treatment, {S['karar_ozet']['deney']} deney")
for x in S["karar_dagilim"]:
    print(f"  {x['karar']:22s} {x['adet']:>3}  (%{x['oran']})")
print("\nozet:", S["karar_ozet"])
print("guven:", S["guven_dagilim"])
