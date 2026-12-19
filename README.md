# Proyek 2 - Analisis Algoritma (Rute & Muatan Logistik)

Isi folder:
- `data_loader.py`: baca CSV, buat subgraf, siapkan data barang
- `rute_dnc.py`     : Divide and Conquer (rute)
- `rute_greedy.py`  : Greedy / Dijkstra (rute)
- `barang_dp.py`    : Dynamic Programming (tabel penuh + versi 1 baris)
- `barang_backtracking.py`: Backtracking dengan pruning
- `jalankan.py`   : uji 4 ukuran data, ukur waktu (`time.perf_counter`) dan memori (`tracemalloc`), sweep multi-skala, grafik teori vs empiris
- `isi_docx.py`   : mengisi Lembar Asesmen (.docx) dari hasil pengukuran
- `teks_jawaban.py`: jawaban desain Bagian 1 dan 2 (ide + pseudocode)

## Cara pakai
1. Letakkan 3 file CSV di folder `data/`:
   `disaster_routing_nodes_L5_5000.csv`, `disaster_routing_edges_L5_50000.csv`, `disaster_allocation_items_S5_2000.csv`
2. `pip install numpy pandas matplotlib python-docx`
3. `python jalankan.py --data ./data --keluar ./hasil`
   (Backtracking otomatis dihentikan setelah 10 detik; ubah dengan `--bt-detik`.)
4. `python isi_docx.py --templat Lembar_Asesmen.docx --hasil ./hasil --keluar Lembar_Asesmen_TERISI.docx --repo https://github.com/<user>/<repo> --nama "Celsi Nabiva" --nim 12550125685`

Kolom CSV dideteksi otomatis (node_id, x/zone_id, u, v, cost, weight_kg, urgency_value; mandatory/forbidden bila ada).
Kalau nama kolom di file kamu berbeda, program akan menampilkan daftar kolom yang tersedia.
