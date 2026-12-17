# 01_kayit.py
# Kendi sesimle Türkçe cümleleri kaydeder (16 kHz, mono, WAV).
#
# Kullanım (proje klasöründe):
#   .venv/bin/python kod/01_kayit.py sessiz       -> sessiz odada kayıt
#   .venv/bin/python kod/01_kayit.py gurultulu    -> gürültülü ortamda kayıt
#   .venv/bin/python kod/01_kayit.py sessiz 7     -> sadece 7. cümleyi tekrar kaydet
#
# Her cümle için: Enter'a bas, cümleyi oku, bitince tekrar Enter'a bas.

import sys
import os
import queue
import numpy as np
import sounddevice as sd
import soundfile as sf

SR = 16000  # örnekleme frekansı (Hz)
PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUMLE_DOSYASI = os.path.join(PROJE, "kod", "cumleler.txt")


def cumleleri_oku():
    with open(CUMLE_DOSYASI, encoding="utf-8") as f:
        return [satir.strip() for satir in f if satir.strip()]


def kaydet(dosya_yolu):
    """Enter ile başlar, Enter ile biter. Sesi WAV olarak kaydeder."""
    q = queue.Queue()

    def callback(indata, frames, time, status):
        q.put(indata.copy())

    input("   Hazır olunca Enter'a bas ve oku...")
    with sd.InputStream(samplerate=SR, channels=1, dtype="float32", callback=callback):
        input("   >>> KAYIT BAŞLADI. Bitince Enter'a bas.")
    parcalar = []
    while not q.empty():
        parcalar.append(q.get())
    if not parcalar or sum(len(p) for p in parcalar) < 0.5 * SR:
        # Enter'a çok hızlı iki kere basılırsa kayıt boş kalır: tekrar dene
        print("   UYARI: Kayıt boş veya çok kısa (Enter'a iki kere hızlı basıldı?). Tekrar deneyelim.")
        return False
    ses = np.concatenate(parcalar)[:, 0]
    sf.write(dosya_yolu, ses, SR)
    sure = len(ses) / SR
    tepe = np.max(np.abs(ses))
    print(f"   Kaydedildi: {os.path.basename(dosya_yolu)}  ({sure:.1f} sn, tepe genlik {tepe:.2f})")
    if tepe < 0.05:
        print("   UYARI: Ses çok kısık. Mikrofona biraz daha yakın konuş.")
    if tepe > 0.99:
        print("   UYARI: Ses kırpılmış (clipping). Biraz uzaklaş.")
    return True


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("sessiz", "hafif_gurultu", "gurultulu"):
        print("Kullanım: python kod/01_kayit.py sessiz|hafif_gurultu|gurultulu [cümle_no | baslangic_no+]")
        print("  Örnek: ... gurultulu 7    -> sadece 7. cümle")
        print("  Örnek: ... gurultulu 24+  -> 24. cümleden sona kadar")
        return
    ortam = sys.argv[1]
    klasor = os.path.join(PROJE, "kayitlar", ortam)
    os.makedirs(klasor, exist_ok=True)

    cumleler = cumleleri_oku()

    # Metinleri baştan yaz (değerlendirmede referans olarak kullanılacak)
    with open(os.path.join(klasor, "metinler.tsv"), "w", encoding="utf-8") as f:
        for i, c in enumerate(cumleler, 1):
            f.write(f"cumle_{i:02d}.wav\t{c}\n")

    numaralar = range(1, len(cumleler) + 1)
    if len(sys.argv) == 3:
        arg = sys.argv[2]
        if arg.endswith("+"):
            numaralar = range(int(arg[:-1]), len(cumleler) + 1)
        else:
            numaralar = [int(arg)]

    print(f"Ortam: {ortam}  |  Mikrofon: {sd.query_devices(kind='input')['name']}")
    for i in numaralar:
        print(f"\n[{i}/{len(cumleler)}]  {cumleler[i - 1]}")
        while not kaydet(os.path.join(klasor, f"cumle_{i:02d}.wav")):
            print(f"\n[{i}/{len(cumleler)}]  {cumleler[i - 1]}")
    print("\nBitti.")


if __name__ == "__main__":
    main()
