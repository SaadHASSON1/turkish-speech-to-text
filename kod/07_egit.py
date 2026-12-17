# 07_egit.py
# CNN-BiLSTM-CTC modelini MediaSpeech log-Mel özellikleriyle eğitir.
#
# Girdi : veri/ozellikler/{egitim,dogrulama}.tsv + .npy dosyaları
# Çıktı : modeller/en_iyi.weights.h5   (doğrulama loss'u en düşük olan)
#         modeller/son.weights.h5      (her epoch sonunda)
#         sonuclar/egitim_gecmisi.csv  (epoch, loss, val_loss, val_cer, lr)
#         sonuclar/grafikler/egitim_egrisi.png
#
# Kullanım:
#   .venv/bin/python kod/07_egit.py              -> sıfırdan
#   .venv/bin/python kod/07_egit.py devam        -> son.weights.h5'ten devam

import os
import sys
import csv
import time
import numpy as np
import tensorflow as tf
import keras
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from model import (model_kur, normalize, spec_augment, metin_to_id,
                   cikis_uzunlugu, greedy_coz, BLANK, N_MELS)

PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_KLASOR = os.path.join(PROJE, "modeller")
SONUC = os.path.join(PROJE, "sonuclar")
GECMIS = os.path.join(SONUC, "egitim_gecmisi.csv")

BATCH = 16
EPOCH = 60
LR = 1e-3
tf.random.set_seed(0)


# ---------------- Veri ----------------
def grup_yukle(grup):
    """Tüm özellikleri belleğe al (normalize edilmiş)."""
    X, Y = [], []
    with open(os.path.join(PROJE, "veri", "ozellikler", grup + ".tsv"), encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            X.append(normalize(np.load(os.path.join(PROJE, r["ozellik"]))))
            Y.append(np.array(metin_to_id(r["metin"]), dtype=np.int32))
    return X, Y


def veri_seti(X, Y, egitim):
    rng = np.random.default_rng(0)

    def uret():
        sira = rng.permutation(len(X)) if egitim else range(len(X))
        for i in sira:
            x = spec_augment(X[i], rng) if egitim else X[i]
            yield x, Y[i], np.int32(cikis_uzunlugu(len(x))), np.int32(len(Y[i]))

    imza = (tf.TensorSpec((None, N_MELS), tf.float32),
            tf.TensorSpec((None,), tf.int32),
            tf.TensorSpec((), tf.int32),
            tf.TensorSpec((), tf.int32))
    ds = tf.data.Dataset.from_generator(uret, output_signature=imza)
    ds = ds.padded_batch(BATCH)
    ds = ds.map(lambda x, y, xl, yl: (x, (y, xl, yl)))
    return ds.prefetch(2)


# ---------------- CTC eğitici ----------------
class CTCEgitici(keras.Model):
    """Logit üreten modeli CTC loss ile eğitir."""

    def __init__(self, ag):
        super().__init__()
        self.ag = ag
        self.loss_izle = keras.metrics.Mean(name="loss")

    def call(self, x, training=False):
        return self.ag(x, training=training)

    @property
    def metrics(self):
        return [self.loss_izle]

    def _ctc(self, y, logit, xl, yl):
        kayip = tf.nn.ctc_loss(labels=y, logits=logit, label_length=yl,
                               logit_length=xl, logits_time_major=False,
                               blank_index=BLANK)
        # Çok kısa çıkışlı (imkânsız) örnekler inf verir: bunları sayma
        kayip = tf.where(tf.math.is_finite(kayip), kayip, tf.zeros_like(kayip))
        return tf.reduce_mean(kayip)

    def train_step(self, data):
        x, (y, xl, yl) = data
        with tf.GradientTape() as tape:
            logit = self.ag(x, training=True)
            kayip = self._ctc(y, logit, xl, yl)
        grad = tape.gradient(kayip, self.ag.trainable_variables)
        self.optimizer.apply(grad, self.ag.trainable_variables)
        self.loss_izle.update_state(kayip)
        return {"loss": self.loss_izle.result()}

    def test_step(self, data):
        x, (y, xl, yl) = data
        logit = self.ag(x, training=False)
        self.loss_izle.update_state(self._ctc(y, logit, xl, yl))
        return {"loss": self.loss_izle.result()}


# ---------------- Yardımcılar ----------------
def duzenleme_mesafesi(a, b):
    """Levenshtein mesafesi (harf düzeyinde)."""
    onceki = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        simdi = [i]
        for j, cb in enumerate(b, 1):
            simdi.append(min(onceki[j] + 1, simdi[j - 1] + 1,
                             onceki[j - 1] + (ca != cb)))
        onceki = simdi
    return onceki[-1]


class CERIzle(keras.callbacks.Callback):
    """Her epoch sonunda doğrulamadan 60 örnekte CER hesaplar, örnek çıktı basar."""

    def __init__(self, X, metinler, n=60):
        super().__init__()
        self.X, self.metinler = X[:n], metinler[:n]

    def on_epoch_end(self, epoch, logs=None):
        hata = toplam = 0
        for i in range(0, len(self.X), BATCH):
            parca = self.X[i:i + BATCH]
            T = max(len(x) for x in parca)
            girdi = np.stack([np.pad(x, ((0, T - len(x)), (0, 0))) for x in parca])
            logit = self.model.ag(girdi, training=False).numpy()
            for k, x in enumerate(parca):
                tahmin = greedy_coz(logit[k], cikis_uzunlugu(len(x)))
                gercek = self.metinler[i + k]
                hata += duzenleme_mesafesi(tahmin, gercek)
                toplam += len(gercek)
                if i == 0 and k == 0:
                    ornek = tahmin
        logs["val_cer"] = hata / toplam
        logs["lr"] = float(self.model.optimizer.learning_rate.numpy())
        print(f"\n  val_cer={logs['val_cer']:.3f}  örnek: {ornek[:90]!r}", flush=True)


def egri_ciz():
    with open(GECMIS) as f:
        satir = list(csv.DictReader(f))
    ep = [int(r["epoch"]) + 1 for r in satir]
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    ax[0].plot(ep, [float(r["loss"]) for r in satir], label="eğitim")
    ax[0].plot(ep, [float(r["val_loss"]) for r in satir], label="doğrulama")
    ax[0].set_xlabel("epoch"); ax[0].set_ylabel("CTC loss"); ax[0].legend(); ax[0].grid(alpha=.3)
    ax[1].plot(ep, [float(r["val_cer"]) for r in satir], color="tab:red")
    ax[1].set_xlabel("epoch"); ax[1].set_ylabel("CER (doğrulama, 60 örnek)"); ax[1].grid(alpha=.3)
    fig.suptitle("CNN-BiLSTM-CTC eğitim eğrileri")
    fig.tight_layout()
    os.makedirs(os.path.join(SONUC, "grafikler"), exist_ok=True)
    fig.savefig(os.path.join(SONUC, "grafikler", "egitim_egrisi.png"), dpi=150)
    plt.close(fig)


class EgriKaydet(keras.callbacks.Callback):
    def on_epoch_end(self, epoch, logs=None):
        egri_ciz()


# ---------------- Ana ----------------
if __name__ == "__main__":
    devam = len(sys.argv) > 1 and sys.argv[1] == "devam"
    os.makedirs(MODEL_KLASOR, exist_ok=True)

    t0 = time.time()
    Xe, Ye = grup_yukle("egitim")
    Xd, Yd = grup_yukle("dogrulama")
    with open(os.path.join(PROJE, "veri", "ozellikler", "dogrulama.tsv"), encoding="utf-8") as f:
        metin_d = [r["metin"] for r in csv.DictReader(f, delimiter="\t")]
    print(f"Veri yüklendi: {len(Xe)} eğitim, {len(Xd)} doğrulama ({time.time() - t0:.0f} sn)")

    ag = model_kur()
    ag.summary()
    egitici = CTCEgitici(ag)
    egitici.compile(optimizer=keras.optimizers.Adam(LR, clipnorm=5.0))
    egitici(np.zeros((1, 100, N_MELS), np.float32))   # ağırlıkları oluştur

    baslangic = 0
    en_iyi_onceki = np.inf
    son_yol = os.path.join(MODEL_KLASOR, "son.weights.h5")
    if devam and os.path.exists(son_yol):
        ag.load_weights(son_yol)
        with open(GECMIS) as f:
            gecmis = list(csv.DictReader(f))
        baslangic = len(gecmis)
        en_iyi_onceki = min(float(r["val_loss"]) for r in gecmis)
        print(f"Devam: epoch {baslangic + 1}'den")

    class AgKaydet(keras.callbacks.Callback):
        """Sadece iç ağı (ag) kaydet: tanıma betiği model_kur() + load_weights ile açar."""
        en_iyi = en_iyi_onceki

        def on_epoch_end(self, epoch, logs=None):
            ag.save_weights(son_yol)
            if logs["val_loss"] < self.en_iyi:
                self.en_iyi = logs["val_loss"]
                ag.save_weights(os.path.join(MODEL_KLASOR, "en_iyi.weights.h5"))
                print(f"  -> en iyi model kaydedildi (val_loss={self.en_iyi:.2f})", flush=True)

    geri_cagri = [
        CERIzle(Xd, metin_d),
        keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=3, verbose=1),
        AgKaydet(),
        keras.callbacks.CSVLogger(GECMIS, append=devam),
        EgriKaydet(),
        keras.callbacks.EarlyStopping(monitor="val_loss", patience=8),
    ]
    egitici.fit(veri_seti(Xe, Ye, True), validation_data=veri_seti(Xd, Yd, False),
                epochs=EPOCH, initial_epoch=baslangic, callbacks=geri_cagri, verbose=2)
    print(f"Bitti. Toplam süre: {(time.time() - t0) / 60:.0f} dk")
