# BİM361 İşletim Sistemleri Dönem Projesi Raporu — CPU Zamanlama Simülatörü

## 3. Girdi Modülü, FCFS ve SJF Algoritmaları

### 3.1. Girdi Okuma ve Doğrulama Modülü (`input_reader.py`)

Simülatörün süreç verilerini dış kaynaklardan okuduğu ve doğruladığı katmandır. `read_processes(path)` fonksiyonu hem düz metin/CSV (`.txt`, `.csv`) hem de `.json` formatındaki dosyaları destekler:

- **Metin / CSV Formatı:** Her satırda virgülle ayrılmış `ID, geliş_zamanı, çalışma_süresi, öncelik` (ör. `P1, 0, 8, 3`) alanları yer alır. Boş satırlar ve `#` ile başlayan yorum satırları yok sayılır.
- **JSON Formatı:** Doğrudan süreç nesneleri listesi (`[...]`) veya `{"processes": [...]}` yapısı desteklenir; hem İngilizce (`process_id`, `arrival_time`, `burst_time`, `priority`) hem de Türkçe (`id`, `geliş`, `süre`, `öncelik`) alan adları kabul edilir.

**Hata Yakalama Yaklaşımı:**
Modül, ilk hatada durmak yerine dosyadaki tüm satırları/kayıtları tarar ve tespit ettiği bütün hataları satır/kayıt konumlarıyla birlikte bir listede toplayarak tek bir `InputValidationError` istisnası altında raporlar:
1. Dosyanın bulunamaması veya tamamen boş olması (`data/test_bos.txt`),
2. Satırda 4'ten az veya fazla alan bulunması ya da JSON kaydında zorunlu alanların eksik olması,
3. Sayısal alanların (`arrival_time`, `burst_time`, `priority`) tam sayıya çevrilememesi (`data/test_hatali.txt` — Satır 3: `'x'`),
4. Aynı süreç kimliğinin (`process_id`) birden fazla süreçte tekrar etmesi (`data/test_hatali.txt` — Satır 2: `'P1'` tekrarı),
5. Geliş zamanının negatif olması (`arrival_time < 0`) veya CPU çalışma süresinin sıfır/negatif olması (`burst_time <= 0`, `data/test_hatali.txt` — Satır 1).

Bozuk JSON sözdizimi gibi dosyanın hiç ayrıştırılamadığı durumlarda hata hemen raporlanır.

**Terminalden Giriş:** `build_process(pid, arrival, burst, priority, mevcut_idler=())` fonksiyonu elle girilen tek bir süreci dosya girdisiyle aynı kontrollerden geçirir; geçerliyse `Process` nesnesi döner, değilse `InputValidationError` fırlatır. Tekrar eden kimlik kontrolü için daha önce girilen kimlikler `mevcut_idler` ile verilir. Fonksiyon `--interactive` modunda kullanılmak üzere hazırlanmıştır.

---

### 3.2. FCFS (First-Come, First-Served — `algorithms/fcfs.py`)

En temel ve kesintisiz (*non-preemptive*) CPU zamanlama algoritmasıdır:
- Süreçler sisteme ulaştıkça hazır kuyruğunun (`ReadyQueue`) sonuna eklenir (`add_process`).
- CPU boşaldığında `select_next` metodu `ready_queue.pop_first()` çağrısıyla kuyruğun en başındaki (en erken gelen) süreci seçer.
- Kesintisiz olduğu için `should_preempt` her zaman `False` döner; başlayan süreç CPU çalışma süresini (`burst_time`) tamamlayana kadar CPU'yu bırakmaz.
- **Değerlendirme:** Uygulaması basittir ve açlık (*starvation*) yaşanmaz. Ancak çalışma süresi çok uzun bir süreç kuyruğun başına geçtiğinde, arkasından gelen kısa süreçlerin tamamı onun bitmesini beklemek zorunda kalır. Bu duruma **Konvoy Etkisi (*Convoy Effect*)** denir ve ortalama bekleme süresini önemli ölçüde yükseltir (örneğin `data/veri_b.txt` üzerinde ortalama bekleme süresi `8.75` birimdir).

---

### 3.3. SJF (Shortest Job First — `algorithms/sjf.py`)

Konvoy etkisini ortadan kaldırmak amacıyla hazır kuyrukta bekleyen süreçler arasından **CPU çalışma süresi (`burst_time`) en kısa olanı** seçen kesintisiz (*non-preemptive*) algoritmadır:
- CPU boşaldığında `select_next` metodu `ready_queue.pop_min(key=...)` ile `burst_time` değeri en küçük süreci seçer.
- Çalışma sürelerinin eşit olması durumunda önce geliş zamanına (`arrival_time`), o da eşitse süreç kimliğinin uzunluğuna ve kendisine (`len(process_id)`, `process_id`) bakılarak deterministik seçim yapılır. Böylece `P2`, `P10`'dan önce seçilir.
- `data/veri_b.txt` veri setinde `P1` çalışırken gelen `P2 (süre=4)`, `P3 (süre=9)` ve `P4 (süre=5)` süreçleri arasından önce `P2`, ardından `P4` ve en son `P3` seçilerek ortalama bekleme süresi FCFS'deki `8.75` değerinden `7.75` değerine düşürülür.

---

### 3.4. Yorum: SJF Neden Bekleme Süresini Düşürür ve Hangi Durumda Uzun Süreci Aç Bırakır?

1. **SJF Neden Ortalama Bekleme Süresini Düşürür?**
   Aynı anda hazır kuyrukta bekleyen $n$ adet sürecin CPU çalışma süreleri $b_1, b_2, \dots, b_n$ olsun. İlk sırada çalıştırılan sürecin çalışma süresi ($b_1$), kendisinden sonra çalışacak olan $(n-1)$ sürecin tamamının bekleme süresine eklenir. İkinci sırada çalışan sürecin süresi ($b_2$) ise kalan $(n-2)$ sürecin bekleme süresine eklenir. Dolayısıyla toplam bekleme süresi:
   $$\text{Toplam Bekleme} = (n-1)b_1 + (n-2)b_2 + \dots + 1 \cdot b_{n-1}$$
   Bu toplamı matematiksel olarak en küçük (minimum) yapmanın yolu, en büyük çarpan olan $(n-1)$ katsayısını en küçük $b_i$ değeriyle eşleştirmek, yani süreçleri $b_1 \le b_2 \le \dots \le b_n$ olacak şekilde **en kısadan en uzuna doğru sıralamaktır**. Kısa bir süreç uzun bir sürecin önüne alındığında, kısa sürecin bekleme süresi uzun sürecin süresi kadar azalırken, uzun sürecin bekleme süresi yalnızca kısa sürecin süresi kadar artar. Net değişim her zaman negatif (azalma yönünde) olduğundan **tüm süreçler aynı anda hazır olduğunda** SJF **en düşük ortalama bekleme süresini garanti eder (optimal)**.

   Süreçler farklı zamanlarda geliyorsa kesintisiz SJF için bu garanti geçerli değildir. Örneğin `L (geliş 0, süre 10)` ve `S (geliş 1, süre 1)` için SJF, `t=0`'da yalnızca `L` hazır olduğundan onu başlatır ve ortalama bekleme `4.5` olur. CPU 1 birim boş bekleyip önce `S`'yi çalıştırsaydı ortalama bekleme `1.0` olurdu.

2. **Hangi Durumda Uzun Süreci Aç Bırakır (*Starvation*)?**
   Hazır kuyrukta çalışma süresi uzun bir süreç (örneğin `burst_time = 40`) beklerken, sisteme sürekli olarak çalışma süresi daha kısa olan yeni süreçler (`burst_time = 2, 4, 5...`) gelmeye devam ederse, SJF her CPU boşaldığında yeni gelen kısa süreçleri uzun sürecin önüne geçirir. Kısa süreçlerin geliş akışı kesilmediği sürece uzun süreç hiçbir zaman seçilemez ve süresiz olarak kuyrukta bekler. Bu duruma **açlık (*starvation* / *indefinite blocking*)** denir.
   - **Çözüm:** Kuyrukta bekleyen süreçlerin bekleme süresi arttıkça önceliklerinin veya seçilme ağırlıklarının kademeli olarak artırıldığı **yaşlandırma (*aging*)** mekanizması kullanmak ya da zaman dilimli (**Round Robin**) zamanlamaya geçmektir.

---

## 4. Priority ve Round Robin Algoritmaları

### 4.1. Priority (`algorithms/priority.py`)

Priority zamanlamasında küçük `priority` değeri daha yüksek öncelik anlamına gelir. CPU boşaldığında hazır kuyruğundaki en yüksek öncelikli süreç seçilir. Eşit öncelikte geliş zamanı, ardından süreç kimliğinin uzunluğu ve kimlik kullanılarak seçim kararlı hale getirilir.

- **Kesintisiz Priority:** Çalışmaya başlayan süreç bitene kadar CPU'yu kullanır. Daha yüksek öncelikli bir süreç sonradan gelse bile çalışan süreç kesilmez.
- **Kesintili Priority:** Yeni gelen süreç çalışan süreçten daha yüksek öncelikliyse çalışan süreç duraklatılır ve hazır kuyruğuna geri alınır.
- **Değerlendirme:** Yüksek öncelikli süreçlerin hızlı hizmet almasını sağlar. Ancak düşük öncelikli bir süreç beklerken sürekli daha yüksek öncelikli işler gelirse süresiz bekleyebilir; bu duruma açlık (*starvation*) denir. Bekleme süresine göre öncelik artıran yaşlandırma (*aging*) bu riski azaltabilir.

### 4.2. Round Robin (`algorithms/round_robin.py`)

Round Robin, süreçleri FIFO hazır kuyruğundan sırayla seçer ve her birine belirli bir quantum süresi verir. Quantum dolduğunda bitmemiş süreç kuyruğun sonuna eklenir. Bu sayede süreçler CPU'yu sırayla paylaşır ve uzun işler diğer süreçleri uzun süre bloke etmez.

Quantum seçimi yanıt verme ile ek zamanlama maliyeti arasında denge kurar. Quantum küçüldükçe süreçler daha sık durdurulup yeniden çalıştırılır; bu da bağlam değiştirme sayısını artırır. Büyük quantum'da davranış kesintisiz FCFS'e yaklaşır.

### 4.3. Quantum Değerlerinin Karşılaştırması (`data/veri_b.txt`)

`python main.py data/veri_b.txt <quantum>` komutu quantum 1, 2, 4 ve 10 ile ayrı ayrı çalıştırıldı. Aşağıdaki tabloda her çalıştırmanın Round Robin sonucu verilmiştir. Bağlam değiştirme sayısı, Gantt şemasındaki ardışık farklı süreç geçişlerinin sayısıdır.

| Quantum | Ortalama bekleme | Ortalama dönüş | Bağlam değiştirme sayısı (`context_switch_count`) |
|---:|---:|---:|---:|
| 1 | 12.50 | 19.00 | 23 |
| 2 | 12.75 | 19.25 | 12 |
| 4 | 11.75 | 18.25 | 7 |
| 10 | 8.75 | 15.25 | 3 |

Bu veri setinde quantum küçüldükçe süreçler daha sık sırayla CPU alır; bağlam değiştirme sayısı artar. Quantum 10, tüm süreçlerin çalışma sürelerine yakın olduğundan daha az geçiş üretir. Bu karşılaştırma yalnızca verilen süreç listesi için geçerlidir.
