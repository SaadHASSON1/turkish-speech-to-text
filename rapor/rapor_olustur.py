# rapor_olustur.py
# Ön raporu (.docx) oluşturur. Times New Roman 12, satır aralığı 1.
# Önce şekiller:   .venv/bin/python rapor/sekiller.py
# Sonra rapor:     .venv/bin/python rapor/rapor_olustur.py  [icindekiler.json]
# icindekiler.json verilirse İçindekiler'e sayfa numaraları yazılır
# (sayfa numaraları PDF'ten okunur, bkz. rapor/sayfa_bul.py).

import json
import os
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAFIK = os.path.join(KOK, "sonuclar", "grafikler")
SEKIL = os.path.join(KOK, "rapor", "sekiller")
CIKTI = os.path.join(KOK, "rapor", "On_Rapor_440046.docx")

OGRENCI = "440046 – Saad HASSON"
EPOSTA = "440046@ogr.ktu.edu.tr"

sayfalar = {}
if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
    sayfalar = json.load(open(sys.argv[1], encoding="utf-8"))

doc = Document()

# ------------------------------------------------------------ genel stil
for s in doc.sections:
    s.top_margin = s.bottom_margin = Cm(2.5)
    s.left_margin = s.right_margin = Cm(2.5)


def font_ayarla(stil, boyut=12, kalin=None):
    stil.font.name = "Times New Roman"
    stil.font.size = Pt(boyut)
    stil.font.color.rgb = RGBColor(0, 0, 0)
    if kalin is not None:
        stil.font.bold = kalin
    rpr = stil.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for k in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rfonts.get(qn(k)) is not None:
            del rfonts.attrib[qn(k)]
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(k), "Times New Roman")
    pf = stil.paragraph_format
    pf.line_spacing = 1.0


normal = doc.styles["Normal"]
font_ayarla(normal)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.space_before = Pt(0)

for ad, once, sonra in (("Heading 1", 12, 6), ("Heading 2", 10, 4), ("Heading 3", 8, 4)):
    st = doc.styles[ad]
    font_ayarla(st, 12, True)
    st.font.italic = False
    st.paragraph_format.space_before = Pt(once)
    st.paragraph_format.space_after = Pt(sonra)
    st.paragraph_format.keep_with_next = True
for ad in ("Caption", "List Bullet", "List Number"):
    font_ayarla(doc.styles[ad])
doc.styles["Caption"].font.italic = False
doc.styles["Caption"].font.size = Pt(11)


# ------------------------------------------------------------ yardımcılar
def sayfa_no_alani(paragraf):
    run = paragraf.add_run()
    for tip, metin in (("begin", None), (None, "PAGE"), ("end", None)):
        if tip:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), tip)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = metin
        run._r.append(e)


def p(metin="", hiza="justify", kalin=False, italik=False, boyut=None, sonra=None):
    par = doc.add_paragraph()
    par.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
                     "center": WD_ALIGN_PARAGRAPH.CENTER,
                     "left": WD_ALIGN_PARAGRAPH.LEFT}[hiza]
    # **kalın** işaretlerini destekle
    parcalar = metin.split("**")
    for i, parca in enumerate(parcalar):
        if not parca:
            continue
        r = par.add_run(parca)
        r.bold = kalin or (i % 2 == 1)
        r.italic = italik
        if boyut:
            r.font.size = Pt(boyut)
    if sonra is not None:
        par.paragraph_format.space_after = Pt(sonra)
    return par


def madde(metin):
    par = p(metin)
    par.style = doc.styles["List Bullet"]
    par.paragraph_format.space_after = Pt(2)
    par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return par


def formul(metin):
    par = p(metin, hiza="center", italik=True, sonra=6)
    return par


def baslik(metin, seviye):
    return doc.add_heading(metin, level=seviye)


sekil_no = [0]
tablo_no = [0]


def sekil(yol, genislik_cm, aciklama):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.keep_with_next = True
    par.paragraph_format.space_after = Pt(2)
    par.add_run().add_picture(yol, width=Cm(genislik_cm))
    sekil_no[0] += 1
    c = doc.add_paragraph(style="Caption")
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = c.add_run(f"Şekil {sekil_no[0]}. ")
    r.bold = True
    c.add_run(aciklama)
    c.paragraph_format.space_after = Pt(8)
    return sekil_no[0]


def hucre_golge(hucre, renk="D9D9D9"):
    tcpr = hucre._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), renk)
    tcpr.append(shd)


def tablo(aciklama, basliklar, satirlar, genislikler, boyut=10):
    tablo_no[0] += 1
    c = doc.add_paragraph(style="Caption")
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.keep_with_next = True
    c.paragraph_format.space_after = Pt(2)
    r = c.add_run(f"Tablo {tablo_no[0]}. ")
    r.bold = True
    c.add_run(aciklama)
    t = doc.add_table(rows=1, cols=len(basliklar))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, b in enumerate(basliklar):
        h = t.rows[0].cells[i]
        h.text = ""
        run = h.paragraphs[0].add_run(b)
        run.bold = True
        run.font.size = Pt(boyut)
        h.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        hucre_golge(h)
    for satir in satirlar:
        cells = t.add_row().cells
        for i, deger in enumerate(satir):
            cells[i].text = ""
            par = cells[i].paragraphs[0]
            run = par.add_run(str(deger))
            run.font.size = Pt(boyut)
            par.paragraph_format.space_after = Pt(0)
            if i > 0 and len(str(deger)) < 14:
                par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for satir in t.rows:
        for i, g in enumerate(genislikler):
            satir.cells[i].width = Cm(g)
        for cell in satir.cells:
            for par in cell.paragraphs:
                par.paragraph_format.space_after = Pt(0)
                par.paragraph_format.keep_with_next = True
    bosluk = doc.add_paragraph()
    bosluk.paragraph_format.space_after = Pt(2)
    return tablo_no[0]


# ------------------------------------------------------------ KAPAK
kapak = [
    ("", 40), ("KTÜ", 30), ("MÜHENDİSLİK FAKÜLTESİ", 14), ("BİLGİSAYAR MÜHENDİSLİĞİ BÖLÜMÜ", 60),
    ("LOG-MEL TABANLI SES ANALİZİ VE CNN-BiLSTM-CTC İLE METNE DÖNÜŞTÜRME", 60),
    ("SİNYALLER VE SİSTEMLER DERSİ DÖNEM PROJESİ", 14), ("ÖN RAPORU", 50),
    (OGRENCI, 14), (EPOSTA, 30), ("Ders Sorumlusu: Dr. Bekir Dizdaroğlu", 30), ("Aralık 2026", 0),
]
for metin, sonra in kapak:
    par = p(metin, hiza="center", kalin=True, boyut=14, sonra=sonra)
doc.paragraphs[-1].runs[0].add_break(WD_BREAK.PAGE)

# ------------------------------------------------------------ İÇİNDEKİLER
p("İçindekiler", hiza="left", kalin=True, sonra=10)
ICINDEKILER = [
    (0, "1. Kullanılması Planlanan Algoritmalar ve Yazılım Mimarileri"),
    (1, "1.1. Önerilen Yöntemin Geliştirilmesi / Yeniden Kullanımı"),
    (2, "1.1.1. Literatürdeki Yöntemler ve Aday Yöntemler"),
    (2, "1.1.2. Veri Setleri ve Seçilme Nedenleri"),
    (2, "1.1.3. Test ve Geçerleme Deneyleri, Performans Ölçümü"),
    (1, "1.2. Yazılım Çözümü"),
    (2, "1.2.1. Kullanım (Use-Case) Çizeneği"),
    (2, "1.2.2. Yazılım Bileşen (Component) Çizeneği"),
    (0, "2. Özgünlük"),
    (1, "2.1. Çözüm İçin Geliştirilen Yöntemler ve Özgünlüğe Katkısı"),
    (0, "3. Proje Takvimi"),
    (1, "3.1. Kilometre Taşları ve Tarihleri"),
    (0, "4. Referanslar"),
]
genislik = doc.sections[0].page_width - doc.sections[0].left_margin - doc.sections[0].right_margin
for seviye, metin in ICINDEKILER:
    par = doc.add_paragraph()
    par.paragraph_format.left_indent = Cm(0.8 * seviye)
    par.paragraph_format.space_after = Pt(4)
    par.paragraph_format.tab_stops.add_tab_stop(genislik, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    r = par.add_run(metin)
    r.bold = seviye == 0
    sayfa = sayfalar.get(metin.split(" ", 1)[1], "")
    par.add_run(f"\t{sayfa}").bold = seviye == 0

# Ana metin yeni bölümde başlar
doc.add_section(WD_SECTION.NEW_PAGE)
for s in doc.sections:
    s.footer.is_linked_to_previous = False
    fp = s.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sayfa_no_alani(fp)

# ============================================================ 1
baslik("1. Kullanılması Planlanan Algoritmalar ve Yazılım Mimarileri", 1)
p("Bu projede Türkçe konuşma sesini yazıya çeviren küçük bir otomatik konuşma tanıma "
  "(ASR) sistemi geliştirilmiştir. Sistem iki ana kısımdan oluşur. Birinci kısım sinyal "
  "işleme kısmıdır: ses sinyali örneklenir, kısa pencerelere bölünür, her pencerenin "
  "frekans içeriği STFT ile hesaplanır, Mel filtre bankasından geçirilir ve logaritması "
  "alınarak log-Mel spektrogramı elde edilir. İkinci kısım öğrenme kısmıdır: log-Mel "
  "spektrogramı bir CNN-BiLSTM ağına verilir ve ağ CTC kaybı ile eğitilerek her zaman adımı "
  "için harf olasılıkları üretir. Sistemin genel blok diyagramı Şekil 1'de verilmiştir.")
sekil(os.path.join(SEKIL, "r1_sistem_blok.png"), 16,
      "Sesten metne sistemin blok diyagramı.")

baslik("1.1. Önerilen Yöntemin Geliştirilmesi / Yeniden Kullanımı", 2)
baslik("1.1.1. Literatürdeki Yöntemler ve Aday Yöntemler", 3)
p("Konuşma tanıma problemi için literatürde farklı yaklaşımlar vardır. Proje şablonunda "
  "verilen Turkish Speech Emotion Recognition with CNN-BiLSTM çalışması [1] da bu projeye "
  "başlangıç noktası olmuştur. Bu çalışmada Türkçe konuşmalardan log-Mel spektrogramı "
  "(16 kHz, 128 Mel filtresi, n_fft=2048, hop=512) çıkarılmış ve CNN-BiLSTM ağı ile 7 farklı "
  "duygu sınıflandırılmıştır. Bizim problemimiz ise sınıflandırma değil, sesi harf dizisine "
  "çevirmektir. Bu yüzden log-Mel + CNN-BiLSTM fikri bu çalışmadan alınmış, çıkış kısmı ise "
  "dizi tanımaya uygun olan CTC ile değiştirilmiştir. Literatürdeki başlıca yöntemler "
  "şunlardır:")
madde("**MFCC + GMM-HMM:** Klasik yöntemdir. Sesten MFCC öznitelikleri çıkarılır [2], her ses "
      "birimi bir Gizli Markov Modeli (HMM) ile, akustik olasılıklar ise Gauss karışımları "
      "(GMM) ile modellenir [3]. Sözlük, telaffuz modeli ve hizalama gerektirdiği için kurması "
      "zahmetlidir.")
madde("**CTC tabanlı uçtan uca modeller:** Graves vd. [4] tarafından önerilen CTC (Connectionist "
      "Temporal Classification) kaybı, ses ile metin arasında çerçeve çerçeve hizalama "
      "olmadan eğitim yapmayı sağlar. Deep Speech [5] ve Deep Speech 2 [6] modelleri "
      "spektrogram + CNN + RNN + CTC yapısını kullanmıştır.")
madde("**Dikkat (attention) tabanlı kodlayıcı-kod çözücü modeller:** Whisper [7] gibi modeller "
      "çok büyük veriyle (yüz binlerce saat) eğitilir ve çok iyi sonuç verir, fakat milyonlarca "
      "parametre ve GPU gerektirir.")
madde("**Öz-denetimli önceden eğitilmiş modeller:** wav2vec 2.0 [8] ham sesten temsil öğrenir "
      "ve az etiketli veriyle ince ayar yapılabilir. Ancak hazır büyük bir modeli kullanmak "
      "sinyal işleme kısmını (log-Mel) projeden çıkarır.")
tablo("Aday yöntemlerin karşılaştırılması.",
      ["Yöntem", "Girdi", "Avantaj", "Dezavantaj"],
      [["MFCC + GMM-HMM [2], [3]", "MFCC", "Az veriyle çalışır", "Sözlük ve hizalama gerekir, kurulumu zor"],
       ["CNN-BiLSTM-CTC [4]–[6]", "log-Mel", "Hizalama gerekmez, küçük model CPU'da eğitilebilir", "Dil modeli yoksa kelime hatası yüksek"],
       ["Attention / Whisper [7]", "log-Mel", "Çok yüksek doğruluk", "Çok büyük model ve veri, GPU gerekir"],
       ["wav2vec 2.0 [8]", "Ham ses", "Az etiketle iyi sonuç", "Hazır dev model, log-Mel kısmı kalmaz"]],
      [3.6, 1.8, 5.0, 5.6])
p("Ders kapsamında log-Mel spektrogramının doğru hesaplanması ve parametrelerinin "
  "incelenmesi istendiği ve model bir MacBook'ta (sadece CPU) eğitileceği için aday olarak "
  "**log-Mel + CNN-BiLSTM-CTC** yöntemi seçilmiştir.")

p("**Log-Mel spektrogramının hesaplanması.** Ses 16 kHz ile örneklenir (Nyquist frekansı "
  "8 kHz, konuşma için yeterli). Sinyal 25 ms'lik (n_fft = 400 örnek) Hann pencerelerine "
  "bölünür ve pencere her seferinde 10 ms (hop = 160 örnek) kaydırılır. Her pencere için "
  "kısa zamanlı Fourier dönüşümü (STFT) hesaplanır [10]:")
formul("X(m, k) = Σₙ x[n + mH] · w[n] · e^(−j2πkn/N),   k = 0, …, N/2")
p("Burada m pencere (çerçeve) numarası, H = 160 kaydırma miktarı, w[n] Hann penceresi ve "
  "N = 400'dür. Böylece her çerçevede 201 frekans kutusu elde edilir, frekans çözünürlüğü "
  "16000/400 = 40 Hz'dir. Güç spektrumu |X(m,k)|² insan kulağına benzer şekilde Mel "
  "ölçeğinde [9] yerleştirilmiş 80 üçgen filtreden geçirilir:")
formul("mel(f) = 2595 · log₁₀(1 + f / 700)")
p("Mel ölçeği düşük frekanslarda sık, yüksek frekanslarda seyrek filtre kullanır. Son olarak "
  "değerler desibele çevrilir: L = 10 · log₁₀(P_mel) (en fazla 80 dB dinamik aralık). "
  "Logaritma, çok büyük ve çok küçük enerjileri aynı ölçekte gösterir. Modelden önce her "
  "kayıt için her Mel kanalı ortalama 0, standart sapma 1 olacak şekilde normalize edilir. "
  "Bu adımlar librosa [18] ile yapılmış (konunun anlatımı için bkz. [24]) ve Şekil 2'de bir örnek üzerinde gösterilmiştir.")
p("**Model mimarisi.** Kullanılan model Şekil 3'te gösterilmiştir. Girdi (T × 80) boyutlu "
  "log-Mel matrisidir ve bir resim gibi düşünülür. İki adet Conv2D katmanı (32 filtre, 3×3, "
  "adım 2, BatchNorm + ReLU) yerel zaman-frekans desenlerini (formant, geçişler) öğrenir ve "
  "zaman eksenini 4'e indirir. Sonra her zaman adımı 640 boyutlu bir vektöre çevrilir ve "
  "256 nöronlu bir Dense katmanından geçer. İki katmanlı çift yönlü LSTM (BiLSTM, her yönde "
  "128 birim) [11], [12] her harfi hem önceki hem sonraki seslere bakarak tahmin eder. Son "
  "katman her zaman adımı için 31 sınıf (29 Türkçe harf + boşluk + CTC 'blank') verir. "
  "Toplam parametre sayısı 970.303'tür.")
sekil(os.path.join(GRAFIK, "p1_adim_adim.png"), 11.5,
      "Bir MediaSpeech kaydı için adım adım: dalga formu, STFT spektrogramı ve log-Mel "
      "spektrogramı (80 Mel filtresi).")

sekil(os.path.join(SEKIL, "r2_model.png"), 16,
      "CNN-BiLSTM-CTC model mimarisi.")
p("**CTC.** Konuşmada hangi harfin hangi çerçeveye denk geldiği bilinmez. CTC [4], [13] her "
  "zaman adımında bir harf ya da 'blank' seçilmesine izin verir ve doğru metne giden bütün "
  "yolların olasılıklarını toplayarak kaybı hesaplar. Tanıma sırasında her adımda en olası "
  "sınıf seçilir, art arda tekrar eden harfler birleştirilir ve blank'ler silinir (greedy "
  "çözme). Örneğin \"bb_uu_gg\" → \"bug\". CTC'nin çalışması için çıkış adımı sayısı metnin "
  "harf sayısından fazla olmalıdır; bu nokta 2.1(c)'de hop seçiminde kullanılmıştır.")
p("**Eğitim ayarları.** Adam [25] (öğrenme oranı 10⁻³, gradyan kırpma 5), yığın boyutu 16, "
  "60 epoch, doğrulama kaybı düşmezse öğrenme oranını yarıya indirme ve erken durdurma "
  "kullanılmıştır. Ezberlemeyi azaltmak için eğitimde hafif SpecAugment [14] (rastgele 2 "
  "frekans bandı ve 2 zaman aralığını sıfırlama) uygulanmıştır. Eğitim TensorFlow/Keras "
  "[19], [20] ile CPU üzerinde yapılmış ve yaklaşık 6 saat sürmüştür. Keras CTC ASR "
  "örneği [23] yol gösterici olarak incelenmiştir.")

baslik("1.1.2. Veri Setleri ve Seçilme Nedenleri", 3)
p("Türkçe konuşma tanıma için açık erişimli birkaç veri seti incelenmiştir (Tablo 2). "
  "Bunların hepsinin kullanılması gerekmediği için bilgisayarın gücüne ve ders süresine uygun "
  "olan seçilmiştir.")
tablo("İncelenen veri setleri.",
      ["Veri seti", "İçerik", "Değerlendirme"],
      [["MediaSpeech TR [15] (OpenSLR 108, CC BY 4.0)", "Haber/medya YouTube kanallarından ≈10 saat, elle yazılmış metin, 16 kHz", "Seçildi: küçük, temiz metinli, kayıt olmadan indirilebiliyor"],
       ["Mozilla Common Voice TR [16]", "Gönüllülerin okuduğu kısa cümleler, çok konuşmacı", "Hesap açıp indirmek gerekiyor, ileride konuşmacı çeşitliliği için eklenebilir"],
       ["ISSAI Turkish Speech Corpus [17]", "≈218 saat, 186 bin cümle", "CPU ile bu kadar veriyi eğitmek proje süresine sığmıyor"],
       ["Kendi kayıtlarım", "30 Türkçe cümle × 3 ortam (sessiz, hafif gürültü, gürültülü)", "Seçildi: sadece test için, özgünlük kısmında kullanıldı"]],
      [4.6, 6.0, 5.4])
p("MediaSpeech'in Türkçe kısmındaki 2513 kayıt (ortalama 14,3 s) rastgele (seed = 42) üç "
  "parçaya bölünmüştür: **eğitim 1980 kayıt (7,9 saat), doğrulama 248, test 248**. Metinler "
  "küçük harfe çevrilmiş, noktalama işaretleri silinmiş ve 30 karakterlik alfabe "
  "(a–z Türkçe harfleri ve boşluk) kullanılmıştır. Kendi kayıtlarım eğitimde hiç "
  "kullanılmamış, sadece modelin yabancı bir konuşmacıda ve gerçek gürültüde nasıl "
  "çalıştığını görmek için test edilmiştir.")

baslik("1.1.3. Test ve Geçerleme Deneyleri, Performans Ölçümü", 3)
p("**Geçerleme:** Her epoch sonunda doğrulama kümesinde CTC kaybı ve 60 kayıt üzerinde CER "
  "hesaplanmıştır. En düşük doğrulama kaybını veren ağırlıklar (epoch 58) saklanmış ve "
  "bütün testler bu ağırlıklarla yapılmıştır. Böylece test kümesi model seçiminde hiç "
  "kullanılmamıştır. Düzenlenen deneyler şunlardır:")
madde("**D1 – Log-Mel parametre çalışması:** n_mels (40/80/128), pencere/hop (400/160, "
      "800/320, 2048/512) ve log alma/almama karşılaştırması.")
madde("**D2 – Temiz test:** MediaSpeech test kümesi (248 kayıt).")
madde("**D3 – Yapay gürültü (AWGN):** Test kümesine 20, 10 ve 0 dB SNR'da beyaz Gauss gürültüsü "
      "eklenmesi.")
madde("**D4 – Kendi sesim, gerçek ortamlar:** Sessiz oda, hafif gürültü ve gürültülü (TV/müzik) "
      "kayıtları.")
madde("**D5 – Kendi sesim + AWGN:** Sessiz kayıtlara 20/10/0 dB beyaz gürültü eklenmesi "
      "(gerçek gürültü ile yapay gürültünün karşılaştırılması).")
p("**Performans ölçümü:** Kelime hata oranı (WER) ve karakter hata oranı (CER) kullanılmıştır. "
  "S yer değiştirme, D silme, I ekleme ve N referanstaki kelime (veya karakter) sayısı "
  "olmak üzere:")
formul("WER = (S + D + I) / N_kelime ,    CER = (S + D + I) / N_karakter")
p("Bu değerler jiwer kütüphanesi [22] ile hesaplanmıştır. Gürültü seviyesi SNR ile verilir: "
  "SNR = 10 · log₁₀(P_sinyal / P_gürültü). AWGN eklerken gürültü gücü "
  "P_gürültü = P_sinyal / 10^(SNR/10) olacak şekilde seçilmiştir. Kendi kayıtlarımda temiz "
  "sinyal olmadığı için en sessiz %10 çerçeve gürültü kabul edilerek SNR tahmin edilmiştir.")

baslik("1.2. Yazılım Çözümü", 2)
baslik("1.2.1. Kullanım (Use-Case) Çizeneği", 3)
p("Sistemde iki aktör vardır (Şekil 4). Öğrenci/geliştirici ses kaydeder, veriyi hazırlar, "
  "log-Mel öznitelikleri çıkarır, modeli eğitir ve deneyleri yapar. Kullanıcı ise sistemi "
  "test aşamasında kullanır: sesini verir (kayıt veya .wav dosyası) ve tanınan metni alır.")
sekil(os.path.join(SEKIL, "r3_usecase.png"), 12.5,
      "Sistemin kullanım (use-case) çizeneği.")
baslik("1.2.2. Yazılım Bileşen (Component) Çizeneği", 3)
p("Yazılım Python 3.12 ile yazılmıştır ve Şekil 5'teki bileşenlerden oluşur. Kayıt bileşeni "
  "sounddevice ve soundfile ile mikrofondan 16 kHz mono kayıt alır. Öznitelik bileşeni "
  "librosa [18] ve numpy ile log-Mel çıkarır; gürültü analizinde dersin kaynak kodu olan "
  "sigsys.py modülündeki my_psd fonksiyonu [21] kullanılmıştır. Model bileşeni "
  "TensorFlow/Keras [19], [20] ile CTC eğitimini ve tanımayı yapar. Değerlendirme bileşeni "
  "jiwer [22] ile WER/CER hesaplar ve matplotlib ile grafik çizer. Bileşenler birbirine disk "
  "üzerindeki dosyalarla (.npy, .h5, .csv) bağlanır, böylece her adım ayrı çalıştırılabilir.")
sekil(os.path.join(SEKIL, "r4_component.png"), 15.5,
      "Kullanılan teknolojileri içeren yazılım bileşen (component) çizeneği.")

# ============================================================ 2
baslik("2. Özgünlük", 1)
baslik("2.1. Çözüm İçin Geliştirilen Yöntemler ve Özgünlüğe Katkısı", 2)
p("**(a) Kendi kaydettiğim sesler.** Günlük hayattan 30 kısa Türkçe cümle (ör. \"bugün hava "
  "çok güzel\", \"bu proje sinyaller ve sistemler dersi için\") hazırladım ve bunları "
  "kendi sesimle, MacBook mikrofonuyla, 16 kHz mono olarak üç farklı ortamda kaydettim: "
  "sessiz oda (tahmini SNR ≈ 36 dB), hafif gürültülü ortam (≈ 30 dB) ve televizyon/müzik "
  "açıkken gürültülü ortam (≈ 23,5 dB). Toplam 90 kayıt alındı. Bu kayıtlar eğitimde "
  "kullanılmadı, model benim sesimi ilk kez test sırasında duydu.")
p("**(b) Farklı ortam ve gürültü koşullarının karşılaştırılması.** Aynı cümleleri üç gerçek "
  "ortamda karşılaştırmanın yanında, hem MediaSpeech test kümesine hem de kendi sessiz "
  "kayıtlarıma kontrollü olarak 20, 10 ve 0 dB AWGN ekledim. Gürültülü ve temiz sinyallerin "
  "güç spektral yoğunluğunu dersin sigsys.py modülündeki my_psd fonksiyonu [21] ile çizdim. "
  "Beyaz gürültünün gücü bütün frekanslara eşit dağıldığı için log-Mel spektrogramında "
  "konuşmanın olmadığı yerleri ve özellikle yüksek frekansları doldurduğu görüldü.")
p("**(c) Log-Mel parametrelerinin etkisi.** Aynı kayıt için farklı parametrelerle log-Mel "
  "çıkarıldı (Tablo 3). Bu çalışma öznitelik düzeyinde yapılmıştır (her ayar için ayrı model "
  "eğitilmedi, model 400/160/80 ile eğitildi).")
tablo("Log-Mel parametrelerinin karşılaştırılması (16 kHz).",
      ["n_fft / hop", "n_mels", "Pencere / hop (ms)", "Çerçeve / s", "Frekans çöz. (Hz)",
       "Değer / s", "CNN sonrası adım / s"],
      [["400 / 160", "40", "25 / 10", "100", "40", "4000", "25"],
       ["400 / 160", "80 (seçilen)", "25 / 10", "100", "40", "8000", "25"],
       ["400 / 160", "128", "25 / 10", "100", "40", "12800", "25"],
       ["800 / 320", "80", "50 / 20", "50", "20", "4000", "12,5"],
       ["2048 / 512", "128", "128 / 32", "31,25", "7,8", "4000", "7,8"]],
      [2.4, 2.0, 2.6, 1.9, 2.2, 1.8, 2.6], boyut=9.5)
madde("**n_mels:** 40 filtrede harmonikler (yatay çizgiler) birbirine karışıyor, 128 filtrede "
      "daha net ama veri boyutu 3,2 kat artıyor ve hesap süresi yükseliyor. 80 filtre iki "
      "durum arasında iyi bir denge olduğu için seçildi.")
madde("**Pencere ve hop:** Uzun pencere (2048) frekans çözünürlüğünü artırır (7,8 Hz) ama "
      "128 ms içinde birkaç harf olduğu için zaman çözünürlüğü kaybolur (Heisenberg/belirsizlik "
      "ilkesi). Ayrıca önemli bir sonuç buldum: eğitim verisinde konuşma hızı ortalama **14,8 "
      "karakter/s** (en fazla ≈ 20). CTC'de çıkış adımı sayısı harf sayısından fazla olmalıdır. "
      "CNN zamanı 4'e böldüğü için hop = 512'de saniyede sadece 7,8 adım, hop = 320'de 12,5 adım "
      "kalır; bu da çoğu cümle için CTC'yi imkânsız yapar. Hop = 160'ta saniyede 25 adım "
      "vardır. Bu yüzden duygu tanıma çalışmasındaki [1] 2048/512 ayarı yerine 400/160 seçildi.")
madde("**Log alma:** Log alınmadan güç değerleri birkaç büyük tepede toplanıyor ve "
      "spektrogramın neredeyse tamamı siyah görünüyor. dB ölçeğinde 80 dB'lik aralığın hepsi "
      "görülebiliyor; bu hem insan kulağına benzer hem de ağın öğrenmesini kolaylaştırıyor.")

p("**(d) ve (e) Ses-metin dönüşümü, sonuçların analizi ve yorumu.** Eğitim eğrisi Şekil 6'da "
  "verilmiştir. Doğrulama CER'i ilk epoch'ta %71'den 60. epoch'ta yaklaşık %23'e düşmüş, "
  "eğitim ve doğrulama kayıpları birbirine yakın kalmıştır (aşırı öğrenme görülmemiştir). "
  "Bütün test sonuçları Tablo 4'te, CER–SNR ilişkisi Şekil 7'de verilmiştir.")
sekil(os.path.join(GRAFIK, "egitim_egrisi.png"), 14,
      "Eğitim ve doğrulama CTC kaybı ile doğrulama CER'i (60 epoch).")
tablo("Test sonuçları: WER ve CER (%).",
      ["Veri", "Gürültü", "SNR (dB)", "Cümle", "WER", "CER"],
      [["MediaSpeech test", "yok", "temiz", "248", "78,9", "23,8"],
       ["MediaSpeech test", "AWGN", "20", "248", "92,1", "34,2"],
       ["MediaSpeech test", "AWGN", "10", "248", "105,9", "49,6"],
       ["MediaSpeech test", "AWGN", "0", "248", "128,0", "70,0"],
       ["Kendi sesim, sessiz oda", "gerçek", "≈36", "30", "100,0", "32,3"],
       ["Kendi sesim, hafif gürültü", "gerçek", "≈30", "30", "95,6", "30,5"],
       ["Kendi sesim, gürültülü (TV/müzik)", "gerçek", "≈23,5", "30", "89,7", "32,7"],
       ["Kendi sesim, sessiz + AWGN", "AWGN", "20", "30", "111,0", "43,3"],
       ["Kendi sesim, sessiz + AWGN", "AWGN", "10", "30", "131,6", "55,6"],
       ["Kendi sesim, sessiz + AWGN", "AWGN", "0", "30", "183,8", "89,5"]],
      [5.4, 2.0, 2.0, 1.6, 1.6, 1.6])
sekil(os.path.join(GRAFIK, "d3_cer_snr.png"), 12.5,
      "CER ile SNR arasındaki ilişki: yapay AWGN ve gerçek ortam gürültüsü.")
tablo("Kendi sesimden örnek tanıma sonuçları.",
      ["Koşul", "Referans", "Modelin çıktısı"],
      [["Sessiz oda", "yapay zeka hayatımızı değiştiriyor", "yapayizeke ha yaktımızı değiştiriyor"],
       ["Hafif gürültü", "yarın okula erken gideceğim", "yarın okula heken gideceğil"],
       ["Gürültülü", "hastanede doktorlar çok yoğun", "hastanede doktollak çok yolun"],
       ["Sessiz + AWGN 10 dB", "bugün hava çok güzel", "buruğyn avake ok bryce brdi n i"]],
      [3.4, 6.0, 6.6])
p("Sonuçlardan çıkardığım yorumlar şunlardır:")
madde("**CER, WER'den daha anlamlıdır.** Model kelimeleri çoğu zaman sesine yakın yazıyor, ama "
      "bir harf yanlış olunca bütün kelime yanlış sayılıyor. Model bazen kelimeyi bölüyor veya "
      "iki kelimeyi birleştiriyor (\"yapayizeke\"); bu ekleme/silme hatası sayıldığı için WER "
      "%100'ü geçebiliyor. Modelde dil modeli veya sözlük olmadığı için harf düzeyindeki CER "
      "sinyal işleme başarısını daha iyi gösteriyor. Temiz testte harflerin yaklaşık 4'te 3'ü "
      "doğru bulunuyor.")
madde("**Beyaz gürültü arttıkça hata düzenli olarak artıyor.** SNR her 10 dB düştüğünde CER "
      "yaklaşık 15–20 puan artıyor. Model eğitimde gürültülü veri görmediği için gürültüyle "
      "dolan log-Mel desenlerini tanıyamıyor.")
madde("**Kendi sesimde hata biraz daha yüksek** (%32,3'e karşı %23,8). Model haber "
      "spikerlerinin sesiyle eğitildi; benim sesim, aksanım ve mikrofonum farklı. Ayrıca "
      "cümlelerim kısa olduğu için tek bir hata oranı daha çok etkiliyor.")
madde("**Gerçek ortam gürültüsü, AWGN kadar zarar vermedi.** Üç gerçek ortamda CER neredeyse "
      "aynı (%32,3 / %30,5 / %32,7). Fakat aynı kayıtlara 20 dB AWGN eklenince CER %43,3'e "
      "çıktı, yani benzer SNR'da beyaz gürültü daha zararlı. Bunun nedeni, beyaz gürültünün "
      "bütün frekansları (özellikle \"s, ş, z\" seslerinin olduğu yüksek frekansları) "
      "kapatması, TV/müzik gürültüsünün ise zamana göre değişken olması ve enerjisinin belli "
      "bantlarda toplanmasıdır. 30 cümlelik küçük kümede %2'lik farklar anlamlı değildir.")
madde("**İyileştirme önerileri:** Eğitimde gürültü ekleyerek veri artırma, daha fazla veri ve "
      "konuşmacı (ör. Common Voice [16]) ve kelime hatalarını azaltmak için beam search ile "
      "dil modeli kullanımı.")

# ============================================================ 3
baslik("3. Proje Takvimi", 1)
baslik("3.1. Kilometre Taşları ve Tarihleri", 2)
p("Projenin kilometre taşları ve tarihleri Tablo 6'da verilmiştir. Ders son teslim tarihi "
  "21 Aralık 2026'dır.")
tablo("Proje takvimi.",
      ["#", "Kilometre taşı", "Çıktı", "Tarih", "Durum"],
      [["1", "Konu seçimi, literatür taraması, proje planı", "Yöntem ve veri seti seçimi", "1–7 Aralık", "Tamamlandı"],
       ["2", "Ortam kurulumu, veri seti indirme ve bölme, kendi ses kayıtlarım", "veri/*.tsv, kayitlar/ (90 kayıt)", "16–17 Aralık", "Tamamlandı"],
       ["3", "Log-Mel çıkarımı, parametre çalışması, gürültü analizi", "Tablo 3, log-Mel .npy dosyaları", "17 Aralık", "Tamamlandı"],
       ["4", "CNN-BiLSTM-CTC modelinin kurulması ve eğitimi (60 epoch)", "en_iyi.weights.h5, Şekil 6", "17 Aralık", "Tamamlandı"],
       ["5", "Test, WER/CER ve gürültü deneyleri", "Tablo 4, Şekil 7", "17 Aralık", "Tamamlandı"],
       ["6", "Ön raporun yazılması", "Bu rapor", "17–19 Aralık", "Devam ediyor"],
       ["7", "Kontrol, düzeltmeler ve teslim", "Rapor + kod", "20–21 Aralık", "Planlandı"],
       ["8", "İyileştirmeler (gürültü ile veri artırma, dil modeli)", "Final rapor", "Final teslimine kadar", "Planlandı"]],
      [0.7, 5.6, 4.2, 2.6, 2.4])

# ============================================================ 4
baslik("4. Referanslar", 1)
REFERANSLAR = [
    "IlhanBal57, \"Turkish Speech Emotion Recognition with CNN-BiLSTM,\" GitHub deposu. https://github.com/IlhanBal57/turkish-speech-emotion-recognition",
    "S. Davis ve P. Mermelstein, \"Comparison of parametric representations for monosyllabic word recognition in continuously spoken sentences,\" IEEE Trans. Acoustics, Speech, and Signal Processing, c. 28, s. 4, ss. 357–366, 1980.",
    "L. Rabiner ve B.-H. Juang, Fundamentals of Speech Recognition. Prentice Hall, 1993.",
    "A. Graves, S. Fernández, F. Gomez ve J. Schmidhuber, \"Connectionist temporal classification: labelling unsegmented sequence data with recurrent neural networks,\" Proc. ICML, ss. 369–376, 2006.",
    "A. Hannun vd., \"Deep Speech: Scaling up end-to-end speech recognition,\" arXiv:1412.5567, 2014.",
    "D. Amodei vd., \"Deep Speech 2: End-to-end speech recognition in English and Mandarin,\" Proc. ICML, 2016.",
    "A. Radford vd., \"Robust speech recognition via large-scale weak supervision,\" Proc. ICML, 2023.",
    "A. Baevski, H. Zhou, A. Mohamed ve M. Auli, \"wav2vec 2.0: A framework for self-supervised learning of speech representations,\" Proc. NeurIPS, 2020.",
    "S. S. Stevens, J. Volkmann ve E. B. Newman, \"A scale for the measurement of the psychological magnitude pitch,\" J. Acoust. Soc. Am., c. 8, s. 3, ss. 185–190, 1937.",
    "A. V. Oppenheim ve R. W. Schafer, Discrete-Time Signal Processing, 3. baskı. Pearson, 2010.",
    "S. Hochreiter ve J. Schmidhuber, \"Long short-term memory,\" Neural Computation, c. 9, s. 8, ss. 1735–1780, 1997.",
    "M. Schuster ve K. K. Paliwal, \"Bidirectional recurrent neural networks,\" IEEE Trans. Signal Processing, c. 45, s. 11, ss. 2673–2681, 1997.",
    "A. Hannun, \"Sequence modeling with CTC,\" Distill, 2017. https://distill.pub/2017/ctc",
    "D. S. Park vd., \"SpecAugment: A simple data augmentation method for automatic speech recognition,\" Proc. Interspeech, 2019.",
    "R. Kolobov vd., \"MediaSpeech: Multilanguage ASR benchmark and dataset,\" arXiv:2103.16193, 2021. Veri: https://www.openslr.org/108 (CC BY 4.0)",
    "R. Ardila vd., \"Common Voice: A massively-multilingual speech corpus,\" Proc. LREC, 2020.",
    "S. Mussakhojayeva vd., \"Multilingual speech recognition for Turkic languages,\" Information, c. 14, s. 2, 74, 2023.",
    "B. McFee vd., \"librosa: Audio and music signal analysis in Python,\" Proc. 14th Python in Science Conf., 2015.",
    "M. Abadi vd., \"TensorFlow: A system for large-scale machine learning,\" Proc. OSDI, 2016.",
    "F. Chollet vd., Keras. https://keras.io",
    "M. Wickert, scikit-dsp-comm (sigsys.py modülü). https://github.com/mwickert/scikit-dsp-comm",
    "jiwer: ASR değerlendirme kütüphanesi (WER/CER). https://github.com/jitsi/jiwer",
    "M. R. Bouadjenek ve N. D. Huynh, \"Automatic speech recognition using CTC,\" Keras örnekleri, 2021. https://keras.io/examples/audio/ctc_asr",
    "V. Velardo, \"Audio Signal Processing for Machine Learning,\" The Sound of AI, YouTube video serisi, 2020.",
    "D. P. Kingma ve J. Ba, \"Adam: A method for stochastic optimization,\" Proc. ICLR, 2015.",
]
for i, ref in enumerate(REFERANSLAR, 1):
    par = doc.add_paragraph()
    par.paragraph_format.left_indent = Cm(0.9)
    par.paragraph_format.first_line_indent = Cm(-0.9)
    par.paragraph_format.space_after = Pt(3)
    par.alignment = WD_ALIGN_PARAGRAPH.LEFT
    par.add_run(f"[{i}]\t{ref}")
    par.paragraph_format.tab_stops.add_tab_stop(Cm(0.9))

doc.save(CIKTI)
print("kaydedildi:", CIKTI)
