<div dir="rtl">

# 🎙️ تحويل الكلام التركي إلى نص باستخدام Log-Mel و CNN-BiLSTM-CTC

**Log-Mel Tabanlı Ses Analizi ve CNN-BiLSTM-CTC ile Metne Dönüştürme**

نظام صغير للتعرّف على الكلام التركي (ASR) مبني من الصفر، كمشروع لمادة
**BIL3021 الإشارات والأنظمة (Sinyaller ve Sistemler)** في **جامعة KTÜ**.

الفكرة ببساطة: الصوت يتحوّل إلى صورة طيفية (log-Mel spectrogram)، ثم شبكة
CNN-BiLSTM تتوقّع حرفاً في كل لحظة زمنية، ثم خوارزمية CTC تحوّل هذه
التوقّعات إلى نص مقروء.

الموديل صغير (حوالي 970 ألف parameter)، وتدرّب على معالج لابتوبي الاسطوري ماكي الM5 PRO (MacBook
بدون GPU) في حوالي 7 ساعات.

> 📄 التقرير الكامل (بالتركي): [`rapor/On_Rapor_440046.pdf`](rapor/On_Rapor_440046.pdf)

---

## 📌 المحتويات

- [مراحل النظام](#-مراحل-النظام)
- [النتائج](#-النتائج)
- [تجربة سريعة: حوّل ملف صوت إلى نص](#-تجربة-سريعة-حوّل-ملف-صوت-إلى-نص)
- [إعادة التدريب من الصفر](#-إعادة-التدريب-من-الصفر)
- [هيكل المشروع](#-هيكل-المشروع)
- [تفاصيل الموديل](#-تفاصيل-الموديل)
- [حدود المشروع](#️-حدود-المشروع)
- [المصادر والشكر](#-المصادر-والشكر)

---

## 🔁 مراحل النظام

</div>

```mermaid
flowchart LR
    A[🎤 Audio<br/>wav / flac] --> B[Resample<br/>16 kHz mono]
    B --> C[STFT<br/>n_fft 400 · hop 160]
    C --> D[Mel filter bank<br/>80 bands]
    D --> E[log / dB]
    E --> F[Normalize<br/>per utterance]
    F --> G[CNN<br/>2× Conv2D, time ÷ 4]
    G --> H[BiLSTM<br/>2 × 128]
    H --> I[Dense<br/>31 classes]
    I --> J[CTC greedy<br/>decode]
    J --> K[📝 Turkish text]
```

<div dir="rtl">

| المرحلة | القيمة | المعنى |
|---|---|---|
| معدّل أخذ العيّنات | 16 kHz | كافي للكلام (Nyquist = 8 kHz) |
| طول النافذة (`n_fft`) | 400 عيّنة | 25 ms |
| الإزاحة (`hop`) | 160 عيّنة | 10 ms، يعني 100 إطار بالثانية |
| عدد فلاتر Mel | 80 | |
| الأحرف الناتجة | 29 حرف تركي + مسافة + blank تبع CTC | |

![log-Mel خطوة بخطوة](sonuclar/grafikler/p1_adim_adim.png)

---

## 📊 النتائج

مجموعة الاختبار: 248 مقطع من MediaSpeech، بالإضافة إلى 30 جملة سجّلتها بصوتي
في ثلاث بيئات حقيقية. AWGN يعني ضجيج أبيض غاوسي مضاف بنسبة SNR محددة.

| حالة الاختبار | البيانات | SNR (dB) | WER % | **CER %** |
|---|---|---:|---:|---:|
| MediaSpeech بدون ضجيج | 248 مقطع | نظيف | 78.9 | **23.8** |
| MediaSpeech + AWGN | 248 مقطع | 20 | 92.1 | 34.2 |
| MediaSpeech + AWGN | 248 مقطع | 10 | 105.9 | 49.6 |
| MediaSpeech + AWGN | 248 مقطع | 0 | 128.0 | 70.0 |
| صوتي، غرفة هادئة | 30 جملة | ~36 | 100.0 | 32.3 |
| صوتي، ضجيج خفيف | 30 جملة | ~30 | 95.6 | 30.5 |
| صوتي، تلفزيون / موسيقى عالية | 30 جملة | ~23.5 | 89.7 | 32.7 |
| صوتي (هادئ) + AWGN | 30 جملة | 20 | 111.0 | 43.3 |
| صوتي (هادئ) + AWGN | 30 جملة | 10 | 131.6 | 55.6 |
| صوتي (هادئ) + AWGN | 30 جملة | 0 | 183.8 | 89.5 |

**المقياس الأساسي هو CER (نسبة الخطأ بالأحرف).** الـ WER عالي جداً لأنه ما في
language model: حرف واحد غلط يخلّي الكلمة كلها غلط، ونسيان مسافة يدمج كلمتين.
أما الأحرف نفسها فصحيحة تقريباً 3 مرات من كل 4.

أهم الملاحظات:
- الضجيج الأبيض يأثّر كثير: الـ CER يرتفع من 24% (نظيف) إلى 70% عند 0 dB.
- الضجيج الحقيقي بالغرفة (تلفزيون، موسيقى) أثّر أقل بكثير من AWGN بنفس الـ SNR تقريباً.
- صوتي أسوأ بحوالي 8 نقاط من بيانات MediaSpeech، لأن الميكروفون والمتكلّم
  وأسلوب الجمل مختلفين عن بيانات التدريب.

| منحنى التدريب | CER مقابل SNR |
|---|---|
| ![](sonuclar/grafikler/egitim_egrisi.png) | ![](sonuclar/grafikler/d3_cer_snr.png) |

| تأثير AWGN على log-Mel | نتائج تسجيلاتي |
|---|---|
| ![](sonuclar/grafikler/g3_awgn_logmel.png) | ![](sonuclar/grafikler/d2_kendi_kayitlar.png) |

مثال من تسجيلي، الجملة 1، والنص الصحيح: *"bugün hava çok güzel"*

</div>

```
غرفة هادئة : mugün ava çok bile e
غرفة فيها ضجيج : bugün hava çolu düze
```

<div dir="rtl">

توقّعات الموديل لكل جملة موجودة في [`sonuclar/tahminler/`](sonuclar/tahminler/)،
والتحليل الكامل (بالتركي) في [`sonuclar/analiz.md`](sonuclar/analiz.md).

> 🔒 ملاحظة: التسجيلات الصوتية الخاصة فيّ مش مرفوعة على الريبو (خصوصية). النتائج
> والرسومات تبعها موجودة، وتقدر تسجّل جملك بنفسك بالخطوات تحت.

---

## 🚀 تجربة سريعة: حوّل ملف صوت إلى نص

أوزان الموديل المدرّب موجودة بالريبو (`modeller/en_iyi.weights.h5`، حجمه 4 MB)،
يعني **ما بتحتاج** الـ dataset ولا GPU لتجرّبه.

**1. نزّل المشروع وثبّت المكتبات** (Python من 3.10 إلى 3.12):

</div>

```bash
git clone https://github.com/SaadHASSON1/turkish-speech-to-text.git
cd turkish-speech-to-text
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

<div dir="rtl">

### 🪟 على Windows

الكود نفسه بيشتغل على Windows بدون أي تعديل، بس أوامر التيرمينال بتختلف شوي.
افتح **PowerShell** أو **cmd** واكتب:

</div>

```powershell
git clone https://github.com/SaadHASSON1/turkish-speech-to-text.git
cd turkish-speech-to-text
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python kod\08_tani.py my_audio.wav
```

<div dir="rtl">

ملاحظات للويندوز:
- استعمل `python` بدل `python3`، وإذا ما اشتغل جرّب `py`.
- إذا PowerShell رفض أمر `activate` وطلع خطأ عن *execution policy*، نفّذ هالأمر مرة وحدة وبعدين جرّب من جديد:
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
- إذا مسار الملف فيه فراغات، حطّه بين علامتي تنصيص: `python kod\08_tani.py "C:\Users\Ali\My Audio\test.wav"`
- لو بدك تسجّل بـ `01_kayit.py`، تأكد إنو Windows سامح للتطبيقات تستعمل الميكروفون
  (Settings ← Privacy & security ← Microphone).
- كل الأوامر الباقية بهالشرح بتنكتب نفسها، بس بتقدر تستعمل `\` بدل `/` بالمسارات.

**2. حوّل أي ملف صوت إلى نص** (wav أو flac أو mp3، وبأي sample rate، البرنامج
يحوّله لـ 16 kHz mono لحاله):

</div>

```bash
python kod/08_tani.py my_audio.wav
python kod/08_tani.py first.wav second.flac
```

<div dir="rtl">

النتيجة بتطلع هيك:

</div>

```
my_audio.wav: bugün hava çolu düze
```

<div dir="rtl">

**3. أو استعمله من داخل كود Python:**

</div>

```python
import sys; sys.path.insert(0, "kod")
from importlib import import_module
Tanici = import_module("08_tani").Tanici

tanici = Tanici()                       # يحمّل modeller/en_iyi.weights.h5
print(tanici.sesten("my_audio.wav"))    # -> نص تركي
```

<div dir="rtl">

**نصائح لنتيجة أحسن:** احكِ تركي بوضوح، خلّي المقطع قصير (من كم ثانية لحد 20
ثانية تقريباً)، وسجّل بمكان هادئ.

**سجّل جملك بصوتك** (بيستعمل الميكروفون، والجمل من `kod/cumleler.txt`):

</div>

```bash
python kod/01_kayit.py sessiz        # غرفة هادئة  -> kayitlar/sessiz/
python kod/01_kayit.py gurultulu     # مكان فيه ضجيج -> kayitlar/gurultulu/
python kod/02_kayit_kontrol.py 1     # فحص الملفات ورسم الجملة 1 وتقدير الـ SNR
python kod/08_tani.py kayitlar/sessiz/cumle_01.wav
```

<div dir="rtl">

---

## 🧪 إعادة التدريب من الصفر

السكربتات مرقّمة بترتيب التشغيل، وكل الأوامر بتنشغل من فولدر المشروع الرئيسي.

**1. نزّل الـ dataset:** حمّل **MediaSpeech Turkish** (ملف `TR.tgz`، حوالي 620 MB)
من [OpenSLR SLR108](https://www.openslr.org/108/) وحطّه بالمسار `veri/TR.tgz`.

</div>

```bash
python kod/03_veri_hazirla.py        # فك الضغط، تنظيف النص، تقسيم 80/10/10
```

<div dir="rtl">

هاد بيكتب `veri/egitim.tsv` و`dogrulama.tsv` و`test.tsv`
(1980 / 248 / 248 مقطع، seed 42). نفس قوائم التقسيم موجودة أصلاً بالريبو.

**2. استخراج ميزات log-Mel** (بتنحفظ كملفات `.npy`، حوالي 1 GB):

</div>

```bash
python kod/04_logmel_cikar.py
```

<div dir="rtl">

**3. (اختياري) رسومات تحليل الإشارة:**

</div>

```bash
python kod/05_parametre_calismasi.py # تأثير n_mels و n_fft/hop و log
python kod/06_gurultu_analizi.py     # AWGN، PSD عن طريق sigsys.my_psd، هادئ مقابل ضجيج
```

<div dir="rtl">

**4. التدريب** (حوالي 5 دقائق لكل epoch على معالج Apple M، و60 epoch):

</div>

```bash
python kod/07_egit.py                # من الصفر
python kod/07_egit.py devam          # كمّل من modeller/son.weights.h5
```

<div dir="rtl">

**5. التقييم بـ WER و CER:**

</div>

```bash
python kod/09_degerlendir.py         # -> sonuclar/wer_cer_tablosu.csv + رسومات
```

<div dir="rtl">

**6. (اختياري) إعادة بناء التقرير:**

</div>

```bash
python rapor/sekiller.py             # المخططات
python rapor/rapor_olustur.py        # -> rapor/On_Rapor_440046.docx
```

<div dir="rtl">

---

## 📁 هيكل المشروع

</div>

```
.
├── kod/                          # كل الكود
│   ├── ozellik.py                # تحميل الصوت، log-Mel، AWGN، SNR
│   ├── model.py                  # الأحرف، موديل CNN-BiLSTM، فك CTC
│   ├── 01_kayit.py               # تسجيل جمل بصوتك
│   ├── 02_kayit_kontrol.py       # فحص التسجيلات
│   ├── 03_veri_hazirla.py        # تجهيز MediaSpeech
│   ├── 04_logmel_cikar.py        # استخراج الميزات
│   ├── 05_parametre_calismasi.py # دراسة بارامترات log-Mel
│   ├── 06_gurultu_analizi.py     # تحليل الضجيج
│   ├── 07_egit.py                # التدريب
│   ├── 08_tani.py                # ▶ تحويل أي ملف صوت إلى نص
│   ├── 09_degerlendir.py         # تقييم WER / CER
│   ├── cumleler.txt              # الـ 30 جملة اللي سجّلتها
│   └── sigsys.py                 # موديول المادة من Mark Wickert (my_psd)
├── modeller/en_iyi.weights.h5    # أوزان الموديل المدرّب (أفضل val loss)
├── sonuclar/                     # النتائج: جداول، توقّعات، رسومات، logs
├── rapor/                        # التقرير Ön Rapor (docx + pdf) وكود بنائه
├── veri/*.tsv                    # قوائم تقسيم MediaSpeech
├── requirements.txt
└── LICENSE
```

<div dir="rtl">

---

## 🧠 تفاصيل الموديل

| الطبقة | شكل الخرج | ملاحظات |
|---|---|---|
| Input | (T, 80) | log-Mel بعد normalize |
| Conv2D 32، stride 2 + BN + ReLU | (T/2, 40, 32) | |
| Conv2D 32، stride 2 + BN + ReLU | (T/4, 20, 32) | الزمن صار أقصر 4 مرات |
| Dense 256 + Dropout 0.2 | (T/4, 256) | |
| BiLSTM 128 | (T/4, 256) | |
| BiLSTM 128 | (T/4, 256) | |
| Dense 31 (logits) | (T/4, 31) | 30 حرف + blank |

- **دالة الخسارة:** CTC (`tf.nn.ctc_loss`)
- **المحسّن:** Adam، lr = 1e-3، clipnorm 5، مع ReduceLROnPlateau و EarlyStopping
- **Batch:** 16، **Epochs:** 60، و**SpecAugment** خفيف (إخفاء زمن وتردد)
- **أفضل نتيجة:** val loss = 205.2 (epoch 58)، و val CER ≈ 23.4%
- **بيانات التدريب:** 1980 مقطع من MediaSpeech (حوالي 7.9 ساعات)

**ليش hop = 160؟** الكلام التركي هون حوالي 15 حرف بالثانية. بعد ما الـ CNN يقسم
الزمن على 4، الـ hop 160 بيعطي 25 خطوة خرج بالثانية، وهاد كافي لـ CTC. أما hop
320 أو 512 بيعطوا بس 12.5 أو 7.8 خطوة بالثانية، وهاد قليل.

---

## ⚠️ حدود المشروع

هاد **مشروع تعليمي**، مش نظام ASR جاهز للاستعمال الحقيقي.

- الـ CER حوالي 24% على البيانات النظيفة، والـ WER عالي (ما في language model ولا beam search).
- تدرّب على حوالي 8 ساعات بس من كلام بأسلوب الأخبار والإذاعة (MediaSpeech).
- الأرقام مش مدعومة (الجمل اللي فيها أرقام انشالت)، فاكتبها كلمات.
- اختبار الصوت الشخصي كان على متكلّم واحد بس (أنا).

أفكار للتحسين: بيانات أكثر (مثل Common Voice TR)، beam search مع language model
تركي، موديل أكبر مع GPU، وإضافة ضجيج وقت التدريب.

---

## 🙏 المصادر والشكر

- **البيانات:** MediaSpeech (التركي)، Kolobov وآخرون، 2021،
  [OpenSLR SLR108](https://www.openslr.org/108/)، برخصة **CC BY 4.0**.
  الـ dataset نفسها مش موجودة بالريبو، بس قوائم التقسيم والنصوص المنظّفة (`veri/*.tsv`).
- **`kod/sigsys.py`:** موديول الإشارات والأنظمة من **Mark Wickert**
  (scikit-dsp-comm)، برخصة BSD 2-Clause، ووصلنا كمادة من الدكتور.
- **المادة:** BIL3021 Sinyaller ve Sistemler، جامعة KTÜ، خريف 2026.
- **مراجع:** Graves وآخرون، *Connectionist Temporal Classification* (2006)؛
  [Distill: Sequence Modeling with CTC](https://distill.pub/2017/ctc/)؛
  [مثال Keras لـ CTC ASR](https://keras.io/examples/audio/ctc_asr/)؛
  Valerio Velardo، *Audio Signal Processing for ML* (يوتيوب).
- **المكتبات:** librosa، NumPy، SciPy، TensorFlow/Keras، matplotlib، jiwer.

**إعداد:** سعد حسون (Saad HASSON) · هندسة الحاسوب، جامعة KTÜ · الرقم 440046

الكود برخصة MIT (شوف [LICENSE](LICENSE)).

</div>
