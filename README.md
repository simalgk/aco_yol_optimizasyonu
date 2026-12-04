# Uşak Arıza Müdahale Rotası — Karınca Kolonisi Algoritması (ACO)

Bu proje, ödev yönergesindeki **Senaryo 2** için hazırlanmıştır. Uşak Merkez'de arıza bildirimi alınan 15 mahalleyi tek bir teknik ekibin ziyaret edip başlangıç noktasına döndüğü kapalı tur problemi ele alınır.

Proje, Google Maps Platform üzerinden gerçek adres/koordinat ve sürüş verilerini alır. Karınca Kolonisi Algoritması (Ant Colony Optimization — ACO) ile toplam sürüş mesafesini veya tahmini sürüş süresini azaltmaya çalışan bir tur oluşturur.

> **Önemli:** ACO sezgisel bir optimizasyon yöntemidir; her çalıştırmada küresel optimumu bulduğu garanti edilmez. Google Geocoding API'nin döndürdüğü mahalle adreslerini de algoritmayı çalıştırmadan önce kontrol edin.

## İçindekiler

- [Özellikler](#özellikler)
- [Kullanılan teknolojiler](#kullanılan-teknolojiler)
- [Proje yapısı](#proje-yapısı)
- [Kurulum](#kurulum)
- [Google Maps API yapılandırması](#google-maps-api-yapılandırması)
- [Uygulamayı çalıştırma](#uygulamayı-çalıştırma)
- [Algoritma ve parametreler](#algoritma-ve-parametreler)
- [Jupyter Notebook](#jupyter-notebook)
- [Testleri çalıştırma](#testleri-çalıştırma)
- [Güvenlik ve API maliyeti](#güvenlik-ve-api-maliyeti)
- [Bilinen sınırlamalar](#bilinen-sınırlamalar)

## Özellikler

- Uşak Merkez'de belirlenen 15 mahalle için Google Geocoding API ile adres ve koordinat alma.
- Google Routes API `computeRouteMatrix` yöntemiyle tüm konum çiftleri için yönlü sürüş mesafesi (km) ve tahmini süre (dk) matrisi oluşturma.
- A → B ve B → A sürüş maliyetlerini ayrı tutma; tek yön ve yol ağı farklılıklarını destekleme.
- Sabit bir başlangıç mahallesinden başlayıp tüm mahalleleri bir kez ziyaret ederek başlangıca dönen kapalı tur oluşturma.
- Toplam mesafe veya tahmini sürüş süresini optimize edebilme.
- Karınca sayısı, iterasyon sayısı, α, β, ρ, Q ve rastgelelik tohumu parametrelerini arayüzden değiştirebilme.
- Google Routes API `computeRoutes` ile alınan rota geometrisini Google haritası üzerinde gösterme. Harita Google Maps JavaScript API ile çizilir; Google Maps içeriği Folium/OpenStreetMap gibi Google dışı bir taban haritası üzerinde gösterilmez.
- En iyi maliyetin iterasyonlara göre değişimini grafikle sunma.
- Rota adımlarının mesafe ve sürelerini tablo olarak gösterme.
- API anahtarı olmadan çalışan birim testleri.

## Kullanılan teknolojiler

| Teknoloji / kütüphane | Kullanım amacı |
|---|---|
| Python 3.10+ | Proje dili |
| NumPy | Maliyet matrisi ve ACO olasılık hesaplamaları |
| Pandas | Mahalle ve rota verilerini yönetme |
| Requests | Google Maps Platform REST API istekleri |
| python-dotenv | API anahtarlarını `.env` dosyasından okuma |
| Streamlit | Web tabanlı kullanıcı arayüzü |
| Google Maps JavaScript API | Rota ve durakları Google taban haritasında gösterme |
| Matplotlib | Notebook sonuç grafikleri |
| Jupyter / IPython | Ödev notebook'unu çalıştırma |
| unittest | Otomatik testler |

## Proje yapısı

```text
aco_yol_optimizasyonu/
├── .streamlit/
│   └── secrets.toml.example   # Streamlit secrets örneği
├── tests/
│   ├── test_aco.py             # ACO algoritması testleri
│   ├── test_map_view.py        # Harita HTML üretimi testleri
│   └── test_maps_utils.py      # API matrisi ve polyline testleri
├── figure/                     # Notebook çıktıları (rota.png, convergence.png) — .gitignore'da
├── .env.example                # Ortam değişkenleri örneği
├── .gitignore                  # Gizli ve geçici dosya kuralları
├── aco.py                      # Karınca Kolonisi algoritması
├── app.py                      # Streamlit uygulaması
├── config.py                   # API anahtarlarını okuma
├── locations.py                # Uşak mahalle listesi
├── map_view.py                 # Google Maps üzerinde rota çizimi
├── maps_utils.py               # Geocoding, mesafe matrisi ve rota geometrisi
├── aco_senaryo2.ipynb           # Ödev sürecini açıklayan Jupyter Notebook
├── requirements.txt             # Python bağımlılıkları
└── README.md                    # Proje dokümantasyonu
```

## Kurulum

### 1. Gereksinimler

Bilgisayarınızda aşağıdakilerin bulunması gerekir:

- Python **3.10 veya üzeri**
- Git
- İnternet bağlantısı
- Google Cloud hesabı

Python sürümünü kontrol edin:

```bash
python --version
```

### 2. Projeyi indirin

```bash
git clone https://github.com/simalgk/aco_yol_optimizasyonu.git
cd aco_yol_optimizasyonu
```

### 3. Sanal ortam oluşturun ve etkinleştirin

**Windows (PowerShell):**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

PowerShell etkinleştirme izni nedeniyle hata alırsanız Komut İstemi'nde (CMD) şu komutu kullanabilirsiniz:

```cmd
.venv\Scripts\activate.bat
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Sanal ortam etkinleştiğinde terminal satırının başında genellikle `(.venv)` görünür.

### 4. Bağımlılıkları yükleyin

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Google Maps API yapılandırması

Proje üç Google Maps Platform API'sini kullanır:

| API | Kullanım |
|---|---|
| Geocoding API | Mahalle adlarını adres ve koordinatlara dönüştürür. |
| Routes API | Sürüş mesafesi, tahmini süre matrisi ve rota geometrisini sağlar. |
| Maps JavaScript API | Rota ve mahalle işaretçilerini Google haritasında gösterir. |

### 1. Google Cloud projesi oluşturun

1. [Google Cloud Console](https://console.cloud.google.com/) sayfasına giriş yapın.
2. Yeni bir proje oluşturun veya mevcut bir projeyi seçin.
3. API Library bölümünden **Geocoding API**, **Routes API** ve **Maps JavaScript API** servislerini etkinleştirin.
4. Google Maps Platform kullanımının gerektirdiği faturalandırma hesabını projeye bağlayın.

### 2. Sunucu API anahtarı oluşturun

Geocoding ve Routes istekleri Python tarafından sunucu tarafında gönderilir.

1. Credentials bölümünden bir API anahtarı oluşturun.
2. Anahtarı mümkünse yalnızca **Geocoding API** ve **Routes API** servisleriyle sınırlandırın.
3. Bu anahtarı `GOOGLE_MAPS_API_KEY` değişkenine yazın.

### 3. Tarayıcı API anahtarı oluşturun

Haritanın tarayıcıda açılması için ayrı bir anahtar kullanılması önerilir.

1. İkinci bir API anahtarı oluşturun.
2. Bu anahtarı yalnızca **Maps JavaScript API** ile sınırlandırın.
3. HTTP referrer kısıtlaması ekleyin. Yerel geliştirme için örnek adres: `http://localhost:8501/*`.
4. Uygulamanızı başka bir alan adında yayınlarsanız o alan adını da izin listesine ekleyin.
5. Bu anahtarı `GOOGLE_MAPS_MAPS_JS_API_KEY` değişkenine yazın.

> Ayrı bir tarayıcı anahtarı tanımlamazsanız uygulama haritayı `GOOGLE_MAPS_API_KEY` ile çizer. Bu durumda o anahtarda **Maps JavaScript API** de etkin olmalıdır. Yerel deneme için yeterlidir; ancak anahtar tarayıcıya gönderildiğinden ayrı ve kısıtlı bir tarayıcı anahtarı önerilir.

### 4. `.env` dosyasını oluşturun

Proje ana dizinindeki `.env.example` dosyasını `.env` adıyla kopyalayın.

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

`.env` dosyasını açın ve iki anahtarı da kendi anahtarlarınızla değiştirin:

```env
GOOGLE_MAPS_API_KEY=SUNUCU_API_ANAHTARINIZ
GOOGLE_MAPS_MAPS_JS_API_KEY=TARAYICI_API_ANAHTARINIZ
```

Alternatif olarak `.streamlit/secrets.toml.example` dosyasını `.streamlit/secrets.toml` adıyla kopyalayıp anahtarları oraya yazabilirsiniz.

```toml
GOOGLE_MAPS_API_KEY = "SUNUCU_API_ANAHTARINIZ"
GOOGLE_MAPS_MAPS_JS_API_KEY = "TARAYICI_API_ANAHTARINIZ"
```

**Gerçek API anahtarlarını kaynak koduna, notebook'a veya GitHub'a eklemeyin.** `.env` ve `.streamlit/secrets.toml` dosyaları `.gitignore` içinde tutulur. Örnek dosyalardaki `YOUR_...` değerleri gerçek anahtar değildir.

## Uygulamayı çalıştırma

Sanal ortam etkin ve API anahtarları tanımlıyken proje ana dizininde şu komutu çalıştırın:

```bash
streamlit run app.py
```

Streamlit uygulamayı tarayıcıda açar. Otomatik açılmazsa şu adresi ziyaret edin:

```text
http://localhost:8501
```

### Arayüzün kullanımı

1. Uygulama ilk açıldığında Google Geocoding API ile 15 mahallenin adres ve koordinatları alınır.
2. **Konumlar ve Google Maps adres eşleşmeleri** bölümünde dönen adresleri ve koordinatları kontrol edin. Hatalı eşleşme varsa `locations.py` içindeki adı/adres sorgusunu düzeltin.
3. Sol panelden başlangıç/bitiş mahallesini seçin.
4. Optimizasyon hedefini seçin. Senaryo 2'de minimum süre hedeflendiği için varsayılan seçim **Tahmini sürüş süresi (dk)** değeridir. Kilometre bazlı sonuç için **Sürüş mesafesi (km)** seçilebilir.
5. Karınca sayısı, iterasyon, α, β, ρ, Q ve rastgelelik tohumu değerlerini ayarlayın.
6. **En iyi rotayı bul** düğmesine basın.
7. Toplam mesafe ve süreyi, ziyaret sırasını, Google haritasındaki güzergâhı, iterasyon grafiğini ve rota adımlarını inceleyin.
8. **Oturum verilerini temizle** düğmesi, mevcut Streamlit oturumunda tutulan geçici verileri siler.

## Algoritma ve parametreler

ACO algoritması, başlangıç konumundan çıkarak ziyaret edilmemiş konumlara sırayla geçiş yapan karıncaların oluşturduğu kapalı turları değerlendirir. Turun son adımında başlangıç konumuna dönüş de maliyete eklenir.

Bir sonraki konumun seçilme olasılığı aşağıdaki temel ifadeye dayanır:

\[
P_{ij} = \frac{\tau_{ij}^{\alpha} \cdot \eta_{ij}^{\beta}}
{\sum_{k \in U} \tau_{ik}^{\alpha} \cdot \eta_{ik}^{\beta}}
\]

- `τ`: ilgili yön için feromon miktarı.
- `η = 1 / maliyet`: sezgisel bilgi; maliyeti düşük olan kenarlar daha çekicidir.
- `U`: henüz ziyaret edilmemiş konumlar.
- `α`: feromon izinin seçim üzerindeki etkisi.
- `β`: mesafe/süre bilgisinin seçim üzerindeki etkisi.

Her iterasyondan sonra feromonlar `ρ` oranında buharlaşır. Karıncalar kullandıkları yönlü kenarlara tur maliyetleriyle ters orantılı feromon bırakır. Mesafe matrisi asimetrik olabileceği için `i → j` geçişine bırakılan feromon otomatik olarak `j → i` yönüne eklenmez.

| Parametre | Açıklama | Etkisi |
|---|---|---|
| Karınca sayısı | Her iterasyonda üretilen tur sayısı | Artması arama çeşitliliğini ve hesaplama süresini artırabilir. |
| İterasyon sayısı | Algoritmanın tekrar sayısı | Daha fazla arama yapılmasını sağlar. |
| α (alpha) | Feromon etkisi | Yüksek değer, daha önce iyi bulunan yönlü kenarlara bağlılığı artırır. |
| β (beta) | Sezgisel bilgi etkisi | Yüksek değer, düşük maliyetli geçişleri daha fazla öne çıkarır. |
| ρ (rho) | Buharlaşma oranı | Yüksek değer, eski feromon bilgisinin daha hızlı azalmasını sağlar. |
| Q | Feromon bırakma sabiti | Feromon güncellemesinin ölçeğini belirler. |
| Rastgelelik tohumu | Rastgele sayı üreteci başlangıcı | Aynı girdilerle tekrarlanabilir deney yapılmasını sağlar. |

## Jupyter Notebook

`aco_senaryo2.ipynb` dosyası ödev sürecini adım adım gösterir ve Streamlit uygulamasıyla aynı `aco.py` ile `maps_utils.py` modüllerini kullanır. Böylece notebook ve uygulama tarafında iki ayrı ACO kodu oluşmaz.

Notebook'u açmak için:

```bash
jupyter notebook
```

Tarayıcıda `aco_senaryo2.ipynb` dosyasını açıp hücreleri sırayla çalıştırın. Notebook, en iyi rotayı ve yakınsama grafiğini `figure/rota.png` ile `figure/convergence.png` dosyalarına kaydeder; `figure/` klasörü yönerge gereği `.gitignore` içindedir. İlk Markdown hücresindeki aşağıdaki alanları teslimden önce kendiniz doldurun:

- Adınız
- Soyadınız
- Okul numaranız
- GitHub repo bağlantınız

Sonuç yorumları bölümünü de kendi API çıktılarınız ve yaptığınız parametre deneyleri üzerinden yazın. Gerçek API sonucu elde edilmeden rota uzunluğu veya yakınsama iterasyonu gibi sayısal sonuçları README'ye eklemeyin.

## Testleri çalıştırma

Birim testleri Google Maps API anahtarı veya internet bağlantısı gerektirmez. Proje ana dizininde şu komutu çalıştırın:

```bash
python -m unittest discover -s tests -v
```

Testler şunları kontrol eder:

- ACO turunun tüm konumları bir kez ziyaret etmesi ve başlangıca dönmesi.
- Başlangıç düğümünün doğru uygulanması.
- Aynı rastgelelik tohumu ile aynı sonucun üretilmesi.
- En iyi maliyet geçmişinin artmaması.
- Asimetrik maliyetlerin desteklenmesi ve geçersiz matrislerin reddedilmesi.
- Google Routes API matrisinden yönlü mesafe/süre değerlerinin doğru ayrıştırılması.
- Eksik rota çiftlerinin ve hatalı polyline verilerinin reddedilmesi.

## Güvenlik ve API maliyeti

- Sunucu anahtarını yalnızca Geocoding API ve Routes API ile sınırlandırın.
- Tarayıcı anahtarını yalnızca Maps JavaScript API ile sınırlandırın ve HTTP referrer kısıtlaması ekleyin.
- Gerçek anahtarları GitHub'a yüklemeyin. Daha önce herkese açık depoya gönderdiyseniz Google Cloud Console'dan iptal edip yenisini oluşturun.
- Proje, API verilerini diske veya dosyaya yazmaz; yeniden çalıştırmalarda gereksiz istekleri önlemek için geçici verileri yalnızca aktif Streamlit oturumunun belleğinde tutar. Oturum verilerini arayüzdeki düğmeyle temizleyebilirsiniz.
- Google Maps Platform istekleri ücret ve kota kurallarına tabidir. 15 konum için `computeRouteMatrix` çağrısı 15 × 15 = **225 rota elemanı** üretir; bu yöntem eleman sayısı üzerinden ücretlendirilir.
- Haritadaki 15 duraklı tam rota `computeRoutes` çağrısında 14 ara durak kullanır. Google, 11 veya daha fazla ara duraklı isteklerin daha yüksek ücret kategorisine girebildiğini belirtir. Kullanımdan önce güncel fiyatlandırmayı ve kotaları kontrol edin.

## Bilinen sınırlamalar

- Tahmini süre matrisi `TRAFFIC_UNAWARE` ayarıyla alınır; canlı trafik koşullarını içermez.
- Geocoding API'nin ilk eşleşmesi kullanılır. Kod, dönen adresin Uşak ifadesini içerdiğini kontrol eder; bu kontrol, her eşleşmenin kesinlikle doğru mahalle merkezi olduğunu garanti etmez. Adres ve koordinatlar kullanıcı tarafından kontrol edilmelidir.
- Google bir mahalleyi bulamazsa ilçe/il merkezini döndürebilir. Uygulama bu durumu uyarı olarak gösterir; iki mahalle aynı noktaya düşerse (aralarındaki mesafe 0 olacağından) mesafe matrisi kurulmadan durur. Bu durumda `locations.py` içindeki `ADRES_SORGULARI` sözlüğüne daha belirgin bir arama metni yazın veya mahalleyi değiştirin, ardından **Oturum verilerini temizle** düğmesine basın.
- A → B sürüş mesafesi/süresi ile B → A değeri yol ağı ve tek yönler nedeniyle farklı olabilir. ACO bu yön farkını korur.
- Google Routes API yol geometrisi alınamazsa harita üzerinde kesikli düz bağlantı gösterilir. Bu çizgi gerçek sürüş güzergâhı değildir; uygulama uyarı mesajı verir.
- ACO sezgiseldir. Daha iyi sonuçlar için farklı parametre ve rastgelelik tohumlarıyla deney yapılması önerilir.

## Kaynaklar

- [Uşak Merkez mahalle listesi](https://mahalleportal.com/merkez-usak)
- [Uşak Belediyesi 2025 Faaliyet Raporu](https://www.usak.bel.tr/tema/genel/uploads/faaliyet_raporlari/dosya/2025faaliyetraporu.pdf)
- [Google Maps Geocoding API](https://developers.google.com/maps/documentation/geocoding/overview)
- [Google Routes API — Compute Route Matrix](https://developers.google.com/maps/documentation/routes/compute_route_matrix)
- [Google Routes API — Compute Routes](https://developers.google.com/maps/documentation/routes/compute-routes)
- [Google Maps JavaScript API](https://developers.google.com/maps/documentation/javascript/overview)
- [Routes API kullanım limitleri ve ücretlendirme](https://developers.google.com/maps/documentation/routes/usage-and-billing)
- [Google Maps Platform hizmet koşulları](https://cloud.google.com/maps-platform/terms/maps-service-terms)
