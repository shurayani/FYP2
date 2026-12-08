# IPECS v4: semua perubahan selepas komen panel Week 7

## Cara pasang (sekali sahaja)
1. Extract zip ni dan **gantikan** semua fail dalam folder `fyp2`. Jangan buang `.env`, `.venv` dan `data/ipecs.db`.
2. Supabase: jalankan `supabase_patch_v23.sql` sekali kalau table `recurring_bills` belum ada.
3. Run seperti biasa: `streamlit run app.py`.
   Untuk tengok versi mobile atas laptop: `$env:IPECS_PLATFORM="mobile"; streamlit run app.py` (PowerShell).
4. Versi hosting (Streamlit Cloud): push ke GitHub seperti biasa. Versi hosting automatik jadi versi mobile.

## 1. Gemini sahaja (PaddleOCR dibuang)
| Fail | Perubahan |
|---|---|
| src/ocr_module.py | Ditulis semula: Gemini sahaja. Offline / tiada key / quota / timeout / JSON rosak → `ScanUnavailable` + mesej "guna Manual Data Form". |
| views/2_Receipts.py | Caption baru; butang "Open the Manual Data Form" bila scan tak boleh. |
| src/preprocessor.py | `parse_items`, `_split_tail` (khas PaddleOCR) dibuang. |
| requirements-ocr.txt | Dibuang. Setup script dan README dikemas kini. |

## 2. Sync bukan modul (8 modul)
| app.py | Sync Status keluar dari menu modul; jadi link kecil bawah status Online (laptop sahaja). |

## 3. Laptop (penuh) vs mobile (ringan)
| utils/config.py | `IS_MOBILE`: versi hosting (IPECS_CLOUD=1) = mobile; laptop = penuh. |
| app.py | Mobile: Dashboard, Receipts, Transactions, Budget & Savings, Anomaly Alerts, Account. Laptop: semua + Forecast, Reports, Categories, Sync Status, Admin Panel. Admin di mobile terus di-logout. |
| views/1_Account.py | Tab Admin Login di mobile: "Admin Panel hanya di versi laptop". |

## 4. Budget: lebih dari amaran
| src/analytics.py | `budget_pace()` (safe-to-spend sehari + tarikh akan lebih budget), `overspend_check()`, `unused_budget()`, `goal_plan()`. |
| utils/ui.py | `budget_gate()`: simpan transaksi yang akan lebih budget → tekanan pertama cuma amaran, kena tekan sekali lagi. |
| views/2_Receipts.py, views/3_Transactions.py | Gate dipasang pada semua butang simpan transaksi. |

## 5. Savings Goals: DIBUANG (keputusan 11 Nov)
Savings goals dibuang sebab IPECS tak dapat tahu duit simpanan sebenar. Modul 5 sekarang "Budget Management";
fail view ditukar nama `views/5_Budget.py` (padam `views/5_Budget_Goals.py` lama). Semua perkataan "goal" dibuang.

## 6. "Intelligent": IPECS belajar dari user
| src/personal.py (baru) | `merchant_memory()` dan `apply_item_memory()`: kategori yang user pernah pilih untuk kedai / item yang sama digunakan dulu sebelum model. `retrain_models()`: latih semula kedua-dua Naive Bayes dengan pembetulan user. |
| src/db_manager.py | `merchant_category_history()`, `item_category_history()`, `correction_examples()`. |
| training/train_model.py, train_item_model.py | Parameter `extra` untuk data dari user. |
| views/2_Receipts.py, views/3_Transactions.py | Guna memori peribadi; skrin bagitahu "IPECS used your earlier choices". |

## 7. Admin boleh buat tindakan, bukan setakat lihat
| views/9_Admin_Panel.py | Users: **Get all accounts from Supabase**, **Reset password** (selain deactivate/reactivate). Transactions: **Resolve alert** (selain flag, export). Tab baru **Classifier & Retraining**: ketepatan cadangan, pembetulan paling kerap, butang **Retrain**. Categories: create/rename/delete (sedia ada). |
| src/sync_manager.py | `pull_all_accounts()`: salin semua akaun + rekod dari Supabase ke laptop. |
| src/auth.py | `reset_password()`. |

### 7b. Setiap paparan admin ada tujuan + tindakan (kemas kini 11 Nov)
Setiap bahagian Admin Panel kini ada satu baris "ⓘ" yang terangkan apa admin belajar dari data itu dan apa perlu buat.
| Paparan | Tindakan baru |
|---|---|
| System status | **Test Gemini connection**, **Test Supabase connection** |
| Gemini usage (baru) | Imbasan hari ini / hari paling sibuk / 30 hari → bandingkan dengan had harian pelan Gemini |
| Transactions per day | Senarai akaun aktif tanpa transaksi 30 hari (hubungi / nyahaktif) |
| Data quality (baru) | Kesan rekod berganda, jumlah sangat besar, tarikh masa depan → **Flag all** (pengguna dapat amaran) |
| Transactions by category (dipindah ke Category Management) | **Make system category** (kategori tersuai yang dibuat ≥2 pengguna jadi kategori sistem; rekod dipindah) dan **Delete unused categories** |
| Transaction oversight | "Are the anomaly alerts useful?": kadar Dismiss → **slider nilai ambang Z** (2.0–3.5) + semak semula semua pengguna |
| Fail | `utils/settings.py` (baru, simpan nilai ambang dalam `data/settings.json`), `src/analytics.py` dan `views/7_Anomaly_Alerts.py` guna nilai ambang itu; `src/db_manager.py`: `popular_custom_categories`, `promote_category`, `data_quality_issues`, `alert_outcomes`, `receipts_per_day`, `system_categories_all` |
| Sync | Kategori sistem yang admin cipta / tukar nama / padam kini dihantar ke Supabase dan ditarik oleh peranti lain (`src/sync_manager.py`, `src/cloud_mode.py`). Selepas tindakan admin, perubahan pengguna terlibat terus dihantar. |

## 8. Rupa baru ("ledger": hijau gelap atas kertas krim)
| .streamlit/config.toml | Palette dan font baru (Inter + Lora). |
| app.py | CSS baru; dashboard laptop: jumlah besar + safe-to-spend + budget + savings goal + "needs a look"; dashboard mobile: resit bulan ini + safe-to-spend; menu dikumpul (Plan, Check). |
| views/1_Account.py, utils/ui.py | Login dua bahagian (panel hijau + borang); di phone panel disembunyikan. |
| src/report_pdf.py, pwa/manifest.json | Warna disamakan. |

### 8b. Dark mode baru + tulisan lebih tajam (11 Nov)
Dark mode lama terbalikkan warna seluruh page dengan CSS `filter`; itu buat tulisan kabur dan semua warna hilang.
Sekarang guna tema gelap Streamlit sendiri (`[theme.light]` dan `[theme.dark]` dalam `.streamlit/config.toml`, perlu
Streamlit 1.51+). Pengguna pilih Light / Dark / ikut peranti di menu ⋮ (atas kanan) → Settings; toggle "Dark mode"
di sidebar dibuang. CSS custom kini ikut warna tema (app.py), carta Plotly ikut tema (utils/ui.py).

### 8c. Kemas kini 11 Nov (petang)
- Bahasa: suis **EN / BM** kini di bar atas (sebelah menu ⋮), bukan di sidebar.
- Menu ⋮ cuma tunjuk pilihan untuk pengguna (`toolbarMode = "viewer"`): tema, Rerun, Print. "Clear cache" (alat developer) disembunyikan.
- Kotak jumlah RM (`components/money_input`) dan butang Install ikut tema light/dark.
- Admin: hantar ke Supabase selepas tindakan admin kini berjalan di latar belakang (tak perlu tunggu); simpan nilai ambang tunjuk "Active alerts: X before, Y now".

## 9. Evaluation Gemini (Chapter 6)
| tools/IPECS_ground_truth_resit.xlsx | Template label resit. |
| tools/evaluate_gemini.py | `python tools/evaluate_gemini.py --labels tools/IPECS_ground_truth_resit.xlsx --images <folder gambar>` → `evaluation_results/gemini_evaluation.xlsx` (accuracy field, TP/FP/FN, precision/recall/F1 item, F1 per kategori, confusion matrix, masa). Jawapan Gemini disimpan dalam cache, jadi run semula tak guna quota. |

## 10. Bil kongsi / split bills (7 Dis)
Semua urusan split kini dalam tab **Transactions → Split bills** (History cuma ada butang "Split this bill" / "Manage split"
yang terus buka tab tu dengan bil yang sama dipilih). Tiga bahagian:
- **Who owes you**: setiap orang dengan baki hutang. **Record payment** (jumlah boleh separuh, tarikh, nota) atau **Paid in full**.
  Bayaran daripada orang yang berhutang atas beberapa bil membayar bil paling lama dahulu.
- **Bills**: "Split a bill" (pilih transaksi, bahagi sama rata atau taip jumlah), dan setiap bil yang dikongsi dengan
  hutang / dibayar / baki setiap orang, butang Record payment, Edit (nama, jumlah) dan Remove person.
- **Payments**: sejarah semua bayaran balik (tarikh, daripada siapa, RM, bil, nota), Export CSV, dan buang bayaran yang tersilap.

Dashboard tunjuk "Friends owe you RM …" (baki yang belum dibayar).
- Transaksi kekal RM 60 (duit yang keluar), tapi **budget, report, Z-score dan forecast guna bahagian anda** (RM 20),
  dalam `analytics.transactions_df`. Contoh: steamboat RM 60 tidak lagi jadi anomali palsu bila bahagian anda cuma RM 12.
- Bayaran balik tidak mengubah bahagian anda (bahagian kawan memang bukan perbelanjaan anda).
- Kawan cuma nama, tidak perlu akaun IPECS, jadi data kekal peribadi (isolation tidak berubah).
- Jadual baharu `bill_splits` dan `split_payments` (SQLite + sync). Supabase: run `supabase_patch_splits.sql`
  (selamat di-run semula); sebelum itu rekod kekal pending di peranti dan dihantar selepas jadual wujud.
- Tidak boleh ubah jumlah transaksi kurang daripada hutang kawan, tidak boleh ubah hutang kurang daripada yang sudah
  dibayar, dan item bil yang dikongsi tidak boleh dipindah kategori.
- Ujian baharu: `test_split_bills`, `test_split_sync`.

## 11. Page Transactions ala app bank (7 Dis, malam)
Dirujuk pada corak app kewangan (Wise, Monzo, Splitwise): senarai transaksi untuk dibaca, tekan satu transaksi untuk butiran.
- **History** kini senarai baca sahaja, dikumpul ikut hari (Hari ini, Semalam, 5 Dis 2026) dengan jumlah sehari, ikon
  kategori berwarna, nama kedai, kategori · sumber, label "Luar biasa" / "Dikongsi", dan jumlah di kanan. Cari ikut nama
  kedai dan butang **Filters** (julat tarikh, kategori, sumber, luar biasa / dikongsi sahaja). 40 baris dahulu, "Show more".
- **Tekan transaksi** = tetingkap butiran: jumlah besar, kedai, tarikh, kategori, sumber, bahagian anda, item resit
  (pindah item), **Split this bill** terus dari situ, dan di bawah sekali **Edit** / **Delete** (padam perlu tekan sekali lagi).
- **Add expense** kini butang di atas page (tetingkap kecil), bukan borang dalam History. Butang **Scan a receipt** di sebelah.
- **Split bills** satu page tanpa sub-tab: kad "Friends owe you RM …" di atas + butang **Split a bill**; kiri "Waiting for
  payment" (setiap bil dengan orang, status berwarna dan butang Record payment / Edit); kanan "Balances" ikut orang
  (Record payment, Paid in full); bawah: bil yang sudah dibayar penuh dan sejarah bayaran (boleh dibuka bila perlu).

## 12. Rupa baharu v5 untuk seluruh app (7 Dis, malam)
Dirujuk pada app kewangan (Wise, Monzo, Revolut, Splitwise): halaman kelabu cerah, kad putih, satu warna hijau jenama,
fon Inter untuk semua teks (serif Lora dibuang), nombor sejajar, kurang teks penerangan.
- Semua gaya kini dalam `assets/ipecs.css`; tema Streamlit baharu dalam `.streamlit/config.toml` (cerah + gelap).
- Setiap page bermula sama: tajuk + satu baris penerangan di kiri, butang utama di kanan (`ui.page_header`).
- Blok baharu dalam `utils/ui.py`: `kpis` (jubin nombor), `row_html` (baris senarai), `badge`, `pill`, `empty`, `sec`.
- **Log masuk**: panel hijau (apa IPECS buat + pratonton papan pemuka) dan satu borang pada satu masa
  (Log in / Create account / Administrator login), tanpa tab.
- **Dashboard**: salam + bulan; kad hijau "Spent this month" + "Safe to spend today"; 4 jubin (baki belanjawan,
  bulan lepas, kawan berhutang, perbelanjaan luar biasa); carta 6 bulan; donut kategori; transaksi terkini (klik = resit);
  belanjawan; "Needs attention".
- **Klik transaksi** (History, Dashboard) = tetingkap butiran dengan **resit yang dijana** daripada rekod (item, diskaun,
  jumlah, siapa berkongsi, bahagian anda), gambar asal jika diimbas, Split this bill, Edit, Delete (`utils/tx_detail.py`).
  Baris boleh diklik dibaiki (butang tersembunyi kini menutup seluruh baris).
- **Receipts, Budgets, Forecast, Reports, Alerts, Categories, Account, Sync, Admin** disusun semula: senarai bergaya
  baris, tetingkap kecil untuk tambah/ubah (budget, bil berulang, kategori), tanpa emoji.

## 13. Kemas kini v5.1 (8 Dis)
- **Tema cerah/gelap dibaiki**: komponen kecil `components/theme_sync` menanda halaman sebagai light/dark sebaik tema
  ditukar dalam menu, jadi kad, jubin dan sidebar terus tukar warna (sebelum ini warna gelap tertinggal dalam mod cerah).
- **Log masuk**: panel kiri lebih lebar dan rendah (tiada scroll); pautan "New to IPECS? **Create an account**" dan
  "Already have an account? **Log in**" kini berwarna jenama dengan garis bawah bila dihala.
- **Istilah**: "Scan receipt", "Manual entry", "Saved receipts"; sumber transaksi "Receipt scan" / "Manual entry".
- **Dashboard**: kad hijau dan setiap jubin boleh diklik terus ke page berkaitan (Budgets, Reports, Split bills, Alerts).
- **Split ikut item** (bil kombo + cukai): tanda siapa ambil setiap item; item dikongsi dibahagi antara yang ditanda;
  cukai / caj perkhidmatan / diskaun dikongsi ikut kadar apa yang setiap orang ambil (`src/split_math.py`, ujian
  `test_split_by_item`).
- **Admin Panel**: disusun semula dengan gaya yang sama (jubin nombor, kad, senarai pengguna boleh diklik untuk urus
  akaun, senarai kategori boleh diklik untuk ubah, tetingkap untuk kategori sistem baharu).

## 14. Kemas kini v5.2 (8 Dis)
- **Log masuk**: panel hijau baharu: latar gradien dengan corak titik halus, tajuk besar ("ringgit" berwarna kuning),
  tiga perkara ringkas, dan gambar IPECS sedang bekerja (resit yang diimbas dengan garis imbasan bergerak, kad
  "Sorted · Groceries" dan kad "Safe to spend today"). Butang Install kini butang garis (tidak bersaing dengan Log in).
- **Tema cerah** kurang kosong: latar halaman lebih gelap sedikit (#EDF0F3), bayang kad lebih jelas, carta tanpa
  kotak kelabu (latar carta lut sinar).
- **Dashboard**: jarak antara jubin atas dan kad bawah dibesarkan. **Admin dashboard** disusun semula (aktiviti,
  perbelanjaan ikut kategori sebagai bar, cadangan yang dikekalkan, pengguna terbaru, amaran terkini sebagai senarai).
- **Split bills**: dua bahagian yang jelas: "Who owes you" (kad setiap orang, satu-satunya tempat rekod bayaran) dan
  "Shared bills" (siapa berkongsi setiap bil, Edit sahaja). Untuk resit yang diimbas, mod "By item" dipilih dahulu
  dan dikira automatik (setiap item dibahagi antara semua orang sehingga ditukar).
- **Reports**: satu laporan pada satu masa (pilih bulan di atas, ✓ = sudah ada laporan), 4 jubin dalam satu baris,
  nama kedai dipendekkan, dua lajur kemas (kategori | sehari, 6 bulan | kedai utama).
- Resit yang dijana: nombor di atas kini berlabel "Ref" (nombor rujukan transaksi).

## 15. Kemas kini v5.3 (8 Dis)
- Log masuk: gambar panel kanan kini satu susunan (resit, kad "Sorted", kad "Unusual", kad "Safe to spend today" dengan
  dua bar belanjawan).
- Split bills: "Who owes you" dan "Shared bills" bersebelahan, setiap satu dalam kotak sendiri.
- Butang tindakan (Pause, Edit, Add as recurring, Looks right, Dismiss, Edit budget/kategori) kini di DALAM kad baris
  masing-masing; butang sekunder kini putih dengan garis jelas dan bertukar hijau bila dihala (sebelum ini kelabu atas kelabu).

## 16. Kemas kini v5.5 (8 Dis)
- Sidebar: ikon untuk setiap menu, page semasa hijau muda dengan bar di kiri, status talian + sync dalam satu kad kecil.
- Dashboard: tarikh penuh hari ini ("Tuesday, 8 December 2026 · 24 day(s) left this month").
- "Add expense" (Dashboard, Transactions) kini membuka **Receipts → Manual entry**, satu tempat untuk masukkan perbelanjaan.
- Forecast: bil berulang yang aktif dikira sebagai kos yang diketahui (ramalan sesuatu kategori tidak kurang daripada
  bilnya; kategori yang cuma ada bil pun diramal).
- Memori kedai: nama kedai yang serupa ("sewa" ↔ "sewa rumah") guna kategori yang sama (`personal.similar_merchants`).
- Padam kategori: pengguna dan admin pilih ke mana transaksinya dipindahkan.
- Account: kad profil (sampul hijau, avatar, statistik) di kiri; butiran, kata laluan dan tetapan dalam kad di kanan.
- Ujian baharu: `test_similar_shop_and_bill_forecast`.

## 17. Kemas kini v5.6 (8 Dis)
- Recurring bills: tekan bil = tetingkap dengan **sejarah bayaran 12 bulan** (Paid RM x on date / Not recorded / Skipped /
  Before the bill was added / Not due yet) dan butang **Add payment** untuk bulan yang terlupa direkod
  (`recurring.payment_history`, `recurring.record_month`).
- Forecast: butang padam kecil dalam setiap baris (tiada lagi senarai "Manage saved forecasts" yang tertutup sendiri).
- Sync status: tarikh/masa "Last sync" muat dalam satu baris.

## 18. Versi phone (mobile) ala app (8 Dis)
- Tiada sidebar di versi mobile; **bar menu bawah**: Home · Transactions · butang bulat **Scan** · Budgets · Account.
- **Home mobile**: tarikh + salam + avatar, kad hijau (Spent this month, Safe to spend today, Budget left), 4 butang
  pantas (Scan · Add · Split · Bills), "Needs attention" (bil sampai tarikh, siapa berhutang, amaran), 5 transaksi terkini.
- Satu lajur sempit, tajuk page lebih kecil tanpa penerangan panjang; butiran transaksi muncul dari bawah skrin.
- Masa dan tarikh ikut Malaysia walaupun pelayan Streamlit Cloud guna UTC (`IPECS_TZ`, lalai Asia/Kuala_Lumpur).
- Versi laptop tidak berubah.

## Ujian
7/7 automated test lulus; semua page dijalankan untuk user dan admin dalam mod laptop dan mobile (EN dan BM) tanpa ralat; kiraan safe-to-spend, savings goal, memori peribadi, retrain, tarik akaun dan skrip evaluation disemak dengan contoh.
