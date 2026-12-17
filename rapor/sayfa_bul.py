# sayfa_bul.py: PDF'te her başlığın hangi sayfada olduğunu bulur -> rapor/icindekiler.json
import json, sys, re
from pypdf import PdfReader
pdf = sys.argv[1]
r = PdfReader(pdf)
metinler = [re.sub(r"\s+", " ", (s.extract_text() or "")) for s in r.pages]
basliklar = ["Kullanılması Planlanan Algoritmalar ve Yazılım Mimarileri",
 "Önerilen Yöntemin Geliştirilmesi / Yeniden Kullanımı", "Literatürdeki Yöntemler ve Aday Yöntemler",
 "Veri Setleri ve Seçilme Nedenleri", "Test ve Geçerleme Deneyleri, Performans Ölçümü", "Yazılım Çözümü",
 "Kullanım (Use-Case) Çizeneği", "Yazılım Bileşen (Component) Çizeneği", "Özgünlük",
 "Çözüm İçin Geliştirilen Yöntemler ve Özgünlüğe Katkısı", "Proje Takvimi", "Kilometre Taşları ve Tarihleri", "Referanslar"]
sonuc = {}
for b in basliklar:
    for i, m in enumerate(metinler):
        if i < 2: continue  # kapak ve içindekiler
        if b in m:
            sonuc[b] = i + 1; break
print("toplam sayfa:", len(r.pages)); print(sonuc)
json.dump(sonuc, open("rapor/icindekiler.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
