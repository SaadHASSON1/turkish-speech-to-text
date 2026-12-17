# 06_gurultu_analizi.py
# Sessiz ve gürültülü sesi karşılaştırır.
#   g1: AWGN eklenmiş sinyaller (SNR 20, 10, 0 dB) - zaman domeni
#   g2: güç spektral yoğunluğu (PSD) - hocanın sigsys.py içindeki my_psd fonksiyonu ile
#   g3: aynı sinyallerin log-Mel spektrogramları
#   g4, g5: kendi kayıtlarım varsa: sessiz oda vs gürültülü ortam (aynı cümle)
#
# Çıktı: sonuclar/grafikler/g*.png
#
# Kullanım:
#   .venv/bin/python kod/06_gurultu_analizi.py            -> otomatik örnek, cümle 1
#   .venv/bin/python kod/06_gurultu_analizi.py 5          -> kendi kayıtlarımda 5. cümle

import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import librosa.display
from ozellik import ses_yukle, log_mel, awgn_ekle, snr_hesapla, SR

PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAFIK = os.path.join(PROJE, "sonuclar", "grafikler")
os.makedirs(GRAFIK, exist_ok=True)

# Hocanın kod klasörü (Dizdaroğlu): sigsys.py buradan import edilir
HOCA_KOD = os.path.join(os.path.dirname(os.path.dirname(PROJE)),
                        "Sinyaller ve Sistemler", "Kod", "Drive (Dizdaroglu)")
sys.path.append(HOCA_KOD)
import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    import sigsys as ss

SNR_LISTESI = [20, 10, 0]
NFFT_PSD = 1024


def psd_db(y):
    """my_psd ile PSD hesaplar ve dB'ye çevirir."""
    Px, f = ss.my_psd(y, NFFT_PSD, SR)
    return f, 10 * np.log10(Px + 1e-20)


def kendi_snr_tahmini(y):
    """Gerçek kayıtta temiz sinyal yok. En sessiz %10 çerçeveyi gürültü kabul ederek SNR tahmini."""
    c = librosa.util.frame(y, frame_length=400, hop_length=160)
    enerji = np.mean(c ** 2, axis=0)
    p_gurultu = np.mean(np.sort(enerji)[: max(1, len(enerji) // 10)])
    p_toplam = np.mean(enerji)
    return 10 * np.log10(max(p_toplam - p_gurultu, 1e-20) / p_gurultu)


def awgn_grafikleri(y, ad):
    sinyaller = [("Temiz", y)] + [(f"SNR {s} dB", awgn_ekle(y, s)) for s in SNR_LISTESI]

    # g1: zaman domeni
    fig, ax = plt.subplots(4, 1, figsize=(10, 8), sharex=True)
    t = np.arange(len(y)) / SR
    for i, (etiket, s) in enumerate(sinyaller):
        ax[i].plot(t, s, lw=0.4)
        if i > 0:
            etiket += f"  (ölçülen SNR: {snr_hesapla(y, s):.1f} dB)"
        ax[i].set_title(etiket)
        ax[i].set_ylabel("Genlik")
    ax[-1].set_xlabel("Zaman (s)")
    fig.suptitle(f"AWGN eklenmiş sinyaller - {ad}")
    fig.tight_layout()
    fig.savefig(os.path.join(GRAFIK, "g1_awgn_dalga.png"), dpi=150)
    plt.close(fig)

    # g2: PSD (my_psd)
    fig, ax = plt.subplots(figsize=(10, 5))
    for etiket, s in sinyaller:
        f, P = psd_db(s)
        ax.plot(f, P, lw=1, label=etiket)
    ax.set_title(f"Güç spektral yoğunluğu (sigsys.my_psd, NFFT={NFFT_PSD})")
    ax.set_xlabel("Frekans (Hz)")
    ax.set_ylabel("PSD (dB/Hz)")
    ax.set_xlim(0, SR / 2)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(GRAFIK, "g2_awgn_psd.png"), dpi=150)
    plt.close(fig)

    # g3: log-Mel
    fig, ax = plt.subplots(4, 1, figsize=(10, 11))
    for i, (etiket, s) in enumerate(sinyaller):
        img = librosa.display.specshow(log_mel(s), sr=SR, hop_length=160, x_axis="time",
                                       y_axis="mel", ax=ax[i], cmap="magma", vmin=-80, vmax=20)
        ax[i].set_title(f"Log-Mel - {etiket}")
        ax[i].set_xlabel("Zaman (s)")
        ax[i].set_ylabel("Hz (Mel)")
        plt.colorbar(img, ax=ax[i], format="%+.0f dB")
    fig.tight_layout()
    fig.savefig(os.path.join(GRAFIK, "g3_awgn_logmel.png"), dpi=150)
    plt.close(fig)


def kendi_karsilastirma(no):
    sessiz = os.path.join(PROJE, "kayitlar", "sessiz", f"cumle_{no:02d}.wav")
    gurultulu = os.path.join(PROJE, "kayitlar", "gurultulu", f"cumle_{no:02d}.wav")
    if not (os.path.exists(sessiz) and os.path.exists(gurultulu)):
        print(f"Kendi kayıtlarım (cümle {no}) henüz yok: g4, g5 atlandı.")
        return
    kayitlar = [("Sessiz oda", ses_yukle(sessiz)), ("Gürültülü ortam", ses_yukle(gurultulu))]

    # g4: dalga + log-Mel
    fig, ax = plt.subplots(2, 2, figsize=(14, 7))
    for j, (etiket, y) in enumerate(kayitlar):
        snr = kendi_snr_tahmini(y)
        t = np.arange(len(y)) / SR
        ax[0, j].plot(t, y, lw=0.4)
        ax[0, j].set_title(f"{etiket} (tahmini SNR ≈ {snr:.1f} dB)")
        ax[0, j].set_xlabel("Zaman (s)")
        ax[0, j].set_ylabel("Genlik")
        img = librosa.display.specshow(log_mel(y), sr=SR, hop_length=160, x_axis="time",
                                       y_axis="mel", ax=ax[1, j], cmap="magma", vmin=-80, vmax=20)
        ax[1, j].set_title(f"Log-Mel - {etiket}")
        plt.colorbar(img, ax=ax[1, j], format="%+.0f dB")
        print(f"{etiket}: tahmini SNR ≈ {snr:.1f} dB")
    fig.suptitle(f"Kendi kaydım, cümle {no}")
    fig.tight_layout()
    fig.savefig(os.path.join(GRAFIK, "g4_kendi_sessiz_gurultulu.png"), dpi=150)
    plt.close(fig)

    # g5: PSD karşılaştırması
    fig, ax = plt.subplots(figsize=(10, 5))
    for etiket, y in kayitlar:
        f, P = psd_db(y)
        ax.plot(f, P, lw=1, label=etiket)
    ax.set_title(f"Kendi kaydım, cümle {no}: PSD (sigsys.my_psd)")
    ax.set_xlabel("Frekans (Hz)")
    ax.set_ylabel("PSD (dB/Hz)")
    ax.set_xlim(0, SR / 2)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(GRAFIK, "g5_kendi_psd.png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    no = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    kendi = os.path.join(PROJE, "kayitlar", "sessiz", f"cumle_{no:02d}.wav")
    if os.path.exists(kendi):
        yol = kendi
    else:
        with open(os.path.join(PROJE, "veri", "test.tsv"), encoding="utf-8") as f:
            next(f)
            yol = os.path.join(PROJE, f.readline().split("\t")[0])
    print("AWGN için örnek:", os.path.relpath(yol, PROJE))
    awgn_grafikleri(ses_yukle(yol), os.path.basename(yol))
    kendi_karsilastirma(no)
    print("Grafikler kaydedildi: sonuclar/grafikler/g*.png")
