# 03_veri_hazirla.py
# MediaSpeech Türkçe veri setini hazırlar:
#   1) veri/TR.tgz dosyasını açar (bir kere)
#   2) her ses dosyasını metniyle eşleştirir
#   3) metni temizler (küçük harf, noktalama yok, sadece Türkçe harfler)
#   4) çok kısa / çok uzun / rakam içeren örnekleri çıkarır
#   5) eğitim / doğrulama / test olarak böler (%80 / %10 / %10)
#   6) listeleri veri/*.tsv olarak kaydeder ve istatistikleri yazar
#
# Kullanım: .venv/bin/python kod/03_veri_hazirla.py

import os
import re
import glob
import random
import tarfile
import soundfile as sf

PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERI = os.path.join(PROJE, "veri")
ARSIV = os.path.join(VERI, "TR.tgz")
SES_KLASORU = os.path.join(VERI, "TR")

ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz "  # 29 harf + boşluk
MIN_SURE, MAX_SURE = 1.0, 15.0  # saniye
TOHUM = 42


def turkce_kucuk_harf(metin):
    """Python'un lower() fonksiyonu 'I' harfini 'i' yapar; Türkçede 'ı' olmalı."""
    metin = metin.replace("I", "ı").replace("İ", "i")
    return metin.lower()


def metni_temizle(metin):
    metin = turkce_kucuk_harf(metin)
    metin = metin.replace("â", "a").replace("î", "i").replace("û", "u")
    metin = re.sub(r"[’'`´]", "", metin)          # kesme işareti: türkiye'nin -> türkiyenin
    metin = re.sub(r"[^\w\s]", " ", metin)        # noktalama -> boşluk
    metin = re.sub(r"\s+", " ", metin).strip()
    return metin


def main():
    if not os.path.isdir(SES_KLASORU):
        print("Arşiv açılıyor...")
        with tarfile.open(ARSIV) as t:
            t.extractall(VERI, filter="data")

    ses_dosyalari = sorted(glob.glob(os.path.join(VERI, "**", "*.flac"), recursive=True) +
                           glob.glob(os.path.join(VERI, "**", "*.wav"), recursive=True))
    print(f"Bulunan ses dosyası: {len(ses_dosyalari)}")

    ornekler, atilan = [], {"metin yok": 0, "rakam/yabancı harf": 0, "süre": 0}
    for yol in ses_dosyalari:
        txt = os.path.splitext(yol)[0] + ".txt"
        if not os.path.exists(txt):
            atilan["metin yok"] += 1
            continue
        with open(txt, encoding="utf-8") as f:
            metin = metni_temizle(f.read())
        if not metin or any(h not in ALFABE for h in metin):
            atilan["rakam/yabancı harf"] += 1
            continue
        bilgi = sf.info(yol)
        sure = bilgi.frames / bilgi.samplerate
        if not (MIN_SURE <= sure <= MAX_SURE):
            atilan["süre"] += 1
            continue
        ornekler.append((os.path.relpath(yol, PROJE), sure, metin))

    random.Random(TOHUM).shuffle(ornekler)
    n = len(ornekler)
    bolumler = {
        "egitim": ornekler[: int(0.8 * n)],
        "dogrulama": ornekler[int(0.8 * n): int(0.9 * n)],
        "test": ornekler[int(0.9 * n):],
    }
    for ad, liste in bolumler.items():
        with open(os.path.join(VERI, f"{ad}.tsv"), "w", encoding="utf-8") as f:
            f.write("yol\tsure\tmetin\n")
            for yol, sure, metin in liste:
                f.write(f"{yol}\t{sure:.2f}\t{metin}\n")

    print(f"Atılan: {atilan}")
    print(f"Kalan örnek: {n}")
    for ad, liste in bolumler.items():
        saat = sum(s for _, s, _ in liste) / 3600
        print(f"  {ad:10s}: {len(liste):5d} örnek, {saat:.2f} saat")
    sureler = [s for _, s, _ in ornekler]
    print(f"Süre: ort {sum(sureler) / n:.1f} sn, min {min(sureler):.1f}, max {max(sureler):.1f}")
    kelimeler = [k for _, _, m in ornekler for k in m.split()]
    print(f"Toplam kelime: {len(kelimeler)}, farklı kelime: {len(set(kelimeler))}")
    print("Örnek metin:", ornekler[0][2])


if __name__ == "__main__":
    main()
