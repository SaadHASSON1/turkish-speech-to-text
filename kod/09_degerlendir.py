# 09_degerlendir.py
# Eğitilmiş modeli WER ve CER ile değerlendirir.
#   (a) MediaSpeech test kümesi: temiz + AWGN (SNR 20, 10, 0 dB)
#   (b) Kendi kayıtlarım: sessiz, hafif_gurultu, gurultulu (gerçek gürültü)
#   (c) Ek: kendi sessiz kayıtlarıma AWGN (20, 10, 0 dB) -> yapay ve gerçek gürültü karşılaştırması
#
# WER = (S + D + I) / N   (kelime düzeyinde: yer değiştirme + silme + ekleme)
# CER = aynı formül, harf düzeyinde
#
# Çıktılar:
#   sonuclar/wer_cer_tablosu.csv         -> tüm koşulların özeti
#   sonuclar/tahminler/<kosul>.csv       -> her cümle: referans, tahmin, WER, CER
#   sonuclar/grafikler/d1..d3*.png       -> grafikler
#
# Kullanım:  .venv/bin/python kod/09_degerlendir.py

import os
import re
import sys
import csv
import numpy as np
import jiwer
import librosa
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ozellik import ses_yukle, log_mel, awgn_ekle
import importlib
Tanici = importlib.import_module("08_tani").Tanici   # 08_tani.py içindeki sınıf

PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SONUC = os.path.join(PROJE, "sonuclar")
GRAFIK = os.path.join(SONUC, "grafikler")
TAHMIN = os.path.join(SONUC, "tahminler")
os.makedirs(GRAFIK, exist_ok=True)
os.makedirs(TAHMIN, exist_ok=True)

SNR_LISTESI = [20, 10, 0]
KENDI = ["sessiz", "hafif_gurultu", "gurultulu"]


def metni_temizle(metin):
    """03_veri_hazirla.py ile aynı temizlik: küçük harf, noktalama yok."""
    metin = metin.replace("I", "ı").replace("İ", "i").lower()
    metin = metin.replace("â", "a").replace("î", "i").replace("û", "u")
    metin = re.sub(r"[’'`´]", "", metin)
    metin = re.sub(r"[^\w\s]", " ", metin)
    return re.sub(r"\s+", " ", metin).strip()


def kendi_snr_tahmini(y):
    """06_gurultu_analizi.py ile aynı: en sessiz %10 çerçeve = gürültü."""
    c = librosa.util.frame(y, frame_length=400, hop_length=160)
    enerji = np.mean(c ** 2, axis=0)
    p_g = np.mean(np.sort(enerji)[: max(1, len(enerji) // 10)])
    return 10 * np.log10(max(np.mean(enerji) - p_g, 1e-20) / p_g)


def puanla(ad, referanslar, tahminler, ek=None):
    """Toplam WER/CER (tüm küme birlikte) + her cümle için kayıt."""
    # boş tahmin jiwer'de sorun çıkarmasın
    tahminler = [t if t.strip() else "-" for t in tahminler]
    wer = jiwer.wer(referanslar, tahminler)
    cer = jiwer.cer(referanslar, tahminler)
    with open(os.path.join(TAHMIN, f"{ad}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["referans", "tahmin", "wer", "cer"])
        for r, t in zip(referanslar, tahminler):
            w.writerow([r, t, round(jiwer.wer(r, t), 3), round(jiwer.cer(r, t), 3)])
    satir = {"kosul": ad, "cumle": len(referanslar),
             "WER": round(100 * wer, 1), "CER": round(100 * cer, 1)}
    satir.update(ek or {})
    print(f"{ad:25s} WER %{satir['WER']:5.1f}   CER %{satir['CER']:5.1f}")
    return satir


def main():
    tanici = Tanici()
    tablo = []

    # (a) MediaSpeech test: özellikler 04_logmel_cikar.py ile hazır
    for grup, snr in [("test", "temiz")] + [(f"test_snr{s}", s) for s in SNR_LISTESI]:
        yollar, refs = [], []
        with open(os.path.join(PROJE, "veri", "ozellikler", f"{grup}.tsv"), encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                yollar.append(os.path.join(PROJE, r["ozellik"]))
                refs.append(r["metin"])
        M = [np.load(p).astype(np.float32) for p in yollar]
        hyp = tanici.toplu_ozellikten(M)
        tablo.append(puanla(f"mediaspeech_{grup}", refs, hyp,
                            {"veri": "MediaSpeech", "gurultu": "AWGN" if snr != "temiz" else "yok",
                             "snr_db": snr}))

    # (b) + (c) kendi kayıtlarım
    for seviye in KENDI:
        klasor = os.path.join(PROJE, "kayitlar", seviye)
        sesler, refs = [], []
        with open(os.path.join(klasor, "metinler.tsv"), encoding="utf-8") as f:
            for satir in f:
                if not satir.strip():
                    continue
                dosya, metin = satir.rstrip("\n").split("\t")[:2]
                if dosya == "dosya":     # başlık satırı varsa atla
                    continue
                sesler.append(ses_yukle(os.path.join(klasor, dosya)))
                refs.append(metni_temizle(metin))
        snr_ort = float(np.mean([kendi_snr_tahmini(y) for y in sesler]))
        hyp = tanici.toplu_ozellikten([log_mel(y).T for y in sesler])
        tablo.append(puanla(f"kendi_{seviye}", refs, hyp,
                            {"veri": "Kendi sesim", "gurultu": "gerçek ortam",
                             "snr_db": round(snr_ort, 1)}))

        if seviye == "sessiz":   # (c) sessiz kayıtlara yapay gürültü
            for s in SNR_LISTESI:
                hyp = tanici.toplu_ozellikten([log_mel(awgn_ekle(y, s, tohum=i)).T
                                               for i, y in enumerate(sesler)])
                tablo.append(puanla(f"kendi_sessiz_snr{s}", refs, hyp,
                                    {"veri": "Kendi sesim", "gurultu": "AWGN", "snr_db": s}))

    alanlar = ["kosul", "veri", "gurultu", "snr_db", "cumle", "WER", "CER"]
    with open(os.path.join(SONUC, "wer_cer_tablosu.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alanlar)
        w.writeheader()
        w.writerows(tablo)

    grafikler(tablo)


def grafikler(tablo):
    k = {s["kosul"]: s for s in tablo}
    etiket = ["Temiz", "20 dB", "10 dB", "0 dB"]

    # d1: MediaSpeech + kendi sessiz, AWGN seviyesine göre WER/CER
    ms = [k["mediaspeech_test"]] + [k[f"mediaspeech_test_snr{s}"] for s in SNR_LISTESI]
    ke = [k["kendi_sessiz"]] + [k[f"kendi_sessiz_snr{s}"] for s in SNR_LISTESI]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for a, olcu in zip(ax, ["WER", "CER"]):
        a.plot(etiket, [s[olcu] for s in ms], "o-", label="MediaSpeech test")
        a.plot(etiket, [s[olcu] for s in ke], "s--", label="Kendi sesim (sessiz + AWGN)")
        for x, s in enumerate(ms):
            a.annotate(f"{s[olcu]:.0f}", (x, s[olcu]), textcoords="offset points", xytext=(0, 6), ha="center")
        a.set_title(f"{olcu} - beyaz Gauss gürültüsü (AWGN)")
        a.set_xlabel("Gürültü seviyesi")
        a.set_ylabel(f"{olcu} (%)")
        a.grid(alpha=0.3)
        a.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(GRAFIK, "d1_awgn_wer_cer.png"), dpi=150)
    plt.close()

    # d2: kendi kayıtlarım, gerçek gürültü seviyeleri (çubuk grafik)
    ad = {"sessiz": "Sessiz oda", "hafif_gurultu": "Hafif gürültü", "gurultulu": "Gürültülü (TV/müzik)"}
    sat = [k[f"kendi_{s}"] for s in KENDI]
    x = np.arange(len(sat))
    fig, a = plt.subplots(figsize=(8, 4))
    b1 = a.bar(x - 0.2, [s["WER"] for s in sat], 0.4, label="WER")
    b2 = a.bar(x + 0.2, [s["CER"] for s in sat], 0.4, label="CER")
    a.bar_label(b1, fmt="%.1f")
    a.bar_label(b2, fmt="%.1f")
    a.set_xticks(x, [f"{ad[s]}\n(SNR≈{k['kendi_' + s]['snr_db']} dB)" for s in KENDI])
    a.set_ylabel("Hata oranı (%)")
    a.set_title("Kendi kayıtlarım: gerçek ortam gürültüsü")
    a.legend()
    a.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(GRAFIK, "d2_kendi_kayitlar.png"), dpi=150)
    plt.close()

    # d3: CER - SNR: yapay (AWGN) ve gerçek gürültü aynı eksende
    fig, a = plt.subplots(figsize=(8, 4.5))
    ms_snr = [s for s in ms[1:]]
    a.plot([s["snr_db"] for s in ms_snr], [s["CER"] for s in ms_snr], "o-", label="MediaSpeech + AWGN")
    a.plot([s["snr_db"] for s in ke[1:]], [s["CER"] for s in ke[1:]], "s--", label="Kendi sesim + AWGN")
    a.plot([s["snr_db"] for s in sat], [s["CER"] for s in sat], "^", ms=10, label="Kendi sesim, gerçek gürültü")
    for s in sat:
        a.annotate(ad[s["kosul"][6:]], (s["snr_db"], s["CER"]), textcoords="offset points", xytext=(5, 5), fontsize=8)
    a.set_xlabel("SNR (dB)")
    a.set_ylabel("CER (%)")
    a.set_title("CER - SNR ilişkisi")
    a.grid(alpha=0.3)
    a.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(GRAFIK, "d3_cer_snr.png"), dpi=150)
    plt.close()


if __name__ == "__main__":
    main()
