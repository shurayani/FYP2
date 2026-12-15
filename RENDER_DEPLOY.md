# Pindah versi phone dari Streamlit Cloud ke Render

Kenapa: Streamlit Community Cloud letak lencana "Hosted with Streamlit" + gambar profil di bucu kanan bawah dan butang
Fork di atas. Lencana itu tidak boleh dibuang. Di Render, app yang SAMA jalan tanpa lencana itu.

Kod tidak berubah. Render guna repo GitHub yang sama (shurayani/FYP2, branch main) dan fail `render.yaml`.

## Sekali sahaja (lebih kurang 15 minit)

1. Push kod terbaru ke GitHub (`git add .`, `git commit -m "..."`, `git push`). Pastikan `render.yaml` ada dalam repo.
2. Pergi ke https://render.com -> **Get Started** -> **Sign in with GitHub**. Benarkan Render baca repo `FYP2`.
3. Dashboard -> **New** -> **Blueprint** -> pilih repo `shurayani/FYP2` -> **Connect**.
4. Render baca `render.yaml` dan minta tiga nilai rahsia. Salin dari fail `.env` kau (JANGAN commit `.env`):
   - `GEMINI_API_KEY`
   - `SUPABASE_URL`
   - `SUPABASE_KEY`
5. Tekan **Apply**. Build pertama ambil 5-10 minit (pasang Prophet, scikit-learn dan lain-lain).
6. Bila status jadi **Live**, buka URL `https://ipecs-xxxx.onrender.com` di phone. Log masuk dengan akaun biasa:
   semua akaun dan rekod datang dari Supabase.
7. Di phone: buka URL itu -> menu browser -> **Add to Home Screen** (ikon IPECS).

## Supabase (sekali sahaja, sebelum demo)

Jalankan `supabase_patch_admin.sql` dalam Supabase -> SQL Editor (jadual permintaan aktif semula dan tetapan
bersama). Jika `supabase_patch_splits.sql` belum dijalankan, jalankan juga.

## Perlu tahu (Render percuma)

- **Tidur selepas 15 minit tiada pelawat.** Bukaan pertama selepas itu ambil kira-kira 1 minit. Sebelum demo, buka
  URL itu 2-3 minit lebih awal.
- **Cakera sementara.** Setiap kali tidur atau deploy, pangkalan data di server kosong semula. IPECS memang dibina
  untuk ini (IPECS_CLOUD=1): data ditarik semula dari Supabase semasa bangun. Tiada data hilang.
- **0.1 CPU / 512 MB.** Lebih perlahan daripada Streamlit Cloud, terutama Ramalan (Prophet). Jika terlalu perlahan
  atau keluar "out of memory" dalam Logs, tukar ke pelan Starter (USD 7 sebulan, 0.5 CPU) di Settings -> Instance Type.
- Setiap `git push` ke `main` akan deploy semula secara automatik.

## Streamlit Cloud

Selepas Render berfungsi, app di Streamlit Cloud boleh dibiarkan (sebagai sandaran) atau dipadam di
share.streamlit.io -> app -> Settings -> Delete. Kedua-duanya guna Supabase yang sama, jadi data tetap sama.
