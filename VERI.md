# Veri kaynağı

## ASOS Digital Experiments Dataset

| | |
|---|---|
| **Yayımcı** | ASOS.com (Liu, Mao, Kang, Ostvold ve ark.) |
| **Barındıran** | OSF — Center for Open Science |
| **Bağlantı** | https://osf.io/64jsb/ |
| **Kalıcı kimlik** | DOI [10.17605/OSF.IO/64JSB](https://doi.org/10.17605/OSF.IO/64JSB) |
| **Lisans** | CC BY 4.0 — atıf şartıyla her kullanıma (ticari dahil) izin verir |
| **Dosya** | `asos_digital_experiments_dataset.csv` · 2,7 MB · 24 153 satır |
| **Dönem** | 2019–2020 (takvim tarihleri anonimleştirme sırasında silinmiş) |

## İçerik

78 deney, 99 treatment kolu, 4 karar metriği, 396 metrik serisi. Her satır bir
deney-kol-metrik-zaman noktasının **kümülatif** özeti.

| Alan | Açıklama |
|---|---|
| `experiment_id` | 6 karakterlik anonim deney kimliği |
| `variant_id` | Deney içindeki treatment kolu (tek başına treatment'ı tanımlamaz) |
| `metric_id` | Karar metriği (1–4); metriğin ne olduğu veride yok |
| `time_since_start` | Deney başlangıcından geçen gün (0,5 veya 1 günlük adımlarla) |
| `count_c` / `count_t` | Kontrol / treatment kolundaki kümülatif kullanıcı sayısı |
| `mean_c` / `mean_t` | Kolların o ana kadarki örneklem ortalaması |
| `variance_c` / `variance_t` | Örneklem varyansı — 779 satırda eksik |

## Veride olmayan, bu yüzden yapılamayan analizler

- **Kullanıcı kimliği yok** → tekrar eden kullanıcı, kollar arası sızma ve kullanıcı
  segmenti analizi yapılamıyor. Veri kol düzeyinde toplulaştırılmış.
- **Takvim tarihi yok** → hafta günü ve mevsim etkileri ayrıştırılamıyor.
- **Metrik adı ve yönü yok** → "birincil / koruyucu" ataması ve "arttı = iyi" çevirisi
  raporun ilan edilmiş tercihidir, veriden okunmuş değil.
- **Örneklem planı / durdurma kuralı yok** → peeking analizi bir simülasyondur;
  ASOS'un gerçekten peeking yaptığını söylemez.
- **Deney adı, hipotez, karar kaydı yok** → rapordaki deney günlüğü bir kayıttan
  aktarılmadı, veriden yeniden kuruldu.

## Bu depoda nasıl ele alındı

- Ham CSV yalnızca `veri/` klasöründe durur; rapora **tek bir ham satır bile** aktarılmadı.
- `rapor.html` yalnızca toplulaştırılmış sonuçları, testleri ve grafikleri içerir.
- Analiz betikleri `python -P` ile çalıştırıldı (indirilen verinin bulunduğu dizin
  `sys.path`'e girmesin diye); dosya yolları argüman olarak geçirildi.

## Tekrar üretmek için

```
veri/asos_digital_experiments_dataset.csv   # OSF'ten indir
python -P kod/01_incele.py
python -P kod/02_hazirla.py
python -P kod/03_kalite.py
python -P kod/04_analiz.py
python -P kod/05_peeking.py
python -P kod/06_karar.py
python -P kod/07_grafik.py
python -P kod/08_rapor.py                   # rapor.html üretir
```

Gereken paketler: `pandas`, `numpy`, `scipy`.
