## 1. Giriş ve Amaç

Bu proje, CPU zamanlama algoritmalarının (FCFS, SJF, SRTF, Priority ve Round Robin) aynı süreç listesi üzerinde çalıştırılıp karşılaştırılmasını sağlayan bir Python simülatörüdür. Her algoritma için Gantt şeması, süreç bazında bekleme, dönüş ve yanıt süreleri ile CPU kullanım oranı hesaplanır; sonunda tüm algoritmalar tek tabloda karşılaştırılır. Kaynak olarak Silberschatz, *Operating System Concepts*, Bölüm 5 esas alınmıştır.

Simülatör yalnızca Python standart kütüphanesiyle çalışır. Grafik çıktısı (`--graph`) isteğe bağlıdır ve `matplotlib` gerektirir.

---

## 2. Mimari ve Simülasyon Motoru

### 2.1. Genel Yapı

Projenin temel tasarım kararı, **zaman döngüsünün algoritmalardan ayrı tutulmasıdır**. Zamanı ilerleten, süreçleri kuyruğa alan ve sonuçları kaydeden kod tek bir yerde (`Simulator`) yazılmıştır. Algoritmalar ise yalnızca "sıradaki süreç hangisi?" sorusuna cevap verir. Bu sayede:

- her algoritma dosyası birkaç satırdan oluşur,
- tüm algoritmalar aynı motor üzerinde çalıştığı için sonuçlar adil biçimde karşılaştırılabilir,
- yeni bir algoritma eklemek için yalnızca `Scheduler` sınıfından türeyen yeni bir sınıf yazmak yeterlidir.

Modüller ve sorumlulukları:

| Dosya | Sorumluluk |
|---|---|
| `process.py` | `Process` sınıfı: geliş, süre, öncelik, kalan süre, başlama ve bitiş zamanı |
| `ready_queue.py` | Hazır kuyruk: ekleme, en küçük anahtara göre seçme, ilk elemanı alma |
| `gantt.py` | Gantt kaydı (`GanttEntry`, `GanttChart`), IDLE aralıkları, metin olarak çizim, bağlam değiştirme sayısı |
| `scheduler.py` | Algoritmaların ortak temel sınıfı `Scheduler` |
| `algorithms/` | Her algoritma için ayrı dosya (FCFS, SJF, SRTF, Priority, Round Robin) |
| `simulator.py` | `Simulator.run`: zaman döngüsü, kesme ve quantum mantığı |
| `metrics.py` | Bekleme, dönüş, yanıt süresi ve CPU kullanımı hesabı |
| `analysis.py` | Algoritmaları çalıştırma, sıralama, en iyiyi bulma, CSV kaydı |
| `input_reader.py` | Dosyadan okuma ve girdi doğrulama |
| `generator.py`, `visualizer.py` | Rastgele süreç üretimi, matplotlib grafikleri |
| `main.py` | Komut satırı girişi ve çıktı tabloları |

### 2.2. Scheduler Temel Sınıfı ve Algoritma Arayüzü

`Scheduler` sınıfı her algoritmaya üç karar noktası sunar:

- `select_next(current_time)`: CPU boşaldığında hazır kuyruktan hangi sürecin seçileceği. Her algoritma bunu kendine göre yazar.
- `should_preempt(running_process, current_time)`: çalışan sürecin kesilip kesilmeyeceği. Varsayılan `False` döner; yalnızca SRTF ve kesintili Priority bunu değiştirir.
- `get_time_quantum()`: zaman dilimi. Varsayılan `None` (sınırsız); yalnızca Round Robin bir değer döner.

Bu arayüz sayesinde `Simulator` hangi algoritmayı çalıştırdığını bilmeden aynı döngüyü kullanır. Örneğin FCFS'te `should_preempt` ve `get_time_quantum` hiç yazılmaz, miras alınan varsayılanlar devreye girer.

### 2.3. Simülasyon Döngüsü (`Simulator.run`)

Simülatör zamanı **birer birim** ilerletir. Her adımda şu sıra izlenir:

1. Çalışan süreç yoksa `select_next` ile bir süreç seçilir. Süreç ilk kez çalışıyorsa `start_time` kaydedilir.
2. Çalışan süreç varsa kalan süresi bir azaltılır ve Gantt kaydına bir birimlik aralık eklenir. Süreç yoksa aralık `IDLE` olarak kaydedilir.
3. Saat bir ilerler ve bu yeni zamanda gelen süreçler hazır kuyruğa eklenir.
4. Süreç bittiyse `finish_time` yazılır ve CPU boşaltılır. Bitmediyse quantum dolmuşsa (Round Robin) süreç kuyruğun sonuna döner.
5. Süreç hâlâ çalışıyorsa `should_preempt` sorulur; `True` ise süreç kuyruğa geri alınır.

Önemli tasarım kararları:

- **Orijinal veri korunur.** Her çalıştırmada süreç listesinin `deepcopy` kopyası alınıp `reset()` uygulanır. Böylece aynı liste birden fazla algoritmada kullanıldığında sonuçlar birbirini etkilemez.
- **IDLE desteği.** Kuyruk boşken ve henüz süreç gelmemişken CPU boşta sayılır, Gantt şemasında `IDLE` olarak görünür ve CPU kullanımına yansır.
- **Sonsuz döngü koruması.** Döngü, `en geç geliş zamanı + toplam burst süresi` kadar bir `time_limit` ile sınırlıdır. Süreçler bu sürede bitmezse `RuntimeError` fırlatılır; bu, hatalı yazılmış bir algoritmanın simülatörü kilitlemesini önler.
- **Bitiş kontrolü saat ilerledikten sonra yapılır**, bu yüzden süreçlerin bitiş zamanı doğrudan `current_time` olarak yazılır.

### 2.4. Eşitlik ve Kesme Kuralları

Belirsizlik doğurabilecek durumlar için aşağıdaki kurallar sabitlenmiş ve testlerle doğrulanmıştır:

- Aynı anda gelen veya seçimde eşit olan süreçlerde **dosyadaki sıra** belirleyicidir. Süreç adları sayı sırasıyla karşılaştırılır (`P2`, `P10`'dan önce gelir).
- SRTF ve kesintili Priority'de çalışan süreç ancak kuyruktaki biri **kesin olarak** daha iyiyse kesilir; eşitlikte kesilmez. Bu, gereksiz bağlam değiştirmeyi önler.
- Round Robin'de quantum'u dolan süreç ile aynı anda yeni gelen süreç kuyruğa girecekse **yeni gelen önce girer**.
- Priority'de **küçük sayı yüksek öncelik** anlamına gelir.

### 2.5. Metrikler (`metrics.py`)

Her süreç için:

- Dönüş süresi = bitiş zamanı − geliş zamanı
- Bekleme süresi = dönüş süresi − çalışma süresi
- Yanıt süresi = ilk çalışma zamanı − geliş zamanı

Bu üç değerin süreçler üzerindeki ortalaması alınır. **CPU kullanımı**, Gantt şemasında IDLE olmayan sürenin toplam süreye oranıdır (yüzde olarak). Bağlam değiştirme sayısı, `GanttChart.context_switch_count()` ile ardışık farklı süreçlerin sayılmasıyla bulunur; IDLE aralıkları sayılmaz.

Örnek (`data/veri_b.txt`, quantum 4):

| Algoritma | Ort. Bekleme | Ort. Dönüş | Ort. Yanıt | CPU % |
|---|---|---|---|---|
| FCFS | 8.75 | 15.25 | 8.75 | 100.0 |
| SJF | 7.75 | 14.25 | 7.75 | 100.0 |
| SRTF | 6.50 | 13.00 | 4.25 | 100.0 |
| Priority | 7.75 | 14.25 | 7.75 | 100.0 |
| Priority (kesintili) | 6.50 | 13.00 | 4.25 | 100.0 |
| Round Robin (q=4) | 11.75 | 18.25 | 4.50 | 100.0 |

Bu veri setinde ortalama bekleme süresi en düşük olan SRTF'dir. Round Robin'in bekleme süresi en yüksektir, ancak yanıt süresi kesintisiz algoritmalardan belirgin biçimde iyidir: süreçler CPU'ya erken ulaşır, bunun bedeli toplam bekleme süresinin artmasıdır.

---

## 7. Kullanım

Girdi kaynağı üç şekilde verilebilir:

```bash
python main.py data/veri_b.txt 4              # dosyadan, quantum 4
python main.py --random 8 --seed 42           # rastgele 8 süreç, tekrarlanabilir
python main.py --interactive                  # terminalden elle giriş
```

İsteğe bağlı bayraklar:

```bash
python main.py data/veri_b.txt 2 sonuc.csv    # sonuçları CSV'ye kaydeder
python main.py data/veri_b.txt 4 --graph      # Gantt ve karşılaştırma grafikleri
```

Testler:

```bash
python -m unittest discover
```
