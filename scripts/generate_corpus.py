"""Generate a realistic 60-document Indonesian news corpus in TXT, DOCX, and PDF formats.

Matches SDD Section 2 specifications:
- 50-80 documents (60 documents: 20 TXT, 20 DOCX, 20 PDF)
- 5 categories: politik, olahraga, teknologi, ekonomi, kesehatan
- Varied length from 1 paragraph to 5 paragraphs (for BM25 length normalization)
- Intentional cross-category keyword overlap for meaningful retrieval case studies
"""

from __future__ import annotations

import os
from typing import Dict, List, Tuple

import docx
from fpdf import FPDF

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCUMENTS_DIR = os.path.join(BASE_DIR, "documents")


# Format: (slug, title, paragraphs)
ARTICLES: List[Tuple[str, str, List[str]]] = [
    # ==================== POLITIK (1-12) ====================
    (
        "politik_anggaran_pendidikan",
        "Pemerintah dan DPR Sepakati Realokasi Anggaran Pendidikan Nasional",
        [
            "Pemerintah bersama Komisi Pendidikan Dewan Perwakilan Rakyat menyepakati penyesuaian alokasi anggaran pendidikan untuk tahun berjalan. Kesepakatan tersebut difokuskan pada peningkatan kualitas sekolah di wilayah tertinggal serta penguatan infrastruktur pembelajaran digital.",
        ],
    ),
    (
        "politik_regulasi_data_pribadi",
        "Kementerian Hukum Terbitkan Aturan Turunan Perlindungan Data Pribadi",
        [
            "Kementerian Hukum resmi mengundangkan peraturan turunan mengenai tata kelola perlindungan data pribadi di sektor publik dan swasta. Kebijakan baru ini mewajibkan setiap penyelenggara sistem elektronik menjaga kerahasiaan data warga negara secara ketat.",
            "Dalam penyusunan regulasi tersebut, pemerintah melibatkan akademisi, praktisi teknologi informasi, dan perwakilan industri keuangan digital. Langkah kolaboratif ini diambil agar ketentuan pengawasan tetap realistis sekaligus mampu mencegah kebocoran data berskala besar.",
            "Lembaga pengawas independen akan diberi kewenangan melakukan audit kepatuhan terhadap instansi pemerintah maupun perusahaan swasta. Sanksi administratif hingga denda proporsional disiapkan bagi pengelola sistem yang lalai mengamankan basis data pengguna.",
            "Pengamat kebijakan publik menilai implementasi aturan ini menjadi fondasi penting bagi transformasi pemerintahan elektronik. Kepercayaan masyarakat terhadap layanan administrasi daring diperkirakan meningkat apabila penegakan hukum berjalan konsisten tanpa pengecualian.",
        ],
    ),
    (
        "politik_pemilu_daerah_serentak",
        "Komisi Pemilihan Umum Tetapkan Tahapan Kampanye Pilkada Serentak",
        [
            "Komisi Pemilihan Umum secara resmi mengumumkan jadwal dan pedoman teknis pelaksanaan kampanye pemilihan kepala daerah serentak. Seluruh pasangan calon diwajibkan menyerahkan laporan dana kampanye secara berkala untuk menjaga transparansi publik.",
            "Selain pengaturan jadwal debat kandidat, penyelenggara pemilu juga memperketat pengawasan terhadap penyebaran informasi menyesatkan di media sosial. Kerja sama dengan pengawas pemilu daerah diperkuat guna menindak pelanggaran netralitas aparatur sipil negara sejak masa persiapan.",
        ],
    ),
    (
        "politik_diplomasi_asean_maritim",
        "Pertemuan Menteri Luar Negeri ASEAN Bahas Keamanan Jalur Maritim",
        [
            "Para menteri luar negeri negara anggota ASEAN menggelar pertemuan tingkat tinggi di Jakarta untuk membahas stabilitas jalur pelayaran regional. Indonesia mendorong pembentukan protokol komunikasi cepat antarpenjaga pantai guna menghindari kesalahpahaman di perairan strategis.",
            "Selain aspek pertahanan dan diplomasi, forum tersebut juga menekankan pentingnya perlindungan ekosistem laut serta pemberantasan penangkapan ikan ilegal. Kesepakatan kerja sama lintas batas dinilai mampu memperkuat pertumbuhan ekonomi biru di kawasan Asia Tenggara.",
            "Delegasi dari sepuluh negara sepakat memperluas pertukaran data maritim berbasis satelit. Pemanfaatan teknologi pemantauan terpadu diharapkan mempermudah patroli bersama sekaligus menjamin kelancaran arus perdagangan antarnegara.",
        ],
    ),
    (
        "politik_reformasi_birokrasi_digital",
        "Reformasi Birokrasi Dorong Integrasi Layanan Publik Satu Pintu",
        [
            "Kementerian Pendayagunaan Aparatur Negara mempercepat reformasi birokrasi melalui integrasi ribuan aplikasi layanan pemerintah daerah ke dalam portal nasional tunggal. Kebijakan ini bertujuan memangkas tumpang tindih perizinan yang selama ini menghambat efisiensi pelayanan warga.",
            "Seluruh pemerintah kabupaten dan kota diminta melakukan standarisasi proses administrasi kependudukan, perizinan usaha, dan pelaporan anggaran. Evaluasi kinerja instansi kini tidak hanya diukur dari penyerapan belanja, melainkan dari kecepatan layanan yang dirasakan langsung oleh masyarakat.",
            "Untuk mendukung transisi pegawai, pemerintah menyiapkan program pelatihan literasi digital bagi aparatur di tingkat kecamatan. Pemanfaatan tanda tangan elektronik dan arsip terpadu terbukti menurunkan biaya operasional perkantoran secara signifikan.",
            "Kalangan pelaku usaha menyambut baik penyederhanaan prosedur perizinan investasi tersebut. Kepastian waktu pengurusan dokumen usaha diharapkan mendorong pembukaan lapangan kerja baru di berbagai provinsi.",
            "Ke depan, kementerian berencana mempublikasikan indeks kepuasan layanan publik secara terbuka setiap triwulan. Langkah ini menjadi instrumen kontrol sosial agar perbaikan kualitas birokrasi berlangsung berkelanjutan.",
        ],
    ),
    (
        "politik_uu_ketenagakerjaan",
        "Parlemen Gelar Rapat Dengar Pendapat Bahas Revisi Aturan Ketenagakerjaan",
        [
            "Badan Legislasi parlemen mengundang serikat pekerja dan asosiasi pengusaha untuk membahas penyempurnaan formula upah minimum serta jaminan sosial pekerja kontrak. Diskusi berlangsung dinamis dengan fokus menjaga keseimbangan antara perlindungan buruh dan daya saing industri nasional.",
        ],
    ),
    (
        "politik_otonomi_daerah_fiskal",
        "Pemerintah Pusat Evaluasi Kinerja Kemandirian Fiskal Pemerintah Daerah",
        [
            "Kementerian Dalam Negeri bersama Kementerian Keuangan merilis hasil evaluasi pengelolaan anggaran pendapatan dan belanja daerah di seluruh Indonesia. Beberapa provinsi dinilai berhasil meningkatkan pendapatan asli daerah tanpa membebani pelaku usaha mikro dengan retribusi berlebihan.",
            "Daerah yang masih bergantung penuh pada dana transfer pusat didorong mengoptimalkan potensi pariwisata, pertanian, dan ekonomi kreatif setempat. Pemerintah pusat juga memberikan insentif fiskal bagi daerah berprestasi dalam pengendalian inflasi pangan.",
            "Pengelolaan anggaran yang akuntabel diharapkan mempercepat pembangunan infrastruktur dasar seperti jalan penghubung, air bersih, dan fasilitas kesehatan di wilayah perbatasan.",
        ],
    ),
    (
        "politik_transparansi_pengadaan",
        "Lembaga Kebijakan Pengadaan Terapkan Katalog Elektronik Generasi Baru",
        [
            "Lembaga Kebijakan Pengadaan Barang dan Jasa Pemerintah meluncurkan pembaruan katalog elektronik untuk meminimalkan praktik persekongkolan tender proyek negara. Setiap proses penawaran kini tercatat otomatis dengan jejak audit digital yang dapat ditelusuri aparat pengawas.",
            "Peningkatan transparansi pengadaan barang publik juga membuka peluang lebih luas bagi usaha kecil dan menengah untuk berpartisipasi sebagai penyedia resmi. Pemerintah menargetkan sebagian besar belanja operasional kementerian menggunakan produk dalam negeri bersertifikat.",
        ],
    ),
    (
        "politik_kebijakan_energi_bersih",
        "Kabinet Bahas Peta Jalan Transisi Energi dan Subsidi Listrik Tepat Sasaran",
        [
            "Rapat kabinet terbatas menyepakati percepatan pembangunan pembangkit listrik tenaga surya dan panas bumi sebagai bagian dari kebijakan transisi energi nasional. Pemerintah turut meninjau ulang skema subsidi agar bantuan energi lebih tepat sasaran bagi rumah tangga berpenghasilan rendah.",
            "Kementerian Energi menyatakan peralihan bertahap dari pembangkit fosil menuju energi terbarukan membutuhkan kepastian regulasi investasi jangka panjang. Pendanaan hijau internasional mulai dijajaki untuk membiayai modernisasi jaringan transmisi listrik antarpulau.",
            "Di sisi lain, parlemen mengingatkan pemerintah agar menjaga keandalan pasokan listrik selama masa transisi berlangsung. Keseimbangan antara target penurunan emisi karbon dan stabilitas tarif industri harus diperhitungkan secara cermat.",
            "Para peneliti kebijakan energi menekankan pentingnya dukungan teknologi penyimpanan baterai dalam skala besar. Tanpa kesiapan jaringan pintar, integrasi energi surya yang bersifat fluktuatif akan menghadapi kendala teknis di lapangan.",
        ],
    ),
    (
        "politik_hubungan_pusat_daerah_kesehatan",
        "Komisi Kesehatan DPR Dorong Pemerataan Dokter Spesialis ke Daerah Terpencil",
        [
            "Komisi Kesehatan Dewan Perwakilan Rakyat mendesak pemerintah mempercepat skema penugasan dokter spesialis di rumah sakit umum daerah wilayah timur Indonesia. Kesenjangan tenaga medis antara kota besar dan daerah kepulauan dinilai masih menghambat kualitas pelayanan kesehatan masyarakat.",
            "Pemerintah daerah diminta menyediakan tunjangan kelayakan hidup serta fasilitas perumahan yang memadai bagi tenaga kesehatan pendatang. Sinergi anggaran pusat dan daerah menjadi kunci agar program pemerataan layanan medis berjalan efektif.",
        ],
    ),
    (
        "politik_modernisasi_alutsista",
        "Pemerintah Fokuskan Penguatan Industri Pertahanan Dalam Negeri",
        [
            "Kementerian Pertahanan meningkatkan kontrak pengadaan peralatan keamanan kepada badan usaha milik negara guna memperkuat kemandirian industri pertahanan nasional. Program alih teknologi dari mitra internasional menjadi syarat utama dalam setiap kerja sama produksi kendaraan taktis dan sistem radar.",
        ],
    ),
    (
        "politik_pencegahan_korupsi_daerah",
        "Strategi Nasional Pencegahan Korupsi Perketat Pengawasan Dana Desa",
        [
            "Tim Strategi Nasional Pencegahan Korupsi memperluas penerapan sistem pelaporan keuangan desa berbasis daring di ribuan kecamatan. Melalui aplikasi terpadu, warga desa dapat memantau rincian penggunaan anggaran pembangunan infrastruktur maupun bantuan sosial secara langsung.",
            "Kejaksaan dan aparat pengawas internal pemerintah memberikan pendampingan hukum preventif bagi kepala desa agar tidak terjebak kesalahan administrasi pengadaan. Pendekatan pencegahan terbukti menurunkan temuan penyimpangan anggaran secara bertahap dalam dua tahun terakhir.",
            "Selain perbaikan tata kelola keuangan, pemerintah juga mengintegrasikan data penerima bantuan sosial dengan basis data kependudukan nasional. Pemutakhiran data secara rutin membantu memastikan penyaluran anggaran negara menjangkau keluarga yang benar-benar membutuhkan.",
        ],
    ),
    # ==================== OLAHRAGA (13-24) ====================
    (
        "olahraga_timnas_sepakbola",
        "Tim Nasional Sepak Bola Gelar Pemusatan Latihan Jelang Kualifikasi Asia",
        [
            "Pelatih tim nasional sepak bola Indonesia memanggil dua puluh enam pemain untuk mengikuti pemusatan latihan intensif menjelang laga kualifikasi tingkat Asia. Program latihan difokuskan pada peningkatan ketahanan fisik, transisi pertahanan cepat, dan efektivitas penyelesaian akhir di kotak penalti.",
        ],
    ),
    (
        "olahraga_bulutangkis_tur_eropa",
        "Ganda Putra Indonesia Melaju ke Final Turnamen Bulu Tangkis Terbuka",
        [
            "Pasangan ganda putra andalan Indonesia berhasil melangkah ke partai puncak turnamen bulu tangkis seri dunia setelah menaklukkan unggulan kedua asal Jepang dalam tiga gim ketat. Permainan agresif di depan net serta variasi pukulan mendatar menjadi kunci kemenangan wakil Merah Putih.",
            "Pelatih pelatnas mengapresiasi ketenangan mental kedua atlet saat menghadapi tekanan poin kritis di gim penentuan. Evaluasi kebugaran tetap dilakukan menjelang laga final agar kondisi fisik pemain berada pada level optimal.",
            "Asosiasi bulu tangkis nasional menilai keberhasilan menembus final menunjukkan hasil pembinaan atlet muda yang semakin konsisten. Prestasi ini sekaligus memperbesar peluang pengumpulan poin peringkat dunia menuju kejuaraan bergengsi akhir musim.",
        ],
    ),
    (
        "olahraga_teknologi_var_liga",
        "Operator Liga Terapkan Teknologi Asisten Wasit Video di Seluruh Stadion",
        [
            "Operator kompetisi sepak bola nasional resmi mengoperasikan sistem asisten wasit berbasis video secara penuh di seluruh pertandingan kasta tertinggi. Penggunaan teknologi analisis tayangan ulang diharapkan menekan kontroversi keputusan offside maupun pelanggaran penalti.",
            "Sebelum kompetisi dimulai, puluhan wasit dan petugas ruang kendali menjalani pelatihan sertifikasi teknis selama beberapa bulan. Perangkat kamera berkecepatan tinggi dipasang di setiap sudut stadion untuk menyediakan sudut pandang jernih bagi pengadil lapangan.",
            "Pelatih sejumlah klub menyambut positif penerapan teknologi tersebut karena meningkatkan keadilan pertandingan. Meski sempat memicu jeda permainan beberapa menit saat peninjauan insiden, kualitas kepemimpinan wasit dinilai membaik signifikan.",
            "Selain pemanfaatan video pertandingan, operator liga juga mulai mengumpulkan data statistik lari dan akurasi umpan pemain secara real-time. Data performa olahraga ini dapat dimanfaatkan tim pelatih maupun jurnalis untuk analisis taktik lebih mendalam.",
        ],
    ),
    (
        "olahraga_infrastruktur_stadion_daerah",
        "Pemerintah Revitalisasi Lima Stadion Regional Berstandar Internasional",
        [
            "Kementerian Pekerjaan Umum menyelesaikan proses revitalisasi lima stadion olahraga daerah dengan pembaruan rumput lapangan, sistem drainase, dan pencahayaan berstandar federasi internasional. Pembiayaan proyek bersumber dari anggaran infrastruktur pemerintah pusat bekerja sama dengan pemerintah provinsi.",
            "Selain menunjang penyelenggaraan turnamen sepak bola dan atletik nasional, kawasan sekitar stadion ditata menjadi ruang publik olahraga bagi warga. Pengelolaan stadion pascarenovasi akan melibatkan skema kerja sama komersial agar biaya perawatan tetap terjaga.",
        ],
    ),
    (
        "olahraga_atletik_pelari_muda",
        "Pelari Muda Nasional Pecahkan Rekor Lari Seratus Meter Kejuaraan Pelajar",
        [
            "Atlet lari jarak pendek berusia delapan belas tahun mencatatkan waktu terbaik baru pada ajang kejuaraan atletik tingkat nasional di Jakarta. Catatan waktu impresif tersebut mematahkan rekor lama yang bertahan selama lebih dari satu dekade.",
        ],
    ),
    (
        "olahraga_sport_science_nutrisi",
        "Komite Olahraga Nasional Perkuat Pendekatan Sport Science dan Nutrisi Atlet",
        [
            "Komite Olahraga Nasional menggandeng dokter kedokteran olahraga dan ahli gizi untuk merancang program latihan berbasis sains bagi atlet pelatnas. Pemantauan detak jantung, kualitas tidur, dan pemulihan otot dilakukan setiap hari menggunakan perangkat sensor biometrik.",
            "Kepala tim medis menjelaskan bahwa cedera lutut dan kelelahan kronis kerap terjadi akibat beban latihan yang tidak terukur secara personal. Dengan analisis data fisiologis, porsi latihan setiap atlet dapat disesuaikan tanpa mengorbankan target prestasi.",
            "Aspek kesehatan mental atlet turut mendapat perhatian khusus melalui pendampingan psikolog olahraga sebelum menghadapi turnamen besar. Pengelolaan stres kompetisi dinilai sama pentingnya dengan kekuatan fisik saat bertanding di level internasional.",
            "Program pemusatan latihan terpadu ini juga menyiapkan skema asuransi kesehatan komprehensif bagi atlet berprestasi. Jaminan perlindungan cedera jangka panjang diharapkan memberi rasa aman bagi atlet muda untuk menekuni karier olahraga profesional.",
        ],
    ),
    (
        "olahraga_liga_basket_nasional",
        "Kompetisi Bola Basket Nasional Catat Kenaikan Jumlah Penonton di Arena",
        [
            "Liga bola basket profesional Indonesia mencatat pertumbuhan jumlah penonton langsung di arena sebesar tiga puluh persen sepanjang musim reguler. Kualitas persaingan antarklub yang semakin merata membuat banyak pertandingan berlangsung ketat hingga detik terakhir.",
            "Kehadiran pemain muda berbakat dari kompetisi mahasiswa turut menyegarkan gaya permainan setiap tim peserta. Manajemen liga berencana memperluas siaran digital agar penggemar di luar kota tetap dapat menyaksikan pertandingan secara interaktif.",
        ],
    ),
    (
        "olahraga_renang_kejurnas",
        "Kejuaraan Renang Nasional Lahirkan Sejumlah Perenang Potensial Pelatnas",
        [
            "Kejuaraan renang nasional yang berlangsung selama lima hari di Surabaya berhasil menjaring belasan perenang junior berpotensi masuk pemusatan latihan. Beberapa atlet daerah tampil mengejutkan dengan memangkas catatan waktu pribadi mereka secara drastis di nomor gaya bebas dan kupu-kupu.",
            "Federasi akuatik nasional berencana mengirimkan perenang terbaik mengikuti uji coba kejuaraan regional Asia Tenggara tahun depan. Pengalaman bertanding di luar negeri diperlukan guna mengasah konsistensi start dan teknik pembalikan di kolam berstandar olimpiade.",
            "Pembinaan kolam renang sekolah di berbagai kabupaten juga didorong agar regenerasi atlet akuatik tidak hanya terpusat di pulau Jawa. Dukungan anggaran pembinaan daerah dianggap krusial untuk menyediakan pelatih bersertifikat.",
        ],
    ),
    (
        "olahraga_ekonomi_pariwisata_maraton",
        "Ajang Lari Maraton Internasional Dongkrak Okupansi Hotel dan Ekonomi Lokal",
        [
            "Penyelenggaraan lomba lari maraton berskala internasional di Bali sukses menarik belasan ribu pelari dari dalam dan luar negeri. Tingkat hunian hotel di kawasan wisata dilaporkan penuh sepanjang akhir pekan pelaksanaan lomba.",
            "Pelaku usaha mikro di sektor kuliner, suvenir, dan transportasi merasakan lonjakan pendapatan yang signifikan selama acara berlangsung. Pemerintah daerah menilai wisata olahraga memiliki potensi ekonomi berkelanjutan bila dikelola dengan standar keselamatan rute yang baik.",
            "Untuk menjaga kenyamanan peserta, panitia menyiapkan pos layanan kesehatan lengkap dengan tim medis bersepeda di sepanjang lintasan. Dukungan teknologi pelacakan waktu berbasis cip di sepatu pelari mempermudah pencatatan hasil lomba secara akurat.",
        ],
    ),
    (
        "olahraga_esports_pelatnas",
        "Pengurus Esports Nasional Siapkan Seleksi Atlet Menuju Kejuaraan Asia",
        [
            "Pengurus besar olahraga elektronik Indonesia memulai seleksi nasional untuk menjaring atlet terbaik pada empat nomor gim yang dipertandingkan di ajang multi-cabang Asia. Para peserta seleksi diuji tidak hanya dari kemampuan mekanik bermain, tetapi juga koordinasi strategi tim dan ketahanan fokus.",
            "Pembinaan cabang esports kini menyertakan sesi latihan kebugaran jasmani agar atlet mampu mempertahankan konsentrasi selama pertandingan maraton. Pemerintah mengakui sektor gim kompetitif turut berkontribusi terhadap pertumbuhan industri ekonomi kreatif digital.",
        ],
    ),
    (
        "olahraga_tenis_putri_juara",
        "Petenis Putri Indonesia Raih Gelar Tunggal Turnamen Sirkuit Asia",
        [
            "Petenis putri kebanggaan Indonesia sukses menjuarai turnamen sirkuit tenis Asia setelah menang dua set langsung atas wakil tuan rumah di Bangkok. Kemenangan ini mengantarkan sang petenis naik dua puluh peringkat dalam daftar rangking dunia terbaru.",
        ],
    ),
    (
        "olahraga_paralimpiade_pembinaan",
        "Pusat Pelatihan Atlet Disabilitas Rampungkan Fasilitas Latihan Baru",
        [
            "Kementerian Pemuda dan Olahraga meresmikan gedung latihan terpadu baru bagi atlet paralimpiade di Solo yang dilengkapi lintasan atletik dalam ruangan serta kolam rehabilitasi medis. Fasilitas ramah disabilitas ini dirancang mendukung persiapan atlet menghadapi kejuaraan dunia dan pesta olahraga difabel Asia.",
            "Ketua komite paralimpiade nasional menyampaikan bahwa prestasi atlet difabel Indonesia terus menunjukkan tren peningkatan pada cabang angkat berat, bulu tangkis, dan tenis meja. Ketersediaan peralatan latihan modern serta pendampingan kesehatan berkala sangat membantu menjaga performa atlet.",
            "Selain pembinaan prestasi, program pencarian bakat atlet muda disabilitas diperluas hingga tingkat sekolah luar biasa di seluruh provinsi. Pemerintah berkomitmen memberikan penghargaan setara bagi seluruh atlet yang mengharumkan nama bangsa.",
            "Kolaborasi antara pelatih teknik dan spesialis fisioterapi olahraga memastikan setiap atlet memperoleh program latihan yang aman sesuai klasifikasi masing-masing. Pendekatan berkelanjutan ini diharapkan mempertahankan tradisi medali emas Indonesia di kancah internasional.",
            "Masyarakat diajak memberikan dukungan moral dan apresiasi yang luas terhadap perjuangan para atlet difabel. Liputan media yang lebih sering diyakini dapat menginspirasi generasi muda penyandang disabilitas untuk aktif berolahraga.",
        ],
    ),
    # ==================== TEKNOLOGI (25-36) ====================
    (
        "teknologi_kecerdasan_buatan_indonesia",
        "Riset Kecerdasan Buatan Bahasa Indonesia Kembangkan Model Pemrosesan Teks",
        [
            "Konsorsium peneliti universitas dan perusahaan rintisan lokal merilis model pemrosesan bahasa alami yang dioptimalkan khusus untuk bahasa Indonesia dan bahasa daerah. Teknologi kecerdasan buatan ini mampu meringkas dokumen berita, menerjemahkan naskah resmi, serta membantu klasifikasi arsip pemerintahan secara otomatis.",
        ],
    ),
    (
        "teknologi_keamanan_siber_perbankan",
        "Pusat Keamanan Siber Nasional Perkuat Deteksi Serangan Perbankan Digital",
        [
            "Badan keamanan siber nasional memperbarui sistem pemantauan ancaman digital guna melindungi infrastruktur perbankan dan layanan pembayaran elektronik dari serangan peretas. Sistem deteksi anomali lalu lintas jaringan mampu mengidentifikasi percobaan pencurian kredensial dalam hitungan detik.",
            "Seluruh bank nasional diwajibkan melakukan uji penetrasi keamanan secara berkala serta menerapkan autentikasi ganda bagi nasabah. Edukasi masyarakat mengenai bahaya tautan penipuan daring juga digencarkan karena faktor kelalaian pengguna sering menjadi celah utama serangan siber.",
            "Para pakar teknologi informasi menekankan bahwa investasi keamanan digital tidak boleh dipandang sebagai beban biaya semata. Perlindungan infrastruktur keuangan merupakan syarat mutlak untuk menjaga stabilitas ekonomi nasional di era transaksi tanpa uang tunai.",
        ],
    ),
    (
        "teknologi_jaringan_5g_industri",
        "Operator Telekomunikasi Perluas Jaringan 5G di Kawasan Industri Manufaktur",
        [
            "Sejumlah operator telekomunikasi nasional memperluas cakupan jaringan seluler generasi kelima di koridor kawasan industri Jawa Barat dan Jawa Timur. Kecepatan transmisi data berlatensi rendah dibutuhkan pabrik modern untuk mengoperasikan sensor otomasi dan robotika lini produksi.",
            "Kementerian Komunikasi menyiapkan lelang spektrum frekuensi tambahan guna mempercepat pemerataan layanan internet berkecepatan tinggi. Pemerintah berupaya menyeimbangkan biaya lisensi spektrum agar operator tetap memiliki ruang investasi pembangunan menara pemancar.",
            "Selain sektor manufaktur, pemanfaatan jaringan 5G mulai diuji coba pada manajemen pelabuhan pintar serta layanan kesehatan jarak jauh. Pengiriman gambar medis beresolusi tinggi antar rumah sakit menjadi lebih lancar tanpa hambatan keterlambatan jaringan.",
            "Asosiasi penyedia jasa internet mengingatkan pentingnya pembangunan jaringan serat optik tulang punggung hingga wilayah kepulauan timur. Tanpa infrastruktur kabel darat dan bawah laut yang kuat, potensi penuh jaringan nirkabel modern sulit tercapai merata.",
        ],
    ),
    (
        "teknologi_satelit_internet_desa",
        "Satelit Komunikasi Nasional Hubungkan Ribuan Sekolah di Wilayah Terpencil",
        [
            "Operasional satelit komunikasi berkapasitas tinggi milik Indonesia mulai melayani koneksi internet bagi ribuan sekolah dasar dan puskesmas di daerah pegunungan serta pulau terluar. Akses jaringan stabil memungkinkan tenaga kesehatan mengirim laporan medis elektronik sekaligus mendukung pembelajaran daring bagi siswa.",
            "Pemerintah daerah turut membantu penyediaan panel surya di titik stasiun bumi kecil agar perangkat internet tetap menyala di desa yang belum teraliri listrik penuh. Program konektivitas inklusif ini bertujuan mempersempit kesenjangan digital antara perkotaan dan pedesaan.",
        ],
    ),
    (
        "teknologi_semikonduktor_talenta",
        "Perguruan Tinggi Buka Laboratorium Desain Cip dan Rekayasa Perangkat Keras",
        [
            "Beberapa perguruan tinggi teknik di Indonesia meresmikan laboratorium desain sirkuit terpadu untuk mencetak talenta rekayasa semikonduktor dalam negeri. Mahasiswa dilatih merancang arsitektur prosesor hemat daya untuk kebutuhan perangkat sensor pertanian pintar dan elektronik rumah tangga.",
        ],
    ),
    (
        "teknologi_cloud_pemerintahan",
        "Pusat Data Nasional Terpadu Mulai Operasikan Layanan Komputasi Awan",
        [
            "Pemerintah meresmikan tahap awal operasional pusat data nasional berstandar keamanan tinggi guna menampung sistem informasi kementerian dan lembaga negara. Konsolidasi server ke dalam infrastruktur komputasi awan terpusat diklaim menghemat anggaran belanja teknologi informasi hingga puluhan persen.",
            "Setiap instansi yang bermigrasi ke pusat data terpadu wajib mematuhi standar enkripsi dan pencadangan data berlapis. Kebijakan ini mencegah hilangnya arsip layanan publik akibat gangguan perangkat keras lokal maupun serangan perangkat lunak pemeras.",
            "Selain efisiensi anggaran, arsitektur data terintegrasi mempermudah pertukaran informasi antarinstansi dalam penyaluran program ekonomi dan kesehatan masyarakat. Proses verifikasi data kependudukan kini dapat berlangsung jauh lebih cepat dan akurat.",
            "Pengamat arsitektur sistem informasi mengingatkan pentingnya menjaga ketersediaan sumber daya manusia pengelola pusat data yang bersertifikat. Pelatihan operasi darurat dan pemulihan bencana digital harus dilakukan rutin untuk menjamin layanan publik tidak terhenti.",
            "Ke depan, pusat data serupa juga direncanakan dibangun di wilayah timur Indonesia guna menjamin redundansi geografis sistem nasional.",
        ],
    ),
    (
        "teknologi_startup_agritech",
        "Perusahaan Rintisan Agritechnology Bantu Petani Pantau Kelembaban Tanah",
        [
            "Sebuah perusahaan rintisan teknologi pertanian asal Bandung mengembangkan sensor lapangan berbiaya rendah untuk memantau kadar air dan unsur hara tanah secara otomatis. Data kondisi lahan dikirim ke ponsel petani sehingga jadwal pemupukan dan pengairan menjadi jauh lebih efisien.",
            "Uji coba di beberapa sentra produksi padi dan sayuran menunjukkan penurunan pemborosan pupuk hingga dua puluh persen tanpa mengurangi hasil panen. Pemerintah daerah mulai mengkaji dukungan pembiayaan teknologi serupa bagi kelompok tani muda.",
        ],
    ),
    (
        "teknologi_baterai_kendaraan_listrik",
        "Peneliti Baterai Kembangkan Teknologi Daur Ulang Sel Lithium Ramah Lingkungan",
        [
            "Tim peneliti material energi berhasil merancang metode ekstraksi ulang nikel dan lithium dari baterai kendaraan listrik bekas dengan tingkat kemurnian tinggi. Proses kimia beremisi rendah ini berpotensi menekan ketergantungan industri otomotif pada penambangan bahan baku baru.",
            "Industri pengolahan mineral di dalam negeri menyambut positif inovasi tersebut karena sejalan dengan agenda hilirisasi dan ekonomi sirkular. Pengolahan limbah baterai secara aman juga mencegah pencemaran tanah dan sumber air di sekitar kawasan industri.",
            "Skala uji coba laboratorium kini tengah ditingkatkan menuju fasilitas percontohan komersial melalui kerja sama dengan produsen komponen kendaraan listrik. Dukungan regulasi standar daur ulang dari pemerintah diharapkan mempercepat adopsi teknologi bersih ini.",
        ],
    ),
    (
        "teknologi_temu_balik_arsip_berita",
        "Sistem Temu Balik Informasi Permudah Redaksi Mencari Arsip Berita Lama",
        [
            "Sejumlah media berita nasional mulai mengadopsi mesin pencari internal berbasis pembobotan teks dan pemrosesan kata dasar bahasa Indonesia untuk menelusuri jutaan arsip artikel lama. Penggunaan algoritma pencocokan kata yang tepat membantu wartawan menemukan referensi laporan sejarah secara cepat.",
            "Berbeda dari pencarian kata persis, sistem temu balik modern mampu mengenali variasi imbuhan kata berbahasa Indonesia seperti memberitakan dan diberitakan dari kata dasar yang sama. Akurasi pemeringkatan dokumen meningkat berkat normalisasi panjang artikel agar berita panjang tidak selalu mendominasi hasil teratas.",
            "Tim pengembang perangkat lunak media mencatat bahwa efisiensi proses indeksasi sangat menentukan kecepatan respons pencarian saat lalu lintas redaksi memuncak. Inovasi teknologi pengolahan teks lokal terus berkembang seiring meningkatnya kebutuhan analisis data berita.",
        ],
    ),
    (
        "teknologi_edtech_kurikulum_koding",
        "Platform Pendidikan Digital Hadirkan Modul Koding dan Literasi Data",
        [
            "Penyedia platform belajar daring meluncurkan kurikulum interaktif pemrograman dasar dan analisis data bagi siswa sekolah menengah di seluruh Indonesia. Materi disusun menggunakan studi kasus lokal seperti pengolahan data cuaca, kesehatan masyarakat, dan kalkulasi ekonomi sederhana.",
            "Program beasiswa pelatihan guru informatika turut digelar secara paralel agar pendidik di daerah mampu mendampingi praktik siswa di laboratorium komputer sekolah. Penguasaan literasi digital sejak bangku sekolah dinilai penting untuk menghadapi persaingan pasar kerja teknologi masa depan.",
        ],
    ),
    (
        "teknologi_iot_transportasi_kota",
        "Pemerintah Kota Pasang Sensor Lalu Lintas Pintar di Dua Puluh Persimpangan",
        [
            "Dinas Perhubungan sebuah kota metropolitan mengoperasikan sistem lampu lalu lintas adaptif berbasis kamera pintar dan sensor kepadatan kendaraan. Durasi lampu hijau kini menyesuaikan volume antrean secara otomatis guna mengurai kemacetan pada jam sibuk pagi dan sore.",
        ],
    ),
    (
        "teknologi_etika_ai_media",
        "Dewan Pers dan Praktisi Teknologi Susun Pedoman Penggunaan AI di Ruang Berita",
        [
            "Dewan Pers bersama asosiasi perusahaan teknologi menyusun pedoman etika pemanfaatan kecerdasan buatan dalam produksi konten jurnalistik. Prinsip utama pedoman tersebut menegaskan bahwa verifikasi fakta dan tanggung jawab redaksional tetap harus dipegang penuh oleh jurnalis manusia.",
            "Setiap gambar atau teks yang dihasilkan oleh sistem otomatis wajib diberi label keterbukaan agar pembaca tidak terkecoh oleh informasi palsu. Pelanggaran hak cipta atas karya berita asli menjadi salah satu isu regulasi yang dibahas secara mendalam dalam forum tersebut.",
            "Selain perlindungan profesi wartawan, pedoman ini mendorong perusahaan media berinvestasi pada teknologi deteksi manipulasi suara dan video. Kredibilitas pers di era informasi digital bergantung pada kecepatan sekaligus ketepatan penyaringan fakta di ruang redaksi.",
            "Sejumlah pemimpin redaksi menilai kecerdasan buatan sebaiknya dimanfaatkan untuk membantu transkripsi wawancara, analisis dokumen anggaran publik, dan penelusuran arsip data. Dengan demikian, wartawan memiliki waktu lebih banyak untuk melakukan liputan investigasi di lapangan.",
        ],
    ),
    # ==================== EKONOMI (37-48) ====================
    (
        "ekonomi_inflasi_pangan_stabil",
        "Bank Sentral Pertahankan Suku Bunga Acuan di Tengah Inflasi Pangan Terkendali",
        [
            "Bank Indonesia memutuskan mempertahankan suku bunga acuan guna menjaga stabilitas nilai tukar rupiah serta mengawal tren inflasi pangan yang mulai melandai. Koordinasi pengendalian pasokan beras dan hortikultura antarwilayah dinilai efektif menahan lonjakan harga di pasar tradisional.",
        ],
    ),
    (
        "ekonomi_digital_umkm_ekspor",
        "Ekonomi Digital Dorong Ribuan Pelaku UMKM Tembus Pasar Ekspor Regional",
        [
            "Kementerian Koperasi dan Usaha Kecil Menengah mencatat peningkatan signifikan jumlah pelaku UMKM yang memasarkan produk kerajinan dan pangan olahan ke pasar Asia Tenggara melalui lokapasar lintas batas. Digitalisasi pembayaran dan logistik terintegrasi memangkas rantai distribusi yang sebelumnya mahal bagi produsen kecil.",
            "Program pendampingan pengemasan produk, sertifikasi standar mutu, dan pemasaran digital digelar di berbagai sentra industri kreatif daerah. Pemerintah menargetkan kontribusi ekspor produk UMKM terhadap total perdagangan nasional terus bertumbuh setiap tahun.",
            "Pelaku usaha menyatakan akses pembiayaan kredit berbunga rendah tetap menjadi faktor penentu untuk memperbesar kapasitas produksi. Sinergi antara lembaga keuangan bank, perusahaan teknologi finansial, dan pemerintah daerah terus diperkuat guna memperluas inklusi modal usaha.",
        ],
    ),
    (
        "ekonomi_investasi_manufaktur",
        "Realisasi Investasi Sektor Manufaktur di Luar Jawa Tumbuh Dua Digit",
        [
            "Kementerian Investasi melaporkan lonjakan realisasi penanaman modal asing dan dalam negeri pada sektor manufaktur serta pengolahan sumber daya alam di luar Pulau Jawa. Kawasan industri di Sulawesi dan Kalimantan mencatat penyerapan puluhan ribu tenaga kerja teknis baru sepanjang semester pertama.",
            "Percepatan pembangunan pelabuhan niaga, jaringan jalan logistik, dan pasokan listrik industri menjadi daya tarik utama bagi investor global. Pemerintah terus memperbaiki kepastian regulasi perpajakan dan perizinan lingkungan agar iklim investasi tetap kompetitif.",
            "Ekonom menilai pergeseran pusat pertumbuhan manufaktur ke luar Jawa membantu mengurangi kesenjangan ekonomi antarwilayah secara bertahap. Meski demikian, peningkatan kualitas sekolah kejuruan di daerah industri perlu dipercepat agar tenaga kerja lokal dapat mengisi posisi strategis.",
            "Di sisi lain, pemerintah mewajibkan perusahaan besar menjalin kemitraan rantai pasok dengan pemasok lokal. Skema keterkaitan industri ini memastikan dampak ekonomi investasi turut dirasakan oleh pengusaha menengah di sekitar kawasan industri.",
        ],
    ),
    (
        "ekonomi_transaksi_qris_lintas_negara",
        "Volume Transaksi Pembayaran QR Lintas Negara Meningkat Pesat",
        [
            "Penggunaan sistem pembayaran kode QR terstandarisasi antarnegara di kawasan Asia Tenggara mengalami kenaikan transaksi yang sangat pesat seiring pulihnya arus wisata dan perdagangan ritel. Wisatawan kini dapat berbelanja langsung di gerai lokal menggunakan aplikasi perbankan dari negara asal dengan konversi kurs otomatis.",
            "Asosiasi sistem pembayaran menilai efisiensi transaksi lintas batas membantu pelaku usaha pariwisata menerima dana lebih cepat tanpa biaya tukar valuta fisik yang tinggi. Perluasan kerja sama interkoneksi pembayaran ke negara mitra di Asia Timur tengah disiapkan bank sentral.",
        ],
    ),
    (
        "ekonomi_pasar_modal_hijau",
        "Otoritas Keuangan Catat Minat Tinggi Investor terhadap Obligasi Hijau",
        [
            "Penerbitan surat utang berwawasan lingkungan atau obligasi hijau di pasar modal domestik mengalami kelebihan permintaan dari investor institusi. Dana yang terhimpun dialokasikan khusus untuk membiayai proyek transportasi massal ramah lingkungan, pengelolaan limbah air, serta efisiensi energi gedung perkantoran.",
        ],
    ),
    (
        "ekonomi_ketahanan_pangan_beras",
        "Pemerintah Perkuat Cadangan Beras Nasional dan Modernisasi Penggilingan Padi",
        [
            "Badan Pangan Nasional bekerja sama dengan perusahaan umum logistik pangan menambah kapasitas penyimpanan cadangan beras strategis di sentra produksi utama. Langkah antisipasi ini dilakukan untuk menghadapi ketidakpastian musim tanam akibat perubahan pola cuaca global.",
            "Selain memperluas gudang penyimpanan modern, pemerintah menyalurkan bantuan mesin pengering gabah dan penggilingan padi efisien bagi gabungan kelompok tani. Pengurangan susut panen pasca-produksi berpotensi meningkatkan pendapatan petani sekaligus menjaga mutu beras dalam negeri.",
            "Kebijakan stabilisasi harga pangan di tingkat produsen dan konsumen terus diselaraskan agar petani tetap menikmati keuntungan layak. Pemantauan stok antarprovinsi kini memanfaatkan dashboard data harian untuk mempercepat keputusan distribusi ke wilayah defisit.",
            "Kementerian Pertanian juga mendorong penggunaan benih padi unggul tahan kekeringan di lahan tadah hujan. Dukungan penelitian agronomi dan akses pupuk bersubsidi tepat waktu menjadi prioritas dalam menjaga kedaulatan pangan nasional.",
            "Pengamat ekonomi pertanian mengingatkan bahwa rantai distribusi yang panjang kerap memicu selisih harga tinggi di pasar kota. Pembentukan pusat distribusi pangan terpadu diharapkan mampu menjaga stabilitas inflasi bahan pokok sepanjang tahun.",
        ],
    ),
    (
        "ekonomi_industri_pariwisata_kreatif",
        "Sektor Pariwisata dan Ekonomi Kreatif Sumbang Devisa Signifikan",
        [
            "Kementerian Pariwisata melaporkan pertumbuhan jumlah kunjungan wisatawan mancanegara yang melampaui proyeksi awal tahun di sejumlah destinasi prioritas. Penguatan promosi budaya lokal, festival kuliner, dan kegiatan olahraga alam mampu memperpanjang lama tinggal wisatawan.",
            "Pelaku industri kreatif subsektor fesyen, kriya, dan animasi turut merasakan dampak positif dari meningkatnya permintaan pasar domestik maupun ekspor. Infrastruktur konektivitas bandara dan jalan tol wisata mempercepat mobilitas pelancong menuju destinasi unggulan daerah.",
        ],
    ),
    (
        "ekonomi_logistik_pelabuhan_otomatis",
        "Pelabuhan Peti Kemas Utama Terapkan Sistem Bongkar Muat Otomatis",
        [
            "Otoritas pengelola pelabuhan nasional mengoperasikan terminal peti kemas berbasis otomasi dan pemantauan digital untuk memangkas waktu tunggu kapal sandar. Efisiensi waktu bongkar muat terbukti menurunkan biaya logistik pengiriman barang antarpulau secara nyata.",
            "Integrasi sistem kepabeanan elektronik dengan jadwal armada truk pelabuhan turut mengurangi antrean kontainer di gerbang terminal. Pelaku industri ekspor dan impor menilai kepastian jadwal pengiriman meningkatkan daya saing produk Indonesia di pasar global.",
            "Transformasi digital pelabuhan juga mencakup pelatihan ulang operator alat berat agar menguasai kendali jarak jauh berbasis komputer. Investasi teknologi infrastruktur transportasi laut ini menjadi penopang utama kelancaran rantai pasok ekonomi nasional.",
        ],
    ),
    (
        "ekonomi_anggaran_infrastruktur_desa",
        "Alokasi Dana Infrastruktur Pedesaan Fokus pada Jalan Tani dan Irigasi",
        [
            "Pemerintah mengarahkan prioritas belanja infrastruktur pedesaan tahun ini pada perbaikan jaringan irigasi tersier dan pembangunan jalan produksi pertanian. Akses jalan yang memadai mempermudah petani mengangkut hasil panen menuju pasar kecamatan dengan biaya angkut lebih murah.",
            "Pelaksanaan proyek padat karya tunai di desa sekaligus menyerap tenaga kerja warga setempat di luar musim panen. Skema ini menjaga daya beli rumah tangga pedesaan di tengah dinamika ekonomi global yang melambat.",
            "Evaluasi lapangan menunjukkan desa dengan fasilitas irigasi terawat mampu meningkatkan frekuensi masa tanam dari dua kali menjadi tiga kali dalam setahun. Sinergi kebijakan anggaran pusat dan pemerintah daerah terus dipantau untuk menjamin kualitas konstruksi.",
        ],
    ),
    (
        "ekonomi_fintech_literasi_keuangan",
        "Otoritas Jasa Keuangan Gencarkan Literasi Pinjaman Digital bagi Pekerja Muda",
        [
            "Otoritas Jasa Keuangan meluncurkan kampanye nasional literasi keuangan digital guna menekan angka kredit macet pinjaman daring di kalangan pekerja muda. Masyarakat diimbau selalu memeriksa legalitas izin aplikasi keuangan serta menyesuaikan rasio cicilan dengan kemampuan penghasilan bulanan.",
            "Selain sosialisasi bahaya pinjaman ilegal, otoritas memperketat aturan batas maksimum bunga harian dan etika penagihan perusahaan teknologi finansial. Perlindungan konsumen keuangan digital dinilai krusial agar inovasi teknologi ekonomi tidak menimbulkan jebakan utang rumah tangga.",
        ],
    ),
    (
        "ekonomi_ekspor_kopi_nusantara",
        "Permintaan Ekspor Kopi Spesialti Nusantara Menguat di Pasar Eropa",
        [
            "Asosiasi eksportir kopi Indonesia mencatat peningkatan pesanan biji kopi spesialti asal Aceh, Toraja, dan Jawa Barat dari pemanggang kopi independen di Eropa. Penerapan standar pascapanen yang konsisten serta sertifikat ketertelusuran kebun meningkatkan nilai jual produk petani di pasar internasional.",
        ],
    ),
    (
        "ekonomi_industri_tekstil_adaptasi",
        "Industri Tekstil Nasional Genjot Efisiensi Mesin untuk Hadapi Persaingan Impor",
        [
            "Pelaku industri tekstil dan produk garmen dalam negeri mulai melakukan peremajaan mesin pintal hemat energi guna menekan biaya produksi di tengah ketatnya persaingan produk impor. Dukungan skema pembiayaan restrukturisasi permesinan dari perbankan pemerintah membantu pabrik menengah bertahan dan memperluas lini ekspor.",
            "Asosiasi pertekstilan meminta pemerintah memperketat pengawasan arus barang masuk di pelabuhan guna melindungi pasar domestik dari serbuan tekstil ilegal. Kombinasi kebijakan perlindungan pasar dan inovasi teknologi desain kain berkelanjutan menjadi strategi utama pemulihan sektor padat karya ini.",
            "Selain pasar tradisional, produsen garmen lokal mulai membidik segmen pakaian olahraga berbahan serat daur ulang yang permintaannya tumbuh pesat. Adaptasi terhadap standar lingkungan global membuka peluang kontrak jangka panjang dari merek ritel internasional.",
            "Penyerapan ratusan ribu tenaga kerja di sentra industri Jawa Tengah dan Jawa Barat sangat bergantung pada daya saing pabrik tekstil nasional. Pemerintah berjanji memfasilitasi pelatihan keahlian operator mesin modern serta kemudahan akses bahan baku industri.",
        ],
    ),
    # ==================== KESEHATAN (49-60) ====================
    (
        "kesehatan_imunisasi_anak_nasional",
        "Kementerian Kesehatan Perluas Cakupan Program Imunisasi Dasar Anak",
        [
            "Kementerian Kesehatan menggulirkan bulan imunisasi nasional guna mengejar ketertinggalan cakupan vaksinasi dasar anak di seluruh provinsi. Tenaga kesehatan puskesmas bersama kader posyandu membuka layanan terpadu di sekolah dan balai warga untuk memastikan setiap anak memperoleh perlindungan penyakit menular.",
        ],
    ),
    (
        "kesehatan_telemedisin_daerah_terpencil",
        "Layanan Telemedisin Permudah Konsultasi Medis Warga Pulau Terpencil",
        [
            "Penggunaan platform telemedisin terpadu di puskesmas daerah kepulauan memungkinkan pasien berkonsultasi langsung dengan dokter spesialis di rumah sakit rujukan provinsi melalui panggilan video. Teknologi kesehatan digital ini menghemat biaya perjalanan laut yang selama ini membebani keluarga pasien.",
            "Rekam medis elektronik pasien dikirimkan secara terenkripsi sebelum sesi konsultasi dimulai sehingga dokter spesialis dapat mengevaluasi hasil pemeriksaan laboratorium awal secara akurat. Apabila kondisi pasien membutuhkan tindakan lanjutan, sistem rujukan darurat dapat disiapkan lebih awal.",
            "Pemerintah terus memperluas konektivitas internet satelit di fasilitas kesehatan tingkat pertama agar layanan telemedisin berjalan stabil tanpa putus. Pelatihan penggunaan aplikasi medis digital juga diberikan kepada perawat dan bidan desa.",
        ],
    ),
    (
        "kesehatan_riset_vaksin_mandiri",
        "Konsorsium Peneliti Medis Uji Klinis Pengembangan Vaksin Produksi Dalam Negeri",
        [
            "Lembaga riset bioteknologi nasional bersama industri farmasi pelat merah memasuki tahap uji klinis lanjutan untuk pengembangan vaksin penyakit tropis produksi dalam negeri. Kemandirian riset kesehatan dinilai strategis agar Indonesia tidak sepenuhnya bergantung pada pasokan impor saat menghadapi wabah.",
            "Seluruh tahapan penelitian diawasi ketat oleh komite etik kedokteran dan badan pengawas obat guna menjamin keamanan serta efektivitas produk bagi relawan uji. Investasi pemerintah pada fasilitas laboratorium biosafety menjadi modal penting memperkuat ketahanan sistem kesehatan nasional.",
            "Para ilmuwan berharap keberhasilan produksi vaksin lokal turut memicu pertumbuhan ekosistem riset obat-obatan berbasis bahan alam Nusantara. Kerja sama antara universitas, rumah sakit pendidikan, dan industri farmasi terus diperluas melalui skema insentif riset.",
            "Selain aspek teknologi biologi, penguatan rantai dingin distribusi vaksin hingga pelosok desa disiapkan menggunakan lemari pendingin bertenaga surya. Kesiapan infrastruktur logistik medis menjamin mutu vaksin tetap terjaga sampai ke tangan masyarakat.",
        ],
    ),
    (
        "kesehatan_pencegahan_diabetes_gaya_hidup",
        "Dokter Spesialis Ingatkan Ancaman Diabetes pada Usia Produktif",
        [
            "Ikatan dokter penyakit dalam menyoroti meningkatnya kasus diabetes melitus tipe dua di kalangan pekerja usia muda perkotaan. Pola konsumsi minuman manis berlebih, kurangnya aktivitas olahraga rutin, serta tingginya tingkat stres kerja menjadi pemicu utama gangguan metabolik tersebut.",
            "Masyarakat diimbau melakukan pemeriksaan kadar gula darah berkala minimal setiap enam bulan sekali meskipun belum merasakan gejala khas. Deteksi dini melalui layanan skrining gratis di puskesmas membantu mencegah komplikasi serius pada ginjal, jantung, dan pembuluh darah.",
        ],
    ),
    (
        "kesehatan_gizi_stunting_posyandu",
        "Program Perbaikan Gizi Ibu dan Anak Tekan Angka Stunting di Pedesaan",
        [
            "Sinergi kader posyandu, ahli gizi puskesmas, dan pemerintah desa berhasil menurunkan prevalensi stunting balita secara bertahap melalui pemantauan tumbuh kembang bulanan serta edukasi pemberian makanan pendamping berprotein hewani lokal.",
        ],
    ),
    (
        "kesehatan_rekam_medis_elektronik",
        "Rumah Sakit Integrasikan Rekam Medis Elektronik ke Sistem Kesehatan Nasional",
        [
            "Ribuan rumah sakit dan klinik pratama resmi menghubungkan sistem rekam medis elektronik mereka ke platform pertukaran data kesehatan nasional. Integrasi ini memudahkan pasien berpindah fasilitas pengobatan tanpa harus mengulang pemeriksaan riwayat penyakit dari awal.",
            "Dengan persetujuan pasien, dokter di fasilitas rujukan dapat langsung membaca riwayat alergi obat, catatan imunisasi, serta hasil foto radiologi sebelumnya. Efisiensi proses administrasi medis tersebut mempercepat penanganan pasien di instalasi gawat darurat.",
            "Kementerian Kesehatan menegaskan keamanan dan kerahasiaan data pasien dilindungi oleh standar enkripsi serta regulasi perlindungan data pribadi yang ketat. Akses terhadap berkas medis hanya diberikan kepada tenaga kesehatan yang berwenang menangani pasien bersangkutan.",
            "Dari sisi manajemen rumah sakit, digitalisasi rekam medis memangkas penggunaan kertas serta menghemat ruang penyimpanan arsip fisik secara drastis. Analisis data penyakit berskala nasional juga membantu pemerintah merancang kebijakan pencegahan wabah lebih tepat sasaran.",
            "Para pengelola teknologi informasi rumah sakit daerah memperoleh pendampingan teknis agar proses migrasi sistem berjalan mulus tanpa mengganggu layanan rawat jalan harian.",
        ],
    ),
    (
        "kesehatan_kesehatan_mental_kerja",
        "Perusahaan Mulai Sediakan Layanan Konseling Kesehatan Mental bagi Karyawan",
        [
            "Semakin banyak perusahaan di sektor keuangan dan teknologi menyediakan program bantuan konseling psikologis gratis bagi karyawan guna mencegah kelelahan mental di tempat kerja. Kebijakan kesejahteraan pegawai ini terbukti menurunkan tingkat absensi serta meningkatkan produktivitas tim secara keseluruhan.",
            "Psikolog industri menyarankan manajemen perusahaan mengatur beban kerja secara wajar dan menghormati waktu istirahat di luar jam kantor. Kesadaran publik terhadap pentingnya menjaga keseimbangan kesehatan jiwa dan raga terus meningkat di kalangan pekerja muda.",
        ],
    ),
    (
        "kesehatan_kualitas_udara_pernapasan",
        "Dinas Kesehatan Pantau Lonjakan Kasus Infeksi Pernapasan Akibat Polusi Udara",
        [
            "Dinas Kesehatan di wilayah aglomerasi perkotaan meningkatkan kesiapsiagaan klinik layanan pernapasan menyusul fluktuasi indeks kualitas udara pada musim kemarau. Kelompok rentan seperti anak-anak, lanjut usia, dan penderita asma disarankan mengenakan masker saat beraktivitas di luar ruangan pada pagi dan sore hari.",
            "Pemerintah daerah berkolaborasi dengan dinas lingkungan hidup memperketat uji emisi kendaraan bermotor serta memperluas pemantauan partikel debu halus menggunakan sensor udara digital. Data kualitas udara real-time dipublikasikan setiap jam agar warga dapat merencanakan aktivitas olahraga luar ruang secara aman.",
            "Selain langkah pencegahan jangka pendek, penguatan transportasi umum berbasis listrik menjadi solusi kebijakan jangka panjang untuk menekan sumber emisi perkotaan. Para dokter paru mengingatkan pentingnya menjaga ventilasi bersih dan memperbanyak ruang terbuka hijau di permukiman padat.",
        ],
    ),
    (
        "kesehatan_ai_deteksi_radiologi",
        "Rumah Sakit Rujukan Uji Coba Kecerdasan Buatan untuk Analisis Foto Rontgen",
        [
            "Sebuah rumah sakit rujukan nasional mulai menguji coba perangkat lunak kecerdasan buatan untuk membantu dokter radiologi mendeteksi tanda awal tuberkulosis dan kelainan paru pada foto rontgen dada. Teknologi pemindaian otomatis ini mampu menandai area mencurigakan dalam hitungan detik sehingga mempercepat antrean pembacaan hasil pemeriksaan.",
            "Kepala instalasi radiologi menegaskan bahwa sistem kecerdasan buatan berperan sebagai alat bantu skrining awal, bukan pengganti keputusan klinis dokter spesialis. Akurasi algoritma terus dilatih menggunakan ribuan citra medis pasien Indonesia yang telah dianonimkan sesuai etika riset.",
            "Penerapan teknologi medis serupa diharapkan dapat segera diperluas ke rumah sakit daerah yang masih kekurangan tenaga dokter radiologi. Kolaborasi antara ilmuwan komputer dan praktisi kesehatan membuka peluang pemerataan layanan diagnosis berkualitas tinggi.",
        ],
    ),
    (
        "kesehatan_alat_medis_lokal",
        "Industri Alat Kesehatan Dalam Negeri Tingkatkan Produksi Perangkat Diagnostik",
        [
            "Produsen alat kesehatan nasional berhasil meningkatkan kapasitas produksi perangkat ultrasonografi portabel, alat ukur tekanan darah digital, serta reagen laboratorium diagnostik. Kebijakan pemerintah memprioritaskan pembelian produk dalam negeri dalam katalog pengadaan rumah sakit memacu pertumbuhan investasi sektor manufaktur medis.",
            "Kementerian Perindustrian bekerja sama dengan lembaga uji standar guna memastikan seluruh perangkat kesehatan lokal memenuhi syarat mutu klinis internasional. Kemandirian produksi alat medis diharapkan mengurangi ketergantungan impor sekaligus menekan biaya operasional layanan kesehatan masyarakat.",
        ],
    ),
    (
        "kesehatan_donor_darah_digital",
        "Aplikasi Stok Darah Terpadu Permudah Pencarian Donor Saat Kondisi Darurat",
        [
            "Palang Merah daerah meluncurkan pembaruan aplikasi pemantau stok darah real-time yang terhubung langsung dengan unit transfusi di puluhan rumah sakit. Pasien dan keluarga kini dapat memantau ketersediaan golongan darah tertentu sekaligus menerima notifikasi jadwal kegiatan donor darah terdekat secara cepat.",
        ],
    ),
    (
        "kesehatan_keselamatan_pangan_sekolah",
        "Badan Pengawas Pangan Perketat Pengawasan Jajanan Sehat di Lingkungan Sekolah",
        [
            "Badan Pengawas Obat dan Makanan bersama dinas pendidikan daerah menggelar inspeksi berkala terhadap kantin serta pedagang jajanan di sekitar sekolah dasar dan menengah. Pemeriksaan dilakukan untuk memastikan makanan anak bebas dari bahan pewarna tekstil, pengawet berbahaya, serta kontaminasi bakteri.",
            "Selain pengujian sampel laboratorium keliling, petugas memberikan edukasi keamanan pangan kepada pengelola kantin sekolah mengenai kebersihan air dan pengolahan bahan segar. Sekolah yang memenuhi standar higienis memperoleh sertifikat bintang keamanan pangan sebagai motivasi bagi pengelola lain.",
            "Orang tua siswa diajak membiasakan anak membawa bekal bergizi seimbang dari rumah serta membaca label informasi nilai gizi pada kemasan makanan ringan. Kebiasaan makan sehat sejak usia sekolah merupakan investasi jangka panjang untuk mencegah penyakit degeneratif di masa dewasa.",
            "Pemerintah daerah juga mendorong integrasi materi literasi gizi dan olahraga ringan ke dalam kegiatan rutin mingguan sekolah. Lingkungan belajar yang sehat membantu meningkatkan konsentrasi belajar serta daya tahan tubuh siswa sepanjang tahun ajaran.",
        ],
    ),
]


def build_documents() -> Dict[str, int]:
    """Generate 60 documents evenly split across TXT (20), DOCX (20), and PDF (20)."""
    os.makedirs(DOCUMENTS_DIR, exist_ok=True)
    extensions = (".txt", ".docx", ".pdf")
    counts = {".txt": 0, ".docx": 0, ".pdf": 0}

    for idx, (slug, title, paragraphs) in enumerate(ARTICLES, start=1):
        ext = extensions[(idx - 1) % 3]
        filename = f"berita_{idx:02d}_{slug}{ext}"
        filepath = os.path.join(DOCUMENTS_DIR, filename)
        full_text = title + "\n\n" + "\n\n".join(paragraphs)

        if ext == ".txt":
            with open(filepath, "w", encoding="utf-8") as handle:
                handle.write(full_text + "\n")
        elif ext == ".docx":
            doc = docx.Document()
            doc.add_heading(title, level=1)
            for para in paragraphs:
                doc.add_paragraph(para)
            doc.save(filepath)
        elif ext == ".pdf":
            pdf = FPDF()
            pdf.set_auto_page_break(auto=True, margin=15)
            pdf.add_page()
            pdf.set_font("Helvetica", style="B", size=13)
            pdf.multi_cell(0, 7, title)
            pdf.ln(3)
            pdf.set_font("Helvetica", size=11)
            for para in paragraphs:
                pdf.multi_cell(0, 6, para)
                pdf.ln(2)
            pdf.output(filepath)

        counts[ext] += 1

    return counts


if __name__ == "__main__":
    result = build_documents()
    print(f"Generated {sum(result.values())} documents in {DOCUMENTS_DIR}: {result}")
