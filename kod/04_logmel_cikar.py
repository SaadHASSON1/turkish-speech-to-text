# 04_logmel_cikar.py
# Ses dosyalarından log-Mel özelliklerini çıkarır ve .npy olarak kaydeder.
#
#   mediaspeech : veri/{egitim,dogrulama,test}.tsv içindeki tüm sesler
#                 + test seti için AWGN eklenmiş sürümler (SNR 20, 10, 0 dB)
#   kendi       : kayitlar/{sessiz,gurultulu}/ içindeki kendi kayıtlarım
#                 + sessiz kayıtlara AWGN eklenmiş sürümler (SNR 20, 10, 0 dB)
#
# Çıktı: veri/ozellikler/<grup>/<ad>.npy  (float16, boyut: çerçeve x n_mels)
#        veri/ozellikler/<grup>.tsv       (ozellik yolu, çerçeve sayısı, metin)
#
# Kullanım:
#   .venv/bin/python kod/04_logmel_cikar.py            -> ikisi de
#   .venv/bin/python kod/04_logmel_cikar.py mediaspeech
#   .venv/bin/python kod/04_logmel_cikar.py kendi

import os
import sys
import time
import numpy as np
from ozellik import ses_yukle, log_mel, awgn_ekle, N_FFT, HOP, N_MELS

PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERI = os.path.join(PROJE, "veri")
CIKTI = os.path.join(VERI, "ozellikler")
SNR_LISTESI = [20, 10, 0]


def grup_kaydet(grup, ornekler, snr=None):
    """ornekler: [(ses_yolu, metin), ...]  ->  her biri için log-Mel .npy"""
    klasor = os.path.join(CIKTI, grup)
    os.makedirs(klasor, exist_ok=True)
    satirlar = []
    t0 = time.time()
    for i, (ses_yolu, metin) in enumerate(ornekler):
        ad = os.path.splitext(os.path.basename(ses_yolu))[0]
        npy_yolu = os.path.join(klasor, ad + ".npy")
        if os.path.exists(npy_yolu):                     # daha önce çıkarıldıysa atla
            cerceve = np.load(npy_yolu, mmap_mode="r").shape[0]
        else:
            y = ses_yukle(ses_yolu)
            if snr is not None:
                y = awgn_ekle(y, snr, tohum=i)
            M = log_mel(y).T.astype(np.float16)           # (çerçeve, n_mels)
            np.save(npy_yolu, M)
            cerceve = M.shape[0]
        satirlar.append((os.path.relpath(npy_yolu, PROJE), cerceve, metin))
        if (i + 1) % 500 == 0:
            print(f"   {grup}: {i + 1}/{len(ornekler)}  ({time.time() - t0:.0f} sn)")

    with open(os.path.join(CIKTI, grup + ".tsv"), "w", encoding="utf-8") as f:
        f.write("ozellik\tcerceve\tmetin\n")
        for yol, c, m in satirlar:
            f.write(f"{yol}\t{c}\t{m}\n")
    print(f"{grup:22s}: {len(satirlar):5d} dosya, {time.time() - t0:.0f} sn")


def mediaspeech():
    for bolum in ["egitim", "dogrulama", "test"]:
        tsv = os.path.join(VERI, bolum + ".tsv")
        if not os.path.exists(tsv):
            print(f"{tsv} yok. Önce kod/03_veri_hazirla.py çalıştır.")
            return
        ornekler = []
        with open(tsv, encoding="utf-8") as f:
            next(f)                                       # başlık satırı
            for satir in f:
                yol, _, metin = satir.rstrip("\n").split("\t")
                ornekler.append((os.path.join(PROJE, yol), metin))
        grup_kaydet(bolum, ornekler)
        if bolum == "test":
            for snr in SNR_LISTESI:
                grup_kaydet(f"test_snr{snr}", ornekler, snr=snr)


def kendi():
    for ortam in ["sessiz", "gurultulu"]:
        klasor = os.path.join(PROJE, "kayitlar", ortam)
        tsv = os.path.join(klasor, "metinler.tsv")
        if not os.path.exists(tsv):
            print(f"kayitlar/{ortam}: henüz kayıt yok, atlanıyor.")
            continue
        ornekler = []
        with open(tsv, encoding="utf-8") as f:
            for satir in f:
                dosya, metin = satir.rstrip("\n").split("\t")
                yol = os.path.join(klasor, dosya)
                if os.path.exists(yol):
                    ornekler.append((yol, metin))
        grup_kaydet(f"kendi_{ortam}", ornekler)
        if ortam == "sessiz":
            for snr in SNR_LISTESI:
                grup_kaydet(f"kendi_sessiz_snr{snr}", ornekler, snr=snr)


if __name__ == "__main__":
    print(f"Parametreler: sr=16000, n_fft={N_FFT}, hop={HOP}, n_mels={N_MELS}")
    secim = sys.argv[1] if len(sys.argv) > 1 else "hepsi"
    if secim in ("mediaspeech", "hepsi"):
        mediaspeech()
    if secim in ("kendi", "hepsi"):
        kendi()
