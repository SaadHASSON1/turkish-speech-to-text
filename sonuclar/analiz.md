# Sonuçların Analizi (Özgünlük bölümü için taslak)

Kod: `kod/09_degerlendir.py` · Tablo: `sonuclar/wer_cer_tablosu.csv` · Her cümle: `sonuclar/tahminler/*.csv`
Grafikler: `d1_awgn_wer_cer.png`, `d2_kendi_kayitlar.png`, `d3_cer_snr.png` (ek olarak g4/g5: kendi sesim sessiz ve gürültülü log-Mel)

## Tablo: WER ve CER (%)

| Veri | Gürültü | SNR (dB) | Cümle | WER | CER |
|---|---|---|---|---|---|
| MediaSpeech test | yok | temiz | 248 | 78.9 | 23.8 |
| MediaSpeech test | AWGN | 20 | 248 | 92.1 | 34.2 |
| MediaSpeech test | AWGN | 10 | 248 | 105.9 | 49.6 |
| MediaSpeech test | AWGN | 0 | 248 | 128.0 | 70.0 |
| Kendi sesim, sessiz oda | gerçek ortam | ≈36 | 30 | 100.0 | 32.3 |
| Kendi sesim, hafif gürültü | gerçek ortam | ≈30 | 30 | 95.6 | 30.5 |
| Kendi sesim, gürültülü (TV/müzik) | gerçek ortam | ≈23.5 | 30 | 89.7 | 32.7 |
| Kendi sesim, sessiz + AWGN | AWGN | 20 | 30 | 111.0 | 43.3 |
| Kendi sesim, sessiz + AWGN | AWGN | 10 | 30 | 131.6 | 55.6 |
| Kendi sesim, sessiz + AWGN | AWGN | 0 | 30 | 183.8 | 89.5 |

Kendi kayıtlarımdaki SNR değerleri tahmindir: temiz sinyal olmadığı için her kayıtta en sessiz %10 çerçeve gürültü kabul edildi ve 30 cümlenin ortalaması alındı.

## Örnek tanıma sonuçları

| Koşul | Referans | Modelin çıktısı |
|---|---|---|
| Sessiz oda | yapay zeka hayatımızı değiştiriyor | yapayizeke ha yaktımızı değiştiriyor |
| Gürültülü | hastanede doktorlar çok yoğun | hastanede doktollak çok yolun |
| Hafif gürültü | yarın okula erken gideceğim | yarın okula heken gideceğil |
| Sessiz + AWGN 10 dB | bugün hava çok güzel | buruğyn avake ok bryce brdi n i |

## Yorum

**1. CER, WER'den daha anlamlı.** Model kelimeleri çoğu zaman sesine yakın yazıyor ama bir harf bile yanlış olunca kelimenin tamamı hatalı sayılıyor. Ayrıca model bazen bir kelimeyi ikiye bölüyor ("bu gün") veya iki kelimeyi birleştiriyor ("yapayizeke"). Bu da ekleme/silme hatası olarak sayıldığı için WER %100'ün üstüne çıkabiliyor. Modelde dil modeli (sözlük) yok, sadece sesten harf tahmini yapıyor. Bu yüzden harf düzeyindeki CER, modelin sinyal işleme başarısını daha doğru gösteriyor. Temiz test kümesinde CER %23.8, yani harflerin yaklaşık 4'te 3'ü doğru.

**2. AWGN arttıkça hata düzenli olarak artıyor.** MediaSpeech'te CER temizde %23.8, 20 dB'de %34.2, 10 dB'de %49.6, 0 dB'de %70.0. SNR her 10 dB düştüğünde CER yaklaşık 15-20 puan artıyor. Beyaz gürültünün gücü bütün frekanslara eşit dağıldığı için log-Mel spektrogramda konuşmanın olmadığı yerler ve yüksek frekanslar gürültüyle doluyor (g3 grafiği). Model eğitimde gürültülü veri görmediği için bu desenleri tanıyamıyor.

**3. Kendi sesimde hata biraz daha yüksek.** Sessiz kayıtlarımda CER %32.3, MediaSpeech temiz testte %23.8. Sebepleri: model başka konuşmacıların sesiyle (haber/radyo) eğitildi, benim sesim, aksanım ve mikrofonum farklı; ayrıca cümlelerim kısa (birkaç kelime), bu yüzden bir hata oranı daha çok etkiliyor. Yine de çoğu cümle okunabilir şekilde tanındı.

**4. Gerçek ortam gürültüsü, AWGN kadar zarar vermedi.** Kendi kayıtlarımda sessiz, hafif gürültülü ve gürültülü ortam arasında CER neredeyse aynı (%32.3, %30.5, %32.7). Gürültülü ortamın tahmini SNR'ı ≈23.5 dB. Aynı kayıtlara yapay olarak 20 dB AWGN eklediğimde ise CER %43.3'e çıktı. Yani benzer SNR'da gerçek gürültü daha az hata yaptı. Olası nedenleri: TV/müzik gürültüsü zamana göre değişken ve enerjisi daha çok belli frekanslarda olabilir (g5 grafiğinde görülebilir), konuşma ise mikrofona yakın ve baskın. Beyaz gürültü ise bütün frekans bantlarını, özellikle "s, ş, z" gibi seslerin bulunduğu yüksek frekansları kapatıyor. Ayrıca gerçek kayıtlarda SNR 23 dB'nin altına inmedi, AWGN'de ise 10 ve 0 dB'ye kadar indik. 30 cümlelik küçük bir kümede %2'lik fark anlamlı değildir.

**5. Sonuç ve iyileştirme önerileri.** Log-Mel + CNN-BiLSTM-CTC modeli küçük olmasına rağmen (~970 bin parametre, 8 saat veri, sadece CPU) temiz konuşmada harflerin çoğunu doğru buluyor. Gürültüye dayanıklılığı artırmak için: eğitimde gürültü ekleme (veri artırma), daha fazla veri ve konuşmacı, kelime hatalarını azaltmak için dil modeli veya beam search kullanılabilir.
