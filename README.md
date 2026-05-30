# 📸 FotoIsim - Hızlı Fotoğraf Adlandırıcı

[![Python Version](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue?style=for-the-badge&logo=python)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/UI--Framework-PyQt6-darkgreen?style=for-the-badge&logo=qt)](https://www.riverbankcomputing.com/software/pyqt/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey?style=for-the-badge&logo=windows)](https://www.microsoft.com/windows)

FotoIsim, binlerce görselden oluşan geniş aile fotoğrafı arşivlerinizi hızlı, pratik ve hatasız bir şekilde **"Mekan-Şahıs1-Şahıs2-Şahıs3..."** formatında yeniden adlandırmanız için tasarlanmış **modern ve yerel bir masaüstü uygulamasıdır.**

10.000 fotoğrafı tek tek klavyeden yazarak adlandırmak yerine, daha önce kullandığınız mekan ve kişi isimlerini hafızasında tutarak tek tıkla dosya adına eklemenizi ve son derece hızlı ilerlemenizi sağlar.

---

## ✨ Öne Çıkan Özellikler

* **🎨 Modern Karanlık Arayüz (Dark Mode):** Uzun saatler çalışırken gözlerinizi yormayan, yarı şeffaf ve animasyonlu butonlara sahip premium karanlık tasarım.
* **💾 Akıllı Yerel Veritabanı:** Girdiğiniz tüm mekan ve şahıs isimleri kalıcı olarak yerel bir dosyada (`.fotoisim_etiketler.json`) saklanır. Uygulamayı kapatsanız bile verileriniz kaybolmaz.
* **🔍 Anlık Filtreleme & Arama:** Sağ panelde biriken yüzlerce etiket arasından ilk birkaç harfi yazarak aradığınız mekanı veya şahsı saniyeler içinde bulup tıklayabilirsiniz.
* **🏷️ Görsel Çip Etiketleri:** Fotoğrafa eklediğiniz kişiler arayüzde şık etiketler halinde listelenir. Tek tıkla listeden çıkarılabilirler.
* **⚡ Canlı Önizleme:** Görselin alacağı yeni ad, siz seçim yaptıkça gerçek zamanlı olarak arayüzde gösterilir.
* **🛡️ Güvenli Çakışma Yönetimi:** Eğer oluşturulan dosya adı diskte zaten varsa, sistem dosyaların üzerine yazılmasını engellemek için otomatik benzersiz sayı ekler (Örn: `Kadikoy-Ahmet_2.jpg`). Verileriniz asla kaybolmaz.
* **↺ Kusursuz Geri Al (Undo):** Hızlı çalışırken yaptığınız hatalı adlandırmaları tek tuşla (`Ctrl+Z`) iptal edebilirsiniz. Uygulama dosya adını disk üzerinde eski haline getirir ve sizi o görsele geri götürür.
* **⚙️ Ek İsim Seçenekleri:** Orijinal dosya adını koruma (Örn: `Kadikoy-Ahmet_DSC102.jpg`) veya alt klasörlerdeki resimleri dahil etme gibi gelişmiş ayarlar.

---

## ⚡ Klavye Kısayolları ile Hızlı Çalışma

| Kısayol Tuşu | İşlev |
| :--- | :--- |
| **`Enter`** veya **`Ctrl + Enter`** | **Adlandır ve Sıradakine Geç:** Görseli adlandırıp sıradakini yükler. |
| **`Sağ Yön Tuşu (➔)`** | **Atla:** Aktif görseli adlandırmadan sıradakine geçer (Giriş kutuları dışındayken). |
| **`Sol Yön Tuşu (◀)`** | **Önceki:** Bir önceki görsele geri döner (Giriş kutuları dışındayken). |
| **`Ctrl + Z`** | **Geri Al (Undo):** Son yapılan adlandırmayı anında iptal eder. |
| **`Escape`** | **Temizle:** Aktif şahıs ve mekan seçimlerini sıfırlar. |

---

## 📦 Kurulum ve Çalıştırma

### Kaynak Koddan Çalıştırma

Uygulamayı Python ile çalıştırmak için sisteminizde Python 3.10+ kurulu olmalıdır:

1. Projeyi bilgisayarınıza indirin veya klonlayın:
   ```bash
   git clone https://github.com/KULLANICI_ADINIZ/foto-renamer.git
   cd foto-renamer
   ```
2. Gerekli kütüphaneleri yükleyin:
   ```bash
   pip install -r requirements.txt
   ```
3. Uygulamayı çalıştırın:
   ```bash
   python main.py
   ```

### `.exe` Olarak Derleme (Windows)

Uygulamayı bağımsız bir Windows programı haline getirmek için şu komutla derleyebilirsiniz:
```bash
python -m PyInstaller --noconsole --onefile --name="FotoIsim" main.py
```
Derleme tamamlandığında tek parça `.exe` dosyanız `dist/` klasörü içinde oluşacaktır.

---

## 📝 Dosya Yapısı

```text
foto-renamer/
│
├── main.py           # PyQt6 Arayüzü ve Uygulama Mantığı
├── styles.py         # QSS Modern Karanlık Tema Tasarımı
├── requirements.txt  # Proje Bağımlılıkları (PyQt6, PyInstaller)
├── .gitignore        # Git Tarafından İzlenmeyecek Dosyalar Listesi
├── LICENSE           # MIT Açık Kaynak Lisansı
└── README.md         # Proje Tanıtım ve Kurulum Belgesi (Bu dosya)
```

---

## 📄 Lisans

Bu proje [MIT Lisansı](LICENSE) kapsamında açık kaynak olarak lisanslanmıştır. Dilediğiniz gibi kullanabilir, değiştirebilir ve dağıtabilirsiniz.
