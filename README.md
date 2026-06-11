# Son Viraj

**Yönetim Bilişim Sistemleri (YBS) Dönem Sonu Projesi**

"Son Viraj", Python programlama dili ve Pygame kütüphanesi kullanılarak geliştirilmiş 2D tabanlı bir yarış/macera oyunudur. Bu proje, üniversite dönem sonu ödevi kapsamında, programlama temellerinin ve yazılım mimarisi konseptlerinin pratik bir uygulaması olarak tasarlanmıştır.

## Projenin Amacı

Bu projenin temel geliştirilme amacı aşağıdaki yazılım ve algoritma konseptlerini pratiğe dökmektir:

*   **Oyun Döngüsü (Game Loop):** Sürekli güncellenen ekran işleme (rendering), kullanıcı olaylarını (event) yakalama ve kare hızı (FPS) optimizasyonu.
*   **Algoritma Mantığı:** Çarpışma tespiti (collision detection), rastgele engel üretimi ve dinamik zorluk artışı algoritmalarının entegrasyonu.

## Oyunun Özellikleri

*   **Dinamik Engeller:** Oyun süresi boyunca rastgele konumlarda ve hızlarda üretilen, oyuncunun reflekslerini ve algoritmanın hata toleransını test eden engel mekaniği.
*   **Durum Yönetimi (State Management):** Ana menü, aktif oyun süreci, başarı (win) ve başarısızlık (lose) ekranları arasında izole bir geçiş sağlayan durum makinesi mantığı.
*   **Ses ve Müzik Entegrasyonu:** `pygame.mixer` modülü kullanılarak oyuna entegre edilmiş, mevcut duruma (menü, arka plan, kazanma ve kaybetme durumları) göre tetiklenen dinamik ses sistemi.

## Kullanılan Teknolojiler

*   **Programlama Dili:** Python 3
*   **Kütüphane / Oyun Motoru:** Pygame
*   **Derleyici:** PyInstaller (Projenin herhangi bir Python ortamına ihtiyaç duymadan çalışabilen bağımsız bir `.exe` dosyasına dönüştürülmesi için kullanılmıştır.)

## Kurulum ve Çalıştırma Talimatları

Projeyi iki farklı yöntemle çalıştırabilirsiniz:

### 1. Kaynak Kod Üzerinden Çalıştırma
Sisteminizde Python 3 yüklüyse, aşağıdaki adımları izleyerek oyunu başlatabilirsiniz:
1. Terminal veya komut satırını açın.
2. Proje dizinine gidin.
3. Gerekli bağımlılığı kurmak için şu komutu çalıştırın: `pip install pygame`
4. Oyunu başlatmak için ana betiği çalıştırın: `python main.py`

### 2. Yürütülebilir Dosya (.exe) Üzerinden Çalıştırma
Bilgisayarınızda Python veya herhangi bir ek kütüphane kurulu olmasına gerek yoktur:
1. Proje dizininde (veya `dist/` klasörü içerisinde) yer alan `.exe` uzantılı derlenmiş oyun dosyasına çift tıklayarak oyunu doğrudan başlatabilirsiniz.

---

**Geliştirici Notu:**
*Oyun döngüsündeki fizik hesaplamaları ve çarpışma testlerini optimize ederken, karmaşık algoritmaları yönetilebilir modüllere bölmenin önemi bir kez daha anlaşıldı. Bazen kod mimarisindeki ağırlıklardan kurtulup daha temiz çözümlere ulaşmak gerektiğinde, Python ekosistemindeki o meşhur `import antigravity` felsefesi – karmaşıklığı soyutlayıp süreci hafifletme yaklaşımı – arka planda oldukça faydalı bir referans oldu.*
