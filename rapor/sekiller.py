# sekiller.py
# Ön rapor için blok diyagramları çizer (matplotlib ile, kutu + ok):
#   r1_sistem_blok.png   : sesten metne sistemin blok diyagramı
#   r2_model.png         : CNN-BiLSTM-CTC model mimarisi
#   r3_usecase.png       : kullanım (use-case) çizeneği
#   r4_component.png     : yazılım bileşen (component) çizeneği
# Çalıştırma: .venv/bin/python rapor/sekiller.py

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse

KLASOR = os.path.join(os.path.dirname(__file__), "sekiller")
os.makedirs(KLASOR, exist_ok=True)


def kutu(ax, x, y, w, h, metin, renk="#dbe9f6", kenar="#2b5d8a", boyut=10, kalin=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=renk, ec=kenar, lw=1.4))
    ax.text(x, y, metin, ha="center", va="center", fontsize=boyut,
            fontweight="bold" if kalin else "normal")


def ok(ax, x1, y1, x2, y2, metin=None, stil="-|>", renk="#333333"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=stil, color=renk, lw=1.4))
    if metin:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, metin, ha="center",
                va="bottom", fontsize=8, color="#444444")


def kaydet(fig, ad):
    yol = os.path.join(KLASOR, ad)
    fig.savefig(yol, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("kaydedildi:", yol)


# ---------------------------------------------------------------- r1
def sistem_blok():
    fig, ax = plt.subplots(figsize=(11, 3.6))
    ax.set_xlim(0, 11); ax.set_ylim(0, 3.6); ax.axis("off")
    y = 2.4
    adimlar = [
        (0.8, "Ses\n(mikrofon /\n.wav, .flac)", "#fde2c8", "#b5651d"),
        (2.45, "Ön işleme\n16 kHz, mono,\n[-1, 1]", "#dbe9f6", "#2b5d8a"),
        (4.1, "STFT\nHann, n_fft=400\nhop=160", "#dbe9f6", "#2b5d8a"),
        (5.75, "Mel filtre\nbankası\n80 filtre", "#dbe9f6", "#2b5d8a"),
        (7.4, "log (dB)\n+ normalizasyon", "#dbe9f6", "#2b5d8a"),
        (9.05, "CNN-BiLSTM\n+ CTC", "#e3f1dc", "#3d7a2b"),
        (10.45, "Metin", "#fde2c8", "#b5651d"),
    ]
    for i, (x, m, r, k) in enumerate(adimlar):
        w = 1.0 if i == len(adimlar) - 1 else 1.4
        kutu(ax, x, y, w, 1.2, m, r, k, boyut=9)
    for (x1, *_), (x2, *_) in zip(adimlar[:-1], adimlar[1:]):
        ok(ax, x1 + 0.72, y, x2 - 0.72 if x2 < 10 else x2 - 0.52, y)
    # alt satır: ara çıktılar
    alt = [(2.45, "x[n]"), (4.1, "|X(m,k)|²\n201 frekans"), (5.75, "Mel güç\n80 kanal"),
           (7.4, "log-Mel\n(T × 80)"), (9.05, "harf olasılıkları\n(T/4 × 31)")]
    for x, m in alt:
        ax.text(x, 1.15, m, ha="center", va="center", fontsize=8, color="#555555",
                style="italic")
    ax.add_patch(FancyBboxPatch((1.6, 0.35), 6.6, 0.45, boxstyle="round,pad=0.02",
                                fc="none", ec="#2b5d8a", ls="--"))
    ax.text(4.9, 0.57, "Sinyal işleme kısmı (librosa, numpy)", ha="center", fontsize=9,
            color="#2b5d8a")
    ax.add_patch(FancyBboxPatch((8.35, 0.35), 1.4, 0.45, boxstyle="round,pad=0.02",
                                fc="none", ec="#3d7a2b", ls="--"))
    ax.text(9.05, 0.57, "TensorFlow/Keras", ha="center", fontsize=9, color="#3d7a2b")
    kaydet(fig, "r1_sistem_blok.png")


# ---------------------------------------------------------------- r2
def model_sekli():
    fig, ax = plt.subplots(figsize=(11, 2.9))
    ax.set_xlim(0, 11); ax.set_ylim(0.4, 3.3); ax.axis("off")
    y = 2.0
    katmanlar = [
        (0.75, "Girdi\nlog-Mel\n(T, 80, 1)", "#fde2c8", "#b5651d"),
        (2.2, "Conv2D\n32 filtre, 3×3\nstride 2\nBN + ReLU", "#dbe9f6", "#2b5d8a"),
        (3.65, "Conv2D\n32 filtre, 3×3\nstride 2\nBN + ReLU", "#dbe9f6", "#2b5d8a"),
        (5.1, "Reshape\n(T/4, 640)\nDense 256", "#eeeeee", "#666666"),
        (6.55, "BiLSTM\n128 + 128", "#e3f1dc", "#3d7a2b"),
        (8.0, "BiLSTM\n128 + 128", "#e3f1dc", "#3d7a2b"),
        (9.45, "Dense 31\n(30 harf\n+ blank)", "#f3e0f5", "#7b3d8a"),
    ]
    for x, m, r, k in katmanlar:
        kutu(ax, x, y, 1.3, 1.25, m, r, k, boyut=8.5)
    for (x1, *_), (x2, *_) in zip(katmanlar[:-1], katmanlar[1:]):
        ok(ax, x1 + 0.67, y, x2 - 0.67, y)
    ok(ax, 10.12, y, 10.55, y)
    ax.text(10.62, y, "CTC\nkaybı /\nçözme", ha="left", va="center", fontsize=9)
    ax.text(2.9, 0.75, "CNN: yerel zaman-frekans desenleri,\nzaman ve frekans 4'e iner",
            ha="center", fontsize=8.5, color="#2b5d8a")
    ax.text(7.25, 0.75, "BiLSTM: cümle bağlamı\n(ileri + geri yön), Dropout 0.3",
            ha="center", fontsize=8.5, color="#3d7a2b")
    ax.text(5.5, 3.2, "Toplam ≈ 970 bin parametre", ha="center", fontsize=10,
            fontweight="bold")
    kaydet(fig, "r2_model.png")


# ---------------------------------------------------------------- r3
def usecase():
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.set_xlim(0, 10); ax.set_ylim(0, 5.2); ax.axis("off")

    def aktor(x, y, ad):
        ax.add_patch(plt.Circle((x, y + 0.55), 0.15, fc="white", ec="black", lw=1.3))
        ax.plot([x, x], [y + 0.4, y - 0.05], "k", lw=1.3)
        ax.plot([x - 0.25, x + 0.25], [y + 0.25, y + 0.25], "k", lw=1.3)
        ax.plot([x, x - 0.2], [y - 0.05, y - 0.4], "k", lw=1.3)
        ax.plot([x, x + 0.2], [y - 0.05, y - 0.4], "k", lw=1.3)
        ax.text(x, y - 0.6, ad, ha="center", va="top", fontsize=9.5)

    ax.add_patch(FancyBboxPatch((2.0, 0.2), 6.0, 4.8, boxstyle="square,pad=0",
                                fc="#fafafa", ec="black", lw=1.2))
    ax.text(5.0, 4.82, "Log-Mel + CNN-BiLSTM-CTC Ses Tanıma Sistemi", ha="center",
            fontsize=10, fontweight="bold")
    vakalar = [
        (5.0, 4.3, "Ses kaydet (sessiz / gürültülü)"),
        (5.0, 3.7, "Veri setini hazırla (eğitim/doğr./test)"),
        (5.0, 3.1, "Log-Mel özniteliği çıkar"),
        (5.0, 2.5, "Modeli eğit"),
        (5.0, 1.9, "Sesi metne dönüştür"),
        (5.0, 1.3, "WER / CER ile değerlendir"),
        (5.0, 0.7, "Gürültü / parametre deneyi yap"),
    ]
    for x, y, m in vakalar:
        ax.add_patch(Ellipse((x, y), 4.2, 0.48, fc="#dbe9f6", ec="#2b5d8a", lw=1.2))
        ax.text(x, y, m, ha="center", va="center", fontsize=9)
    aktor(0.9, 2.9, "Öğrenci /\nGeliştirici")
    aktor(9.1, 2.6, "Kullanıcı")
    for _, y, _ in vakalar:
        ax.plot([1.2, 2.9], [3.0, y], color="#777777", lw=0.8)
    for y in (4.3, 1.9):
        ax.plot([8.8, 7.1], [2.7, y], color="#777777", lw=0.8)
    ax.text(9.1, 1.3, "(sesini verir,\nmetni alır)", ha="center", fontsize=8,
            color="#555555")
    kaydet(fig, "r3_usecase.png")


# ---------------------------------------------------------------- r4
def component():
    fig, ax = plt.subplots(figsize=(11, 4.4))
    ax.set_xlim(0, 11); ax.set_ylim(0.5, 4.9); ax.axis("off")

    def bilesen(x, y, w, h, baslik, icerik, renk, kenar):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02",
                                    fc=renk, ec=kenar, lw=1.3))
        # UML bileşen simgesi
        ax.add_patch(plt.Rectangle((x + w - 0.38, y + h - 0.32), 0.24, 0.2, fc="white",
                                   ec=kenar, lw=0.9))
        ax.text(x + 0.1, y + h - 0.12, baslik, ha="left", va="top", fontsize=9.5,
                fontweight="bold")
        ax.text(x + 0.1, y + h - 0.45, icerik, ha="left", va="top", fontsize=8)

    mavi, mk = "#dbe9f6", "#2b5d8a"
    yesil, yk = "#e3f1dc", "#3d7a2b"
    turuncu, tk = "#fde2c8", "#b5651d"
    gri, gk = "#eeeeee", "#666666"
    bilesen(0.1, 3.2, 2.4, 1.6, "Kayıt", "01_kayit.py\n02_kayit_kontrol.py\nsounddevice,\nsoundfile",
            turuncu, tk)
    bilesen(0.1, 1.3, 2.4, 1.5, "Veri hazırlama", "03_veri_hazirla.py\nMediaSpeech TR\n(.flac + .txt)",
            turuncu, tk)
    bilesen(3.0, 2.2, 2.5, 2.0, "Öznitelik (log-Mel)",
            "ozellik.py\n04_logmel_cikar.py\n05_parametre_calismasi.py\n06_gurultu_analizi.py\nlibrosa, numpy,\nsigsys.py (my_psd)",
            mavi, mk)
    bilesen(6.0, 2.2, 2.4, 2.0, "Model",
            "model.py\n07_egit.py\n08_tani.py\nTensorFlow / Keras\n(CTC kaybı)",
            yesil, yk)
    bilesen(8.9, 2.2, 2.0, 2.0, "Değerlendirme", "09_degerlendir.py\njiwer (WER/CER)\nmatplotlib",
            gri, gk)
    bilesen(3.0, 0.6, 7.9, 0.85, "Dosyalar (disk)",
            "veri/ozellikler/*.npy (log-Mel)    modeller/en_iyi.weights.h5    "
            "sonuclar/*.csv    sonuclar/grafikler/*.png", "#fff8d6", "#a08a1e")
    ok(ax, 2.5, 4.0, 3.0, 3.6)
    ok(ax, 2.5, 2.0, 3.0, 2.7)
    ok(ax, 5.5, 3.2, 6.0, 3.2, "T×80")
    ok(ax, 8.4, 3.2, 8.9, 3.2, "metin")
    for x in (4.25, 7.2, 9.9):
        ok(ax, x, 2.2, x, 1.47, stil="<|-|>")
    ax.text(5.5, 4.75, "Python 3.12 · macOS (CPU)", ha="center", fontsize=9, color="#555555")
    kaydet(fig, "r4_component.png")


if __name__ == "__main__":
    sistem_blok()
    model_sekli()
    usecase()
    component()
