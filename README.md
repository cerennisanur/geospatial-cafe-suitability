Görseli inceledim, projenin tüm dosyaları ve az önce konuştuğumuz o devasa `geo_env` klasörü ile `data` dosyaları GitHub'a yüklenmiş fakat `README.md` dosyasının içi boş kalmış ya da Git dosyayı tam yakalayamamış. Hiç sorun değil, bunu GitHub arayüzü üzerinden tarayıcıda doğrudan düzeltebiliriz!

Şu an ekranında açık olan o sayfada (tarayıcında) şu adımları izleyerek hazırladığımız şık yazıyı ekleyebilirsin:

### 1. Adım: GitHub Üzerinde Düzenleme Modunu Aç

1. Dosya listesinde bulunan **`README.md`** yazısının üzerine tıkla. Dosya açılacaktır (şu an içi boş görünecektir).
2. Sağ üst köşede bulunan **Kalem (Edit this file)** ikonuna tıkla.

### 2. Adım: Yazıyı Yapıştır

Açılan metin düzenleyici alanının içerisine aşağıdaki metnin **tamamını** kopyala ve yapıştır:

```markdown
# ☕ Geospatial Cafe Suitability Analysis (Geo-Spatial MCDA)

Bu proje, belirli bir bölge (varsayılan olarak Kadıköy, İstanbul) için **Ağırlıklı Çok Kriterli Karar Analizi (MCDA)** ve **Mekansal Veri Bilimi** yöntemlerini kullanarak en optimize yeni kafe lokasyonlarını tespit eden modüler bir web/veri analitiği uygulamasıdır. 

Proje; OpenStreetMap (OSM) verilerini dinamik olarak çeker, bölgeyi 100 metrelik gridlere böler, çekim merkezlerine (POI) olan yakınlığı ve mevcut rakiplere olan mesafeyi **Scipy KDTree** kullanarak hesaplar ve interaktif, kartografik standartlara uygun bir HTML harita çıktısı üretir.

## 🚀 Öne Çıkan Özellikler

* **Dinamik Veri Çekimi (`OSMnx`):** Belirlenen bölge sınırları içerisindeki mevcut kafeleri, ulaşım ağlarını ve çekim merkezlerini (okul, metro, avm, tarihi yerler) canlı olarak OpenStreetMap üzerinden indirir ve yerel diskte `.gpkg` (GeoPackage) formatında önbelleğe alır.
* **Vektör Izgara Sistemi (Grid-Based Modeling):** Çalışma alanını, bölge sınırlarına göre dinamik UTM izdüşümü (Projection) kullanarak 100m x 100m'lik karesel hücrelere böler ve sadece çalışma alanı içindeki hücreleri CBS standartlarında maskeler.
* **KDTree ile Mekansal Optimizasyon:** Binlerce nokta arasındaki mesafe analizlerini anlık yapabilmek için `scipy.spatial.KDTree` veri yapısını kullanır.
* **Gelişmiş Kartografik Görselleştirme (`Folium`):** Renk körü uyumlu ColorBrewer paletleri, kümelenmiş (Cluster) rakip analizi, dinamik tek-kutu lejant tasarımı ve özel ölçek çubukları içeren gelişmiş bir interaktif harita (`.html`) üretir.

---

## 📐 Analiz Metodolojisi & Formül

Hücrelerin uygunluk skorları (Final Score) iki temel kriterin ağırlıklandırılmasıyla hesaplanır:

1.  **Çekim Merkezi (POI) Skoru (%60):** Hücre merkezinin en yakın cazibe merkezine olan uzaklığı ile **ters orantılıdır** (Yakın olan kazanır).
2.  **Rekabet Avantajı Skoru (%40):** Hücre merkezinin en yakın rakip kafeye olan uzaklığı ile **doğru orantılıdır** (Rakipten uzak olan kazanır).

Formül:
Final Score = (Score_poi * 0.6) + (Score_competition * 0.4)

---

## 📁 Proje Yapısı

```text
PORTFOLIO/
├── cache/                  # Önbellek dosyaları
├── data/                   # İndirilen GeoPackage (.gpkg) katmanları
│   ├── cafes.gpkg
│   ├── pois.gpkg
│   └── walk_network.gpkg
├── geo_env/                # Python Sanal Ortamı (Virtual Environment)
├── src/                    # Kaynak Kodlar
│   ├── data_fetcher.py     # OSMnx üzerinden veri çekme ve önbelleğe alma
│   ├── processor.py        # Grid oluşturma, KDTree mesafe ve MCDA hesaplama
│   └── visualizer.py       # Gelişmiş Folium harita üretimi ve kartografi
├── kafe_uygunluk_sonuc.html # Çıktı olarak üretilen interaktif harita
├── main.py                 # Uygulamayı başlatan ana script
└── README.md

```

---

## 🛠️ Kurulum ve Çalıştırma

### 1. Kurulum Bilgileri

Sisteminizde Python 3.8+ ve temel CBS kütüphanelerinin kurulu olduğundan emin olun.

### 2. Depoyu Klonlayın

```bash
git clone [https://github.com/cerennisanur/geospatial-cafe-suitability.git](https://github.com/cerennisanur/geospatial-cafe-suitability.git)
cd geospatial-cafe-suitability

```

### 3. Bağımlılıkları Yükleyin

```bash
pip install osmnx geopandas numpy scipy shapely folium branca networkx

```

### 4. Analizi Başlatın

Projenin ana dizininde bulunan `main.py` dosyasını çalıştırarak analizi tetikleyebilirsiniz:

```bash
python main.py

```

Analiz tamamlandığında dizinde `kafe_uygunluk_sonuc.html` adında interaktif bir harita dosyası oluşacaktır.

---

## 🗺️ Harita Çıktısı Öznitelikleri

Üretilen harita katmanları şu yeteneklere sahiptir:

* **🏆 En Uygun Alanlar (Top 20):** En yüksek skora sahip 20 grid hücresi koropleth (dereceli renk) yöntemiyle gösterilir. Hücrelere tıklandığında POI ve Rekabet skor detayları açılır.
* **🔵 Çekim Merkezleri (POI):** Türlerine göre (Metro, Eğitim, AVM, Tarihi vb.) özel renk kodlarıyla haritada listelenir.
* **🔴 Mevcut Kafeler:** Harita açılışında görsel gürültüyü önlemek için kapalı gelir; açıldığında ise performans dostu kümelenmiş (Cluster) yapıda rakipleri gösterir.

---

## 🧑‍💻 Teknolojik Araç Seti

* **Dil:** Python
* **Coğrafi Veri Analizi:** `GeoPandas`, `Shapely`
* **Ağ ve OSM Veri Entegrasyonu:** `OSMnx`, `NetworkX`
* **Matematik & Hesaplama:** `NumPy`, `SciPy (KDTree)`
* **Haritalama:** `Folium`, `Branca (Colormap)`

---

*Bu proje mekansal veri analitiği pratikleri ve lokasyon bazlı iş zekası (Location Intelligence) yaklaşımı ile geliştirilmiştir.*

```
