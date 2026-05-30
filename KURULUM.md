# FotoIsim – Yüz Tanıma Kurulumu

## 1. Temel bağımlılıklar
```
pip install PyQt6
```

## 2. Yüz tanıma kütüphaneleri

### Windows
```
pip install cmake
pip install dlib
pip install face-recognition opencv-python
```
> Dlib derlenemiyor ise: https://github.com/z-mahmud22/Dlib_Windows_Python3.x
> adresinden önceden derlenmiş `.whl` dosyasını indirip `pip install dlib‑xxx.whl` yapabilirsiniz.

### macOS
```
brew install cmake
pip install face-recognition opencv-python
```

### Linux (Ubuntu/Debian)
```
sudo apt install cmake libopenblas-dev liblapack-dev
pip install face-recognition opencv-python
```

## 3. Çalıştırma
```
python main.py
```

## Yüz Tanıma Olmadan Çalıştırma
Kütüphane kurulu olmasa da uygulama normal adlandırma moduyla çalışır.
Sadece yüz tespit / tanıma özellikleri pasif kalır.

## Nasıl Öğrenir?
1. Fotoğraf açılır → yüzler otomatik tespit edilir → yeşil (tanındı) / kırmızı (bilinmiyor) kutular görünür.
2. Bilinmeyen yüze tıklayın ya da "Bilinmeyen Yüzleri İsimlendir" butonuna basın.
3. İsim girin → "Kaydet ve Öğren" → sistem bu yüzü artık tanır.
4. Sonraki fotoğraflarda aynı kişi varsa otomatik şahıs listesine eklenir.

## Veri Dosyaları
- `~/.fotoisim_etiketler.json` — mekan/şahıs etiketleri
- `~/.fotoisim_yuzler.json`   — yüz vektörleri (kişi başına maks. 10 örnek)
