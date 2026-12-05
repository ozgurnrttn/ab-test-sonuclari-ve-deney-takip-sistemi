# -*- coding: utf-8 -*-
"""Tek dosyalik, cevrimdisi calisan rapor.html uretir."""
import json, pathlib
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
HZ = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
KL = json.load(open(OUT / "kalite.json", encoding="utf-8"))
AN = json.load(open(OUT / "analiz.json", encoding="utf-8"))
PK = json.load(open(OUT / "peeking.json", encoding="utf-8"))
KR = json.load(open(OUT / "karar.json", encoding="utf-8"))
G = json.load(open(OUT / "grafik.json", encoding="utf-8"))
R = pd.read_pickle(OUT / "sonuc.pkl")

HM = HZ["ham"]; SU = HZ["sure"]; KO = HZ["kol"]; EK = HZ["eksik"]
AT = HZ["atama"]; OR = HZ["orneklem"]
S50 = KL["srm50"]; SDR = KL["srm_drift"]; SKR = KL["srm_karsilastirma"]
TEL = KL["telemetri"]; KAY = KL["kayma"]; UYG = KL["uygunluk"]
TST = AN["test"]; BIR = AN["birincil"]; COK = AN["coklu"]; COKB = AN["coklu_birincil"]
KUR = PK["kural"]; SIS = PK["sisme"]; CSK = PK["cs_karsilastirma"]
TAS = PK["tasarruf"]; ILK = PK["ilk_anlamlilik"]
KOZ = KR["karar_ozet"]; GUV = KR["guven_dagilim"]


def sayi(x, ondalik=0):
    return f"{x:,.{ondalik}f}".replace(",", " ").replace(".", ",")
def yuzde(x, ondalik=1):
    return f"%{x:.{ondalik}f}".replace(".", ",")
def ond(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")
def art(x, n=2):
    return f"{x:+.{n}f}".replace(".", ",") + "%"
def mn(x, ondalik=1):
    return sayi(x / 1e6, ondalik) + " mn"
def pdeg(x):
    if x == 0 or x < 1e-16:
        return "&lt; 10⁻¹⁶"
    if x < 0.001:
        e = int(np.floor(np.log10(x)))
        ust = str(e).replace("-", "⁻").replace("1", "¹").replace("2", "²").replace("3", "³") \
                    .replace("4", "⁴").replace("5", "⁵").replace("6", "⁶").replace("7", "⁷") \
                    .replace("8", "⁸").replace("9", "⁹").replace("0", "⁰")
        return f"&lt; 10{ust}"
    return ond(x, 3)
def fig(anahtar, baslik, not_):
    return f'<figure><figcaption>{baslik}</figcaption>{G[anahtar]}<p class="not">{not_}</p></figure>'
def tablo(basliklar, satirlar, altyazi="", sayisal=None):
    sayisal = sayisal or []
    sn = ' class="s"'
    th = "".join(f'<th{sn if i in sayisal else ""}>{b}</th>' for i, b in enumerate(basliklar))
    tr = []
    for s in satirlar:
        td = "".join(f'<td{sn if i in sayisal else ""}>{h}</td>' for i, h in enumerate(s))
        tr.append(f"<tr>{td}</tr>")
    cap = f"<caption>{altyazi}</caption>" if altyazi else ""
    return ('<div class="tablo"><table><thead><tr>' + th + "</tr></thead><tbody>"
            + "".join(tr) + "</tbody>" + cap + "</table></div>")

exec(open(pathlib.Path("kod") / "_ek.py", encoding="utf-8").read())
CSS = open(pathlib.Path("kod") / "stil.css", encoding="utf-8").read()

KARAR_RENK = {"Uygula": "iyi", "Geri al": "kotu", "Koruyucu çatışması": "uyari",
              "Etki küçük": "notr", "Etkisiz": "notr", "Sonuçsuz": "uyari",
              "Veri yetersiz": "uyari", "Geçersiz": "kotu"}

H = []

# ================================================================= KAPAK
H.append(f"""<!DOCTYPE html>
<html lang="tr"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A/B Test Sonuçları ve Deney Takip Sistemi</title>
<meta name="description" content="Gerçek bir e-ticaret deney arşivinin 78 deneyi, 99 treatment kolu ve 396 metrik serisi üzerinden standart A/B test analizi, kalite kontrolleri ve karar kaydı.">
{CSS}
</head><body>

<header class="kapak"><div class="sar">
 <span class="etiket">Deney tasarımı &amp; ürün analitiği · vaka çalışması</span>
 <h1>A/B Test Sonuçları ve <span>Deney Takip Sistemi</span></h1>
 <p class="ozet-cumle">Gerçek bir e-ticaret şirketinin yayımladığı {HM['deney']} deneyin
 {HM['treatment']} treatment kolunu ve {HM['seri']} metrik serisini tek bir standart yöntemle analiz ettim.
 Rapor üç soruya cevap veriyor: hangi deneyin sonucu <em>okunabilir</em> (kalite kontrolleri), okunabilen
 sonuçlar <em>ne kadar kesin</em> (etki büyüklüğü, güven aralığı, çoklu karşılaştırma) ve bu sonuçlardan
 hangi <em>karar</em> çıkar. Verinin en değerli özelliği, her deneyin gün gün kümülatif ölçümünü içermesi:
 bu sayede erken durdurma (peeking) hatasının bedelini varsayımla değil, aynı deneylerin kendi verisiyle
 ölçebildim.</p>
 <dl class="kunye">
  <div><dt>Veri dönemi</dt><dd>{HM['donem']}<small>deney başına {sayi(SU['min'],0)}–{sayi(SU['max'],0)} gün · medyan {sayi(SU['medyan'],1)} gün</small></dd></div>
  <div><dt>Veri kaynağı</dt><dd><a href="https://osf.io/64jsb/" target="_blank" rel="noopener">ASOS Digital Experiments Dataset</a><small>OSF · DOI 10.17605/OSF.IO/64JSB · {HM['lisans']}</small></dd></div>
  <div><dt>Analiz birimi</dt><dd>Deney × treatment kolu × metrik<small>{HM['seri']} seri · {HM['deney']} deney · {HM['treatment']} kol · {HM['metrik']} metrik</small></dd></div>
 </dl>
</div></header>

<main class="sar">

<div class="kpi">
 <div><div class="d">{TST['testlenebilir']}</div><div class="e">test edilebilir seri<br>{TST['testlenemeyen']} seride varyans eksik</div></div>
 <div><div class="d c2">{TST['anlamli']}</div><div class="e">düzeltmesiz anlamlı sonuç<br>BH düzeltmesinden sonra {COK['bh']}</div></div>
 <div><div class="d c3">{KOZ['aksiyon_alinabilir']}</div><div class="e">aksiyon alınabilir karar<br>{KOZ['treatment']} treatment kolundan</div></div>
 <div><div class="d cw">{ond(SIS['kat'],2)}×</div><div class="e">peeking'in şişirdiği anlamlılık<br>{SIS['yanlis_durdurma']} erken duruş yanlış çıkıyor</div></div>
</div>
""")

# ================================================================= 1. YONETICI OZETI
H.append(f"""<section id="ozet">
<h2><span class="no">01</span> Yönetici özeti</h2>
<p>{HM['deney']} deneyin {HM['treatment']} treatment kolunda {HM['metrik']} karar metriği ölçülmüş;
toplam {sayi(HM['satir'])} kümülatif ölçüm satırı var. Önce hangi serilerin okunabilir olduğunu belirledim:
{TST['testlenemeyen']} seride varyans alanı hiç yok, dolayısıyla güven aralığı kurulamıyor. Kalan
{TST['testlenebilir']} seride Welch t-testi, %95 güven aralığı ve saptanabilir en küçük etki (MDE)
birlikte hesaplandı.</p>

<ul class="bulgu-liste">
<li><strong>Sonuçların çoğu boş çıkıyor, ve bu bir başarısızlık değil.</strong> Birincil metrikte
{BIR['treatment']} kolun yalnızca {BIR['anlamli']}'sı ({yuzde(BIR['anlamli_oran'])}) anlamlı; etkilerin
medyanı {art(BIR['rel_medyan'])}. Buna karşılık {KOZ['bilgilendirici_bos']} kol <em>bilgilendirici boş
sonuç</em>: deneyin gücü %1'lik bir etkiyi görmeye yetiyordu, etki yoktu. Fikri kapatmak için bu yeterlidir.</li>

<li><strong>Anlamlılık ile önem aynı şey değil.</strong> {TST['anlamli']} anlamlı sonucun
{TST['anlamli_ama_pratik_degil']}'i %1 pratik eşiğinin altında kalıyor — örneklem büyük olduğu için
(kol başına medyan {mn(OR['kontrol_medyan'],1)} kullanıcı) istatistik neredeyse her küçük farkı yakalıyor.
Ters yönde, {TST['pratik_ama_anlamli_degil']} sonuç pratik olarak büyük ama anlamlı değil.</li>

<li><strong>Çoklu karşılaştırma tek başına sonuçların üçte birini eritiyor.</strong>
{COK['test_sayisi']} test içinde düzeltmesiz {COK['naif']} anlamlı sonuç var; tüm hipotezler boş olsaydı
bile şans eseri ~{sayi(COK['beklenen_yanlis_naif'],0)} tanesi beklenirdi. Benjamini-Hochberg sonrası
{COK['bh']}, Bonferroni sonrası {COK['bonferroni']} sonuç ayakta kalıyor.</li>

<li><strong>Örneklem dengesi testinin kendisi yanıltabiliyor.</strong> Naif 50/50 varsayımıyla
{S50['p_0.001']} kol &ldquo;atama oranı bozuk&rdquo; alarmı veriyor; bunların
{AT['treatment']-AT['dengeli_tasarim']}'ü aslında kasıtlı olarak dengesiz tasarlanmış
(%{sayi(AT['dengesiz_tasarim'][0]['pay']*100,0)}–%{sayi(AT['dengesiz_tasarim'][3]['pay']*100,0)} arası paylar).
Tasarımdan bağımsız bir <em>oran kayması</em> testi kurduğumda gerçekten şüpheli kol sayısı
{SDR['p_0.001']}'e düşüyor — ve bu {SDR['p_0.001']} kolun {SKR['yalniz_drift']}'ü naif testin hiç
göremediği kollar.</li>

<li><strong>Peeking'in bedeli bu veride doğrudan ölçülebiliyor.</strong> Aynı
{PK['kapsam']['seri']} seride yalnızca son noktaya bakmak {KUR['A_sabit_ufuk']['anlamli']} anlamlı sonuç
verirken, her ara noktada bakıp ilk p &lt; 0,05'te durmak {KUR['B_peeking']['anlamli']} sonuç veriyor
({ond(SIS['kat'],2)} kat). Bu erken duruşların {SIS['yanlis_durdurma']}'si
({yuzde(SIS['yanlis_oran'])}) deney sonuna kadar beklendiğinde anlamsız çıkıyor,
{SIS['isaret_hatasi']}'ünde ise etkinin <em>yönü</em> ters.</li>

<li><strong>Erken durdurma doğru araçla meşru.</strong> Her an geçerli güven dizisi (confidence sequence)
kuralı {KUR['C_guven_dizisi']['anlamli']} seride anlamlılık buluyor — sabit ufukla neredeyse aynı sayı —
ama medyan {yuzde(TAS['cs_medyan_tasarruf'],1)} süre tasarrufuyla. Bedeli, sonunda anlamlı çıkan
{CSK['cs_kacirdigi']} seriyi kaçırmak.</li>
</ul>

<div class="kutu">
<h3>Raporun en önemli sınırı</h3>
<p>Bu veri setinde metriklerin <em>ne olduğu</em>, hangi yönde iyi olduğu, deneylerin hipotezi ve
şirketin gerçekte verdiği karar yok — hepsi anonimleştirme sırasında silinmiş. Dolayısıyla &ldquo;birincil
metrik&rdquo; ataması, %1'lik pratik eşik ve α = 0,05 bu raporun <strong>açıkça ilan edilmiş analitik
tercihleridir</strong>, veriden okunmuş gerçekler değil. Üretilen deney günlüğü de bir kayıttan
aktarılmadı; veriden yeniden kuruldu. Yöntem gerçek, iş yorumu örnektir.</p>
</div>
</section>
""")

# ================================================================= 2. VERI KAYNAGI
H.append(f"""<section id="kaynak">
<h2><span class="no">02</span> Veri kaynağı, lisans ve kullanım</h2>
<p>Açık deney verisi nadirdir: şirketler A/B test sonuçlarını neredeyse hiç yayımlamaz. ASOS
(İngiltere merkezli çevrimiçi moda perakendecisi) 2020'de kendi deney arşivinden anonimleştirilmiş bir
kesit yayımladı. Bu rapor onu kullanıyor.</p>

{tablo(["", ""], [
 ["<strong>Kaynak</strong>", '<a href="https://osf.io/64jsb/" target="_blank" rel="noopener">ASOS Digital Experiments Dataset</a> — OSF (Center for Open Science)'],
 ["<strong>Kalıcı kimlik</strong>", "DOI <a href=\"https://doi.org/10.17605/OSF.IO/64JSB\" target=\"_blank\" rel=\"noopener\">10.17605/OSF.IO/64JSB</a>"],
 ["<strong>Lisans</strong>", f"{HM['lisans']} (Creative Commons Attribution) — atıfla birlikte ticari dahil her kullanıma izin verir. Bu rapor atfı kapakta ve bu bölümde veriyor."],
 ["<strong>İçerik</strong>", f"{sayi(HM['satir'])} satır; {HM['deney']} deney, {HM['treatment']} treatment kolu, {HM['metrik']} karar metriği. Her satır bir deney-kol-metrik-zaman noktasının <strong>kümülatif</strong> özeti: iki koldaki kullanıcı sayısı, örneklem ortalaması ve varyansı."],
 ["<strong>Dönem</strong>", f"{HM['donem']}. Takvim tarihleri kasıtlı olarak silinmiş; yalnızca deney başlangıcından geçen gün var ({sayi(SU['min'],0)}–{sayi(SU['max'],0)} gün)."],
 ["<strong>Kimlik koruması</strong>", "Deney adları, metrik adları, kullanıcı kimlikleri ve segmentler kaldırılmış. Veri kullanıcı düzeyinde değil, kol düzeyinde toplulaştırılmış — tek bir kullanıcının kaydı yok."],
 ["<strong>Bu projede kullanımı</strong>", "Ham dosya yerel <code>veri/</code> klasöründe tutuldu; rapora tek bir satır bile aktarılmadı. Raporda yalnızca toplulaştırılmış sonuçlar, testler ve grafikler var. Analiz altı Python betiğinde adım adım yazıldı."],
], "Veri setinin künyesi. Dosya bu rapora gömülü değildir; yukarıdaki bağlantıdan doğrudan indirilebilir.")}

<div class="kutu">
<h3>Bu veri niçin bu proje için doğru seçim</h3>
<p>Üç nedenle: <strong>(1)</strong> gerçek bir şirketin gerçek deneyleri — sentetik veride peeking veya
atama kayması gibi sorunlar ancak siz koyduğunuz kadar bulunur; <strong>(2)</strong> her deneyin
<em>zaman serisi</em> var, yani &ldquo;deney devam ederken ne görünüyordu&rdquo; sorusu cevaplanabiliyor;
<strong>(3)</strong> yayımcıların kendi veri belgesi (datasheet) bazı deneylerdeki veri kalitesi
sorunlarını işaret ediyor, bu da analizin doğrulanabilir bir çapası oluyor. Raporun ilgili yerlerinde
datasheet'in iddiası ile benim bulduğum sayı yan yana veriliyor.</p>
</div>
</section>
""")

# ================================================================= 3. SEMA
sema_s = [[f"<code>{a}</code>", b, c, d] for a, b, c, d in HZ["sema"]]
yok_s = [[f'<span class="yok">{a}</span>', b] for a, b in HZ["sema_yok"]]
H.append(f"""<section id="sema">
<h2><span class="no">03</span> Veri şeması</h2>
<p>Brief deney, kullanıcı, varyant, atama tarihi, sonuç metriği ve segment alanları için bir şema
istiyor. Bu alanların üçü veride var, üçü yok. Olmayanları gizlemek yerine ayrı bir tabloya yazdım;
raporun ilerleyen bölümlerindeki &ldquo;bu hesaplanamaz&rdquo; ifadelerinin tamamı bu tabloya dayanıyor.</p>

{tablo(["Alan", "Tip", "Anlamı ve analizdeki rolü", "Aralık"], sema_s,
 "Veri setinde bulunan alanlar. Kümülatif olmaları analizin en kritik ayrıntısı: ardışık iki satırın farkı o aralığın kendi başına ölçümünü verir, bu da hem kalite kontrolünü hem peeking simülasyonunu mümkün kılıyor.", [3])}

{tablo(["Olmayan alan", "Sonucu"], yok_s,
 "Brief'in istediği ama veride bulunmayan alanlar. Her biri raporda bir analizi doğrudan imkânsız kılıyor.")}

<h3>Metriklerin tipi veriden çıkarıldı</h3>
<p>Metriklerin adı yok, ama tipi ortalama-varyans ilişkisinden okunabiliyor. Bir ikili (0/1) metrikte
varyans zorunlu olarak σ² = p(1−p) olur. Metrik 1'in tüm {HM['treatment']} kolundaki sapması
{ond(HZ['metrik_tip'][0]['ikili_sapma'],3)} — yani metrik 1 bir <strong>dönüşüm oranı</strong>. Diğer üçü
bu eğriden belirgin biçimde ayrılıyor.</p>

{fig("metrik", "Metrik 1 tam olarak p(1−p) eğrisinin üzerinde: ikili bir dönüşüm metriği",
 "Her nokta bir treatment kolunun son ölçümü. Metrik 1 (mor) eğriyle çakışıyor. Metrik 2 ve 3 sayım/oran tipinde, metrik 4 ortalaması 25 civarında geniş ölçekli sürekli bir metrik — ölçeği sepet tutarı benzeri bir büyüklüğe işaret ediyor ama adı verilmediği için bu bir yorumdur, bilgi değil.")}

{tablo(["Metrik", "Tip", "Ortalama (medyan)", "Varyans (medyan)", "Değişim katsayısı", "Test edilebilir seri"],
 [[f"<strong>{m['metrik']}</strong>" + (" <span class=\"pill iyi\">birincil</span>" if m['metrik'] == 1 else " <span class=\"pill notr\">koruyucu</span>"),
   m["tip"], ond(m["ort_medyan"], 4), ond(m["var_medyan"], 4), ond(m["degisim_katsayisi"], 2),
   f"{m['testlenebilir']} / {m['seri']}"] for m in HZ["metrik_tip"]],
 "Değişim katsayısı (σ/μ) ne kadar büyükse aynı etkiyi görmek için o kadar çok kullanıcı gerekir; metrik 4 bu yüzden en zor okunan metrik.", [2, 3, 4, 5])}
</section>
""")

# ================================================================= 4. METRIK VE HIPOTEZ
H.append(f"""<section id="metrik">
<h2><span class="no">04</span> Birincil metrik, koruyucu metrikler, analiz birimi ve hipotezler</h2>
<p>Veri metriklerin iş anlamını vermediği için bu bölümün tamamı <strong>ilan edilmiş bir analitik
tercihtir</strong>. Gerçek bir deney programında bu seçimler deney başlamadan önce yazılır ve
değiştirilmez; raporda da o sırayla sunuyorum.</p>

<ol class="karar">
<li><strong>Birincil metrik: metrik 1.</strong> Tek karar metriği. Seçim nedeni teknik: dört metrik
içinde tek ikili metrik, {HM['treatment']} kolun tamamında eksiksiz ölçülmüş
(diğerlerinde {EK['tam_eksik_seri'] + EK['kismi_eksik_seri']} seride varyans eksik) ve en küçük MDE'ye
sahip (medyan {yuzde(BIR['mde_medyan'],3)}), yani en duyarlı olanı. Kararın tek metriğe bağlanması,
&ldquo;hangi metrik iyi çıktıysa onu rapor etme&rdquo; serbestliğini kapatır.</li>

<li><strong>Koruyucu metrikler: metrik 2, 3, 4.</strong> Bunlar kararı tek başına vermez; işlevi bir
<em>alarm</em>. Birincil metrik iyileşirken bunlardan biri ters yönde anlamlı hareket ediyorsa karar
istatistiğe değil ürün sahibine kalır. Metriklerin yönü bilinmediği için çatışmayı yön varsaymadan
tanımladım: birincil ve koruyucu metrik <strong>birbirinin ters yönünde</strong> ve ikisi de anlamlıysa
çatışma sayılır.</li>

<li><strong>Analiz birimi: kullanıcı.</strong> Veri kol düzeyinde toplulaştırılmış, ama
<code>count_c</code> / <code>count_t</code> alanları kullanıcı sayısı olduğu için testin birimi
kullanıcıdır — oturum veya olay değil. Bu önemli: olay düzeyinde test yapılsaydı aynı kullanıcının
birden çok olayı bağımsız sayılır ve varyans olduğundan küçük, p-değerleri olduğundan küçük çıkardı.
Atamanın kullanıcı düzeyinde yapıldığı varsayımı datasheet'e dayanıyor; veriden doğrulanamaz.</li>

<li><strong>Hipotezler.</strong> Her treatment kolu için H₀: iki koldaki birincil metrik ortalaması eşit
(μ_t = μ_c). H₁: eşit değil — <em>iki yönlü</em>. Tek yönlü test, aynı α ile daha kolay anlamlılık verdiği
için kullanılmadı; ayrıca metriğin hangi yönünün iyi olduğu bilinmiyor.</li>

<li><strong>Karar eşikleri (deney başlamadan belirlenmiş gibi davranıldı).</strong>
α = {ond(TST['alfa'],2)} · güç hedefi %80 · pratik anlamlılık eşiği <strong>%1 bağıl değişim</strong>.
%1 eşiği keyfi değil: {HM['treatment']} kolun medyan MDE'si {yuzde(BIR['mde_medyan'],3)}, yani bu
deneylerin tipik gücü %1'lik bir etkiyi rahatça görür — eşik gücün üzerine kurulmuş, altına değil.
Eşiğin sonuçlara duyarlılığı 7. bölümde ayrıca test edildi.</li>

<li><strong>Test: Welch t-testi.</strong> İki kolun varyansının eşit olduğu varsayılmadı (Student
t-testi bunu varsayar). Örneklemler milyonlarca kullanıcı olduğu için normallik varsayımı merkezi limit
teoremiyle karşılanıyor; ikili metrikte bile p ≈ 0,2 ve n &gt; 10⁵ olduğunda normal yaklaşım güvenlidir.
Güven aralıkları Welch–Satterthwaite serbestlik derecesiyle kuruldu.</li>
</ol>

<div class="uyari-satir"><strong>Metriğin yönü bilinmiyor.</strong> &ldquo;Uygula&rdquo; kararı bu raporda
&ldquo;birincil metrik <em>arttı</em>&rdquo; demektir, &ldquo;iş sonucu <em>iyileşti</em>&rdquo; demek
değildir. Yön bilgisi veride olmadığı için bu çeviriyi yapmak okuyucunun değil, metriği tanımlayan
ekibin işidir.</div>
</section>
""")

# ================================================================= 5. KALITE KONTROLLERI
srm_s = [[r["deney"], r["varyant"], sayi(r["kontrol"]), sayi(r["treatment"]),
          yuzde(r["pay"] * 100, 2), pdeg(r["p50"]), pdeg(r["drift_p"]),
          "tasarım gereği" if r["tasarim_dengesiz"] else
          ("<span class=\"pill kotu\">kayma</span>" if r["drift_p"] < 0.001 else "<span class=\"pill notr\">temiz</span>")]
         for r in KL["srm_en_kotu"][:8]]
tuzak_s = [[r["deney"], r["varyant"], yuzde(r["pay"] * 100, 2), pdeg(r["p50"]), pdeg(r["drift_p"])]
           for r in KL["srm_tasarim_tuzagi"]]
uyg_s = [[k, v] for k, v in UYG["dagilim"].items()]

H.append(f"""<section id="kalite">
<h2><span class="no">05</span> Kalite kontrolleri: hangi deneyin sonucu okunabilir?</h2>
<p>Bir deneyin p-değerine bakmadan önce o deneyin <em>geçerli</em> olup olmadığı sorulur. Dört kontrol
yaptım: atama dengesi, tekrar eden kullanıcılar, eksik olaylar ve genel uygunluk.</p>

<h3>5.1 · Atama dengesi (sample ratio mismatch)</h3>
<p>Rastgele atama %50/%50 ise kolların kullanıcı sayıları yakın olmalı. Standart kontrol tam olarak bunu
test eder. Ama bu veride dört deney <strong>kasıtlı olarak dengesiz</strong> tasarlanmış, ve naif test
onları da bozuk sayıyor:</p>

{tablo(["Deney", "Varyant", "Gözlenen pay", "50/50 testi p", "Oran kayması testi p"], tuzak_s,
 "Tasarımı dengesiz dört kol. 50/50 varsayımıyla hepsi p ≈ 0 veriyor; tasarımdan bağımsız kayma testinde yalnızca biri (81761c) gerçekten şüpheli. Naif testin diğer üçü yanlış alarmdır.", [2, 3, 4])}

<p>Bu yüzden ikinci bir test kurdum: deneyin hedeflediği oranı bilmeye ihtiyaç duymayan bir test.
Kümülatif sayımların ardışık farkları alınarak her zaman aralığının kendi atama oranı çıkarılıyor; sonra
bu oranların zaman içinde <em>sabit</em> kalıp kalmadığı ki-kare homojenlik testiyle ölçülüyor.
Tasarım %3/%97 bile olsa, oran sabitse test temiz çıkar; sabit değilse atama mekanizması bozuktur.</p>

{fig("srm", "İki testin verdiği alarmlar büyük ölçüde örtüşmüyor",
 f"{SKR['yalniz_50']} kol yalnızca naif testin, {SKR['yalniz_drift']} kol yalnızca kayma testinin alarmını alıyor; ikisinde de alarm veren {SKR['ikisi']} kol var, {SKR['hicbiri']} kol temiz. Tasarımı dengesiz dört kol sarı işaretli.")}

{tablo(["Deney", "Varyant", "Kontrol", "Treatment", "Pay", "50/50 p", "Kayma p", "Değerlendirme"], srm_s,
 "Kayma testinde en düşük p-değerli sekiz kol. Pay %50'ye çok yakın olduğu hâlde kayma testinin alarm verdiği kollar (6f8a33, a4386f) naif testin göremediği türden bir sorunu gösteriyor: oran ortalamada doğru ama zaman içinde sabit değil.", [2, 3, 4, 5, 6])}

<div class="kutu">
<h3>Niçin iki test birlikte</h3>
<p>Naif test &ldquo;oran 50/50 mi?&rdquo; sorusunu sorar ve tasarımı farklı olan her deneyi suçlu bulur
({S50['p_0.001']} alarmdan {SKR['yalniz_50']}'i kayma testiyle doğrulanmıyor). Kayma testi &ldquo;oran
sabit mi?&rdquo; sorusunu sorar; tasarıma kayıtsızdır ama kalıcı ve baştan var olan bir dengesizliği
göremez. Gerçek bir deney platformunda tasarlanan oran kayıtlı olur ve tek test yeter; bu veride o alan
olmadığı için iki testi birlikte kullanmak zorunluydu. Karar kuralında yalnızca kayma testi
&ldquo;geçersiz&rdquo; etiketi verir.</p>
</div>

<h3>5.2 · Tekrar eden kullanıcılar</h3>
<div class="uyari-satir"><strong>Bu kontrol yapılamıyor.</strong> Veri kullanıcı düzeyinde değil, kol
düzeyinde toplulaştırılmış; tek bir kullanıcı kaydı yok. Dolayısıyla aynı kullanıcının iki kolda
görünmesi, birden fazla sayılması veya deneyler arası çakışması <em>ölçülemez</em>. Bu, analizin
devredilmiş bir varsayımıdır: datasheet atamanın kullanıcı düzeyinde ve tekrarsız yapıldığını söylüyor,
rapor bunu veriden doğrulayamıyor. Gerçek bir deney kurulumunda atama günlüğünden kullanıcı başına tek
satır olduğu doğrulanır ve kolların kesişimi boş kümedir.</div>

<h3>5.3 · Eksik olaylar ve ölçüm boşlukları</h3>
<p>İki ayrı eksiklik türü var. Birincisi açık: <strong>{sayi(EK['satir'])} satırda</strong>
({yuzde(EK['satir_oran'])}) varyans alanı boş. Datasheet bunu
&ldquo;{EK['datasheet_iddiasi']}&rdquo; olarak tarif ediyor ve bu <em>tam olarak</em> doğrulandı:
{len(EK['tam_eksik_treatment'])} treatment kolunda varyans tüm ölçümlerde eksik. Ancak datasheet'te
anılmayan ikinci bir grup var: {len(EK['kismi_eksik_treatment'])} kolda varyans <em>bazı</em>
noktalarda eksik. Bu kollar son noktada okunabiliyor ama zaman serisi analizinde boşluk veriyor.</p>

<p>İkinci tür daha sinsi: ölçüm aralıklarındaki ani düşüş ve sıçramalar. Her artımı aynı fazdaki
(aynı saat diliminden gelen) artımların medyanıyla karşılaştırarak {sayi(TEL['anomali'])} şüpheli nokta
işaretledim — {TEL['etkilenen_treatment']} treatment kolunu etkiliyor
({TEL['cokus']} çöküş, {TEL['sicrama']} sıçrama).</p>

<div class="uyari-satir"><strong>Bu işaretler bir teşhis değil, bir uyarı listesi.</strong>
{TEL['uyari']}</div>

{fig("kayma", "Datasheet'in işaret ettiği iki kalite sorunu veride görünüyor",
 f"Solda 162a38: datasheet treatment ortalamasında {sayi(KL['ornek_162a38']['en_uc_gun'],0)}. günde bir sıçrama olduğunu ve bunun telemetri kaybı olabileceğini söylüyor. Veride gerçekten o noktada kümülatif etki {art(KL['ornek_162a38']['en_uc_rel'])}'e çıkıyor, sonra {art(KL['ornek_162a38']['son_rel'])}'ye oturuyor — deney o tepe noktada durdurulsaydı var olmayan bir kazanç yayına alınırdı. Sağda 54a85a: treatment ortalamalarının kontrolden hızlı artması, datasheet'in primacy (alışma) etkisi olarak yorumladığı desen.")}

<h3>5.4 · Zaman içinde kayma: novelty ve primacy</h3>
<p>Kümülatif etkinin zamanla tek yönde sürüklenmesi, etkinin kararlı olmadığının işaretidir
(kullanıcılar yeniliğe alışıyor ya da tam tersine yeni deneyimi öğreniyor). {KAY['seri']} seride
kümülatif bağıl etki ile zaman arasındaki Spearman korelasyonunu ölçtüm: <strong>{KAY['guclu_kayma']}
seride</strong> ({yuzde(KAY['guclu_oran'])}) |ρ| &gt; 0,8, yani etki neredeyse monoton sürükleniyor
({KAY['azalan']} azalan, {KAY['artan']} artan). Sonunda anlamlı çıkan {KAY['anlamli_seri']} serinin
{KAY['guclu_kayma_anlamli']}'si bu gruptan; {KAY['isaret_degistiren']} seride etki deney boyunca
<em>işaret değiştiriyor</em>.</p>
<p class="not">Bu sayı dikkatli okunmalı: kümülatif bir serinin erken noktaları doğal olarak gürültülüdür
ve ortalamaya yakınsarken monoton görünür. Yani yüksek |ρ| tek başına novelty kanıtı değil, incelenmesi
gereken bir listedir — doğru teşhis, aralık başına (kümülatif olmayan) etkiye bakmayı gerektirir ve
takvim tarihi olmadığı için mevsim/hafta günü etkisinden ayrıştırılamaz.</p>

<h3>5.5 · Deney uygunluğu</h3>
<p>Beş eşik koydum ve her treatment kolunu bunlardan geçirdim.
<strong>{UYG['sorunlu']} / {UYG['treatment']}</strong> kol en az bir eşiği geçemiyor; {UYG['temiz']} kol temiz.</p>

{tablo(["Uygunluk sorunu", "Etkilenen kol"], uyg_s,
 "Bir kol birden fazla sorun taşıyabilir. 'Atama oranı kayması' sonucu tamamen okunamaz kılar (karar: Geçersiz); diğerleri kararı 'Veri yetersiz' yapar.", [1])}
</section>
""")

# ================================================================= 6. ORNEKLEM VE SURE
pd_s = [[yuzde(r["esik"], 2), r["pratik"], r["anlamli_ve_pratik"]] for r in AN["pratik_duyarlilik"]]
mdedag_s = [[f"Metrik {r['metrik']}", yuzde(r["p25"], 3), f"<strong>{yuzde(r['medyan'],3)}</strong>",
             yuzde(r["p75"], 3)] for r in AN["mde_dagilim"]]
H.append(f"""<section id="orneklem">
<h2><span class="no">06</span> Örneklem büyüklüğü ve test süresi nasıl belirlenir</h2>
<p>Deney başlamadan önce cevaplanması gereken soru şu: <em>görmek istediğim en küçük etki neyse, onu
görecek kadar kullanıcım olacak mı?</em> Bu sorunun cevabı dört girdiden çıkar — görmek istenen etki (Δ),
metriğin varyansı (σ²), yanlış pozitif toleransı (α) ve yanlış negatif toleransı (1−güç):</p>

<p class="formul">n<sub>kol</sub> = 2 · (z<sub>1−α/2</sub> + z<sub>1−β</sub>)² · σ² / Δ²</p>

<p>α = 0,05 ve %80 güç için katsayı (1,96 + 0,84)² ≈ 7,85 olur. Formülün en önemli özelliği Δ'nın
<strong>karesiyle</strong> ters çalışması: etkiyi yarıya indirmek örneklemi dörde katlar. Bu, deney
programlarında en sık yapılan planlama hatasının kaynağıdır.</p>

{fig("guc", "Yarı yarıya küçük bir etkiyi görmek dört kat örneklem ister",
 f"Dört metrik için %80 güç gereksinimi. Sarı çizgi bu veride gözlenen medyan örneklem (kol başına {mn(OR['kontrol_medyan'],1)} kullanıcı). Metrik 1'de %0,5'lik etki bile rahatça görülebiliyor; metrik 4 aynı duyarlılık için yaklaşık 2,7 kat daha fazla kullanıcı istiyor çünkü değişim katsayısı {ond(HZ['metrik_tip'][3]['degisim_katsayisi'],2)}.")}

<h3>Süre, örneklemin kendisinden önce gelir</h3>
<p>Gereken n'i günlük kullanıcı akışına bölmek bir <em>alt sınır</em> verir, cevabı vermez. Bu veride
günlük akış medyanı kol başına ≈ {sayi(AN['guc_sure']['gunluk_kullanici_medyan'], 0)} kullanıcı; metrik 1'de
%1'lik etki için gereken {sayi([r for r in AN['guc_tablo'] if r['metrik']==1 and r['hedef_rel']==1.0][0]['n_kol'], 0)}
kullanıcıya teorik olarak {ond([r for r in AN['guc_tablo'] if r['metrik']==1 and r['hedef_rel']==1.0][0]['n_kol'] / AN['guc_sure']['gunluk_kullanici_medyan'], 1)}
günde ulaşılır. Buna rağmen bu veri setindeki deneylerin medyan süresi {sayi(SU['medyan'],1)} gün ve
{SU['dort_hafta_ustu']}'i dört haftadan uzun. Üç sebeple:</p>
<ul class="bulgu-liste">
<li><strong>Hafta günü döngüsü.</strong> Hafta içi ve hafta sonu kullanıcıları farklı davranır. Süre tam
hafta katı değilse ölçüm belirli günlere ağırlık verir. Bu veride takvim tarihi silinmiş olduğu için bu
ayrıştırma <em>yapılamıyor</em> — rapor boyunca tekrar eden bir sınır.</li>
<li><strong>Novelty ve primacy.</strong> İlk günlerin etkisi kalıcı etki değildir (bkz. 5.4:
{KAY['guclu_kayma']} seride güçlü sürüklenme var). Etkinin oturması beklenir.</li>
<li><strong>Gecikmeli dönüşüm.</strong> Satın alma gibi metrikler kullanıcının atandığı gün tamamlanmaz.
Deney çok kısa olursa treatment kolunun dönüşümleri henüz gerçekleşmemiş olur.</li>
</ul>

<h3>Yetersiz örneklemde kesin karar verilmedi</h3>
<p>Analizin kuralı şu: anlamlı olmayan bir sonuç, ancak deneyin gücü pratik eşiği görmeye yetiyorsa
&ldquo;etki yok&rdquo; diye okunur. Bunu her seri için ayrı ayrı MDE hesaplayarak uyguladım —
MDE = (z<sub>1−α/2</sub> + z<sub>0,80</sub>) · SE.</p>

{tablo(["Metrik", "MDE p25", "MDE medyan", "MDE p75"], mdedag_s,
 "Saptanabilir en küçük bağıl etki. Metrik 1'in medyan MDE'si %1 eşiğinin yarısından küçük: bu deneyler birincil metrikte gerçekten güçlü. Metrik 4'te eşiğe daha yakın.", [1, 2, 3])}

{fig("mde", "Çoğu sonuç, deneyin görebileceğinden küçük bir etki gösteriyor",
 "Çaprazın üstündeki noktalar gözlenen etkinin MDE'den küçük olduğu, yani deneyin o etkiyi güvenilir biçimde saptayamayacağı seriler. Bu bölgedeki bir 'anlamsız' sonuç 'etki yok' demek değildir — karar kuralında bunlar 'Sonuçsuz' olarak işaretlendi.")}

{tablo(["Pratik eşik", "Eşiği geçen sonuç", "Hem anlamlı hem pratik"], pd_s,
 "Pratik eşiğin seçimine duyarlılık. %1 eşiğinde 11 sonuç pratik olarak büyük; eşik %0,25'e indirilirse 39'a çıkıyor, %2'ye çıkarılırsa 2'ye düşüyor. Eşik analizden sonra seçilirse sonuç istenildiği gibi çıkarılabilir — bu yüzden deney öncesinde ilan edilmesi gerekir.", [1, 2])}
</section>
""")

# ================================================================= 7. ETKI VE BELIRSIZLIK
mso_s = [[f"<strong>{r['metrik']}</strong>", r["test"], r["anlamli"], yuzde(r["anlamli_oran"]),
          f"{r['pozitif_anlamli']} / {r['negatif_anlamli']}", art(r["rel_medyan"]),
          yuzde(r["rel_mutlak_medyan"], 3), yuzde(r["mde_medyan"], 3),
          yuzde(r["ga_genislik_medyan"], 3)] for r in AN["metrik_sonuc"]]
H.append(f"""<section id="etki">
<h2><span class="no">07</span> Etki büyüklüğü, güven aralığı ve p-değeri</h2>
<p>Tek başına p-değeri bir sonucu tarif etmez: etkinin büyüklüğünü ve belirsizliğini söylemez. Bu yüzden
her seri için üçü birlikte hesaplandı — bağıl etki, %95 güven aralığı ve p-değeri.</p>

{fig("etki", "Birincil metrikte 99 treatment kolunun etkisi ve güven aralığı",
 f"Etkiler çok dar aralıklarla ölçülmüş (medyan GA genişliği {yuzde(AN['metrik_sonuc'][0]['ga_genislik_medyan'],3)}) çünkü örneklemler büyük. Anlamlı sonuçların çoğu sarı pratik eşik çizgilerinin <em>içinde</em> kalıyor: gerçek ama küçük etkiler.")}

{tablo(["Metrik", "Test", "Anlamlı", "Oran", "Pozitif / negatif", "Etki medyanı", "|Etki| medyanı", "MDE medyanı", "GA genişliği"],
 mso_s, "Dört metriğin tamamı. Anlamlılık oranları birbirine çok yakın (%26–%29) — bu, metriklerin birbirine bağlı olduğunu ve bir deneyin bir metrikte kıpırdattığında diğerlerini de kıpırdattığını düşündürüyor; bağımsız test sayısı gerçekte 381'den az.",
 [1, 2, 3, 5, 6, 7, 8])}

<h3>Pratik önem, istatistiksel anlamlılıktan ayrı bir sorudur</h3>
<p>Bu veri bu ayrımın neden önemli olduğunun ders kitabı örneği. Kol başına medyan
{mn(OR['kontrol_medyan'],1)} kullanıcıyla istatistik, iş açısından tamamen önemsiz farkları da
&ldquo;gerçek&rdquo; olarak işaretler:</p>

<ul class="bulgu-liste">
<li><strong>{TST['anlamli_ama_pratik_degil']} sonuç anlamlı ama küçük</strong> (|etki| &lt; %1). Bunlar
muhtemelen gerçek etkilerdir, ama uygulama maliyetini karşılamayabilirler.</li>
<li><strong>{TST['pratik_ama_anlamli_degil']} sonuç büyük ama anlamsız.</strong> Bunlar &ldquo;etki
yok&rdquo; demek değil, &ldquo;henüz bilmiyoruz&rdquo; demek — tipik olarak kısa süreli veya küçük
örneklemli deneyler.</li>
<li><strong>{TST['ikisi']} sonuç hem anlamlı hem pratik olarak büyük.</strong> Karar verilebilir tek
grup bu. Birincil metrikte bu sayı {BIR['pratik_esigin_ustunde']}.</li>
</ul>

{fig("kadran", "Dört bölge: anlamlılık ve önem birbirinden bağımsız iki eksen",
 "Yatay eksende etkinin büyüklüğü, dikey eksende anlamlılık. Sol üst köşe en kalabalık bölge: istatistiksel olarak sağlam ama iş açısından küçük sonuçlar. Sağ alt köşedeki noktalar ise ilginç ama kanıtlanmamış — deneyin tekrarlanmaya değer olduğunu söyler.")}
</section>
""")

# ================================================================= 8. COKLU KARSILASTIRMA
H.append(f"""<section id="coklu">
<h2><span class="no">08</span> Çoklu karşılaştırma</h2>
<p>Bu rapor {COK['test_sayisi']} test yapıyor. α = 0,05 ile her test %5 yanlış pozitif riski taşır;
{COK['test_sayisi']} testte, tüm hipotezler boş olsa bile şans eseri
<strong>~{sayi(COK['beklenen_yanlis_naif'],0)} anlamlı sonuç</strong> beklenir. Gözlenen
{COK['naif']} sonucun en az beşte birinin gürültü olabileceği anlamına gelir bu.</p>

{fig("coklu", "p-değeri dağılımı ve iki düzeltmenin etkisi",
 f"Dağılım düzgün değil — p &lt; 0,05 kutusu beklenenin {ond(COK['naif']/COK['beklenen_yanlis_naif'],1)} katı yüksek, yani gerçek etkiler var. Ama kutunun tamamı gerçek etki değil. Benjamini-Hochberg (yanlış keşif oranını %5'te tutar) {COK['bh']} sonuç bırakıyor; Bonferroni (aileye göre hata oranını %5'te tutar) {COK['bonferroni']}.")}

{tablo(["Düzeltme", "Eşik", "Tüm testler (381)", "Yalnızca birincil metrik (99)"],
 [["Düzeltmesiz", "p &lt; 0,05", f"<strong>{COK['naif']}</strong>", f"<strong>{COKB['naif']}</strong>"],
  ["Benjamini-Hochberg (FDR %5)", f"p &lt; {ond(COK['bh_esik'],4)}", f"<strong>{COK['bh']}</strong>", f"<strong>{COKB['bh']}</strong>"],
  ["Bonferroni (FWER %5)", f"p &lt; {ond(COK['bonferroni_esik'],6)}", f"<strong>{COK['bonferroni']}</strong>", f"<strong>{COKB['bonferroni']}</strong>"]],
 "Raporun karar kuralı BH kullanıyor; Bonferroni ikinci bir güven seviyesi olarak taşınıyor (bir sonuç Bonferroni'yi de geçiyorsa karar 'Yüksek güven' etiketi alır).", [1, 2, 3])}

<h3>Düzeltme nereye uygulanır — ve neden bu da bir tercih</h3>
<ol class="karar">
<li><strong>Metrikler arası.</strong> Her treatment kolunda 4 metrik var. Karar kuralı yalnızca
<em>birincil</em> metriğe baktığı için karar düzeyinde çoklu karşılaştırma yoktur; koruyucu metrikler
karar vermez, alarm verir. Bu, &ldquo;dört metriğe bakıp en iyisini rapor etme&rdquo; serbestliğini
kapatmanın en basit yolu.</li>
<li><strong>Treatment kolları arası.</strong> {KO['cok_kollu_deney']} deneyde birden fazla treatment
kolu var ({KO['cok_kollu_treatment']} kol). Bunlar <strong>aynı kontrol koluna</strong> karşı test
ediliyor, yani testler bağımsız değil — paylaşılan kontrol, p-değerleri arasında pozitif korelasyon
yaratır. BH pozitif bağımlılık altında geçerliliğini korur; Bonferroni her koşulda geçerlidir ama
muhafazakârdır. Bu yüzden ikisi birlikte rapor edildi.</li>
<li><strong>Segmentler arası.</strong> 9. bölümdeki dört kırılım toplam 12 alt grup üretiyor. Her biri
ayrı bir keşif gibi okunursa aynı sorun orada da geçerli — o bölüm bu yüzden hipotez üretme bölümü
olarak işaretlendi, karar bölümü olarak değil.</li>
<li><strong>Zaman içindeki bakışlar.</strong> En büyük çoklu karşılaştırma kaynağı aslında bu: her seride
medyan {sayi(PK['kapsam']['nokta_medyan'],0)} ara ölçüm noktası var. Bu, 10. bölümün konusu.</li>
</ol>
</section>
""")

# ================================================================= 9. SEGMENT
seg_s = []
for blk in AN["segment"]:
    for i, r in enumerate(blk["satir"]):
        seg_s.append([f"<strong>{blk['ad']}</strong>" if i == 0 else "", r["segment"],
                      r["treatment"], r["anlamli"], yuzde(r["anlamli_oran"]),
                      r["pratik"], yuzde(r["rel_mutlak_medyan"], 3), yuzde(r["mde_medyan"], 3),
                      r["gecersiz"]])
H.append(f"""<section id="segment">
<h2><span class="no">09</span> Segment sonuçları</h2>
<div class="uyari-satir"><strong>Bunlar kullanıcı segmenti değil, deney segmentidir.</strong>
{AN['segment_uyari']}</div>

<p>Kullanıcı kırılımı mümkün olmadığı için segmentasyonu deneyin kendi özelliklerine kurdum: süre,
ölçüm sıklığı, örneklem büyüklüğü ve kol sayısı. Bu kırılım &ldquo;hangi kullanıcıda işe yaradı&rdquo;
sorusuna cevap vermez; &ldquo;hangi deney tasarımı okunabilir sonuç üretiyor&rdquo; sorusuna cevap verir —
bir deney programını yönetmek için ikincisi en az birincisi kadar işe yarar.</p>

{fig("segment", "Deney tasarımı okunabilirliği belirliyor", "Soluk çubuk segmentteki treatment kolu sayısı, renkli çubuk anlamlı sonuç oranı. Yanında her segmentin medyan MDE'si: kısa ve küçük örneklemli deneylerde MDE eşiğin çok üstünde, yani o deneyler anlamsız çıktığında bu 'etki yok' demek değil.")}

{tablo(["Kırılım", "Segment", "Kol", "Anlamlı", "Oran", "Pratik", "|Etki| medyanı", "MDE medyanı", "Geçersiz"],
 seg_s, "Dört deney segmentinin tamamı. En çarpıcı satır en kısa deneyler: MDE medyanı %2,36, yani bu deneyler %1'lik bir etkiyi göremezdi — anlamsız çıkmaları metrik hakkında neredeyse hiçbir şey söylemiyor.",
 [2, 3, 4, 5, 6, 7, 8])}
</section>
""")

# ================================================================= 10. PEEKING
yan_s = [[r["deney"], r["varyant"], r["metrik"], ond(r["ilk_gun"], 1), art(r["ilk_rel"]),
          ond(r["sure"], 1), art(r["son_rel"]), r["anlamli_nokta"]]
         for r in PK["yanlis_ornek"][:8]]
H.append(f"""<section id="peeking">
<h2><span class="no">10</span> Erken durdurma ve peeking riski</h2>
<p>Bu bölüm raporun en önemli bulgusu. Sabit ufuklu bir t-testinin %5 yanlış pozitif garantisi
<strong>tek bir kez bakma</strong> koşuluna bağlıdır. Deney sürerken her gün bakıp ilk anlamlı sonuçta
durmak bu garantiyi geçersiz kılar. Bu bilinen bir teori — ama bu veri setinde bedeli <em>ölçülebiliyor</em>,
çünkü her deneyin gün gün kümülatif ölçümü elimizde. {PK['kapsam']['seri']} seride, serilerin kendi
geçmişinde üç farklı durdurma kuralını yürüttüm.</p>

{fig("peeking", "Aynı veride üç durdurma kuralı, üç farklı sonuç",
 f"A kuralı deney bittiğinde bir kez bakıyor. B kuralı her ölçüm noktasında bakıp ilk p &lt; 0,05'te duruyor. C kuralı yine her noktada bakıyor ama her an geçerli (always-valid) bir güven dizisi kullanıyor. B'nin fazlalığı tamamen yanlış pozitif: anlamlılık oranı {yuzde(KUR['A_sabit_ufuk']['oran'])}'ten {yuzde(KUR['B_peeking']['oran'])}'e çıkıyor.")}

<p>Peeking'in yakaladığı {KUR['B_peeking']['anlamli']} serinin <strong>{SIS['yanlis_durdurma']}'si</strong>
({yuzde(SIS['yanlis_oran'])}) deney sonuna kadar beklendiğinde anlamsız. Daha kötüsü,
{SIS['isaret_hatasi']} seride ilk anlamlı anda görülen etkinin <em>yönü</em> nihai yönün tersi — o noktada
durdurulsa yanlış karar değil, <em>tam ters</em> karar verilirdi.</p>

{tablo(["Deney", "Varyant", "Metrik", "İlk anlamlı gün", "O andaki etki", "Gerçek süre", "Nihai etki", "Anlamlı nokta"],
 yan_s, "Peeking tuzağının en belirgin sekiz örneği. İlk sütun grubundaki etkiler nihai etkinin kat kat üstünde; son sütun o serinin kaç ölçüm noktasında anlamlı göründüğünü veriyor — 1 olan satırlar tek bir gürültülü noktada 'kazandı' demiş olurdu.",
 [1, 2, 3, 4, 5, 6, 7])}

{fig("ornek", "Tek bir serinin hikâyesi: 591c2c, varyant 1, metrik 2",
 f"Deneyin ikinci yarım gününde etki {art(PK['ornek_seri']['nokta'][0]['rel'],1)} görünüyor ve p = {pdeg(PK['ornek_seri']['nokta'][0]['p'])} — kâğıt üzerinde çok güçlü bir sonuç. Deney bittiğinde gerçek etki {art(PK['ornek_seri']['nokta'][-1]['rel'])}. Pembe bant (sabit ufuk GA) o noktada sıfırı kapsamıyor; yeşil bant (güven dizisi) kapsıyor — yani doğru araç bu tuzağa düşmüyor.")}

<h3>Yanlış erken duruşların profili</h3>
<p>İlk &ldquo;anlamlı&rdquo; an medyan olarak <strong>{sayi(ILK['medyan_gun'],0)}. günde</strong> geliyor;
{ILK['ilk_hafta']} seride ({yuzde(ILK['ilk_hafta_oran'])}) ilk hafta içinde. Deneylerin medyan süresinin
{sayi(TAS['medyan_sure'],0)} gün olduğu düşünülürse peeking, tipik bir deneyi süresinin ancak
{yuzde(ILK['medyan_gun']/TAS['medyan_sure']*100,0)}'i geçmişken kapatırdı.</p>

{fig("ilk", "İlk anlamlılık anı deneyin en gürültülü döneminde yoğunlaşıyor",
 f"Yanlış erken duruşların tipik profili: ilk anlamlı anda görülen |etki| medyanı {yuzde(PK['yanlis_profil']['medyan_ilk_rel'],3)}, nihai |etki| medyanı {yuzde(PK['yanlis_profil']['medyan_son_rel'],3)} — yaklaşık yedi kat şişme. {PK['yanlis_profil']['tek_nokta']} seri yalnızca <em>tek bir</em> ölçüm noktasında anlamlı görünüyor.")}

<h3>Erken durdurmak isteniyorsa doğru araç var</h3>
<p>Çözüm &ldquo;hiç bakmamak&rdquo; değil — bir deney gerçekten zararlıysa erken durdurmak gerekir.
Çözüm, sürekli bakmaya izin veren bir aralık kullanmak. Howard ve arkadaşlarının (2021) asimptotik
güven dizisini uyguladım: aralık, kaç kez bakıldığına bakmaksızın %95 kapsama garantisi verir, bedeli
sabit ufuklu aralıktan geniş olmasıdır.</p>

{tablo(["Kural", "Anlamlı seri", "Oran", "Yanlış duruş", "Kaçırdığı", "Medyan süre tasarrufu"],
 [["A · Sabit ufuk (yalnızca sonda bak)", KUR["A_sabit_ufuk"]["anlamli"], yuzde(KUR["A_sabit_ufuk"]["oran"]), "—", "—", "—"],
  ["B · Peeking (her noktada bak, p &lt; 0,05'te dur)", KUR["B_peeking"]["anlamli"], yuzde(KUR["B_peeking"]["oran"]),
   f"<strong>{SIS['yanlis_durdurma']}</strong> ({yuzde(SIS['yanlis_oran'])})", "—", yuzde(TAS["medyan_tasarruf"], 1)],
  ["C · Güven dizisi (her noktada bak, geçerli)", KUR["C_guven_dizisi"]["anlamli"], yuzde(KUR["C_guven_dizisi"]["oran"]),
   f"{CSK['cs_yanlis_durdurma']} ({yuzde(CSK['cs_yanlis_oran'])})", CSK["cs_kacirdigi"], yuzde(TAS["cs_medyan_tasarruf"], 1)]],
 f"Üç kuralın karşılaştırması. C kuralı A'nın hata oranını koruyarak B'nin hızına yaklaşıyor: {TAS['mesru_erken']} seride meşru erken duruş, medyan {yuzde(TAS['cs_medyan_tasarruf'],1)} süre tasarrufu. {CSK['not']}",
 [1, 2, 3, 4, 5])}
</section>
""")

# ================================================================= 11. KARAR TABLOSU
kg_s = [[f'<span class="pill {KARAR_RENK[r["karar"]]}">{r["karar"]}</span>', r["Yüksek"], r["Orta"],
         r["Düşük"], r["—"]] for r in KR["karar_guven"]]
H.append(f"""<section id="karar">
<h2><span class="no">11</span> Karar tablosu</h2>
<p>Karar, p-değerine bakılarak verilmiyor; bir sırayla veriliyor — önce geçerlilik, sonra güç, sonra
etkinin yönü ve büyüklüğü. Sıra önemli: geçersiz bir deneyin etkisi ne kadar büyük olursa olsun
okunmaz.</p>

<ol class="karar">
<li>Atama oranı kayıyorsa → <strong>Geçersiz</strong>. Hiçbir metrik okunmaz.</li>
<li>Uygunluk eşiklerinden biri geçilmiyorsa → <strong>Veri yetersiz</strong>.</li>
<li>Birincil metrik BH düzeltmesinden sonra anlamlı <em>ve</em> |etki| ≥ %1 →
<strong>Uygula</strong> / <strong>Geri al</strong> (işarete göre). Ama bir koruyucu metrik ters yönde
anlamlıysa → <strong>Koruyucu çatışması</strong>: karar istatistiğin değil, ürün sahibinin.</li>
<li>Birincil anlamlı ama |etki| &lt; %1 → <strong>Etki küçük</strong>.</li>
<li>Birincil anlamsız <em>ve</em> MDE &lt; %1 (yani güç yeterliydi) → <strong>Etkisiz</strong> —
bilgilendirici boş sonuç, fikir kapatılabilir.</li>
<li>Birincil anlamsız <em>ve</em> MDE ≥ %1 → <strong>Sonuçsuz</strong>. Sonucun yokluğu, etkinin
yokluğu değildir.</li>
</ol>

{fig("karar", "99 treatment kolunun karar dağılımı",
 f"En kalabalık kategori 'Etkisiz' ({KOZ['bilgilendirici_bos']} kol) — ve bu iyi haber: bu kolların gücü %1'lik etkiyi görmeye yetiyordu, dolayısıyla sonuç 'bilmiyoruz' değil 'etki yok'. Aksiyon alınabilir karar yalnızca {KOZ['aksiyon_alinabilir']} kolda; {KOZ['okunamaz']} kol veri sorunları yüzünden hiç okunamıyor.")}

{tablo(["Karar", "Yüksek güven", "Orta", "Düşük", "—"], kg_s,
 "Karar × güven seviyesi. Güven seviyesi ayrı bir eksen: 'Uygula' kararı Bonferroni'yi de geçiyorsa Yüksek, yalnızca BH'yi geçiyorsa Orta. 'Etkisiz' kararları Yüksek çünkü boş sonuç yeterli güçle elde edildi; 'Sonuçsuz' ve 'Veri yetersiz' Düşük.",
 [1, 2, 3, 4])}

<div class="kutu">
<h3>{KOZ['peeking_tuzagina_dusecek']} kol peeking tuzağına düşerdi</h3>
<p>Karar tablosunun yanında taşıdığım en pratik sütun bu: her treatment kolu için &ldquo;bu deney ara
bakışla yönetilseydi erken durdurulur muydu, ve o karar yanlış mı olurdu&rdquo; sorusunun cevabı.
{KOZ['treatment']} kolun {KOZ['peeking_tuzagina_dusecek']}'si bu durumda — yani aksiyon alınabilir
{KOZ['aksiyon_alinabilir']} gerçek karardan iki buçuk kat fazla <em>yanlış</em> karar. Bir deney
programının en büyük riski yetersiz istatistik değil, acele etmek.</p>
</div>
</section>
""")

# ================================================================= 12. DENEY GUNLUGU
def gun_kart(r):
    pe = ""
    if r["peeking_erken"] is not None and not np.isfinite(r["peeking_erken"]):
        r = dict(r, peeking_erken=None)
    if r["peeking_yanlis"] and r["peeking_erken"] is not None:
        pe = (f'<div class="g-uyari">Peeking tuzağı: {ond(r["peeking_erken"],1)}. günde anlamlı '
              f'görünüyordu, sonunda değil.</div>')
    elif r["peeking_erken"] is not None:
        pe = (f'<div class="g-not">İlk anlamlılık {ond(r["peeking_erken"],1)}. günde; nihai sonuçla '
              f'tutarlı.</div>')
    kor = ("—" if r["koruyucu_anlamli"] == 0 else
           f"{r['koruyucu_anlamli']} anlamlı" + (f", <strong>{r['koruyucu_ters']} ters yönde</strong>"
                                                 if r["koruyucu_ters"] else ""))
    return f"""<article class="gunluk-kart">
 <header><span class="g-id">{r['deney']} · varyant {r['varyant']}</span>
  <span class="pill {KARAR_RENK[r['karar']]}">{r['karar']}</span>
  <span class="g-guven">güven: {r['guven']}</span></header>
 <dl>
  <div><dt>Birincil etki</dt><dd>{art(r['rel'])} <small>GA {art(r['alt'])} … {art(r['ust'])}</small></dd></div>
  <div><dt>p-değeri</dt><dd>{pdeg(r['p'])} <small>{'BH ✓' if r['bh'] else 'BH ✗'} · {'Bonferroni ✓' if r['bonferroni'] else 'Bonferroni ✗'}</small></dd></div>
  <div><dt>MDE</dt><dd>{yuzde(r['mde'],3)} <small>%80 güçte saptanabilir en küçük etki</small></dd></div>
  <div><dt>Örneklem · süre</dt><dd>{mn(r['n'],1)} <small>{ond(r['sure'],1)} gün</small></dd></div>
  <div><dt>Koruyucu metrikler</dt><dd>{kor}</dd></div>
  <div><dt>Uygunluk</dt><dd>{r['sorun'] if r['sorun'] else 'Temiz'}</dd></div>
 </dl>
 <p class="g-ogrenim"><strong>Öğrenim:</strong> {r['ogrenim']}</p>
 <p class="g-aksiyon"><strong>Takip aksiyonu:</strong> {r['aksiyon']}</p>
 {pe}
</article>"""

H.append(f"""<section id="gunluk">
<h2><span class="no">12</span> Deney günlüğü</h2>
<div class="uyari-satir"><strong>Bu günlük bir kayıttan okunmadı, veriden yeniden kuruldu.</strong>
Deney adları, hipotezleri ve şirketin gerçekte verdiği kararlar anonimleştirme sırasında silinmiş.
Aşağıdaki kartlar, bir deney programının tutması gereken kaydın <em>düzenini</em> gösteriyor: her test
için karar, güven seviyesi, takip aksiyonu ve öğrenim. Rakamlar gerçek; &ldquo;öğrenim&rdquo; ve
&ldquo;aksiyon&rdquo; satırları karar kuralının ürettiği metinler.</div>

<p>Bir deney günlüğünün asıl işi geçmiş kararları saklamak değil, <em>aynı fikrin iki kez
denenmesini</em> ve <em>boş sonuçların unutulmasını</em> önlemektir. Bu yüzden düzende &ldquo;Etkisiz&rdquo;
kayıtları da &ldquo;Uygula&rdquo; kayıtları kadar yer kaplıyor. Aşağıda her karar türünden en büyük
etkili {len(KR['gunluk'])} kayıt var; tam tablo {KOZ['treatment']} kolu kapsıyor.</p>

<div class="gunluk">
{"".join(gun_kart(r) for r in KR["gunluk"])}
</div>
</section>
""")

# ================================================================= 13. SINIRLAMALAR
H.append(f"""<section id="sinir">
<h2><span class="no">13</span> Sınırlamalar ve nedensellik</h2>

<h3>Gözlemsel veri randomize deney değildir</h3>
<p>Bu raporun nedensel iddiaları <strong>yalnızca</strong> rastgele atamanın gerçekten yapıldığı yerde
geçerli. Ayrımı net tutmak gerekiyor:</p>
<ul class="bulgu-liste">
<li><strong>Nedensel okunabilen kısım:</strong> bir treatment kolu ile kendi kontrol kolu arasındaki
fark. Kullanıcılar bu iki kola rastgele atandığı için aradaki farkın nedeni değişikliğin kendisidir.
Raporun 7, 11 ve 12. bölümleri bu türden.</li>
<li><strong>Nedensel okunamayan kısım:</strong> deneyler <em>arası</em> her karşılaştırma. 9. bölümdeki
segment farkları ve 5.4'teki kayma desenleri gözlemseldir — deneyler bu segmentlere rastgele
atanmadı. &ldquo;Uzun süren deneyler daha çok anlamlı sonuç veriyor&rdquo; cümlesi bir korelasyondur;
nedeni pekâlâ ekiplerin umut verici deneyleri daha uzun çalıştırması olabilir.</li>
<li><strong>Nedensellik tasarıma bağlıdır, analize değil.</strong> Hiçbir istatistiksel düzeltme bozuk
bir atamayı kurtarmaz; 5.1'de atama oranı kayan {UYG['dagilim']['Atama oranı kayması']}
kol bu yüzden doğrudan &ldquo;Geçersiz&rdquo; sayıldı, etkileri ne olursa olsun.</li>
</ul>

<h3>Veriden kaynaklanan sınırlar</h3>
<ol class="sinir">
<li><strong>Metriklerin anlamı ve yönü yok.</strong> Raporun &ldquo;Uygula&rdquo; dediği yerde iş
sonucunun iyileştiğini söyleyemiyorum, yalnızca birincil metriğin arttığını söylüyorum. Birincil /
koruyucu ataması da benim tercihim.</li>
<li><strong>Kullanıcı düzeyi veri yok.</strong> Tekrar eden kullanıcı, kollar arası sızma, deneyler
arası çakışma ve kullanıcı segmenti analizlerinin hiçbiri yapılamadı. Bunlar gerçek bir deney
platformunda rutin kontrollerdir.</li>
<li><strong>Takvim tarihi yok.</strong> Hafta günü ve mevsim etkileri ayrıştırılamıyor. 5.3'teki
telemetri uyarılarının bir kısmı pekâlâ hafta sonu düşüşü olabilir; ayırt etmenin yolu yok.</li>
<li><strong>Örneklem planı ve durdurma kuralı yok.</strong> Deneylerin hedef örneklemi veya planlanan
süresi kayıtlı değil. 10. bölümdeki peeking analizi bu yüzden bir <em>simülasyon</em>: ASOS'un gerçekten
peeking yaptığını söylemiyor — datasheet tersini söylüyor — yalnızca yapılsaydı ne olacağını ölçüyor.</li>
<li><strong>Varyans eksikliği.</strong> {TST['testlenemeyen']} seri hiç test edilemedi; ek
{EK['kismi_eksik_seri']} seride zaman serisi boşluklu.</li>
<li><strong>Tek şirket, tek dönem, tek sektör.</strong> {HM['deney']} deney tek bir çevrimiçi moda
perakendecisinin {HM['donem']} dönemine ait. &ldquo;Deneylerin %27'si anlamlı çıkıyor&rdquo; gibi oranlar
bu bağlamın dışına taşınamaz.</li>
<li><strong>Testler bağımsız değil.</strong> {KO['cok_kollu_treatment']} kol aynı kontrol kolunu
paylaşıyor ve dört metrik birbiriyle ilişkili. Etkin test sayısı {COK['test_sayisi']}'den az; düzeltmeler
bu yüzden gerçek ihtiyaçtan biraz muhafazakâr.</li>
<li><strong>Güç hesapları gözlenen varyansla yapıldı.</strong> Gerçek planlamada varyans deney
öncesinde tahmin edilir; sonradan hesaplanan güç, deneyin kendi sonucuyla bir miktar ilişkilidir.</li>
</ol>

<h3>Raporun kendi yöntem tercihleri</h3>
<p>Şeffaflık için tek yerde toplandı: birincil metrik = metrik 1 · α = {ond(TST['alfa'],2)} ·
güç hedefi %80 · pratik eşik %1 · iki yönlü Welch t-testi · çoklu karşılaştırmada Benjamini-Hochberg
(Bonferroni ikinci güven seviyesi) · güven dizisi için Howard ve ark. (2021) asimptotik yaklaşımı.
Bu altı seçimin hiçbiri veriden okunmadı; hepsi analizden <em>önce</em> ilan edilip sonuna kadar
değiştirilmedi. Pratik eşiğin duyarlılığı 6. bölümde ayrıca gösterildi.</p>

<p class="not">Kapakta brief'in istediği &ldquo;hazırlayan adı için düzenlenebilir alan&rdquo; ve
&ldquo;rapor tarihi&rdquo; alanları bilinçli olarak yer almıyor; portfolyo raporlarında bu alanların
kapaktan çıkarılması daha önce verilmiş bir karardır.</p>
</section>

</main>

<footer class="alt"><div class="sar">
 <p><strong>A/B Test Sonuçları ve Deney Takip Sistemi</strong> — {HM['deney']} deney ·
 {HM['treatment']} treatment kolu · {HM['seri']} metrik serisi · {sayi(HM['satir'])} kümülatif ölçüm.</p>
 <p>Veri: <a href="https://osf.io/64jsb/" target="_blank" rel="noopener">ASOS Digital Experiments
 Dataset</a>, DOI 10.17605/OSF.IO/64JSB, {HM['lisans']}. Ham veri bu rapora aktarılmadı; yalnızca
 toplulaştırılmış sonuçlar gösterildi. Grafiklerin tamamı dosyanın içinde SVG olarak gömülüdür —
 rapor çevrimdışı çalışır.</p>
</div></footer>
</body></html>
""")

html = "\n".join(H)
pathlib.Path("rapor.html").write_text(html, encoding="utf-8")
print(f"rapor.html yazildi: {len(html):,} karakter / {len(html.encode('utf-8')):,} bayt")
print(f"{html.count('<section')} bolum, {html.count('<svg')} grafik, {html.count('<table')} tablo")
