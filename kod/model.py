# model.py
# Ortak model kodu (07_egit.py ve 08_tani.py bu dosyayı import eder):
#   ALFABE / metin_to_id / id_to_metin : harf <-> sayı dönüşümü
#   normalize        : her konuşma için ayrı ortalama/std normalizasyonu
#   spec_augment     : eğitimde hafif frekans/zaman maskeleme
#   model_kur        : CNN + BiLSTM + Dense (CTC için)
#   cikis_uzunlugu   : CNN sonrası çerçeve sayısı (zaman 4'e bölünür)
#   greedy_coz       : CTC greedy decode (en olası harf, tekrarları ve blank'i sil)

import numpy as np
import keras
from keras import layers

ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz "   # 30 karakter
BLANK = len(ALFABE)                         # 30 -> CTC blank
SINIF_SAYISI = len(ALFABE) + 1              # 31
N_MELS = 80

_harf_id = {h: i for i, h in enumerate(ALFABE)}


def metin_to_id(metin):
    return [_harf_id[h] for h in metin if h in _harf_id]


def id_to_metin(idler):
    return "".join(ALFABE[i] for i in idler if 0 <= i < len(ALFABE))


def normalize(M):
    """M: (çerçeve, n_mels). Her Mel kanalı için ortalama 0, std 1."""
    M = M.astype(np.float32)
    return (M - M.mean(axis=0)) / (M.std(axis=0) + 1e-5)


def spec_augment(M, rng, f_maske=2, f_gen=15, t_maske=2, t_gen=40):
    """Rastgele 2 frekans bandını ve 2 zaman aralığını sıfırlar."""
    M = M.copy()
    T, F = M.shape
    for _ in range(f_maske):
        g = rng.integers(0, f_gen + 1)
        f0 = rng.integers(0, F - g + 1)
        M[:, f0:f0 + g] = 0.0
    for _ in range(t_maske):
        g = rng.integers(0, min(t_gen, T // 10) + 1)
        t0 = rng.integers(0, T - g + 1)
        M[t0:t0 + g, :] = 0.0
    return M


def cikis_uzunlugu(T):
    """İki tane stride=2 'same' konvolüsyon: T -> ceil(ceil(T/2)/2)."""
    return (T + 3) // 4


def model_kur(lstm_birim=128, cnn_filtre=32):
    """Girdi: (zaman, 80) log-Mel.  Çıktı: (zaman/4, 31) logit."""
    girdi = layers.Input(shape=(None, N_MELS), name="logmel")
    x = layers.Reshape((-1, N_MELS, 1))(girdi)              # görüntü gibi: (T, 80, 1)

    # CNN: yerel zaman-frekans desenleri. Zaman ve frekans 2'ye bölünür (x2).
    for _ in range(2):
        x = layers.Conv2D(cnn_filtre, (3, 3), strides=(2, 2), padding="same",
                          use_bias=False)(x)
        x = layers.BatchNormalization()(x)
        x = layers.ReLU()(x)
    # (T/4, 20, 32) -> her zaman adımı için 640 boyutlu vektör
    x = layers.Reshape((-1, (N_MELS // 4) * cnn_filtre))(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.2)(x)

    # BiLSTM: cümle bağlamı (ileri + geri)
    for _ in range(2):
        x = layers.Bidirectional(layers.LSTM(lstm_birim, return_sequences=True))(x)
        x = layers.Dropout(0.3)(x)

    # Her zaman adımı için 31 sınıf (30 harf + blank)
    cikti = layers.Dense(SINIF_SAYISI, name="logit")(x)
    return keras.Model(girdi, cikti, name="cnn_bilstm_ctc")


def greedy_coz(logit, uzunluk=None):
    """logit: (zaman, 31). Her adımda en olası sınıfı al,
    art arda tekrarları birleştir, blank'leri at."""
    if uzunluk is not None:
        logit = logit[:uzunluk]
    en_iyi = np.argmax(logit, axis=-1)
    sonuc, onceki = [], -1
    for k in en_iyi:
        if k != onceki and k != BLANK:
            sonuc.append(int(k))
        onceki = k
    return id_to_metin(sonuc)
