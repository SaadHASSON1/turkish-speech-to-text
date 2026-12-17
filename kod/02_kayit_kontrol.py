# 02_kayit_kontrol.py
# Kayıtları kontrol eder: eksik dosya var mı, süre, genlik, yaklaşık SNR.
# Ayrıca bir cümlenin sessiz ve gürültülü dalga formunu yan yana çizer.
#
# Kullanım: .venv/bin/python kod/02_kayit_kontrol.py [cümle_no]

import sys
import os
import numpy as np
import soundfile as sf
import matplotlib.pyplot as plt

PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 16000


def yaklasik_snr(ses):
    """Kabaca SNR (dB): en sessiz %10'luk kısım gürültü, en yüksek %10'luk kısım konuşma kabul edilir."""
    pencere = int(0.025 * SR)
    enerjiler = np.array([np.mean(ses[i:i + pencere] ** 2) + 1e-12
                          for i in range(0, len(ses) - pencere, pencere)])
    enerjiler.sort()
    k = max(1, len(enerjiler) // 10)
    return 10 * np.log10(np.mean(enerjiler[-k:]) / np.mean(enerjiler[:k]))


def main():
    with open(os.path.join(PROJE, "kod", "cumleler.txt"), encoding="utf-8") as f:
        n = len([s for s in f if s.strip()])

    for ortam in ("sessiz", "hafif_gurultu", "gurultulu"):
        klasor = os.path.join(PROJE, "kayitlar", ortam)
        eksik, sureler, snrler = [], [], []
        for i in range(1, n + 1):
            yol = os.path.join(klasor, f"cumle_{i:02d}.wav")
            if not os.path.exists(yol):
                eksik.append(i)
                continue
            ses, sr = sf.read(yol)
            assert sr == SR, f"{yol}: örnekleme frekansı {sr}, 16000 olmalı"
            sureler.append(len(ses) / sr)
            snrler.append(yaklasik_snr(ses))
        print(f"\n== {ortam} ==")
        print(f"  Kayıt sayısı: {n - len(eksik)}/{n}" + (f"   Eksik: {eksik}" if eksik else ""))
        if sureler:
            print(f"  Süre: ort {np.mean(sureler):.1f} sn (min {min(sureler):.1f}, max {max(sureler):.1f})")
            print(f"  Yaklaşık SNR: ort {np.mean(snrler):.1f} dB")

    no = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    fig, eksenler = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
    for eksen, ortam in zip(eksenler, ("sessiz", "gurultulu")):
        yol = os.path.join(PROJE, "kayitlar", ortam, f"cumle_{no:02d}.wav")
        if os.path.exists(yol):
            ses, sr = sf.read(yol)
            t = np.arange(len(ses)) / sr
            eksen.plot(t, ses, linewidth=0.5)
        eksen.set_title(f"Cümle {no} - {ortam}")
        eksen.set_ylabel("Genlik")
    eksenler[-1].set_xlabel("Zaman (sn)")
    plt.tight_layout()
    cikti = os.path.join(PROJE, "sonuclar", "grafikler", f"dalga_formu_cumle_{no:02d}.png")
    os.makedirs(os.path.dirname(cikti), exist_ok=True)
    plt.savefig(cikti, dpi=150)
    print(f"\nGrafik: {cikti}")


if __name__ == "__main__":
    main()
