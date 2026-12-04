"""Senaryo 2 için Uşak Merkez'den seçilen 15 mahalle.

Konumların Google Geocoding API tarafından döndürülen adresleri uygulamada
listelenir. Optimizasyondan önce her adresin gerçekten hedeflenen mahalleyle
eşleştiği kullanıcı tarafından kontrol edilmelidir.
"""

CITY = "Uşak"
DISTRICT = "Merkez"

# Tur ilk olarak listedeki seçilen başlangıç mahallesinden başlar.
# Başlangıç noktası Streamlit arayüzünden değiştirilebilir.
MAHALLELER = [
    "Atatürk Mahallesi",
    "Aybey Mahallesi",
    "Bozkurt Mahallesi",
    "Cumhuriyet Mahallesi",
    "Dikilitaş Mahallesi",
    "Durak Mahallesi",
    "Elmalıdere Mahallesi",
    "Fatih Mahallesi",
    "Fevzi Çakmak Mahallesi",
    "Hacıkadem Mahallesi",
    "Işık Mahallesi",
    "İslice Mahallesi",
    "Karaağaç Mahallesi",
    "Kemalöz Mahallesi",
    "Köme Mahallesi",
]

# Google Geocoding API'ye gönderilen arama metinleri.
# "<Ad> Mahallesi, Merkez, Uşak" biçimi bazı mahallelerde yanlış sonuç veriyor
# (ör. Dikilitaş ve Kemalöz Sarıdere köyüne, Cumhuriyet ve Fevzi Çakmak Yavi köyüne,
# Fatih Sivaslı ilçesine, Atatürk ise il geneline eşleşiyordu). Bu nedenle her mahalle için
# Google'da doğru mahalleyi döndürdüğü 04.12.2026 tarihinde kontrol edilen sorgu kullanılır.
# Yazılmayan mahalleler için "<Ad>, Merkez, Uşak, Türkiye" sorgusu kullanılır.
ADRES_SORGULARI: dict[str, str] = {
    "Atatürk Mahallesi": "Atatürk, Uşak Merkez/Uşak, Türkiye",
    "Aybey Mahallesi": "Aybey, Uşak Merkez/Uşak, Türkiye",
    "Bozkurt Mahallesi": "Bozkurt, Uşak Merkez/Uşak, Türkiye",
    "Cumhuriyet Mahallesi": "Cumhuriyet, Uşak Merkez/Uşak, Türkiye",
    "Dikilitaş Mahallesi": "Dikilitaş, Uşak Merkez/Uşak, Türkiye",
    "Durak Mahallesi": "Durak, Uşak Merkez/Uşak, Türkiye",
    "Elmalıdere Mahallesi": "Elmalıdere, Uşak Merkez/Uşak, Türkiye",
    "Fatih Mahallesi": "Fatih, Uşak Merkez/Uşak, Türkiye",
    "Fevzi Çakmak Mahallesi": "Fevzi Çakmak, Uşak Merkez/Uşak, Türkiye",
    "Hacıkadem Mahallesi": "Hacıkadem, Uşak Merkez/Uşak, Türkiye",
    "Işık Mahallesi": "Işık, Uşak Merkez/Uşak, Türkiye",
    "İslice Mahallesi": "İslice, Uşak Merkez/Uşak, Türkiye",
    # Kısa biçim burada "Yeşil Karaağaç"ı buluyor; uzun biçim doğru mahalleyi veriyor.
    "Karaağaç Mahallesi": "Karaağaç Mahallesi, Merkez, Uşak, Türkiye",
    "Kemalöz Mahallesi": "Kemalöz, Uşak Merkez/Uşak, Türkiye",
    "Köme Mahallesi": "Köme, Uşak Merkez/Uşak, Türkiye",
}
