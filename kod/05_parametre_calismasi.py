# 05_parametre_calismasi.py
# Log-Mel parametrelerinin etkisini inceler ve grafikleri kaydeder.
#   p1: dalga şekli -> STFT spektrogramı -> log-Mel (adım adım)
#   p2: n_mels etkisi (40 / 80 / 128)
#   p3: pencere (n_fft) ve kaydırma (hop) etkisi (400/160, 800/320, 2048/512)
#   p4: log'un etkisi (log'suz Mel ve log-Mel + değer dağılımları)
#   tablo: her ayar için boyut, çözünürlük ve hesaplama süresi
#
# Çıktı: sonuclar/grafikler/p*.png ve sonuclar/parametre_tablosu.csv
#
# Kullanım:
#   .venv/bin/python kod/05_parametre_calismasi.py              -> otomatik örnek
#   .venv/bin/python kod/05_parametre_calismasi.py kayitlar/sessiz/cumle_01.wav

import os
import sys
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import librosa
import librosa.display
from ozellik import ses_yukle, log_mel, SR

PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAFIK = os.path.join(PROJE, "sonuclar", "grafikler")
os.makedirs(GRAFIK, exist_ok=True)


def ornek_sec():
    """Komut satırında dosya verilmediyse: önce kendi kaydım, yoksa MediaSpeech test örneği."""
    if len(sys.argv) > 1:
        return os.path.join(PROJE, sys.argv[1]) if not os.path.isabs(sys.argv[1]) else sys.argv[1]
    kendi = os.path.join(PROJE, "kayitlar", "sessiz", "cumle_01.wav")
    if os.path.exists(kendi):
        return kendi
    with open(os.path.join(PROJE, "veri", "test.tsv"), encoding="utf-8") as f:
        next(f)
        return os.path.join(PROJE, f.readline().split("\t")[0])


def mel_ciz(ax, M, hop, baslik, sr=SR, log=True):
    img = librosa.display.specshow(M, sr=sr, hop_length=hop, x_axis="time", y_axis="mel",
                                   ax=ax, cmap="magma")
    ax.set_title(baslik)
    ax.set_xlabel("Zaman (s)")
    ax.set_ylabel("Frekans (Hz, Mel ölçeği)")
    plt.colorbar(img, ax=ax, format="%+.0f dB" if log else "%.1e")


def p1_adim_adim(y, ad):
    fig, ax = plt.subplots(3, 1, figsize=(10, 9))
    t = np.arange(len(y)) / SR
    ax[0].plot(t, y, lw=0.5)
    ax[0].set_title(f"1) Ses sinyali (zaman domeni) - {ad}")
    ax[0].set_xlabel("Zaman (s)")
    ax[0].set_ylabel("Genlik")
    ax[0].set_xlim(0, t[-1])

    D = librosa.stft(y, n_fft=400, hop_length=160, window="hann")
    D_db = librosa.amplitude_to_db(np.abs(D), ref=1.0)
    img = librosa.display.specshow(D_db, sr=SR, hop_length=160, x_axis="time", y_axis="hz",
                                   ax=ax[1], cmap="magma")
    ax[1].set_title("2) STFT spektrogramı (n_fft=400, hop=160, 201 frekans kutusu)")
    ax[1].set_xlabel("Zaman (s)")
    ax[1].set_ylabel("Frekans (Hz)")
    plt.colorbar(img, ax=ax[1], format="%+.0f dB")

    mel_ciz(ax[2], log_mel(y), 160, "3) Log-Mel spektrogramı (80 Mel filtresi)")
    fig.tight_layout()
    fig.savefig(os.path.join(GRAFIK, "p1_adim_adim.png"), dpi=150)
    plt.close(fig)


def p2_n_mels(y):
    fig, ax = plt.subplots(3, 1, figsize=(10, 9))
    for i, n in enumerate([40, 80, 128]):
        M = log_mel(y, n_mels=n)
        mel_ciz(ax[i], M, 160, f"n_mels = {n}  ->  boyut {M.shape[0]} x {M.shape[1]}")
    fig.tight_layout()
    fig.savefig(os.path.join(GRAFIK, "p2_n_mels.png"), dpi=150)
    plt.close(fig)


def p3_pencere(y):
    ayarlar = [(400, 160), (800, 320), (2048, 512)]
    fig, ax = plt.subplots(3, 1, figsize=(10, 9))
    for i, (n_fft, hop) in enumerate(ayarlar):
        M = log_mel(y, n_fft=n_fft, hop=hop)
        mel_ciz(ax[i], M, hop,
                f"n_fft={n_fft} ({1000 * n_fft / SR:.0f} ms), hop={hop} ({1000 * hop / SR:.0f} ms)"
                f"  ->  {M.shape[1]} çerçeve")
    fig.tight_layout()
    fig.savefig(os.path.join(GRAFIK, "p3_pencere_hop.png"), dpi=150)
    plt.close(fig)


def p4_log(y):
    S = log_mel(y, log=False)
    L = log_mel(y)
    fig, ax = plt.subplots(2, 2, figsize=(12, 7), gridspec_kw={"width_ratios": [3, 1]})
    mel_ciz(ax[0, 0], S, 160, "Log'suz Mel spektrogramı (doğrusal güç)", log=False)
    mel_ciz(ax[1, 0], L, 160, "Log-Mel spektrogramı (dB)")
    ax[0, 1].hist(S.ravel(), bins=100)
    ax[0, 1].set_title("Değer dağılımı (log'suz)")
    ax[0, 1].set_yscale("log")
    ax[0, 1].set_xlabel("Güç")
    ax[1, 1].hist(L.ravel(), bins=100)
    ax[1, 1].set_title("Değer dağılımı (log)")
    ax[1, 1].set_xlabel("dB")
    fig.tight_layout()
    fig.savefig(os.path.join(GRAFIK, "p4_log_etkisi.png"), dpi=150)
    plt.close(fig)


def tablo():
    """Her ayar için: boyut, zaman/frekans çözünürlüğü, 1 saniyelik veri boyutu, hız."""
    with open(os.path.join(PROJE, "veri", "test.tsv"), encoding="utf-8") as f:
        next(f)
        yollar = [os.path.join(PROJE, s.split("\t")[0]) for s in f][:50]
    sesler = [ses_yukle(p) for p in yollar]
    toplam_sure = sum(len(s) for s in sesler) / SR

    ayarlar = [  # (n_fft, hop, n_mels, log)
        (400, 160, 40, True), (400, 160, 80, True), (400, 160, 128, True),
        (800, 320, 80, True), (2048, 512, 80, True), (2048, 512, 128, True),
        (400, 160, 80, False),
    ]
    satirlar = ["n_fft;hop;n_mels;log;pencere_ms;hop_ms;cerceve_per_sn;"
                "frekans_cozunurlugu_Hz;deger_per_sn;hesap_suresi_ms_per_sn"]
    for n_fft, hop, n_mels, log in ayarlar:
        t0 = time.time()
        for s in sesler:
            log_mel(s, n_fft=n_fft, hop=hop, n_mels=n_mels, log=log)
        hiz = 1000 * (time.time() - t0) / toplam_sure
        cps = SR / hop
        satirlar.append(f"{n_fft};{hop};{n_mels};{'evet' if log else 'hayir'};"
                        f"{1000 * n_fft / SR:.1f};{1000 * hop / SR:.1f};{cps:.2f};"
                        f"{SR / n_fft:.1f};{cps * n_mels:.0f};{hiz:.2f}")
    yol = os.path.join(PROJE, "sonuclar", "parametre_tablosu.csv")
    with open(yol, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar) + "\n")
    print(f"Tablo ({len(sesler)} dosya, {toplam_sure:.0f} sn ses):")
    print("\n".join(satirlar))


if __name__ == "__main__":
    yol = ornek_sec()
    print("Örnek ses:", os.path.relpath(yol, PROJE))
    y = ses_yukle(yol)
    ad = os.path.basename(yol)
    p1_adim_adim(y, ad)
    p2_n_mels(y)
    p3_pencere(y)
    p4_log(y)
    print("Grafikler kaydedildi: sonuclar/grafikler/p1..p4")
    tablo()
