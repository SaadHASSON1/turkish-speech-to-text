# 08_tani.py
# Herhangi bir ses dosyasını (wav, flac, ...) metne çevirir.
#   ses -> 16 kHz mono -> log-Mel -> normalize -> model -> greedy CTC decode
#
# Kullanım:
#   .venv/bin/python kod/08_tani.py kayitlar/sessiz/001.wav [baska.wav ...]
#   .venv/bin/python kod/08_tani.py --model modeller/son.weights.h5 ses.wav
#
# Diğer betikler için:  from tani import ... yerine
#   tanici = Tanici();  metin = tanici.sesten("ses.wav")

import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ozellik import ses_yukle, log_mel
from model import model_kur, normalize, greedy_coz, cikis_uzunlugu

PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VARSAYILAN_MODEL = os.path.join(PROJE, "modeller", "en_iyi.weights.h5")


class Tanici:
    def __init__(self, agirlik=VARSAYILAN_MODEL):
        self.ag = model_kur()
        self.ag.load_weights(agirlik)

    def ozellikten(self, M):
        """M: (çerçeve, 80) log-Mel (normalize edilmemiş) -> metin"""
        x = normalize(M)[None]                       # (1, T, 80)
        logit = self.ag(x, training=False).numpy()[0]
        return greedy_coz(logit, cikis_uzunlugu(len(M)))

    def toplu_ozellikten(self, liste, batch=16):
        """Birden çok log-Mel için hızlı tanıma (WER/CER hesabı için)."""
        sonuc = []
        for i in range(0, len(liste), batch):
            parca = [normalize(M) for M in liste[i:i + batch]]
            T = max(len(x) for x in parca)
            girdi = np.stack([np.pad(x, ((0, T - len(x)), (0, 0))) for x in parca])
            logit = self.ag(girdi, training=False).numpy()
            sonuc += [greedy_coz(logit[k], cikis_uzunlugu(len(x))) for k, x in enumerate(parca)]
        return sonuc

    def sesten(self, yol):
        """Ses dosyası -> metin"""
        return self.ozellikten(log_mel(ses_yukle(yol)).T)


if __name__ == "__main__":
    argumanlar = sys.argv[1:]
    agirlik = VARSAYILAN_MODEL
    if argumanlar[:1] == ["--model"]:
        agirlik, argumanlar = argumanlar[1], argumanlar[2:]
    if not argumanlar:
        print(__doc__ if __doc__ else "Kullanım: 08_tani.py ses.wav")
        sys.exit(1)
    tanici = Tanici(agirlik)
    for yol in argumanlar:
        print(f"{os.path.basename(yol)}: {tanici.sesten(yol)}")
