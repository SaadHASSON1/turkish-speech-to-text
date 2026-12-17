# ozellik.py
# Ortak fonksiyonlar (diğer betikler bu dosyayı import eder):
#   ses_yukle  : sesi okur, 16 kHz mono yapar
#   log_mel    : ses -> STFT -> Mel filtre bankası -> log (dB)
#   awgn_ekle  : istenen SNR (dB) değerinde beyaz Gauss gürültüsü ekler
#   snr_hesapla: temiz ve gürültülü sinyalden gerçek SNR'ı hesaplar

import numpy as np
import librosa

# Varsayılan parametreler (konuşma tanımada yaygın değerler)
SR = 16000      # örnekleme frekansı (Hz)
N_FFT = 400     # pencere uzunluğu = 25 ms (400 / 16000)
HOP = 160       # kaydırma = 10 ms  -> saniyede 100 çerçeve
N_MELS = 80     # Mel filtre sayısı


def ses_yukle(yol, sr=SR):
    """Sesi okur, mono yapar ve sr'ye yeniden örnekler."""
    y, _ = librosa.load(yol, sr=sr, mono=True)
    return y


def log_mel(y, sr=SR, n_fft=N_FFT, hop=HOP, n_mels=N_MELS, log=True):
    """Log-Mel spektrogramı döndürür. Boyut: (n_mels, çerçeve sayısı)."""
    # 1) STFT + 2) Mel filtre bankası (güç spektrumu, power=2)
    S = librosa.feature.melspectrogram(
        y=y, sr=sr, n_fft=n_fft, hop_length=hop, win_length=n_fft,
        window="hann", n_mels=n_mels, power=2.0)
    if not log:
        return S
    # 3) log: gücü desibele çevir (10*log10). 80 dB altı kesilir.
    return librosa.power_to_db(S, ref=1.0, amin=1e-10, top_db=80.0)


def awgn_ekle(y, snr_db, tohum=0):
    """y sinyaline SNR = snr_db olacak şekilde beyaz Gauss gürültüsü ekler.
    SNR(dB) = 10*log10(P_sinyal / P_gurultu)  ->  P_gurultu = P_sinyal / 10^(SNR/10)"""
    rng = np.random.default_rng(tohum)
    p_sinyal = np.mean(y ** 2)
    p_gurultu = p_sinyal / (10 ** (snr_db / 10))
    gurultu = rng.normal(0.0, np.sqrt(p_gurultu), size=len(y))
    return (y + gurultu).astype(np.float32)


def snr_hesapla(temiz, gurultulu):
    """Gerçekleşen SNR'ı (dB) hesaplar: kontrol için."""
    g = gurultulu - temiz
    return 10 * np.log10(np.mean(temiz ** 2) / np.mean(g ** 2))
