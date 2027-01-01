# A/B Test Sonuçları ve Deney Takip Sistemi

Gerçek bir e-ticaret şirketinin (ASOS) yayımladığı **78 deneyin 99 treatment kolunu ve
396 metrik serisini** tek bir standart yöntemle analiz eden vaka çalışması.
Ana çıktı tek dosyalık, çevrimdışı çalışan **[`rapor.html`](rapor.html)**.

| | |
|---|---|
| **Veri** | [ASOS Digital Experiments Dataset](https://osf.io/64jsb/) · DOI 10.17605/OSF.IO/64JSB · CC BY 4.0 |
| **Hacim** | 24 153 kümülatif ölçüm · 78 deney · 99 treatment · 4 metrik · 396 seri · 2019–2020 |
| **Çıktı** | `rapor.html` — ~235 KB, 13 bölüm, 13 gömülü SVG, 15 tablo, Türkçe, mobil uyumlu |
| **Araçlar** | Python · Pandas · numpy · scipy · elle yazılmış SVG |

<!-- ozet -->
## Özet

| | |
|---|---|
| **Sorun** | Bir A/B testinde en pahalı hata sonuca erken varmak. Deney programındaki “kazanan”ların ne kadarı gerçek? |
| **Yaklaşım** | ASOS'un yayımladığı 78 deneyin 99 kolunu ve 396 metrik serisini tek bir standart yöntemle analiz ettim; her gün bakıp erken durmanın (peeking) bedelini aynı deneylerin verisiyle ölçtüm, çoklu karşılaştırma düzeltmesi yaptım ve üç aşamalı bir karar kuralı kurdum. |
| **Bulgu** | Her gün bakıp erken durmak anlamlı bulma oranını %28,9'dan %63,2'ye çıkarıyor; bu erken duruşların %54,2'si deney sonunda anlamsız. 105 anlamlı sonuçtan düzeltme sonrası 43'ü kalıyor. Güven dizisi aynı kararı medyanda %77,2 daha kısa sürede veriyor. |
| **Önerilen aksiyon** | Erken durmak gerekiyorsa sabit p-değeri yerine güven dizisi kullanmak; çok metrikli deneylerde çoklu karşılaştırma düzeltmesi yapmak; karar vermeden önce kolun okunabilirliğini ve gücünü kontrol etmek; okunamayan 16 kol için deney kurulumunu düzeltmek. |

Ayrıntılı anlatım: [ozgurnurettinozturk.com/projeler/ab-test-sonuclari-ve-deney-takip-sistemi](https://ozgurnurettinozturk.com/projeler/ab-test-sonuclari-ve-deney-takip-sistemi)
<!-- /ozet -->

## Rapor ne yapıyor

Üç soruya sırayla cevap veriyor:

1. **Hangi deneyin sonucu okunabilir?** Atama dengesi, eksik olaylar, ölçüm boşlukları
   ve uygunluk eşikleri. 99 kolun 16'sı en az bir eşiği geçemiyor.
2. **Okunabilen sonuç ne kadar kesin?** Etki büyüklüğü, %95 güven aralığı ve p-değeri
   birlikte; pratik önem ile istatistiksel anlamlılık ayrı; 381 test için çoklu
   karşılaştırma düzeltmesi.
3. **Hangi karar çıkar?** Geçerlilik → güç → etki sırasıyla işleyen bir karar kuralı,
   karar × güven çapraz tablosu ve deney günlüğü düzeni.

## Öne çıkan bulgular

- **Peeking'in bedeli varsayımla değil, aynı deneylerin kendi verisiyle ölçüldü.**
  Sabit ufukla 342 serinin 99'u (%28,9) anlamlı; her ara noktada bakıp ilk p < 0,05'te
  durmak 216'ya (%63,2) çıkarıyor — **2,18 kat**. Bu erken duruşların **117'si (%54,2)**
  deney sonuna kadar beklendiğinde anlamsız, 3'ünde etkinin **yönü ters**.
- **Doğru araçla erken durdurmak meşru.** Howard ve ark. (2021) asimptotik güven dizisi
  100 seride (%29,2) anlamlılık buluyor — sabit ufukla neredeyse aynı — ama medyan
  **%77,2 süre tasarrufuyla**. Bedeli, sonunda anlamlı çıkan 30 seriyi kaçırmak.
- **Standart SRM testi yanlış alarm üretiyor.** Naif 50/50 varsayımı 12 kolu "bozuk"
  işaretliyor; bunların 4'ü kasıtlı dengesiz tasarım (%3 – %88,7 paylar). Tasarımdan
  bağımsız bir oran kayması testi kurdum: gerçekten şüpheli kol 4'e düşüyor ve
  bunların 3'ü naif testin hiç göremediği kollar.
- **Anlamlılık ile önem aynı şey değil.** 105 anlamlı sonucun 61'i %1 pratik eşiğinin
  altında (kol başına medyan 3,1 mn kullanıcıyla istatistik her küçük farkı yakalıyor);
  12 sonuç ise pratik olarak büyük ama anlamlı değil.
- **Çoklu karşılaştırma sonuçların üçte birini eritiyor.** 381 testte düzeltmesiz 105
  anlamlı sonuç var; tüm hipotezler boş olsa bile ~19'u beklenirdi.
  Benjamini-Hochberg sonrası 68, Bonferroni sonrası 43 kalıyor.
- **Boş sonuç bir başarısızlık değil.** 99 kolun 64'ü "bilgilendirici boş sonuç":
  deneyin gücü %1'lik bir etkiyi görmeye yetiyordu, etki yoktu. Fikri kapatmak için
  bu yeterli. Aksiyon alınabilir karar yalnızca 8 kolda; 16 kol hiç okunamıyor.
- **Datasheet'in iddiaları doğrulandı ve genişletildi.** Yayımcıların belgesi
  "5 of 99 treatments" varyans eksikliği diyor — birebir uyuşuyor; ancak belgede
  anılmayan 7 kolda varyans **kısmen** eksik. Belgedeki iki kalite örneği (162a38'in
  38. gündeki sıçraması, 54a85a'nın primacy deseni) veride görünüyor ve rapora grafik
  olarak alındı.

## Raporun açıkça ilan ettiği tercihler

Veri setinde metriklerin anlamı, yönü, deneylerin hipotezi ve şirketin verdiği karar
yok. Dolayısıyla şu altı seçim **raporun analitik tercihidir**, veriden okunmuş değil:

birincil metrik = metrik 1 · α = 0,05 · güç hedefi %80 · pratik eşik %1 bağıl değişim ·
iki yönlü Welch t-testi · çoklu karşılaştırmada Benjamini-Hochberg (Bonferroni ikinci
güven seviyesi). Pratik eşiğin sonuçlara duyarlılığı raporun 6. bölümünde ayrıca
gösterildi.

## Dosyalar

```
rapor.html              ana çıktı — tek dosya, çevrimdışı, grafikler gömülü
VERI.md                 veri kaynağı, lisans, yapılamayan analizler, tekrar üretim
kod/01_incele.py        yapı ve bütünlük raporu
kod/02_hazirla.py       şema, metrik tipi çıkarımı, eksik veri haritası
kod/03_kalite.py        iki SRM testi, telemetri anomalileri, kayma, uygunluk
kod/04_analiz.py        Welch testi, güven aralığı, MDE, güç, çoklu karşılaştırma
kod/05_peeking.py       üç durdurma kuralının simülasyonu, güven dizisi
kod/06_karar.py         karar kuralı, karar × güven tablosu, deney günlüğü
kod/07_grafik.py        13 SVG grafik
kod/08_rapor.py         rapor.html üretimi
kod/stil.css            rapor stili
veri/                   ham CSV (depoya alınmaz, OSF'ten indirilir)
cikti/*.json            ara sonuçlar — rapora giren tüm sayılar
cikti/*.pkl             büyük ara dosyalar (depoya alınmaz, boru hattı yeniden üretir)
requirements.txt        gereken paketler
```

Not: kapakta **hazırlayan alanı ve rapor tarihi bilinçli olarak yok** — portfolyo
raporlarında bu alanların kapaktan çıkarılması daha önce verilmiş bir karardır.
