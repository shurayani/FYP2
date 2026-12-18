"""English / Bahasa Melayu interface toggle (scope item vi).

t("English text") returns the Bahasa Melayu translation when the sidebar language is 'ms';
any string that is not in the dictionary falls back to the English text."""
import streamlit as st

MS = {
    # ---- navigation / titles
    "Dashboard": "Papan Pemuka", "Account": "Akaun", "Login / Register": "Log Masuk / Daftar",
    "Receipts": "Resit", "Transactions": "Transaksi", "Categories": "Kategori", "Budget Goals": "Matlamat Belanjawan",
    "Reports": "Laporan", "Anomaly Alerts": "Amaran Anomali", "Forecast": "Ramalan", "Sync Status": "Status Penyegerakan",
    "Admin Panel": "Panel Admin", "Integrated Personal Expense Categorization System": "Sistem Pengkategorian Perbelanjaan Peribadi Bersepadu",
    "Receipt & Transaction Entry": "Kemasukan Resit & Transaksi", "Transaction Management": "Pengurusan Transaksi",
    "Expense Category Management": "Pengurusan Kategori Perbelanjaan", "Budget Goal Management": "Pengurusan Matlamat Belanjawan",
    "Spending Report Management": "Pengurusan Laporan Perbelanjaan", "Anomaly Alert Management": "Pengurusan Amaran Anomali",
    "Spending Forecast Management": "Pengurusan Ramalan Perbelanjaan",
    # ---- common
    "Please log in to continue.": "Sila log masuk untuk meneruskan.", "Go to login": "Pergi ke log masuk",
    "Access denied. This page is only available to the administrator.": "Akses dinafikan. Halaman ini hanya untuk pentadbir.",
    "Online": "Dalam talian", "Offline": "Luar talian", "Log out": "Log keluar", "Log in": "Log masuk", "Login": "Log masuk",
    "Register": "Daftar", "Username": "Nama pengguna", "Password": "Kata laluan", "Email": "E-mel",
    "Confirm password": "Sahkan kata laluan", "Create account": "Cipta akaun", "Date": "Tarikh", "Merchant": "Pedagang",
    "Category": "Kategori", "Amount (RM)": "Jumlah (RM)", "Total": "Jumlah", "Month": "Bulan", "All": "Semua", "Name": "Nama",
    "Cancel": "Batal", "Delete": "Padam", "Rename": "Namakan semula", "Update": "Kemas kini", "Remove": "Buang", "Add": "Tambah",
    "Status": "Status", "Type": "Jenis", "System": "Sistem", "Custom": "Tersuai", "Active": "Aktif", "Deactivated": "Dinyahaktifkan",
    "Manual": "Manual", "Source": "Sumber", "Anomaly": "Anomali", "Filter": "Tapis", "Filters": "Penapis", "History": "Sejarah",
    "Settings": "Tetapan", "Profile": "Profil", "Record": "Rekod", "Table": "Jadual", "User": "Pengguna", "Never": "Tidak pernah",
    "Share": "Kongsi", "Spent": "Dibelanjakan", "Budget": "Belanjawan", "Remaining": "Baki", "Range": "Julat",
    "Role": "Peranan", "Member since": "Ahli sejak", "Uploaded": "Dimuat naik", "Linked transaction": "Transaksi berkaitan",
    "transaction(s)": "transaksi", "generated": "dijana", "Hello, {name}!": "Helo, {name}!",
    "Sync: {p} pending · {c} conflict(s)": "Segerak: {p} belum selesai · {c} konflik",
    # ---- auth messages
    "Username must be at least 3 characters.": "Nama pengguna mesti sekurang-kurangnya 3 aksara.",
    "Please enter a valid email address.": "Sila masukkan alamat e-mel yang sah.",
    "Password must be at least 6 characters.": "Kata laluan mesti sekurang-kurangnya 6 aksara.",
    "Passwords do not match.": "Kata laluan tidak sepadan.", "That username is already taken.": "Nama pengguna itu telah digunakan.",
    "That email is already registered.": "E-mel itu telah didaftarkan.",
    "Account created. You can now log in.": "Akaun dicipta. Anda boleh log masuk sekarang.",
    "Invalid username or password.": "Nama pengguna atau kata laluan tidak sah.",
    "This account has been deactivated.": "Akaun ini telah dinyahaktifkan.", "Profile updated.": "Profil dikemas kini.",
    "Current password is incorrect.": "Kata laluan semasa tidak betul.", "Password changed.": "Kata laluan ditukar.",
    # ---- account
    "Save profile": "Simpan profil", "Change password": "Tukar kata laluan", "Current password": "Kata laluan semasa",
    "New password": "Kata laluan baharu", "Confirm new password": "Sahkan kata laluan baharu",
    "The administrator password is configured through the ADMIN_PASSWORD setting, but you can also change it here.":
        "Kata laluan pentadbir ditetapkan melalui ADMIN_PASSWORD, tetapi anda juga boleh menukarnya di sini.",
    "Application preferences": "Keutamaan aplikasi", "The interface language can be changed from the sidebar (English / Bahasa Melayu).":
        "Bahasa antara muka boleh ditukar dari bar sisi (English / Bahasa Melayu).",
    "Data management": "Pengurusan data", "You have {tx} transaction(s) and {rc} receipt(s) stored.":
        "Anda mempunyai {tx} transaksi dan {rc} resit disimpan.",
    "Export your transactions from the Transactions page.": "Eksport transaksi anda dari halaman Transaksi.",
    "System information": "Maklumat sistem", "Deactivate account": "Nyahaktifkan akaun",
    "Deactivating your account will prevent you from logging in. Contact the administrator to reactivate it.":
        "Menyahaktifkan akaun akan menghalang anda log masuk. Hubungi pentadbir untuk mengaktifkannya semula.",
    "I understand and want to deactivate my account": "Saya faham dan mahu menyahaktifkan akaun saya",
    "Deactivate my account": "Nyahaktifkan akaun saya",
    # ---- dashboard
    "You are logged in as the administrator. Use the Admin Panel to manage users and system data.":
        "Anda log masuk sebagai pentadbir. Gunakan Panel Admin untuk mengurus pengguna dan data sistem.",
    "Total users": "Jumlah pengguna", "Total transactions": "Jumlah transaksi", "Receipts uploaded": "Resit dimuat naik",
    "Active anomaly alerts": "Amaran anomali aktif", "Open Admin Panel": "Buka Panel Admin",
    "Spent this month": "Dibelanjakan bulan ini", "Transactions recorded": "Transaksi direkodkan",
    "Most frequent category": "Kategori paling kerap", "Budget used": "Belanjawan digunakan",
    "Unresolved alerts": "Amaran belum selesai", "Forecast next month": "Ramalan bulan depan",
    "No transactions yet. Upload a receipt or add a transaction manually to get started.":
        "Belum ada transaksi. Muat naik resit atau tambah transaksi secara manual untuk bermula.",
    "Add your first transaction": "Tambah transaksi pertama anda", "Monthly spending trend": "Trend perbelanjaan bulanan",
    "Category breakdown": "Pecahan kategori", "No spending recorded this month.": "Tiada perbelanjaan direkodkan bulan ini.",
    "Budget progress": "Kemajuan belanjawan", "No budget goals set for this month.": "Tiada matlamat belanjawan ditetapkan bulan ini.",
    "Set a budget goal": "Tetapkan matlamat belanjawan", "Anomaly alerts": "Amaran anomali",
    "No active anomaly alerts.": "Tiada amaran anomali aktif.", "View all alerts": "Lihat semua amaran",
    "Forecast preview": "Pratonton ramalan", "No forecast yet. Open the Forecast page and press Recalculate.":
        "Belum ada ramalan. Buka halaman Ramalan dan tekan Kira semula.", "Open forecasts": "Buka ramalan",
    "Recent transactions": "Transaksi terkini", "Financial insights": "Pandangan kewangan", "Quick navigation": "Navigasi pantas",
    # ---- receipts
    "OCR Receipt Upload": "Muat Naik Resit OCR", "Manual Data Form": "Borang Data Manual", "Receipt Gallery": "Galeri Resit",
    "Receipts are read by Gemini AI and need an internet connection. Offline, use the Manual Data Form.":
        "Resit dibaca oleh Gemini AI dan memerlukan internet. Jika luar talian, gunakan Borang Data Manual.",
    "Open the Manual Data Form": "Buka Borang Data Manual",
    "No internet connection. Receipt scanning needs the internet. You can still add this receipt with the Manual Data Form.":
        "Tiada sambungan internet. Imbasan resit memerlukan internet. Anda masih boleh tambah resit ini melalui Borang Data Manual.",
    "Receipt scanning is not set up (no Gemini API key). You can still add this receipt with the Manual Data Form.":
        "Imbasan resit belum disediakan (tiada kunci API Gemini). Anda masih boleh tambah resit ini melalui Borang Data Manual.",
    "Image source": "Sumber imej", "Upload file": "Muat naik fail", "Take a photo": "Ambil gambar",
    "Receipt image (JPEG or PNG, up to 10 MB)": "Imej resit (JPEG atau PNG, sehingga 10 MB)",
    "Take a photo of the receipt": "Ambil gambar resit", "Only JPEG or PNG images are accepted.": "Hanya imej JPEG atau PNG diterima.",
    "Image is larger than 10 MB.": "Imej melebihi 10 MB.", "Extract transaction details": "Ekstrak butiran transaksi",
    "Reading receipt...": "Membaca resit...", "Extraction failed": "Pengekstrakan gagal", "Extracted with": "Diekstrak dengan",
    "Some fields could not be read reliably. Please complete them below.": "Sesetengah medan tidak dapat dibaca dengan pasti. Sila lengkapkan di bawah.",
    "Please check and correct the values before saving.": "Sila semak dan betulkan nilai sebelum menyimpan.",
    "Total amount (RM)": "Jumlah keseluruhan (RM)", "Confirm and save": "Sahkan dan simpan", "Discard": "Buang",
    "Merchant and a positive amount are required.": "Pedagang dan jumlah positif diperlukan.", "Transaction saved.": "Transaksi disimpan.",
    "Record a transaction without a receipt. Leave the category on Auto to let the classifier decide.":
        "Rekod transaksi tanpa resit. Biarkan kategori pada Auto supaya pengelas memutuskan.",
    "Auto (classify automatically)": "Auto (kelaskan secara automatik)", "Save transaction": "Simpan transaksi",
    "No receipts uploaded yet.": "Belum ada resit dimuat naik.", "Image file not found on this device.": "Fail imej tidak ditemui pada peranti ini.",
    "Replace / delete": "Ganti / padam", "New image": "Imej baharu", "Replace image": "Ganti imej", "Delete receipt": "Padam resit",
    # ---- transactions
    "Date range": "Julat tarikh", "Maximum amount (RM)": "Jumlah maksimum (RM)", "0 = no limit": "0 = tiada had",
    "Entry method": "Kaedah kemasukan", "No transactions match the current filters.": "Tiada transaksi sepadan dengan penapis semasa.",
    "Export CSV": "Eksport CSV", "Add transaction manually": "Tambah transaksi secara manual",
    "Correct or delete a transaction": "Betulkan atau padam transaksi", "Select a transaction": "Pilih transaksi",
    "Save changes": "Simpan perubahan", "Delete transaction": "Padam transaksi", "Transaction updated.": "Transaksi dikemas kini.",
    "Transaction deleted.": "Transaksi dipadam.",
    # ---- categories
    "System categories (read-only)": "Kategori sistem (baca sahaja)", "Total spent": "Jumlah dibelanjakan",
    "Your custom categories": "Kategori tersuai anda", "New category name": "Nama kategori baharu", "Create category": "Cipta kategori",
    "Please enter a category name.": "Sila masukkan nama kategori.", "A category with that name already exists.": "Kategori dengan nama itu sudah wujud.",
    "Category created.": "Kategori dicipta.", "You have no custom categories yet.": "Anda belum mempunyai kategori tersuai.",
    "{n} transaction(s) use this category. Choose a fallback category to reassign them to.":
        "{n} transaksi menggunakan kategori ini. Pilih kategori ganti untuk memindahkannya.",
    "Reassign to": "Pindahkan ke", "Confirm delete": "Sahkan padam",
    # ---- budget
    "Current Month": "Bulan Semasa", "Monthly budget (RM)": "Belanjawan bulanan (RM)", "Save goal": "Simpan matlamat",
    "Budget must be greater than zero.": "Belanjawan mesti lebih daripada sifar.", "Budget goal saved.": "Matlamat belanjawan disimpan.",
    "No budget goals for this month yet.": "Belum ada matlamat belanjawan bulan ini.", "Overall budget": "Belanjawan keseluruhan",
    "Adjust amount": "Laraskan jumlah", "No budget history in the last 6 months.": "Tiada sejarah belanjawan dalam 6 bulan lepas.",
    # ---- reports
    "Generate report": "Jana laporan", "Regenerate report": "Jana semula laporan", "Report saved.": "Laporan disimpan.",
    "Saved reports": "Laporan tersimpan", "No reports saved yet. Choose a month and press Generate report.":
        "Belum ada laporan tersimpan. Pilih bulan dan tekan Jana laporan.", "Highest category": "Kategori tertinggi",
    "Top merchant": "Pedagang teratas", "Average per day": "Purata sehari", "Share": "Bahagian", "Variance": "Varians",
    "Month-on-month trend": "Trend bulan ke bulan", "Top merchants": "Pedagang teratas", "Regenerate": "Jana semula",
    "Delete report": "Padam laporan", "Transactions are checked per category. A transaction is flagged when |Z| > {z} (needs at least {n} transactions in the category).":
        "Transaksi disemak mengikut kategori. Transaksi ditandakan apabila |Z| > {z} (memerlukan sekurang-kurangnya {n} transaksi dalam kategori).",
    # ---- anomaly
    "Re-scan transactions": "Imbas semula transaksi", "Clear all resolved": "Kosongkan semua yang selesai",
    "Scan complete: {f} anomalous transaction(s), {n} new alert(s).": "Imbasan selesai: {f} transaksi anomali, {n} amaran baharu.",
    "Active alerts": "Amaran aktif", "above": "melebihi", "below": "di bawah", "standard deviations": "sisihan piawai",
    "the category mean": "purata kategori", "High": "Tinggi", "Medium": "Sederhana", "Reviewed": "Disemak", "Dismiss": "Ketepikan",
    "Resolved alerts": "Amaran diselesaikan", "reviewed": "disemak", "dismissed": "diketepikan", "active": "aktif",
    # ---- forecast
    "Next-month forecasts per category are computed offline with Prophet from your monthly history (at least {n} months per category).":
        "Ramalan bulan depan bagi setiap kategori dikira secara luar talian dengan Prophet daripada sejarah bulanan anda (sekurang-kurangnya {n} bulan setiap kategori).",
    "Recalculate forecasts": "Kira semula ramalan", "Forecasting...": "Meramal...", "Forecast failed": "Ramalan gagal",
    "{n} forecast(s) saved for {m}.": "{n} ramalan disimpan untuk {m}.",
    "Not enough history to forecast yet. Record transactions across at least {n} different months.":
        "Sejarah belum mencukupi untuk meramal. Rekod transaksi merentasi sekurang-kurangnya {n} bulan berbeza.",
    "Skipped (not enough history): ": "Dilangkau (sejarah tidak mencukupi): ",
    "No forecasts saved yet. Press Recalculate forecasts.": "Belum ada ramalan tersimpan. Tekan Kira semula ramalan.",
    "Forecast month": "Bulan ramalan", "Total forecast": "Jumlah ramalan", "vs this month": "berbanding bulan ini",
    "higher": "lebih tinggi", "lower": "lebih rendah", "similar": "hampir sama", "AI spending insights": "Pandangan perbelanjaan AI",
    "Optional: add GEMINI_API_KEY to .env to get written insights when online.": "Pilihan: tambah GEMINI_API_KEY dalam .env untuk mendapat pandangan bertulis apabila dalam talian.",
    "Offline — showing the Prophet forecast only. AI insights appear when you are online.":
        "Luar talian — hanya ramalan Prophet dipaparkan. Pandangan AI muncul apabila anda dalam talian.",
    "Generate AI insights": "Jana pandangan AI", "Asking Gemini...": "Bertanya Gemini...", "AI insights are unavailable right now.": "Pandangan AI tidak tersedia sekarang.",
    # ---- sync
    "Connection": "Sambungan", "Last sync": "Segerak terakhir", "Pending changes": "Perubahan belum selesai", "Conflicts": "Konflik",
    "Supabase is not configured. IPECS works fully offline; add SUPABASE_URL and SUPABASE_KEY to .env to enable synchronisation.":
        "Supabase belum dikonfigurasi. IPECS berfungsi sepenuhnya luar talian; tambah SUPABASE_URL dan SUPABASE_KEY dalam .env untuk mengaktifkan penyegerakan.",
    "Sync Now": "Segerak Sekarang", "Synchronising...": "Menyegerak...", "Conflicts and the version kept": "Konflik dan versi yang dikekalkan",
    "No conflicts.": "Tiada konflik.", "Kept version": "Versi dikekalkan", "Local time": "Masa tempatan", "Remote time": "Masa jauh",
    "local": "tempatan", "remote": "jauh", "Record sync status": "Status penyegerakan rekod", "No records tracked yet.": "Belum ada rekod dijejak.",
    "Operation": "Operasi", "Local change": "Perubahan tempatan", "Synced at": "Disegerakkan pada",
    "Conflict on {tbl} record {rid}: the {kept} version was kept (last-write-wins).": "Konflik pada rekod {tbl} {rid}: versi {kept} dikekalkan (penulisan terakhir menang).",
    "Sync runs automatically once when you log in (if configured and online) and whenever you press Sync Now.":
        "Penyegerakan berjalan automatik sekali apabila anda log masuk (jika dikonfigurasi dan dalam talian) dan setiap kali anda menekan Segerak Sekarang.",
    # ---- admin
    "User Management": "Pengurusan Pengguna", "System Overview": "Gambaran Sistem", "Category Management": "Pengurusan Kategori",
    "Transaction Oversight": "Pemantauan Transaksi", "Registered users": "Pengguna berdaftar", "Search users": "Cari pengguna",
    "Registered": "Didaftarkan", "Select a user": "Pilih pengguna", "Reactivate account": "Aktifkan semula akaun", "No users found.": "Tiada pengguna ditemui.",
    "No transactions yet.": "Belum ada transaksi.", "Transactions by category": "Transaksi mengikut kategori", "Daily activity": "Aktiviti harian",
    "System integrity": "Integriti sistem", "Database": "Pangkalan data",
    "installed": "dipasang", "not installed": "tidak dipasang", "AI module (Gemini)": "Modul AI (Gemini)", "API key configured": "Kunci API dikonfigurasi",
    "no API key": "tiada kunci API", "New system category name": "Nama kategori sistem baharu", "Create system category": "Cipta kategori sistem",
    "The seven predefined categories are protected. Other categories can be renamed or deleted.":
        "Tujuh kategori pratakrif dilindungi. Kategori lain boleh dinamakan semula atau dipadam.",
    "Select a category": "Pilih kategori", "Rename to": "Namakan semula kepada", "Flag a suspicious transaction": "Tandakan transaksi mencurigakan",
    "Flag for review": "Tandakan untuk semakan", "This transaction already has an alert.": "Transaksi ini sudah mempunyai amaran.",
    "Alert created for the user.": "Amaran dicipta untuk pengguna.",
    # ---- the seven predefined categories
    "Food and Beverage": "Makanan dan Minuman", "Groceries": "Barangan Runcit", "Transport": "Pengangkutan", "Utilities": "Utiliti",
    "Education": "Pendidikan", "Health": "Kesihatan", "Entertainment": "Hiburan",
}


def lang() -> str:
    try:
        return st.session_state.get("lang", "en")
    except Exception:
        return "en"


def t(text: str, **kw) -> str:
    out = MS.get(text, text) if lang() == "ms" else text
    return out.format(**kw) if kw else out


MS.update({
    "Next-month forecasts per category are computed offline with Prophet. Needs {m} months of history, or {w} weeks for a lower-accuracy short-history estimate.":
        "Ramalan bulan depan bagi setiap kategori dikira secara luar talian dengan Prophet. Perlukan {m} bulan sejarah, atau {w} minggu untuk anggaran sejarah pendek yang kurang tepat.",
    "Not enough history to forecast yet. Record transactions across at least {w} weeks.":
        "Sejarah belum mencukupi untuk meramal. Rekod transaksi merentasi sekurang-kurangnya {w} minggu.",
})


MS.update({
    "Low confidence: the suggested category may be wrong (it is based on the merchant name only). Please check it.":
        "Keyakinan rendah: kategori yang dicadangkan mungkin salah (ia berdasarkan nama kedai sahaja). Sila semak.",
    "Low confidence: please check the category in the Transactions page.":
        "Keyakinan rendah: sila semak kategori di halaman Transaksi.",
})


MS.update({
    "Split across several categories": "Pecahkan kepada beberapa kategori",
    "Set the total first, then edit the rows. Add a row by clicking the empty row at the bottom of the table.":
        "Tetapkan jumlah dahulu, kemudian edit baris. Tambah baris dengan mengklik baris kosong di bawah jadual.",
    "Allocated {a} of {tot}.": "Diperuntukkan {a} daripada {tot}.",
    "Allocated {a} of {tot}. Remaining: {r}": "Diperuntukkan {a} daripada {tot}. Baki: {r}",
    "The split amounts must add up exactly to the total.": "Jumlah pecahan mesti sama tepat dengan jumlah keseluruhan.",
    "{n} transactions saved.": "{n} transaksi disimpan.",
    "Linked transactions": "Transaksi berkaitan",
})


MS.update({
    "Gemini read the items on this receipt and suggests the categories below. Please review them.":
        "Gemini membaca barang pada resit ini dan mencadangkan kategori di bawah. Sila semak.",
    "Items read from the receipt": "Barang yang dibaca dari resit",
    "Item": "Barang",
    "Category suggested from the receipt items.": "Kategori dicadangkan daripada barang pada resit.",
    "The suggested split was adjusted for tax, rounding or discounts.":
        "Pecahan yang dicadangkan dilaraskan untuk cukai, pembundaran atau diskaun.",
})


MS.update({
    "Gemini read the items on this receipt. Each item has its own category - please review them.":
        "Gemini membaca barang pada resit ini. Setiap barang ada kategori sendiri - sila semak.",
    "Ignore the items and save as a single transaction": "Abaikan barang dan simpan sebagai satu transaksi",
    "Add at least one item.": "Tambah sekurang-kurangnya satu barang.",
    "Item": "Barang",
    "Transactions that will be saved": "Transaksi yang akan disimpan",
    "The items differ from the receipt total by {d} (tax, rounding or discount). It is added to {c}.":
        "Barang berbeza daripada jumlah resit sebanyak {d} (cukai, pembundaran atau diskaun). Ia ditambah kepada {c}.",
    "The items add up to {s} but the receipt total is {tot}. Fix the items or the total.":
        "Jumlah barang ialah {s} tetapi jumlah resit ialah {tot}. Betulkan barang atau jumlah.",
    "Please fix the items so they add up to the receipt total.": "Sila betulkan barang supaya sepadan dengan jumlah resit.",
    "{n} transactions saved with {m} items.": "{n} transaksi disimpan dengan {m} barang.",
    "Items": "Barang",
    "Items on this transaction": "Barang dalam transaksi ini",
})


MS.update({
    "Next-month forecasts per category are computed offline with Prophet from your last 12 months (at least {n} complete months per category; the current month is not counted).":
        "Ramalan bulan depan bagi setiap kategori dikira secara luar talian dengan Prophet daripada 12 bulan terakhir anda (sekurang-kurangnya {n} bulan lengkap setiap kategori; bulan semasa tidak dikira).",
    "{n} item(s) could not be categorised because the name is unreadable or only a code. They use the shop's category - please check them.":
        "{n} barang tidak dapat dikategorikan kerana nama tidak dapat dibaca atau hanya kod. Ia guna kategori kedai - sila semak.",
})


MS.update({
    "The items were read offline from the OCR text. This is less reliable - please check every row.":
        "Barang dibaca secara luar talian daripada teks OCR. Ini kurang tepat - sila semak setiap baris.",
    "Set by the model": "Ditetapkan oleh model",
    "Model suggests {c}": "Model cadangkan {c}",
    "Note": "Catatan",
})


MS.update({
    "Rounding of {d} is spread across the categories.": "Pembundaran {d} diagihkan antara kategori.",
    "Discount or voucher of {d} detected: the items add up to {s} but you paid {tot}. It is spread across the categories in proportion to their amounts.":
        "Diskaun atau baucar {d} dikesan: jumlah barang {s} tetapi anda membayar {tot}. Ia diagihkan antara kategori mengikut nisbah jumlah.",
    "Extra charges of {d} (delivery, service charge, tax) detected: the items add up to {s} but you paid {tot}. They are spread across the categories in proportion to their amounts.":
        "Caj tambahan {d} (penghantaran, caj perkhidmatan, cukai) dikesan: jumlah barang {s} tetapi anda membayar {tot}. Ia diagihkan antara kategori mengikut nisbah jumlah.",
    "Printed on the receipt: {d}": "Tertera pada resit: {d}",
    "This date looks unusual ({d}). Please check it.": "Tarikh ini nampak luar biasa ({d}). Sila semak.",
    "Item prices are shown before discounts and fees. The transaction amount is what you paid.":
        "Harga barang dipaparkan sebelum diskaun dan caj. Jumlah transaksi ialah yang anda bayar.",
})


MS.update({
    "User Login": "Log Masuk Pengguna",
    "Admin Login": "Log Masuk Admin",
    "Administrator access only.": "Akses pentadbir sahaja.",
    "Log in as administrator": "Log masuk sebagai pentadbir",
    "This is an administrator account. Please use the Admin Login tab.": "Ini akaun pentadbir. Sila guna tab Log Masuk Admin.",
    "This account is not an administrator.": "Akaun ini bukan pentadbir.",
    "Over budget this month: {items}": "Melebihi belanjawan bulan ini: {items}",
    "Close to the budget limit (75% or more): {items}": "Hampir mencapai had belanjawan (75% atau lebih): {items}",
})


MS.update({
    "Use IPECS like an app": "Guna IPECS seperti aplikasi",
    "Install it on your phone: it opens full-screen, with its own icon on the home screen.":
        "Pasang pada telefon anda: ia dibuka skrin penuh, dengan ikon sendiri di skrin utama.",
    "Install IPECS app": "Pasang aplikasi IPECS",
    "Installing...": "Sedang memasang...",
    "IPECS is installed": "IPECS telah dipasang",
    "Open it from your home screen.": "Buka dari skrin utama anda.",
    "In Safari, tap the Share button (the square with an arrow), then choose 'Add to Home Screen' and tap 'Add'.":
        "Dalam Safari, ketik butang Kongsi (petak dengan anak panah), kemudian pilih 'Tambah ke Skrin Utama' dan ketik 'Tambah'.",
    "Open the browser menu (the three dots) and choose 'Install app' or 'Add to Home screen'.":
        "Buka menu pelayar (tiga titik) dan pilih 'Pasang aplikasi' atau 'Tambah ke skrin Utama'.",
    "This link is not secure (http://), so the phone can only add a shortcut: open the browser menu (the three dots) and choose 'Add to Home screen'. For the full app, open the https:// link shown by start_phone.py --tunnel.":
        "Pautan ini tidak selamat (http://), jadi telefon hanya boleh menambah pintasan: buka menu pelayar (tiga titik) dan pilih 'Tambah ke skrin Utama'. Untuk aplikasi penuh, buka pautan https:// yang dipaparkan oleh start_phone.py --tunnel.",
    "Installation was cancelled. You can press the button again.":
        "Pemasangan dibatalkan. Anda boleh tekan butang sekali lagi.",
})


MS.update({
    "Here is where your money went in {m}.": "Ini ke mana wang anda pergi pada {m}.",
    "Scan a receipt": "Imbas resit",
    "All transactions": "Semua transaksi",
    "Spending so far this month": "Perbelanjaan setakat ini bulan ini",
    "No spending recorded yet this month.": "Belum ada perbelanjaan direkodkan bulan ini.",
    "Most frequent category: {c}": "Kategori paling kerap: {c}",
    "Other categories": "Kategori lain",
    "Budget used this month": "Belanjawan digunakan bulan ini",
    "Snap a receipt and IPECS sorts your spending into categories, tracks your budgets and warns you about unusual expenses.":
        "Imbas resit dan IPECS menyusun perbelanjaan anda mengikut kategori, menjejak belanjawan dan memberi amaran tentang perbelanjaan luar biasa.",
})


MS.update({
    "This account has been deactivated. Contact the administrator to reactivate it.":
        "Akaun ini telah dinyahaktifkan. Hubungi pentadbir untuk mengaktifkannya semula.",
    "System overview for the administrator.": "Gambaran keseluruhan sistem untuk pentadbir.",
    "Activity per month": "Aktiviti setiap bulan",
    "Receipts": "Resit",
    "How receipts were read": "Cara resit dibaca",
    "Newest users": "Pengguna terbaru",
    "Latest anomaly alerts": "Amaran anomali terkini",
    "Shopping": "Beli-belah",
})


MS.update({
    "Show": "Tunjuk",
    "All transactions": "Semua transaksi",
    "Unusual only (|Z| > 2)": "Luar biasa sahaja (|Z| > 2)",
    "Highest |Z| first": "|Z| tertinggi dahulu",
    "Largest amounts first": "Jumlah terbesar dahulu",
    "Transactions shown": "Transaksi dipaparkan",
    "Unusual (|Z| > 2)": "Luar biasa (|Z| > 2)",
    "Already have an alert": "Sudah ada amaran",
    "Alert": "Amaran",
})


MS.update({
    # navigation
    "Price Check": "Semak Harga", "Recurring Bills": "Bil Berulang",
    # admin: suggestions in real use
    "Category suggestions in real use": "Cadangan kategori dalam penggunaan sebenar",
    "No data yet. This fills in as users save transactions with the category IPECS suggested.":
        "Belum ada data. Ia akan terisi apabila pengguna menyimpan transaksi dengan kategori yang dicadangkan IPECS.",
    "Suggestions kept by users": "Cadangan dikekalkan pengguna",
    "{k} of {n} suggested categories were kept.": "{k} daripada {n} kategori yang dicadangkan dikekalkan.",
    "Most common corrections": "Pembetulan paling kerap", "Suggested": "Dicadangkan", "Changed to": "Ditukar kepada",
    "Times": "Kali", "No suggestion has been corrected so far.": "Belum ada cadangan yang dibetulkan.",
    # PDF
    "Download PDF": "Muat turun PDF", "Monthly spending report": "Laporan perbelanjaan bulanan",
    "Total spent": "Jumlah dibelanjakan", "Average per day": "Purata sehari", "vs previous month": "berbanding bulan lepas",
    "Spending by category": "Perbelanjaan mengikut kategori", "Share": "Bahagian", "Variance": "Varians",
    "A negative variance means the category went over its budget.":
        "Varians negatif bermaksud kategori itu melebihi belanjawan.",
    "Visits": "Lawatan", "Notes": "Nota", "Generated by IPECS on {d}": "Dijana oleh IPECS pada {d}",
    "PDF download needs the reportlab package: pip install reportlab":
        "Muat turun PDF memerlukan pakej reportlab: pip install reportlab",
    # price check
    "Search for something you have bought before to see what you paid at each shop and where it was cheapest.":
        "Cari barang yang pernah anda beli untuk melihat harga di setiap kedai dan di mana paling murah.",
    "No receipt items saved yet. Scan receipts that list their items, then come back here.":
        "Belum ada barang resit disimpan. Imbas resit yang menyenaraikan barang, kemudian kembali ke sini.",
    "Bought most often: {items}": "Paling kerap dibeli: {items}",
    "Nothing on your receipts matches '{q}'. Try a shorter word, like the brand name.":
        "Tiada barang pada resit anda sepadan dengan '{q}'. Cuba perkataan lebih pendek, seperti jenama.",
    "Cheapest": "Paling murah", "Most expensive": "Paling mahal", "Times bought": "Kali dibeli",
    "Cheapest at {shop} on {d}: {p}.": "Paling murah di {shop} pada {d}: {p}.",
    "Lowest price at each shop": "Harga terendah di setiap kedai", "Shop": "Kedai", "Lowest price": "Harga terendah",
    "Products found": "Produk ditemui",
    "Remove products that are not the same item (another size or pack) to compare like with like.":
        "Buang produk yang bukan barang sama (saiz atau pek lain) supaya perbandingan adil.",
    "Choose at least one product.": "Pilih sekurang-kurangnya satu produk.",
    "Last bought": "Terakhir dibeli", "Every purchase ({n})": "Setiap pembelian ({n})", "Item as printed": "Barang seperti dicetak",
    "Prices are the line totals printed on the receipt. If you bought more than one, the price covers all of them, and different sizes are listed separately by name.":
        "Harga ialah jumlah baris yang dicetak pada resit. Jika anda membeli lebih daripada satu, harga meliputi semuanya, dan saiz berbeza disenaraikan berasingan mengikut nama.",
    # recurring bills
    "Get a reminder for bills you pay every month, like Netflix, a phone plan or rent. Nothing is added automatically: each month you add, change or skip the payment, and you can pause a bill at any time.":
        "Dapatkan peringatan untuk bil yang anda bayar setiap bulan, seperti Netflix, pelan telefon atau sewa. Tiada apa-apa ditambah secara automatik: setiap bulan anda tambah, ubah atau langkau bayaran, dan anda boleh menjeda bil pada bila-bila masa.",
    "Add a recurring bill": "Tambah bil berulang", "Day of the month": "Hari dalam bulan", "Save bill": "Simpan bil",
    "A name and a positive amount are required.": "Nama dan jumlah positif diperlukan.",
    "Your recurring bills": "Bil berulang anda", "Paused": "Dijeda", "every month on day {d}": "setiap bulan pada hari {d}",
    "Pause": "Jeda", "Resume": "Sambung", "Edit": "Ubah", "Delete bill": "Padam bil",
    "Found in your history": "Ditemui dalam sejarah anda",
    "You paid these with a similar amount in at least 3 of the last 4 months.":
        "Anda membayar ini dengan jumlah yang hampir sama dalam sekurang-kurangnya 3 daripada 4 bulan lepas.",
    "Add as recurring": "Tambah sebagai berulang", "Bills due": "Bil perlu dibayar",
    "overdue since {d}": "tertunggak sejak {d}", "due {d}": "perlu dibayar {d}", "Skip": "Langkau",
    "Change amount": "Ubah jumlah", "This month's amount": "Jumlah bulan ini",
    "Use this amount from now on": "Guna jumlah ini mulai sekarang", "Add with this amount": "Tambah dengan jumlah ini",
})


MS.update({"Recurring bills": "Bil berulang", "Price check": "Semak harga"})


MS.update({
    "items": "barang", "Move an item to another category": "Pindahkan satu barang ke kategori lain",
    "Move to": "Pindah ke", "Move item": "Pindahkan barang", "Moved {item} to {cat}.": "{item} dipindahkan ke {cat}.",
    "Use a photo of a receipt or bill only. Other photos cannot be read.":
        "Guna gambar resit atau bil sahaja. Gambar lain tidak dapat dibaca.",
    "This photo does not look like a receipt. Please upload or take a photo of a receipt or bill.":
        "Gambar ini tidak kelihatan seperti resit. Sila muat naik atau ambil gambar resit atau bil.",
    "Nothing could be read from this photo. Please take a clear, well-lit photo of the whole receipt.":
        "Tiada apa-apa dapat dibaca daripada gambar ini. Sila ambil gambar resit yang jelas, terang dan lengkap.",
    "Open reports": "Buka laporan", "Open budget goals": "Buka matlamat belanjawan",
    "No transactions yet.": "Belum ada transaksi.",
})


# v4: Gemini-only scanning, laptop (full) vs mobile (lighter) version
MS.update({
    "Mobile version": "Versi mudah alih", "Laptop version (full)": "Versi laptop (penuh)",
    "The Admin Panel is only available on the laptop version of IPECS.":
        "Panel Pentadbir hanya boleh diakses melalui versi laptop IPECS.",
    "No forecast yet. Forecasts are calculated in the laptop version.":
        "Belum ada ramalan. Ramalan dikira dalam versi laptop.",
})


# v4: budget pace, confirmation gate, savings goals
MS.update({
    "Budget and Savings Goals": "Matlamat Belanjawan dan Simpanan", "Budget & Savings": "Belanjawan & Simpanan",
    "Monthly budgets": "Belanjawan bulanan", "Savings goals": "Matlamat simpanan", "budget": "belanjawan",
    "Safe to spend: **{x} per day** for the next {n} day(s).":
        "Selamat dibelanjakan: **{x} sehari** untuk {n} hari akan datang.",
    "At your current pace you will pass this budget on {d}.":
        "Pada kadar sekarang, anda akan melebihi belanjawan ini pada {d}.",
    "Over budget by {x}. Stop spending in this category for this month.":
        "Melebihi belanjawan sebanyak {x}. Berhenti berbelanja dalam kategori ini untuk bulan ini.",
    "This will take you over budget: {items}. Change the amount or category, or press the save button again to save anyway.":
        "Ini akan melebihi belanjawan anda: {items}. Ubah jumlah atau kategori, atau tekan butang simpan sekali lagi untuk tetap simpan.",
    "Save towards something you want, for example a laptop, a trip or emergency money.":
        "Simpan untuk sesuatu yang anda mahu, contohnya laptop, percutian atau duit kecemasan.",
    "Goal name": "Nama matlamat", "e.g. New laptop": "cth. Laptop baharu", "Target amount (RM)": "Jumlah sasaran (RM)",
    "Target date": "Tarikh sasaran", "Create goal": "Cipta matlamat",
    "Please give the goal a name and a target greater than zero.": "Sila beri nama matlamat dan sasaran lebih daripada sifar.",
    "No savings goals yet.": "Belum ada matlamat simpanan.", "Goal reached. Well done!": "Matlamat dicapai. Syabas!",
    "The target date has passed. {x} still to go - choose a new date or keep saving.":
        "Tarikh sasaran sudah lepas. Masih kurang {x} - pilih tarikh baharu atau teruskan menyimpan.",
    "Save **{x} per month** for {n} month(s) to reach it on time.":
        "Simpan **{x} sebulan** selama {n} bulan untuk capai tepat pada masanya.",
    "Add money": "Tambah wang", "Delete": "Padam",
    "Move last month's unused budget ({x}) here": "Pindahkan baki belanjawan bulan lepas ({x}) ke sini",
})


# v4: personal memory, admin actions
MS.update({
    "IPECS used your earlier choices: {shop}{items}": "IPECS menggunakan pilihan anda sebelum ini: {shop}{items}",
    "this shop was {c} {n} time(s) before. ": "kedai ini dimasukkan ke {c} sebanyak {n} kali sebelum ini. ",
    "{n} item(s) categorised like last time.": "{n} barang dikategorikan seperti kali lepas.",
    "Same as last time": "Sama seperti kali lepas",
    "Accounts from the mobile version": "Akaun dari versi mudah alih",
    "Users who registered on the mobile (hosted) version are stored in Supabase. Copy them and their records to this laptop so they appear here.":
        "Pengguna yang mendaftar di versi mudah alih disimpan dalam Supabase. Salin akaun dan rekod mereka ke laptop ini supaya dipaparkan di sini.",
    "Get all accounts from Supabase": "Ambil semua akaun dari Supabase",
    "Copying accounts from Supabase...": "Menyalin akaun dari Supabase...",
    "Could not reach Supabase: {e}": "Tidak dapat menghubungi Supabase: {e}",
    "{a} account(s) checked, {p} record(s) copied.": "{a} akaun disemak, {p} rekod disalin.",
    "Reset password": "Set semula kata laluan", "Gives the user a new temporary password.": "Beri pengguna kata laluan sementara yang baharu.",
    "New temporary password for {u} (shown only once, give it to the user):":
        "Kata laluan sementara baharu untuk {u} (dipaparkan sekali sahaja, berikan kepada pengguna):",
    "Resolve alert": "Selesaikan amaran", "Alert resolved.": "Amaran diselesaikan.",
    "Classifier & Retraining": "Pengelas & Latihan Semula", "Suggestions kept by users": "Cadangan dikekalkan pengguna",
    "Of all transactions where IPECS suggested the category.": "Daripada semua transaksi yang kategorinya dicadangkan IPECS.",
    "Shop corrections": "Pembetulan kedai", "Saved receipt items": "Barang resit yang disimpan",
    "Most common corrections": "Pembetulan paling kerap", "IPECS suggested": "IPECS cadangkan", "User chose": "Pengguna pilih",
    "Times": "Kali",
    "Retraining adds what users actually saved to the training data of both Naive Bayes models, so the suggestions improve for everyone. Takes a few seconds.":
        "Latihan semula menambah apa yang benar-benar disimpan pengguna ke data latihan kedua-dua model Naive Bayes, supaya cadangan bertambah baik untuk semua. Mengambil beberapa saat.",
    "Retrain the category models": "Latih semula model kategori", "Retraining...": "Melatih semula...",
    "Retrained with {m} shop correction(s) and {i} item(s). Weighted F1 on the test split: merchant {mf:.3f}, item {if_:.3f}.":
        "Dilatih semula dengan {m} pembetulan kedai dan {i} barang. Weighted F1 pada set ujian: kedai {mf:.3f}, barang {if_:.3f}.",
})


# v4: new look (login panel, dashboard)
MS.update({
    "Reads your receipts with Gemini AI": "Membaca resit anda dengan Gemini AI",
    "Tells you how much is safe to spend each day": "Memberitahu berapa yang selamat dibelanjakan setiap hari",
    "Helps you save for the things you want": "Membantu anda menyimpan untuk perkara yang anda mahu",
    "EXPENSE TRACKER FOR STUDENTS": "PENJEJAK PERBELANJAAN PELAJAR",
    "Snap the receipt.": "Snap resit.", "We will do the bookkeeping.": "Kami uruskan buku akaun.",
    "Every item on your receipt goes into the right category, and your budget tells you how much you can still spend today.":
        "Setiap barang dalam resit masuk ke kategori yang betul, dan belanjawan anda memberitahu berapa lagi yang boleh dibelanjakan hari ini.",
    "Welcome back": "Selamat kembali", "Log in to see where your money went this month.":
        "Log masuk untuk lihat ke mana wang anda pergi bulan ini.",
    "SPENT THIS MONTH": "DIBELANJAKAN BULAN INI", "{p:.0f}% of your {b} budget": "{p:.0f}% daripada belanjawan {b}",
    "No monthly budget set yet.": "Belum ada belanjawan bulanan.",
    "{c} is where you spend most often": "{c} ialah kategori paling kerap",
    "SAFE TO SPEND TODAY": "SELAMAT DIBELANJAKAN HARI INI",
    "Set a monthly budget to see how much you can spend each day.":
        "Tetapkan belanjawan bulanan untuk melihat berapa yang boleh dibelanjakan setiap hari.",
    "Stay under this every day and all your budgets last until {d} ({n} day(s) left).":
        "Kekal di bawah jumlah ini setiap hari dan semua belanjawan anda cukup sehingga {d} ({n} hari lagi).",
    "No monthly budgets yet.": "Belum ada belanjawan bulanan.",
    "At this pace {c} passes its budget on {d}.": "Pada kadar ini, {c} akan melebihi belanjawan pada {d}.",
    "Save {x} per month to reach it on time.": "Simpan {x} sebulan untuk capai tepat pada masanya.",
    "{s} of {g} · by {d}": "{s} daripada {g} · sebelum {d}",
    "Hi {name} - {n} day(s) left this month": "Hai {name} - tinggal {n} hari bulan ini",
    "Open budget and savings": "Buka belanjawan dan simpanan", "Budgets": "Belanjawan", "Savings goal": "Matlamat simpanan",
    "No savings goal yet. Create one in Budget & Savings.": "Belum ada matlamat simpanan. Cipta di Belanjawan & Simpanan.",
    "Needs a look": "Perlu disemak", "Nothing unusual this month.": "Tiada yang luar biasa bulan ini.",
    "unusually large for {c}": "luar biasa besar untuk {c}", "unusually small for {c}": "luar biasa kecil untuk {c}",
    "Plan": "Rancang", "Check": "Semak",
})
MS.update({"This month's budgets are used up. Anything you spend now goes over budget until {d}.":
           "Belanjawan bulan ini sudah habis. Apa sahaja yang dibelanjakan sekarang melebihi belanjawan sehingga {d}."})
MS.update({
    "Transactions per day (last 90 days)": "Transaksi sehari (90 hari lepas)", "System status": "Status sistem",
    "Gemini API key": "Kunci API Gemini", "Configured": "Disediakan", "Missing": "Tiada", "Maintenance": "Penyelenggaraan",
    "Re-check unusual spending for all users": "Semak semula perbelanjaan luar biasa semua pengguna",
    "Runs the Z-score check again for every user, e.g. after many records were copied from Supabase.":
        "Jalankan semula semakan Z-score untuk setiap pengguna, contohnya selepas banyak rekod disalin dari Supabase.",
    "Run anomaly check": "Jalankan semakan anomali", "Checking...": "Menyemak...",
    "Checked {n} user(s): {a} new alert(s).": "{n} pengguna disemak: {a} amaran baharu.",
    "Back up the database": "Sandar pangkalan data",
    "Downloads a copy of the local database file (ipecs.db). Keep it somewhere safe.":
        "Muat turun salinan fail pangkalan data tempatan (ipecs.db). Simpan di tempat selamat.",
    "Download backup": "Muat turun sandaran",
    "Scanning and sync available": "Imbasan dan penyegerakan tersedia",
    "Use manual entry; changes sync later": "Guna kemasukan manual; perubahan disegerak kemudian",
})
MS.update({
    "Budget Management": "Pengurusan Belanjawan", "Save budget": "Simpan belanjawan", "Budget saved.": "Belanjawan disimpan.",
    "No budgets for this month yet.": "Belum ada belanjawan untuk bulan ini.",
    "No budgets set for this month.": "Tiada belanjawan ditetapkan untuk bulan ini.",
    "Open budgets": "Buka belanjawan", "Next month": "Bulan depan",
    "Forecast total: {x} (Prophet, 80% range shown).": "Jumlah ramalan: {x} (Prophet, julat 80% ditunjukkan).",
    "Spending by category": "Perbelanjaan mengikut kategori",
})

# Admin Panel: purpose of each section + actions (Week 8)
MS.update({
    "Who can use IPECS. Deactivate accounts that are misused or no longer used; reset a password when a user is locked out.":
        "Siapa boleh guna IPECS. Nyahaktifkan akaun yang disalah guna atau tidak digunakan lagi; set semula kata laluan bila pengguna tidak dapat log masuk.",
    "If something here is not OK, users cannot scan or sync. Test it, then fix the key in .env.":
        "Jika ada yang tidak OK di sini, pengguna tidak boleh imbas atau segerak. Uji, kemudian betulkan key dalam .env.",
    "Test Gemini connection": "Uji sambungan Gemini", "Test Supabase connection": "Uji sambungan Supabase",
    "Gemini answered in {s:.1f} s. Receipt scanning works.": "Gemini menjawab dalam {s:.1f} s. Imbasan resit berfungsi.",
    "Gemini did not answer: {e}. Users will be asked to use the Manual Data Form until this is fixed.":
        "Gemini tidak menjawab: {e}. Pengguna akan diminta guna Borang Data Manual sehingga ini dibetulkan.",
    "Gemini usage (receipts scanned per day)": "Penggunaan Gemini (resit diimbas sehari)",
    "Every scan is one Gemini request. Compare the busiest day with the daily limit of your Gemini API plan: if it gets close, set GEMINI_FALLBACK_MODEL or move to a paid plan before scans start failing.":
        "Setiap imbasan ialah satu permintaan Gemini. Bandingkan hari paling sibuk dengan had harian pelan API Gemini: jika hampir, tetapkan GEMINI_FALLBACK_MODEL atau tukar ke pelan berbayar sebelum imbasan mula gagal.",
    "Scans today": "Imbasan hari ini", "Busiest day (30 days)": "Hari paling sibuk (30 hari)",
    "Scans in 30 days": "Imbasan dalam 30 hari",
    "Shows whether people are using IPECS. A sudden drop to zero usually means sync or login is broken; a sudden spike on one day is often duplicates - check 'Data quality' below.":
        "Menunjukkan sama ada IPECS digunakan. Jatuh mendadak ke sifar biasanya bermaksud segerak atau log masuk rosak; lonjakan pada satu hari selalunya rekod berganda - semak 'Kualiti data' di bawah.",
    "{n} active account(s) with no transaction in 30 days": "{n} akaun aktif tanpa transaksi dalam 30 hari",
    "Contact them, or deactivate accounts that are no longer used (User Management).":
        "Hubungi mereka, atau nyahaktifkan akaun yang tidak digunakan lagi (Pengurusan Pengguna).",
    "Data quality": "Kualiti data",
    "Mistakes like a receipt saved twice spoil the user's budget, forecast and anomaly check. Flag them so the user sees an alert and can fix or delete the record.":
        "Kesilapan seperti resit disimpan dua kali merosakkan belanjawan, ramalan dan semakan anomali pengguna. Tandakan supaya pengguna nampak amaran dan boleh betulkan atau padam rekod.",
    "Treat amounts from RM ... as suspicious": "Anggap jumlah dari RM ... sebagai mencurigakan",
    "Possible duplicates": "Kemungkinan berganda", "Very large amounts": "Jumlah sangat besar",
    "Dates in the future": "Tarikh pada masa depan", "Problem": "Masalah",
    "Flag all {n} for the users to check": "Tandakan semua {n} untuk disemak pengguna",
    "{n} alert(s) created. The users see them under Anomaly Alerts.": "{n} amaran dicipta. Pengguna melihatnya di Amaran Anomali.",
    "No problems found.": "Tiada masalah ditemui.",
    "Shows which categories people really use. Categories nobody uses can be deleted; a custom category that many users made for themselves should become a shared system category (below).":
        "Menunjukkan kategori yang benar-benar digunakan. Kategori yang tiada siapa guna boleh dipadam; kategori tersuai yang dibuat oleh ramai pengguna patut dijadikan kategori sistem dikongsi (di bawah).",
    "Custom categories made by several users": "Kategori tersuai yang dibuat oleh beberapa pengguna",
    "No custom category is shared by two or more users yet.": "Belum ada kategori tersuai yang dikongsi oleh dua pengguna atau lebih.",
    "{u} users made it, {n} transaction(s)": "{u} pengguna membuatnya, {n} transaksi",
    "Make system category": "Jadikan kategori sistem",
    "'{c}' is now a system category for everyone. Users' records were moved to it.":
        "'{c}' kini kategori sistem untuk semua. Rekod pengguna telah dipindahkan ke situ.",
    "All categories": "Semua kategori", "Delete {n} unused categor(ies)": "Padam {n} kategori yang tidak digunakan",
    "Are the anomaly alerts useful?": "Adakah amaran anomali berguna?",
    "'Dismiss' means the user said the alert was not a problem. If most alerts are dismissed, IPECS warns too often and users start ignoring it: raise the threshold. If almost none are dismissed, it can stay.":
        "'Abaikan' bermaksud pengguna kata amaran itu bukan masalah. Jika kebanyakan amaran diabaikan, IPECS memberi amaran terlalu kerap dan pengguna mula tidak endah: naikkan nilai ambang. Jika hampir tiada yang diabaikan, kekalkan.",
    "Waiting for the user": "Menunggu pengguna", "Dismissed": "Diabaikan", "Dismiss rate": "Kadar diabaikan",
    "More than half of the alerts were dismissed. Consider raising the threshold.":
        "Lebih separuh amaran diabaikan. Pertimbangkan untuk menaikkan nilai ambang.",
    "Most alerts were useful to the users. The threshold can stay.": "Kebanyakan amaran berguna kepada pengguna. Nilai ambang boleh dikekalkan.",
    "Only {n} alert(s) answered so far - wait for at least 10 before changing the threshold.":
        "Baru {n} amaran dijawab - tunggu sekurang-kurangnya 10 sebelum menukar nilai ambang.",
    "Anomaly threshold (|Z| above this creates an alert)": "Nilai ambang anomali (|Z| melebihi nilai ini mencipta amaran)",
    "Re-check all users with the new threshold now": "Semak semula semua pengguna dengan nilai ambang baharu sekarang",
    "Save threshold": "Simpan nilai ambang", "Threshold saved: {z}.": "Nilai ambang disimpan: {z}.",
    "All users were re-checked.": "Semua pengguna telah disemak semula.",
    "Review transactions": "Semak transaksi",
    "Find suspicious records across all users (largest |Z| or amount first) and flag them so the user checks them, or resolve alerts you have already checked.":
        "Cari rekod mencurigakan bagi semua pengguna (|Z| atau jumlah terbesar dahulu) dan tandakan supaya pengguna menyemaknya, atau selesaikan amaran yang sudah anda semak.",
    "Unusual only (|Z| > {z})": "Luar biasa sahaja (|Z| > {z})", "Unusual (|Z| > {z})": "Luar biasa (|Z| > {z})",
    "Shows how often users had to correct the suggested category. If the same correction keeps coming back, retrain so IPECS learns it for everyone.":
        "Menunjukkan berapa kerap pengguna terpaksa membetulkan kategori yang dicadangkan. Jika pembetulan yang sama berulang, latih semula supaya IPECS mempelajarinya untuk semua.",
    "Where users' money goes this month. Categories missing here may be unused (clean them up in Admin Panel → Category Management).":
        "Ke mana wang pengguna pergi bulan ini. Kategori yang tiada di sini mungkin tidak digunakan (bersihkan di Panel Admin → Pengurusan Kategori).",
})

MS.update({"Dark mode: menu ⋮ (top right) → Settings": "Mod gelap: menu ⋮ (atas kanan) → Settings"})
MS.update({"Language": "Bahasa", "Active alerts: {a} before, {b} now.": "Amaran aktif: {a} sebelum, {b} sekarang."})

MS.update({"Warns you when a spending looks unusual": "Memberi amaran bila perbelanjaan nampak luar biasa"})

MS.update({"Gemini suggested {c}": "Gemini mencadangkan {c}"})
MS.update({"+ New category": "+ Kategori baharu"})

# ---- split bills
MS.update({
    "Split bills": "Bil kongsi", "Split this bill": "Kongsi bil ini", "Your share": "Bahagian anda",
    "Add people who shared this bill": "Tambah orang yang berkongsi bil ini",
    "Did you pay for other people too?": "Anda bayar untuk orang lain juga?",
    "Who shared it? Type a name and press Enter.": "Siapa yang berkongsi? Taip nama dan tekan Enter.",
    "e.g. Aina": "cth. Aina", "New names (comma separated)": "Nama baharu (pisahkan dengan koma)",
    "How to split": "Cara bahagi", "Equally, me included": "Sama rata, termasuk saya",
    "I type each amount": "Saya taip setiap jumlah",
    "{n} people incl. you: {each} each. Your share becomes {m}.":
        "{n} orang termasuk anda: {each} seorang. Bahagian anda menjadi {m}.",
    "Your share becomes {m}.": "Bahagian anda menjadi {m}.", "Save split": "Simpan perkongsian",
    "Every person needs an amount above RM 0.00.": "Setiap orang perlu jumlah melebihi RM 0.00.",
    "Others cannot owe more than your current share ({m}).":
        "Orang lain tidak boleh berhutang lebih daripada bahagian anda sekarang ({m}).",
    "Split saved. Your share of this bill is {m}.": "Perkongsian disimpan. Bahagian anda bagi bil ini ialah {m}.",
    "You paid {paid}. Others owe {o}. Your share: {m} (budgets and reports use your share).":
        "Anda bayar {paid}. Orang lain berhutang {o}. Bahagian anda: {m} (belanjawan dan laporan guna bahagian anda).",
    "Owes you": "Berhutang dengan anda", "Paid back": "Sudah bayar balik", "Undo": "Batal tanda",
    "Other people owe the whole amount, so nothing more can be split.":
        "Orang lain berhutang keseluruhan jumlah, jadi tiada lagi yang boleh dikongsi.",
    "Your budgets, reports, Z-scores and forecasts will then count only your share.":
        "Belanjawan, laporan, skor Z dan ramalan anda kemudian hanya mengira bahagian anda.",
    "Paid for friends too? Split the bill and IPECS keeps track of who owes you. Budgets, reports, alerts and forecasts count only your share. Friends do not need an IPECS account.":
        "Bayar untuk kawan juga? Kongsi bil dan IPECS akan rekod siapa berhutang dengan anda. Belanjawan, laporan, amaran dan ramalan hanya mengira bahagian anda. Kawan tidak perlu akaun IPECS.",
    "No split bills yet. Open History, choose a transaction and use Split this bill.":
        "Belum ada bil kongsi. Buka Sejarah, pilih transaksi dan guna Kongsi bil ini.",
    "Owed to you": "Hutang kepada anda", "People": "Orang", "Paid back so far": "Sudah dibayar balik",
    "Who owes you": "Siapa berhutang dengan anda", "Mark all paid back": "Tanda semua sudah bayar",
    "Marked {name} as paid back.": "{name} ditanda sudah bayar balik.",
    "Everyone has paid you back.": "Semua orang sudah bayar balik.", "Paid back ({n})": "Sudah bayar balik ({n})",
    "Paid back on": "Dibayar balik pada",
    "Friends owe you {x} ({n} unpaid split(s)).": "Kawan berhutang {x} dengan anda ({n} perkongsian belum dibayar).",
    "The amount cannot be less than what others owe on this bill ({x}). Change the split first.":
        "Jumlah tidak boleh kurang daripada hutang orang lain bagi bil ini ({x}). Ubah perkongsian dahulu.",
    "This bill is split with other people, so its items cannot be moved. Remove the split first.":
        "Bil ini dikongsi dengan orang lain, jadi itemnya tidak boleh dipindahkan. Buang perkongsian dahulu.",
})
MS.update({
    "A payment from someone who owes on several bills pays their oldest bill first.":
        "Bayaran daripada orang yang berhutang atas beberapa bil akan membayar bil paling lama dahulu.",
    "Add people to this bill": "Tambah orang ke bil ini", "Amount owed (RM)": "Jumlah hutang (RM)",
    "Amount paid back (RM)": "Jumlah dibayar balik (RM)", "Bills": "Bil",
    "Enter an amount above RM 0.00.": "Masukkan jumlah melebihi RM 0.00.", "For bill": "Untuk bil", "From": "Daripada",
    "Fully paid back ({n})": "Sudah dibayar penuh ({n})", "Manage split": "Urus perkongsian",
    "No payments recorded yet. Use Record payment when someone pays you back.":
        "Belum ada bayaran direkod. Guna Rekod bayaran bila seseorang bayar balik.",
    "No split bills yet. Open Bills and choose a transaction to split.":
        "Belum ada bil kongsi. Buka Bil dan pilih transaksi untuk dikongsi.",
    "Note (optional)": "Nota (pilihan)", "Note": "Nota",
    "Others cannot owe more than the bill ({x}).": "Orang lain tidak boleh berhutang lebih daripada bil ({x}).",
    "Paid for other people too? Split this bill.": "Bayar untuk orang lain juga? Kongsi bil ini.",
    "Paid in full": "Sudah bayar penuh", "Paid on": "Dibayar pada", "Paid {p}, {left} left": "Bayar {p}, baki {left}",
    "Payment": "Bayaran", "Payment of {x} saved.": "Bayaran {x} disimpan.", "Payment removed.": "Bayaran dibuang.",
    "Payments": "Bayaran", "Record payment": "Rekod bayaran",
    "Remove a payment entered by mistake": "Buang bayaran yang tersilap masuk", "Remove payment": "Buang bayaran",
    "Remove person": "Buang orang", "Save payment": "Simpan bayaran",
    "Shared with {names}. Your share: {m}.": "Dikongsi dengan {names}. Bahagian anda: {m}.",
    "Split a bill": "Kongsi bil", "That is more than what is still owed ({x}).": "Itu lebih daripada baki hutang ({x}).",
    "Waiting for payment": "Menunggu bayaran", "Which bill did you pay for others?": "Bil mana yang anda bayar untuk orang lain?",
    "e.g. bank transfer": "cth. pindahan bank",
    "{name} already paid back {x}. Remove a payment first.": "{name} sudah bayar balik {x}. Buang bayaran dahulu.",
    "you paid": "anda bayar", "your share": "bahagian anda", "owes you": "berhutang", "paid": "bayar",
    "left": "baki", "split": "dikongsi",
})

# ---- Transactions page (banking-app layout)
MS.update({
    "Add expense": "Tambah perbelanjaan", "Balances": "Baki hutang",
    "Budgets, reports, alerts and forecasts count only your share. Friends do not need an IPECS account.":
        "Belanjawan, laporan, amaran dan ramalan hanya mengira bahagian anda. Kawan tidak perlu akaun IPECS.",
    "Deleting also removes its items and any split with friends.":
        "Memadam juga membuang item dan perkongsian dengan kawan.",
    "Entered by": "Dimasukkan melalui", "Friends owe you": "Kawan berhutang dengan anda",
    "Items on this receipt": "Item dalam resit ini", "Manage in Split bills": "Urus di Bil kongsi",
    "No one owes you money.": "Tiada siapa berhutang dengan anda.",
    "No split bills yet. Press Split a bill, or open a transaction in History and split it there.":
        "Belum ada bil kongsi. Tekan Kongsi bil, atau buka transaksi di Sejarah dan kongsi di situ.",
    "Nothing waiting. Everyone has paid you back.": "Tiada yang menunggu. Semua orang sudah bayar balik.",
    "Open": "Buka", "Owes {x}": "Hutang {x}",
    "Paid for friends too? Split the bill and IPECS keeps track of who owes you.":
        "Bayar untuk kawan juga? Kongsi bil dan IPECS rekod siapa berhutang dengan anda.",
    "Payment history ({n})": "Sejarah bayaran ({n})", "Receipt": "Resit", "Receipt scan": "Imbasan resit",
    "Remove from this bill": "Buang daripada bil ini", "Save expense": "Simpan perbelanjaan",
    "Saved {m} · {a}.": "Disimpan {m} · {a}.", "Search": "Cari", "Search by shop name": "Cari ikut nama kedai",
    "Show more ({n} more)": "Tunjuk lagi ({n} lagi)", "Split": "Dikongsi", "Split only": "Dikongsi sahaja",
    "Split with friends": "Kongsi dengan kawan", "This transaction no longer exists.": "Transaksi ini sudah tiada.",
    "Today": "Hari ini", "Transaction details": "Butiran transaksi", "Unusual": "Luar biasa",
    "Unusual only": "Luar biasa sahaja", "Yes, delete it": "Ya, padam", "Yesterday": "Semalam",
    "e.g. Mydin": "cth. Mydin", "from {n} people · {x} paid back so far": "daripada {n} orang · {x} sudah dibayar balik",
    "yours": "bahagian anda", "{n} bill(s)": "{n} bil", "Show": "Tunjuk",
})

# ---- v5 interface (all pages)
MS.update({
    "A summary of each month: totals, categories, budgets and top shops. Download it as a PDF.":
        "Ringkasan setiap bulan: jumlah, kategori, belanjawan dan kedai utama. Muat turun sebagai PDF.",
    "Active bills": "Bil aktif", "Add the bills you pay every month to get a reminder.": "Tambah bil bulanan untuk dapat peringatan.",
    "Administrator login": "Log masuk pentadbir", "All clear.": "Semuanya baik.",
    "Already have an account? Log in": "Sudah ada akaun? Log masuk",
    "At this pace you pass the budget on {d}.": "Pada kadar ini anda melebihi belanjawan pada {d}.",
    "Back to user login": "Kembali ke log masuk pengguna", "Bill deleted.": "Bil dipadam.", "Bill saved.": "Bil disimpan.",
    "Budget and spending per month": "Belanjawan dan perbelanjaan setiap bulan", "Budget left": "Baki belanjawan",
    "Budget removed.": "Belanjawan dibuang.", "By category": "Ikut kategori", "Catch unusual spending": "Kesan perbelanjaan luar biasa",
    "Category deleted.": "Kategori dipadam.", "Category renamed.": "Kategori dinamakan semula.", "Charges / tax": "Caj / cukai",
    "Check again": "Semak semula", "Choose a month and press Create report.": "Pilih bulan dan tekan Cipta laporan.",
    "Classifier": "Pengelas", "Clear resolved alerts": "Kosongkan amaran yang selesai",
    "Create one for things like rent or a hobby.": "Cipta satu untuk perkara seperti sewa atau hobi.",
    "Create report": "Cipta laporan", "Create your account": "Cipta akaun anda", "Delete category": "Padam kategori",
    "Difference": "Beza", "Discount / rounding": "Diskaun / pembundaran", "Edit bill": "Ubah bil", "Edit budget": "Ubah belanjawan",
    "Edit category": "Ubah kategori", "Edit transaction": "Ubah transaksi", "Entered by hand": "Dimasukkan secara manual",
    "Every item is read and put in the right category.": "Setiap item dibaca dan dimasukkan ke kategori yang betul.",
    "Every month": "Setiap bulan", "Every record and its sync status": "Semua rekod dan status penyegerakan",
    "Everything you spent, newest first. Click a transaction to see its receipt.":
        "Semua perbelanjaan anda, terbaru dahulu. Klik transaksi untuk melihat resitnya.",
    "Explain my forecast": "Terangkan ramalan saya", "For the system administrator only.": "Untuk pentadbir sistem sahaja.",
    "Forecast for {m}": "Ramalan {m}", "Forecast for {m}: {x}.": "Ramalan {m}: {x}.",
    "Good afternoon": "Selamat petang", "Good evening": "Selamat malam", "Good morning": "Selamat pagi",
    "How it works: each transaction is compared with the others in its category. It is flagged when |Z| > {z} (the category needs at least {n} transactions).":
        "Cara ia berfungsi: setiap transaksi dibandingkan dengan transaksi lain dalam kategorinya. Ia ditanda bila |Z| > {z} (kategori perlu sekurang-kurangnya {n} transaksi).",
    "IPECS flags amounts that do not fit your habits.": "IPECS menanda jumlah yang tidak sesuai dengan tabiat anda.",
    "It takes a minute. Your data stays on your device and your own cloud.":
        "Hanya seminit. Data anda kekal di peranti anda dan awan anda sendiri.",
    "Know what is safe to spend": "Tahu berapa yang selamat dibelanjakan", "Know where every ringgit goes.": "Tahu ke mana setiap ringgit pergi.",
    "Language: use the EN / BM switch at the top right. Light or dark mode: app menu (⋮) → Settings.":
        "Bahasa: guna suis EN / BM di atas kanan. Mod cerah atau gelap: menu aplikasi (⋮) → Settings.",
    "Last 6 months": "6 bulan lepas", "Last bought {d} · {n} time(s)": "Terakhir dibeli {d} · {n} kali", "Last month": "Bulan lepas",
    "Left": "Baki", "Looks right": "Betul", "Manage": "Urus", "Manage saved forecasts": "Urus ramalan yang disimpan",
    "Manage users, categories and the classifier, and check that the system is healthy.":
        "Urus pengguna, kategori dan pengelas, dan pastikan sistem berjalan dengan baik.",
    "Mark as reviewed: the amount is correct.": "Tanda sebagai disemak: jumlahnya betul.", "More": "Lagi",
    "Needs attention": "Perlu perhatian", "New category": "Kategori baharu", "New to IPECS? Create an account": "Baru dengan IPECS? Cipta akaun",
    "No budget set": "Tiada belanjawan", "No budgets for {m} yet.": "Belum ada belanjawan untuk {m}.", "No forecast yet.": "Belum ada ramalan.",
    "No receipts saved yet.": "Belum ada resit disimpan.", "No recurring bills yet.": "Belum ada bil berulang.", "No reports yet.": "Belum ada laporan.",
    "No spending looks unusual right now.": "Tiada perbelanjaan yang nampak luar biasa sekarang.", "None yet.": "Belum ada.",
    "Nothing matches.": "Tiada padanan.", "Nothing spent yet this month.": "Belum ada perbelanjaan bulan ini.", "Nothing to note.": "Tiada catatan.",
    "Original photo": "Gambar asal", "Over budget": "Lebih belanjawan", "Over budget by {x}.": "Lebih belanjawan sebanyak {x}.",
    "Personal expense tracking for students: scan receipts, set budgets and see your spending clearly.":
        "Penjejak perbelanjaan peribadi untuk pelajar: imbas resit, tetapkan belanjawan dan lihat perbelanjaan dengan jelas.",
    "Preferences": "Pilihan",
    "Press Recalculate. IPECS needs at least {n} complete months of spending per category.":
        "Tekan Kira semula. IPECS perlukan sekurang-kurangnya {n} bulan lengkap perbelanjaan bagi setiap kategori.",
    "Press Set a budget to add a monthly limit for a category.": "Tekan Tetapkan belanjawan untuk menambah had bulanan bagi kategori.",
    "Recalculate": "Kira semula",
    "Receipts are read by Gemini AI and need an internet connection. Offline, use Type it in.":
        "Resit dibaca oleh Gemini AI dan perlukan internet. Jika luar talian, guna Taip sendiri.",
    "Recorded": "Direkod", "Remove budget": "Buang belanjawan", "Replace or delete": "Ganti atau padam", "Resolved": "Selesai",
    "Resolved ({n})": "Selesai ({n})", "Review alerts": "Semak amaran", "Safe per day": "Selamat sehari",
    "Safe to spend today": "Selamat dibelanjakan hari ini", "Safe to spend {x} per day.": "Selamat dibelanjakan {x} sehari.",
    "Saved as {n} transactions (one per category).": "Disimpan sebagai {n} transaksi (satu bagi setiap kategori).",
    "Saved receipts": "Resit disimpan",
    "Scan a receipt and IPECS reads the shop, date, total and every item. No receipt? Type it in.":
        "Imbas resit dan IPECS membaca kedai, tarikh, jumlah dan setiap item. Tiada resit? Taip sendiri.",
    "Scan a receipt or add an expense to get started.": "Imbas resit atau tambah perbelanjaan untuk bermula.",
    "Scan any receipt": "Imbas apa-apa resit", "Scanned receipt": "Resit diimbas",
    "Scanned receipts appear here with their photo.": "Resit yang diimbas dipaparkan di sini bersama gambarnya.",
    "See all": "Lihat semua", "Set a budget": "Tetapkan belanjawan",
    "Set a monthly limit per category. IPECS tells you how much is safe to spend each day.":
        "Tetapkan had bulanan bagi setiap kategori. IPECS beritahu berapa yang selamat dibelanjakan setiap hari.",
    "Shared with": "Dikongsi dengan",
    "Spend at most this each day and every budget lasts until {d}.":
        "Belanja tidak lebih daripada ini setiap hari dan semua belanjawan cukup hingga {d}.",
    "Spending per day": "Perbelanjaan sehari", "Spending that does not fit your usual pattern in its category.":
        "Perbelanjaan yang tidak sesuai dengan corak biasa dalam kategorinya.",
    "Spending, last 6 months": "Perbelanjaan, 6 bulan lepas", "Standard categories": "Kategori standard", "Sync now": "Segerak sekarang",
    "Sync runs automatically once when you log in (if configured and online) and whenever you press Sync now.":
        "Penyegerakan berjalan sekali semasa log masuk (jika dikonfigurasi dan dalam talian) dan setiap kali anda tekan Segerak sekarang.",
    "Sync status": "Status penyegerakan", "TOTAL": "JUMLAH",
    "The eight standard categories plus any you create yourself.": "Lapan kategori standard dan kategori yang anda cipta sendiri.",
    "This is an administrator account. Use Administrator login below.": "Ini akaun pentadbir. Guna Log masuk pentadbir di bawah.",
    "This month": "Bulan ini", "This month so far": "Bulan ini setakat ini", "This month's budgets are used up.": "Belanjawan bulan ini sudah habis.",
    "To review": "Untuk disemak", "Top shop": "Kedai utama", "Top shops": "Kedai utama", "Total budget": "Jumlah belanjawan",
    "Try another shop name or clear the filters.": "Cuba nama kedai lain atau kosongkan penapis.", "Type it in": "Taip sendiri",
    "Type it in instead": "Taip sendiri", "Unusual for this category": "Luar biasa bagi kategori ini", "Unusual spending": "Perbelanjaan luar biasa",
    "Update report": "Kemas kini laporan", "Update with latest data": "Kemas kini dengan data terkini", "Users": "Pengguna",
    "Waiting to sync": "Menunggu segerak",
    "What you are likely to spend next month in each category, worked out from your history.":
        "Anggaran perbelanjaan bulan depan bagi setiap kategori, dikira daripada sejarah anda.",
    "Where it went this month": "Ke mana duit pergi bulan ini",
    "Worked out with Prophet from your last 12 months (at least {n} complete months per category; the current month is not counted). The shaded bar is the likely range.":
        "Dikira dengan Prophet daripada 12 bulan lepas (sekurang-kurangnya {n} bulan lengkap bagi setiap kategori; bulan semasa tidak dikira). Bar berlorek ialah julat yang mungkin.",
    "Written insights": "Penerangan bertulis", "You are offline.": "Anda luar talian.", "You are online.": "Anda dalam talian.",
    "Your budgets turn into one amount for today.": "Belanjawan anda menjadi satu jumlah untuk hari ini.",
    "Your categories": "Kategori anda", "Your data": "Data anda",
    "Your data is kept on this laptop and copied to your Supabase cloud when you are online.":
        "Data anda disimpan di laptop ini dan disalin ke awan Supabase anda bila dalam talian.",
    "Your profile, password and settings.": "Profil, kata laluan dan tetapan anda.", "Your username": "Nama pengguna anda",
    "alerts to review": "amaran untuk disemak", "all clear": "semuanya baik", "e.g. Rent": "cth. Sewa", "for {n} more day(s)": "untuk {n} hari lagi",
    "generated {d}": "dijana {d}", "likely between {a} and {b}": "mungkin antara {a} dan {b}", "of": "daripada", "of {b}": "daripada {b}",
    "over": "lebih", "part {n} of a receipt split by category": "sebahagian daripada resit yang dibahagi kepada {n} kategori",
    "this month": "bulan ini", "{m} · {n} day(s) left this month": "{m} · tinggal {n} hari bulan ini",
    "{n} transaction(s)": "{n} transaksi", "{n} unpaid split(s)": "{n} perkongsian belum dibayar", "{n} visit(s)": "{n} lawatan",
    "|Z| of 3 or more": "|Z| 3 atau lebih", "Anomaly alerts": "Amaran anomali", "Budgets": "Belanjawan", "Forecast": "Ramalan",
    "Reports": "Laporan", "Categories": "Kategori", "Account": "Akaun", "Receipts": "Resit", "Transactions": "Transaksi",
})

# ---- v5.1 (login links, wording, split by item, admin)
MS.update({
    "'Dismiss' means the user said the alert was not a problem. If most alerts are dismissed, IPECS warns too often: raise the threshold.":
        "'Abaikan' bermaksud pengguna kata amaran itu bukan masalah. Jika kebanyakan amaran diabaikan, IPECS memberi amaran terlalu kerap: naikkan ambang.",
    "A custom category that many users made for themselves can become a shared system category.":
        "Kategori tersuai yang dicipta oleh ramai pengguna boleh dijadikan kategori sistem untuk semua.",
    "Accounts": "Akaun", "Already have an account?": "Sudah ada akaun?", "Busiest day": "Hari paling sibuk", "By item": "Ikut item",
    "Create an account": "Cipta akaun", "Discount": "Diskaun", "Error": "Ralat",
    "Every scan is one Gemini request. If the busiest day gets close to your plan's daily limit, set GEMINI_FALLBACK_MODEL or move to a paid plan.":
        "Setiap imbasan ialah satu permintaan Gemini. Jika hari paling sibuk hampir dengan had harian pelan anda, tetapkan GEMINI_FALLBACK_MODEL atau tukar ke pelan berbayar.",
    "Find suspicious records across all users (largest |Z| or amount first) and flag them so the user checks them.":
        "Cari rekod yang mencurigakan bagi semua pengguna (|Z| atau jumlah terbesar dahulu) dan tanda supaya pengguna menyemaknya.",
    "Gemini did not answer: {e}. Users will be asked to use manual entry until this is fixed.":
        "Gemini tidak menjawab: {e}. Pengguna akan diminta guna kemasukan manual sehingga ini dibaiki.",
    "IPECS suggested the first, the user chose the second": "IPECS mencadangkan yang pertama, pengguna memilih yang kedua",
    "Its transactions move to Food and Beverage when it is deleted.": "Transaksinya dipindahkan ke Makanan dan Minuman apabila dipadam.",
    "Last 30 days": "30 hari lepas", "Made by several users": "Dicipta oleh beberapa pengguna", "Manage account": "Urus akaun",
    "Manual entry": "Kemasukan manual", "Me": "Saya", "New system category": "Kategori sistem baharu", "New to IPECS?": "Baru dengan IPECS?",
    "No custom category is shared by two or more users.": "Tiada kategori tersuai yang dikongsi oleh dua atau lebih pengguna.",
    "Nothing yet.": "Belum ada.", "OK": "OK", "Pays": "Bayar", "Person": "Orang", "Receipt scanning": "Imbasan resit",
    "Receipts are read by Gemini AI and need an internet connection. Offline, use Manual entry.":
        "Resit dibaca oleh Gemini AI dan perlukan internet. Jika luar talian, guna Kemasukan manual.",
    "Receipts scanned per day": "Resit diimbas sehari",
    "Scan a receipt and IPECS reads the shop, date, total and every item. No receipt? Use manual entry.":
        "Imbas resit dan IPECS membaca kedai, tarikh, jumlah dan setiap item. Tiada resit? Guna kemasukan manual.",
    "Scan receipt": "Imbas resit", "Search by username or email": "Cari ikut nama pengguna atau e-mel",
    "Shows whether people are using IPECS. A sudden drop to zero usually means sync or login is broken; a spike on one day is often duplicates (see Data quality).":
        "Menunjukkan sama ada orang menggunakan IPECS. Jatuh mendadak ke sifar biasanya bermaksud penyegerakan atau log masuk rosak; lonjakan pada satu hari selalunya rekod berganda (lihat Kualiti data).",
    "Standard": "Standard", "Sync and mobile accounts": "Penyegerakan dan akaun mudah alih", "Tax / charges": "Cukai / caj",
    "Test Gemini": "Uji Gemini", "Test Supabase": "Uji Supabase",
    "The eight standard categories are protected. Click any other category to rename or delete it.":
        "Lapan kategori standard dilindungi. Klik kategori lain untuk menamakan semula atau memadamnya.",
    "The items add up to {s}; the bill is {p}. The difference of {d} (tax, service charge or discount) is shared in proportion to what each person had.":
        "Jumlah item {s}; bil ialah {p}. Beza {d} (cukai, caj perkhidmatan atau diskaun) dikongsi mengikut kadar apa yang setiap orang ambil.",
    "Tick who had each item. A shared item (like a combo for everyone) is divided between the people ticked. Add a row for anything missing, or change a price to break a combo into parts.":
        "Tanda siapa ambil setiap item. Item yang dikongsi (seperti set kombo untuk semua) dibahagi antara orang yang ditanda. Tambah baris untuk apa yang tiada, atau ubah harga untuk pecahkan set kombo kepada bahagian.",
    "Use manual entry": "Guna kemasukan manual",
    "Which categories people really use. Unused ones can be deleted.": "Kategori yang benar-benar digunakan. Yang tidak digunakan boleh dipadam.",
    "Whole bill": "Seluruh bil", "Yes": "Ya", "nothing owed": "tiada hutang", "since": "sejak", "{k} of {n}": "{k} daripada {n}",
    "{n} active account(s) with no transaction in 30 days: {names}": "{n} akaun aktif tanpa transaksi dalam 30 hari: {names}",
    "{n} time(s)": "{n} kali", "{u} was deactivated.": "{u} telah dinyahaktifkan.", "{u} was reactivated.": "{u} telah diaktifkan semula.",
    "Receipt scan": "Imbasan resit", "Get accounts from Supabase": "Ambil akaun daripada Supabase",
})

# ---- v5.2
MS.update({
    "A summary of each month: totals, categories, budgets and top shops.": "Ringkasan setiap bulan: jumlah, kategori, belanjawan dan kedai utama.",
    "Activity, last 6 months": "Aktiviti, 6 bulan lepas", "Category suggestions kept": "Cadangan kategori yang dikekalkan",
    "Fills in as users save transactions with the suggested category.": "Akan terisi apabila pengguna menyimpan transaksi dengan kategori yang dicadangkan.",
    "Get warned about unusual spending": "Dapat amaran tentang perbelanjaan luar biasa", "No data yet.": "Belum ada data.",
    "No report for {m} yet.": "Belum ada laporan untuk {m}.", "No split bills yet.": "Belum ada bil kongsi.",
    "Nothing spent this month.": "Tiada perbelanjaan bulan ini.",
    "Press Create report to make one. Months with a saved report have a ✓ in the list.":
        "Tekan Cipta laporan untuk membuatnya. Bulan yang ada laporan disimpan bertanda ✓ dalam senarai.",
    "Press Split a bill, or open a transaction in History and split it there.": "Tekan Kongsi bil, atau buka transaksi di Sejarah dan kongsi di situ.",
    "Ref": "Ruj.", "Scan a receipt, every item is sorted for you": "Imbas resit, setiap item disusun untuk anda",
    "Scan receipts, set budgets and see your spending clearly, even offline.":
        "Imbas resit, tetapkan belanjawan dan lihat perbelanjaan dengan jelas, walaupun luar talian.",
    "See how much is safe to spend today": "Lihat berapa yang selamat dibelanjakan hari ini", "Shared bills": "Bil yang dikongsi",
    "Smart expense tracking for students": "Penjejak perbelanjaan pintar untuk pelajar", "Sorted": "Disusun",
    "Spending by category · {m}": "Perbelanjaan ikut kategori · {m}", "What stood out": "Yang menonjol",
    "When someone pays you back, record it here. One payment can cover several bills (oldest first).":
        "Bila seseorang bayar balik, rekod di sini. Satu bayaran boleh meliputi beberapa bil (yang paling lama dahulu).",
    "Who shared each bill and how much. Use Edit to change a person's amount or remove them.":
        "Siapa berkongsi setiap bil dan berapa. Guna Ubah untuk menukar jumlah seseorang atau membuangnya.",
    "Works offline · English and Bahasa Melayu · Your data stays yours": "Berfungsi luar talian · English dan Bahasa Melayu · Data anda milik anda",
    "ringgit": "ringgit",
})
MS.update({"Nothing waiting.": "Tiada yang menunggu.", "Bills that are fully paid back are listed below.":
           "Bil yang sudah dibayar penuh disenaraikan di bawah."})
MS.update({
    "Standard categories are seen by every user. The eight built-in ones cannot be changed; standard categories you add can be renamed or deleted. Personal categories belong to one user.":
        "Kategori standard dilihat oleh semua pengguna. Lapan kategori terbina dalam tidak boleh diubah; kategori standard yang anda tambah boleh dinamakan semula atau dipadam. Kategori peribadi milik seorang pengguna.",
    "Built-in": "Terbina dalam", "Added by admin": "Ditambah admin", "Personal": "Peribadi",
    "When two or more users create a personal category with the same name, it appears here so you can make it a standard category for everyone.":
        "Bila dua atau lebih pengguna mencipta kategori peribadi dengan nama yang sama, ia muncul di sini supaya anda boleh menjadikannya kategori standard untuk semua.",
    "No personal category name is used by two or more users yet.": "Belum ada nama kategori peribadi yang digunakan oleh dua atau lebih pengguna.",
    "Make standard": "Jadikan standard", "New standard category": "Kategori standard baharu",
    "'{c}' is now a standard category for everyone. Users' records were moved to it.":
        "'{c}' kini kategori standard untuk semua. Rekod pengguna telah dipindahkan ke situ.",
    "Every user will see this category.": "Semua pengguna akan melihat kategori ini.", "Category name": "Nama kategori",
    "Standard categories are the same for every user. Your own categories are only for you.":
        "Kategori standard sama untuk semua pengguna. Kategori anda sendiri hanya untuk anda.",
})
MS.update({
    "{d} · {n} day(s) left this month": "{d} · tinggal {n} hari bulan ini",
    "Your recurring bills are included as known costs: {b}.": "Bil berulang anda dimasukkan sebagai kos yang diketahui: {b}.",
    "includes recurring bills": "termasuk bil berulang",
    "Worked out with Prophet from your last 12 months (at least {n} complete months per category; the current month is not counted). Active recurring bills are added as known costs. The shaded bar is the likely range.":
        "Dikira dengan Prophet daripada 12 bulan lepas (sekurang-kurangnya {n} bulan lengkap bagi setiap kategori; bulan semasa tidak dikira). Bil berulang yang aktif ditambah sebagai kos yang diketahui. Bar berlorek ialah julat yang mungkin.",
    "Move its {n} transaction(s) to": "Pindahkan {n} transaksinya ke",
    "{n} transaction(s) use this category. When it is deleted they move to the category you choose here, so no spending is lost.":
        "{n} transaksi menggunakan kategori ini. Bila ia dipadam, transaksi itu dipindahkan ke kategori yang anda pilih di sini, jadi tiada perbelanjaan hilang.",
    "Move them to": "Pindahkan ke", "Own categories": "Kategori sendiri", "Password": "Kata laluan",
    "Personal details": "Butiran peribadi", "Use at least 6 characters. You stay logged in on this device.":
        "Guna sekurang-kurangnya 6 aksara. Anda kekal log masuk di peranti ini.",
    "Language": "Bahasa", "Use the EN / BM switch at the top right.": "Guna suis EN / BM di atas kanan.",
    "Appearance": "Paparan", "Light, dark or follow the device: app menu (⋮) → Settings.": "Cerah, gelap atau ikut peranti: menu aplikasi (⋮) → Settings.",
    "Export": "Eksport", "Download your transactions as CSV from the Transactions page.": "Muat turun transaksi anda sebagai CSV dari page Transaksi.",
    "Storage": "Simpanan", "Kept on this device, copied to your Supabase cloud when online.": "Disimpan di peranti ini, disalin ke awan Supabase anda bila dalam talian.",
    "Save changes": "Simpan perubahan", "User": "Pengguna", "Admin": "Pentadbir",
})
MS.update({
    "Months paid": "Bulan dibayar", "since the bill was added": "sejak bil ditambah", "Paid in the last 12 months": "Dibayar dalam 12 bulan lepas",
    "Payment history": "Sejarah bayaran", "Not recorded": "Tiada rekod", "Skipped": "Dilangkau",
    "Before the bill was added": "Sebelum bil ditambah", "Not due yet": "Belum sampai tarikh", "Paid {x} on {d}": "Dibayar {x} pada {d}",
    "Add payment": "Tambah bayaran",
    "Paid but forgot to record it? This adds the payment on the bill's day of that month.":
        "Sudah bayar tapi lupa rekod? Ini menambah bayaran pada hari bil dalam bulan itu.",
    "A month counts as paid when a transaction that month has the bill's name or a similar one (for example 'sewa' and 'sewa rumah').":
        "Sesuatu bulan dikira dibayar bila ada transaksi bulan itu dengan nama bil atau nama yang serupa (contohnya 'sewa' dan 'sewa rumah').",
    "see payments": "lihat bayaran", "Remove this forecast (Recalculate makes it again).": "Buang ramalan ini (Kira semula akan menghasilkannya lagi).",
})
MS.update({"Home": "Utama", "Scan": "Imbas", "Add": "Tambah", "Split bill": "Kongsi", "Bills": "Bil", "Recent": "Terkini",
           "{name} owes you": "{name} berhutang", "Unusual for {c}": "Luar biasa bagi {c}", "Check": "Semak", "overdue": "lewat"})
MS.update({"{s} of {b} budgeted": "{s} daripada {b} yang dibajet",
           "{x} in categories with no budget": "{x} dalam kategori tanpa belanjawan",
           "{l} budget left ÷ {n} day(s) left (until {d}).": "Baki belanjawan {l} ÷ {n} hari lagi (hingga {d}).",
           "= budget left ÷ {n} day(s) left this month": "= baki belanjawan ÷ {n} hari lagi bulan ini",
           "Prices": "Harga", "Alerts": "Amaran"})
# ---- Admin rework (Dec 2026): accounts from Supabase, reactivation requests, retrain check, no user data
MS.update({
    "Manage accounts, standard categories and the category models, and check that the system works.":
        "Urus akaun, kategori standard dan model kategori, dan pastikan sistem berfungsi.",
    "This deletes {u} and ALL their records (transactions, receipts and images, budgets, bills, splits, forecasts, personal categories) on every device. It cannot be undone.":
        "Ini memadam {u} dan SEMUA rekodnya (transaksi, resit dan gambar, belanjawan, bil, kongsi bil, ramalan, kategori peribadi) di semua peranti. Tidak boleh dibatalkan.",
    "Use Deactivate instead if the person may come back: their records are kept.":
        "Guna Nyahaktif jika pengguna mungkin kembali: rekodnya disimpan.",
    "Type the username to confirm": "Taip nama pengguna untuk mengesahkan", "Delete for good": "Padam terus",
    "Read from Supabase: accounts from every device (laptop and phone).": "Dibaca dari Supabase: akaun dari semua peranti (laptop dan telefon).",
    "Supabase cannot be reached: showing the accounts on this laptop only. Changes are sent at the next sync.":
        "Supabase tidak dapat dihubungi: hanya akaun di laptop ini dipaparkan. Perubahan dihantar pada penyegerakan seterusnya.",
    "Saved in Supabase: every device sees it now.": "Disimpan di Supabase: semua peranti nampak sekarang.",
    "Saved on this laptop only (offline); it goes to Supabase at the next sync.": "Disimpan di laptop ini sahaja (luar talian); dihantar ke Supabase pada penyegerakan seterusnya.",
    "Deactivate": "Nyahaktif", "Reactivate": "Aktifkan semula", "Delete account": "Padam akaun",
    "Who can use IPECS. Deactivate an account that is misused, reset a password when someone is locked out, delete an account when the person asks for their data to be removed.":
        "Siapa boleh guna IPECS. Nyahaktifkan akaun yang disalah guna, set semula kata laluan bila pengguna tidak dapat masuk, padam akaun bila pengguna minta datanya dibuang.",
    "How much IPECS is used (last 6 months)": "Penggunaan IPECS (6 bulan lepas)",
    "Counts of records added, all users together. A sudden drop to zero usually means login, scanning or sync is broken.":
        "Bilangan rekod ditambah, semua pengguna digabungkan. Jatuh mendadak ke sifar biasanya bermaksud log masuk, imbasan atau penyegerakan rosak.",
    "Anomaly threshold for everyone": "Ambang anomali untuk semua",
    "Users get an alert when a spending amount is unusual for its category (|Z| above the threshold). 'Dismiss' means the user said it was not a problem. If most alerts are dismissed, IPECS warns too often: raise the threshold.":
        "Pengguna dapat amaran bila amaun luar biasa bagi kategorinya (|Z| melebihi ambang). 'Abaikan' bermaksud pengguna kata ia bukan masalah. Jika kebanyakan amaran diabaikan, IPECS terlalu kerap memberi amaran: naikkan ambang.",
    "Back up this laptop's database": "Sandaran pangkalan data laptop ini",
    "Downloads a copy of the local database file (ipecs.db). Supabase keeps its own copy of every record.":
        "Muat turun salinan fail pangkalan data tempatan (ipecs.db). Supabase menyimpan salinan setiap rekod sendiri.",
    "Standard categories are seen by every user. The eight built-in ones cannot be changed; standard categories you add can be renamed or deleted. Personal categories belong to one user; their owner is not shown.":
        "Kategori standard dilihat oleh semua pengguna. Lapan kategori terbina tidak boleh diubah; kategori standard yang anda tambah boleh dinamakan semula atau dipadam. Kategori peribadi milik seorang pengguna; pemiliknya tidak dipaparkan.",
    "No user examples yet - nothing to learn": "Belum ada contoh pengguna - tiada apa untuk dipelajari",
    "How the check works": "Cara semakan berfungsi",
    "1. **Fixed test set**: 20% of the original dataset (seed 42), the same rows every time, so before and after are comparable.  \n2. **Before** = trained on the other 80% only. **After** = the same 80% + what users saved (shop names whose suggestion they corrected, and every receipt item with its category).  \n3. **User test**: 20% of the user examples are held back and used to check whether IPECS learned them (needs 10 or more).  \n4. The new model is used only if its F1 is not lower than before by more than 0.01. The old files are kept so you can undo.  \nOnly the shop or item name and the chosen category are used - not who, how much or when.":
        "1. **Set ujian tetap**: 20% daripada dataset asal (seed 42), baris yang sama setiap kali, jadi sebelum dan selepas boleh dibandingkan.  \n2. **Sebelum** = dilatih dengan 80% lagi sahaja. **Selepas** = 80% yang sama + apa yang pengguna simpan (nama kedai yang cadangannya diubah, dan setiap item resit dengan kategorinya).  \n3. **Ujian pengguna**: 20% contoh pengguna diasingkan untuk menyemak sama ada IPECS mempelajarinya (perlu 10 atau lebih).  \n4. Model baru hanya diguna jika F1 tidak lebih rendah daripada sebelum melebihi 0.01. Fail lama disimpan supaya boleh dibatalkan.  \nHanya nama kedai atau item dan kategori yang dipilih digunakan - bukan siapa, berapa atau bila.",
    "Deleting...": "Memadam...", "Could not delete: {e}": "Tidak dapat memadam: {e}", "{u} was deleted.": "{u} telah dipadam.",
    "Removed from Supabase and this laptop.": "Dibuang dari Supabase dan laptop ini.",
    "Supabase could not be reached: deleted on this laptop only. Delete it again when online.":
        "Supabase tidak dapat dihubungi: dipadam di laptop ini sahaja. Padam sekali lagi bila dalam talian.",
    "Created": "Dicipta", "created": "dicipta", "Last change": "Perubahan terakhir",
    "The person cannot log in on any device. Records are kept.": "Pengguna tidak dapat log masuk di mana-mana peranti. Rekod disimpan.",
    "Supabase cannot be reached, so the password cannot be changed now.": "Supabase tidak dapat dihubungi, jadi kata laluan tidak boleh ditukar sekarang.",
    "Reactivation requests": "Permintaan aktif semula",
    "A deactivated user asked to use IPECS again (from the login page). Approve to reactivate the account.":
        "Pengguna yang dinyahaktif meminta untuk guna IPECS semula (dari halaman log masuk). Luluskan untuk mengaktifkan semula akaun.",
    "Is everything working?": "Semuanya berfungsi?",
    "Each test sends a real request now and shows how long it took. If one fails, users cannot scan receipts (Gemini) or sync and use the phone version (Supabase).":
        "Setiap ujian menghantar permintaan sebenar sekarang dan menunjukkan tempoh masanya. Jika gagal, pengguna tidak dapat mengimbas resit (Gemini) atau menyegerak dan guna versi telefon (Supabase).",
    "Every scan is one Gemini request. If the busiest day gets close to the plan's daily limit, set GEMINI_FALLBACK_MODEL or move to a paid plan.":
        "Setiap imbasan ialah satu permintaan Gemini. Jika hari paling sibuk hampir had harian pelan, tetapkan GEMINI_FALLBACK_MODEL atau tukar ke pelan berbayar.",
    "Better or equal: new model in use": "Lebih baik atau sama: model baru digunakan",
    "Worse: kept the current model": "Lebih teruk: model semasa dikekalkan",
    "Model": "Model", "User examples": "Contoh pengguna", "F1 before": "F1 sebelum", "F1 after": "F1 selepas",
    "User test before": "Ujian pengguna sebelum", "User test after": "Ujian pengguna selepas", "Result": "Keputusan",
    "Retrain and compare": "Latih semula dan bandingkan",
    "Training and testing both models... (about 10-30 s)": "Melatih dan menguji kedua-dua model... (kira-kira 10-30 s)",
    "Result of this retraining": "Keputusan latihan semula ini",
    "IPECS suggested the first category, the user chose the second. If the same correction keeps coming back, retrain.":
        "IPECS mencadangkan kategori pertama, pengguna memilih yang kedua. Jika pembetulan sama berulang, latih semula.",
    "Earlier retraining": "Latihan semula terdahulu",
    "Undo puts back the model from before the last accepted retraining.": "Batal mengembalikan model sebelum latihan semula terakhir yang diterima.",
    "Requests waiting": "Permintaan menunggu", "Approve": "Lulus", "Reject": "Tolak",
    "Request from {u} rejected. The account stays deactivated.": "Permintaan {u} ditolak. Akaun kekal dinyahaktif.",
    "Model {m} · reply: “{r}” · {s} s": "Model {m} · jawapan: “{r}” · {s} s",
    "Suggestions corrected": "Cadangan dibetulkan", "Undo {m}": "Batal {m}", "The previous {m} is back in use.": "{m} sebelumnya digunakan semula.",
    "Shop-name model": "Model nama kedai", "Item model": "Model item",
    "Accounts, sync and the phone version": "Akaun, penyegerakan dan versi telefon",
    "Gemini answered in {s} s. Receipt scanning works.": "Gemini menjawab dalam {s} s. Imbasan resit berfungsi.",
    "Gemini did not answer: {e}. Users are asked to use manual entry until this is fixed.":
        "Gemini tidak menjawab: {e}. Pengguna diminta guna kemasukan manual sehingga ini dibaiki.",
    "Reading and writing a test row...": "Membaca dan menulis baris ujian...",
    "Supabase works: read in {r} ms, write and read back in {w} ms.": "Supabase berfungsi: baca dalam {r} ms, tulis dan baca semula dalam {w} ms.",
    "{n} user account(s) in Supabase.": "{n} akaun pengguna dalam Supabase.", "Supabase test failed: {e}": "Ujian Supabase gagal: {e}",
    "Marked 'looks right'": "Ditanda 'betul'", "Data: {s}.": "Data: {s}.",
    "The new model files were shared through Supabase; the phone version loads them within 10 minutes.":
        "Fail model baru dikongsi melalui Supabase; versi telefon memuatkannya dalam masa 10 minit.",
    "Not retrained yet.": "Belum dilatih semula.", "Waiting": "Menunggu", "Database on this laptop": "Pangkalan data di laptop ini",
    "Transactions added": "Transaksi ditambah", "Receipts scanned": "Resit diimbas",
    "Every device uses it from the user's next saved transaction.": "Semua peranti menggunakannya mulai transaksi seterusnya yang disimpan pengguna.",
    "Saved on this laptop only: Supabase could not be reached or supabase_patch_admin.sql was not run.":
        "Disimpan di laptop ini sahaja: Supabase tidak dapat dihubungi atau supabase_patch_admin.sql belum dijalankan.",
    "made by one user": "dicipta oleh seorang pengguna", "Key set": "Kunci ada", "No key": "Tiada kunci",
    "Supabase (all devices)": "Supabase (semua peranti)", "this laptop only": "laptop ini sahaja",
    "What needs your attention as administrator.": "Perkara yang perlu tindakan anda sebagai pentadbir.",
    "Counts of all users together. A sudden drop to zero usually means login, scanning or sync is broken.":
        "Bilangan semua pengguna digabungkan. Jatuh mendadak ke sifar biasanya bermaksud log masuk, imbasan atau penyegerakan rosak.",
    "Receipts scanned today": "Resit diimbas hari ini", "Needs your action": "Perlu tindakan anda", "Newest accounts": "Akaun terbaru",
    "{u} asks to be reactivated": "{u} minta diaktifkan semula", "No API key: receipt scanning is off": "Tiada kunci API: imbasan resit tidak berfungsi",
    "No key: accounts and the phone version cannot sync": "Tiada kunci: akaun dan versi telefon tidak dapat disegerak",
    "No requests and no setup problems.": "Tiada permintaan dan tiada masalah tetapan.", "Answer requests": "Jawab permintaan", "Fix": "Baiki",
    "{k} of {n} suggested categories were kept. When many are corrected, retrain in Admin Panel → Classifier.":
        "{k} daripada {n} kategori cadangan dikekalkan. Jika banyak dibetulkan, latih semula di Panel Admin → Pengelas.",
    "Deactivating your account stops you from logging in on every device. To come back, log in and press Request reactivation; the administrator approves it.":
        "Menyahaktifkan akaun menghalang anda log masuk di semua peranti. Untuk kembali, log masuk dan tekan Minta aktif semula; pentadbir akan meluluskannya.",
    "Account deactivated": "Akaun dinyahaktif",
    "{u} cannot log in until the administrator reactivates it.": "{u} tidak boleh log masuk sehingga pentadbir mengaktifkannya semula.",
    "Your request has been sent. Try logging in again after the administrator approves it.":
        "Permintaan anda telah dihantar. Cuba log masuk semula selepas pentadbir meluluskannya.",
    "Message to the administrator (optional)": "Mesej kepada pentadbir (pilihan)", "Request reactivation": "Minta aktif semula",
    "e.g. I deactivated it by mistake.": "cth. Saya tersilap nyahaktifkannya.",
    "Request sent. The administrator will see it in the Admin Panel.": "Permintaan dihantar. Pentadbir akan melihatnya di Panel Admin.",
    "Record a transaction without a receipt. Type the shop name and IPECS suggests the category; change it if it is wrong.":
        "Rekod transaksi tanpa resit. Taip nama kedai dan IPECS mencadangkan kategori; tukar jika salah.",
    "e.g. Tealive, Petronas, Mydin": "cth. Tealive, Petronas, Mydin",
    "Suggested from your earlier choice for this shop ({n} time(s)).": "Dicadangkan dari pilihan anda sebelum ini untuk kedai ini ({n} kali).",
    "Suggested from the shop name ({p:.0f}% sure).": "Dicadangkan dari nama kedai ({p:.0f}% pasti).",
    "Not sure: please check it.": "Kurang pasti: sila semak.",
    "This account has been deactivated. You can ask the administrator to reactivate it below.":
        "Akaun ini telah dinyahaktif. Anda boleh minta pentadbir mengaktifkannya semula di bawah.",
})
MS.update({"Reports, forecasts and categories are in the laptop version of IPECS.":
           "Laporan, ramalan dan kategori ada dalam versi laptop IPECS."})
MS.update({"{n} reactivation request(s)": "{n} permintaan aktif semula",
           "Answer them in Admin Panel → Accounts.": "Jawab di Panel Admin → Akaun.", "Refresh": "Muat semula",
           "The request could not be sent to the administrator. Please try again later.":
               "Permintaan tidak dapat dihantar kepada pentadbir. Sila cuba lagi kemudian."})
MS.update({"Your note": "Nota anda", "IPECS": "IPECS",
           "Discount {d} (price {p})": "Diskaun {d} (harga {p})",
           "What the item really is, e.g. 'overnight pads' for a short or unclear name. IPECS learns from it when the model is retrained.":
               "Apa sebenarnya item ini, cth. 'tuala wanita malam' untuk nama yang pendek atau kurang jelas. IPECS belajar daripadanya apabila model dilatih semula.",
           "Tip: if an item name is short or unclear, write what it is in Your note. IPECS remembers your category for that item next time.":
               "Tip: jika nama item pendek atau kurang jelas, tulis apa item itu dalam Nota anda. IPECS ingat kategori anda untuk item itu pada kali seterusnya."})
MS.update({"{p} change(s) waiting to sync": "{p} perubahan menunggu untuk disegerak",
           "All changes synced · {when}": "Semua perubahan disegerak · {when}",
           "Not synced yet": "Belum disegerak"})
