// The privacy notice text, in English and Bahasa Malaysia (14 Oct). Malaysia's PDPA 2010 s.7: the notice must say what
// is processed, the purposes, the source, the right of access and correction and how to make enquiries or complaints,
// the classes of third parties, the choices for limiting processing, which data is obligatory and what happens if it
// isn't given; in the national language and English (references.md "Privacy notice"). Facts: docs/data_flow.md.
// The Bahasa Malaysia text is a draft translation to be proofread before release.

const IN_SHORT = {
  en: {
    title: 'In short',
    lines: [
      ['We collect', 'your account details, academic record and projects, and contact details if you add them.'],
      ['We use them', 'to match your skills to jobs and explain your skill gaps.'],
      ['Employers see', 'your profile only when you apply or choose to be visible; your contact details only if they shortlist you.'],
      ['Our AI provider', '(Groq, United States) reads the text of your projects and chats to find skills and answer you.'],
      ['You can', 'see, correct, download or delete your data at any time.'],
    ],
  },
  ms: {
    title: 'Secara ringkas',
    lines: [
      ['Kami mengumpul', 'butiran akaun, rekod akademik dan projek anda, serta butiran hubungan jika anda menambahnya.'],
      ['Kami menggunakannya', 'untuk memadankan kemahiran anda dengan pekerjaan dan menerangkan jurang kemahiran anda.'],
      ['Majikan melihat', 'profil anda hanya apabila anda memohon atau memilih untuk kelihatan; butiran hubungan anda hanya jika mereka menyenarai pendek anda.'],
      ['Pembekal AI kami', '(Groq, Amerika Syarikat) membaca teks projek dan perbualan anda untuk mengenal pasti kemahiran dan menjawab anda.'],
      ['Anda boleh', 'melihat, membetulkan, memuat turun atau memadam data anda pada bila-bila masa.'],
    ],
  },
}

// The table in section 2: [what, required or optional, why]
const DATA_TABLE = {
  en: {
    head: ['Information', 'Required?', 'Why we need it'],
    rows: [
      ['Name, username, email, password', 'Required', 'To create and secure your account'],
      ['Programme and intake (students)', 'Required', 'To list the modules you take'],
      ['Module grades', 'Optional', 'Show how strong the evidence for a skill is'],
      ['Projects, certifications, awards', 'Optional', 'Find skills beyond your modules'],
      ['Phone, city, available from', 'Optional', 'Let a shortlisting employer contact you'],
      ['Career goal', 'Optional', 'Focus your Dashboard on one kind of job'],
      ['Company name (employers)', 'Required', 'So the career office can approve the account'],
    ],
    note: 'Without the required information an account cannot be created. Leaving out optional information means SkillMap finds fewer of your skills and fewer matching jobs.',
  },
  ms: {
    head: ['Maklumat', 'Wajib?', 'Mengapa kami memerlukannya'],
    rows: [
      ['Nama, nama pengguna, e-mel, kata laluan', 'Wajib', 'Untuk mencipta dan melindungi akaun anda'],
      ['Program dan pengambilan (pelajar)', 'Wajib', 'Untuk menyenaraikan modul yang anda ambil'],
      ['Gred modul', 'Pilihan', 'Menunjukkan kekuatan bukti bagi sesuatu kemahiran'],
      ['Projek, pensijilan, anugerah', 'Pilihan', 'Mengenal pasti kemahiran selain daripada modul anda'],
      ['Telefon, bandar, tersedia mulai', 'Pilihan', 'Membolehkan majikan yang menyenarai pendek anda menghubungi anda'],
      ['Matlamat kerjaya', 'Pilihan', 'Memfokuskan Papan Pemuka anda pada satu jenis pekerjaan'],
      ['Nama syarikat (majikan)', 'Wajib', 'Supaya pejabat kerjaya boleh meluluskan akaun'],
    ],
    note: 'Tanpa maklumat wajib, akaun tidak boleh dicipta. Jika maklumat pilihan tidak diberikan, SkillMap akan menemui lebih sedikit kemahiran anda dan lebih sedikit pekerjaan yang sepadan.',
  },
}

// Sections: [id, title, bullet points]. Section 2 also shows DATA_TABLE.
const SECTIONS = {
  en: [
    ['who', 'Who we are and how to contact us', [
      'SkillMap is a career platform that maps a student\'s academic record and projects to the skills employers ask for.',
      'The **university\'s career office** runs SkillMap and is responsible for your personal data. It also approves employer accounts.',
      'For any question about your personal data, email the career office at {contact}.',
    ]],
    ['collect', 'What we collect and where it comes from', [
      'Almost everything comes **from you**: what you type at sign-up and in My Profile.',
      'Module names and descriptions come **from the university**; skills in them are found by our AI and checked by the career office.',
      'If you import a GitHub repository, we read that **public** repository only.',
      'If you **connect your GitHub account**, we keep its username to show employers which repositories are yours. SkillMap only reads public information and does not keep GitHub\'s access key.',
      'We also keep your **applications and their progress**, invitations to apply, your **AI Assistant conversations**, and security records (failed sign-ins, one-time codes that expire).',
      'When our AI suggests skills for your project, we keep **what it suggested and which skills you kept**, to measure and improve how accurate it is. The project text itself is not copied.',
      'We **do not ask** for your identity card number, date of birth, gender, race, religion or a photograph.',
    ]],
    ['why', 'Why we use it', [
      'To identify your skills, **match them to jobs**, explain which skills you have and which are missing, and suggest how to learn them.',
      'To let you **apply** for jobs posted on SkillMap and follow the progress of your applications.',
      'To keep your account **secure**.',
    ]],
    ['share', 'Who we share it with', [
      '**Employers:** your profile and skill match when you apply for one of their jobs, or when you are visible and fit one of their jobs. Your grades only if you allow it. Your **email, phone, city and availability only after they shortlist you**.',
      '**Other students:** never your profile; only anonymous totals for a job, such as how many people applied.',
      '**The career office:** accounts, to approve employers and handle misuse.',
      '**Service providers:** our AI provider (Groq) and our email service, only to run SkillMap.',
    ]],
    ['abroad', 'Information sent outside Malaysia', [
      'The text of your projects, certifications, awards and AI Assistant messages is sent to **Groq in the United States** to identify skills and answer you. Groq does not keep it by default, but may keep it for **up to 30 days** to investigate errors or abuse.',
      'Job advertisements, which contain no student data, are also read by Groq and formatted by Gemini.',
    ]],
    ['keep', 'How long we keep it', [
      'Your data is kept **while your account exists**.',
      'An AI Assistant conversation is deleted automatically **18 months after its last message**, and a record of skills suggested for your project **18 months after it was made**.',
      'When you **delete your account**, your profile, grades, projects, certifications, awards, applications, invitations, AI Assistant conversations, the records of skills suggested for your projects and your connected GitHub accounts are deleted.',
      'One-time codes are deleted once used or expired.',
    ]],
    ['choices', 'Your choices', [
      'Leave optional information out, or remove it at any time.',
      'Turn **"Visible to employers"** off, and **"Show grades"** off, in My Profile.',
      'Delete single projects, certificates, awards or AI Assistant conversations.',
    ]],
    ['rights', 'Your rights', [
      '**See and correct** your information in My Profile and Account settings.',
      '**Download** a copy of everything SkillMap holds about you: Account settings → Download my data.',
      '**Delete** your account and its data: Account settings → Delete account.',
    ]],
    ['complain', 'How to complain', [
      'Email the **career office** first at {contact}; they will reply and correct any mistake.',
      'If you are not satisfied, you may complain to the **Personal Data Protection Commissioner** of Malaysia.',
    ]],
  ],
  ms: [
    ['who', 'Siapa kami dan cara menghubungi kami', [
      'SkillMap ialah platform kerjaya yang memetakan rekod akademik dan projek pelajar kepada kemahiran yang diperlukan oleh majikan.',
      '**Pejabat kerjaya universiti** mengendalikan SkillMap dan bertanggungjawab ke atas data peribadi anda. Ia juga meluluskan akaun majikan.',
      'Untuk sebarang pertanyaan tentang data peribadi anda, e-mel pejabat kerjaya di {contact}.',
    ]],
    ['collect', 'Apa yang kami kumpul dan dari mana', [
      'Hampir semua maklumat datang **daripada anda**: apa yang anda taip semasa mendaftar dan dalam Profil Saya.',
      'Nama dan penerangan modul datang **daripada universiti**; kemahiran di dalamnya dikenal pasti oleh AI kami dan disemak oleh pejabat kerjaya.',
      'Jika anda mengimport repositori GitHub, kami hanya membaca repositori **awam** tersebut.',
      'Jika anda **menyambungkan akaun GitHub anda**, kami menyimpan nama penggunanya untuk menunjukkan kepada majikan repositori yang merupakan milik anda. SkillMap hanya membaca maklumat awam dan tidak menyimpan kunci akses GitHub.',
      'Kami juga menyimpan **permohonan anda dan kemajuannya**, jemputan untuk memohon, **perbualan Pembantu AI** anda, dan rekod keselamatan (log masuk yang gagal, kod sekali guna yang tamat tempoh).',
      'Apabila AI kami mencadangkan kemahiran untuk projek anda, kami menyimpan **apa yang dicadangkan dan kemahiran yang anda kekalkan**, untuk mengukur dan meningkatkan ketepatannya. Teks projek itu sendiri tidak disalin.',
      'Kami **tidak meminta** nombor kad pengenalan, tarikh lahir, jantina, kaum, agama atau gambar anda.',
    ]],
    ['why', 'Mengapa kami menggunakannya', [
      'Untuk mengenal pasti kemahiran anda, **memadankannya dengan pekerjaan**, menerangkan kemahiran yang anda ada dan yang kurang, serta mencadangkan cara mempelajarinya.',
      'Untuk membolehkan anda **memohon** pekerjaan yang disiarkan di SkillMap dan mengikuti kemajuan permohonan anda.',
      'Untuk memastikan akaun anda **selamat**.',
    ]],
    ['share', 'Dengan siapa kami berkongsi', [
      '**Majikan:** profil dan padanan kemahiran anda apabila anda memohon salah satu pekerjaan mereka, atau apabila anda kelihatan dan sesuai dengan salah satu pekerjaan mereka. Gred anda hanya jika anda membenarkannya. **E-mel, telefon, bandar dan tarikh tersedia anda hanya selepas mereka menyenarai pendek anda**.',
      '**Pelajar lain:** tidak sekali-kali melihat profil anda; hanya jumlah tanpa nama bagi sesuatu pekerjaan, seperti bilangan pemohon.',
      '**Pejabat kerjaya:** akaun, untuk meluluskan majikan dan menangani salah guna.',
      '**Penyedia perkhidmatan:** pembekal AI kami (Groq) dan perkhidmatan e-mel kami, hanya untuk mengendalikan SkillMap.',
    ]],
    ['abroad', 'Maklumat yang dihantar ke luar Malaysia', [
      'Teks projek, pensijilan, anugerah dan mesej Pembantu AI anda dihantar kepada **Groq di Amerika Syarikat** untuk mengenal pasti kemahiran dan menjawab anda. Groq tidak menyimpannya secara lalai, tetapi mungkin menyimpannya **sehingga 30 hari** untuk menyiasat ralat atau salah guna.',
      'Iklan pekerjaan, yang tidak mengandungi data pelajar, juga dibaca oleh Groq dan diformatkan oleh Gemini.',
    ]],
    ['keep', 'Berapa lama kami menyimpannya', [
      'Data anda disimpan **selagi akaun anda wujud**.',
      'Perbualan Pembantu AI dipadam secara automatik **18 bulan selepas mesej terakhirnya**, dan rekod kemahiran yang dicadangkan untuk projek anda **18 bulan selepas ia dibuat**.',
      'Apabila anda **memadam akaun**, profil, gred, projek, pensijilan, anugerah, permohonan, jemputan, perbualan Pembantu AI, rekod kemahiran yang dicadangkan untuk projek anda dan akaun GitHub yang disambungkan dipadam.',
      'Kod sekali guna dipadam sebaik sahaja digunakan atau tamat tempoh.',
    ]],
    ['choices', 'Pilihan anda', [
      'Tidak memberikan maklumat pilihan, atau membuangnya pada bila-bila masa.',
      'Matikan **"Kelihatan kepada majikan"** dan **"Tunjukkan gred"** dalam Profil Saya.',
      'Padam projek, sijil, anugerah atau perbualan Pembantu AI secara berasingan.',
    ]],
    ['rights', 'Hak anda', [
      '**Melihat dan membetulkan** maklumat anda dalam Profil Saya dan Tetapan Akaun.',
      '**Memuat turun** salinan semua yang disimpan oleh SkillMap tentang anda: Tetapan Akaun → Muat turun data saya.',
      '**Memadam** akaun anda dan datanya: Tetapan Akaun → Padam akaun.',
    ]],
    ['complain', 'Cara membuat aduan', [
      'E-mel **pejabat kerjaya** terlebih dahulu di {contact}; mereka akan menjawab dan membetulkan sebarang kesilapan.',
      'Jika anda tidak berpuas hati, anda boleh membuat aduan kepada **Pesuruhjaya Perlindungan Data Peribadi** Malaysia.',
    ]],
  ],
}

// 21 Oct 2026 version: work experience and activities, languages and an optional CGPA (references.md "What employers
// look for in graduates"). Made from the 14 Oct text by replacing the lines that changed, so the 14 Oct entry below
// keeps exactly what people agreed to then.
const revise = (sections, lang, swaps) => ({ ...sections, [lang]: sections[lang].map(([id, title, items]) =>
  [id, title, items.map(t => swaps.reduce((acc, [a, b]) => acc.replace(a, b), t))]) })
const DATA_TABLE_1021 = {
  en: { ...DATA_TABLE.en, rows: DATA_TABLE.en.rows.flatMap(r => r[0] === 'Projects, certifications, awards'
    ? [['Projects, work experience, activities, certifications, awards', 'Optional', 'Find skills beyond your modules'],
       ['Languages, CGPA', 'Optional', 'Show employers; CGPA only if you switch it on']] : [r]) },
  ms: { ...DATA_TABLE.ms, rows: DATA_TABLE.ms.rows.flatMap(r => r[0] === 'Projek, pensijilan, anugerah'
    ? [['Projek, pengalaman kerja, aktiviti, pensijilan, anugerah', 'Pilihan', 'Mengenal pasti kemahiran selain daripada modul anda'],
       ['Bahasa, PNGK', 'Pilihan', 'Ditunjukkan kepada majikan; PNGK hanya jika anda menghidupkannya']] : [r]) },
}
const SECTIONS_1021 = revise(revise(SECTIONS, 'en', [
  ['Your grades only if you allow it.', 'Your grades and CGPA only if you allow it.'],
  ['The text of your projects, certifications, awards', 'The text of your projects, work experience, activities, certifications, awards'],
  ['your profile, grades, projects, certifications, awards,', 'your profile, grades, projects, work experience, activities, certifications, awards,'],
  ['Turn **"Visible to employers"** off, and **"Show grades"** off, in My Profile.', 'Turn **"Visible to employers"**, **"Show my CGPA"** and **"Show my module grades"** off in Profile & privacy.'],
  ['Delete single projects, certificates, awards', 'Delete single projects, experience, certificates, awards'],
]), 'ms', [
  ['Gred anda hanya jika anda membenarkannya.', 'Gred dan PNGK anda hanya jika anda membenarkannya.'],
  ['Teks projek, pensijilan, anugerah', 'Teks projek, pengalaman kerja, aktiviti, pensijilan, anugerah'],
  ['profil, gred, projek, pensijilan, anugerah,', 'profil, gred, projek, pengalaman kerja, aktiviti, pensijilan, anugerah,'],
  ['Matikan **"Kelihatan kepada majikan"** dan **"Tunjukkan gred"** dalam Profil Saya.', 'Matikan **"Kelihatan kepada majikan"**, **"Tunjukkan PNGK"** dan **"Tunjukkan gred modul"** dalam Profil & privasi.'],
  ['Padam projek, sijil, anugerah', 'Padam projek, pengalaman, sijil, anugerah'],
])

// 27 Nov 2026 version (deployment): where SkillMap's data is kept (Google Cloud, Singapore), the email service (Brevo,
// France), the SSM number and optional website employers give (20 Nov), and the internet (IP) address kept for usage
// limits. Made from the 21 Oct text the same way, so the 21 Oct entry below keeps exactly what people agreed to then.
const addItems = (sections, lang, id, items, first) => ({ ...sections, [lang]: sections[lang].map(([sid, title, list]) =>
  sid === id ? [sid, title, first ? [...items, ...list] : [...list, ...items]] : [sid, title, list]) })
const employerRows = {
  en: [['Company name and SSM registration number (employers)', 'Required', 'So the career office can check and approve the company'],
       ['Company website (employers)', 'Optional', 'Helps the career office check the company']],
  ms: [['Nama syarikat dan nombor pendaftaran SSM (majikan)', 'Wajib', 'Supaya pejabat kerjaya boleh menyemak dan meluluskan syarikat'],
       ['Laman web syarikat (majikan)', 'Pilihan', 'Membantu pejabat kerjaya menyemak syarikat']],
}
const DATA_TABLE_1127 = {
  en: { ...DATA_TABLE_1021.en, rows: DATA_TABLE_1021.en.rows.flatMap(r => r[0] === 'Company name (employers)' ? employerRows.en : [r]) },
  ms: { ...DATA_TABLE_1021.ms, rows: DATA_TABLE_1021.ms.rows.flatMap(r => r[0] === 'Nama syarikat (majikan)' ? employerRows.ms : [r]) },
}
const IN_SHORT_1127 = {
  en: { ...IN_SHORT.en, lines: [...IN_SHORT.en.lines.slice(0, 4),
    ['Your data is kept', 'on Google Cloud servers in Singapore; emails are sent through Brevo (France).'], IN_SHORT.en.lines[4]] },
  ms: { ...IN_SHORT.ms, lines: [...IN_SHORT.ms.lines.slice(0, 4),
    ['Data anda disimpan', 'pada pelayan Google Cloud di Singapura; e-mel dihantar melalui Brevo (Perancis).'], IN_SHORT.ms.lines[4]] },
}
let SECTIONS_1127 = revise(revise(SECTIONS_1021, 'en', [
  ['and security records (failed sign-ins, one-time codes that expire).',
   'and security records (failed sign-ins, one-time codes that expire, and your internet (IP) address, used to limit how often sign-up, sign-in and password resets can be tried).'],
  ['**Service providers:** our AI provider (Groq) and our email service, only to run SkillMap.',
   '**Service providers**, only to run SkillMap: **Google Cloud** (hosts SkillMap and stores its data), our AI providers (**Groq**, and **Gemini** for job advertisements) and our email service (**Brevo**, which sends sign-up codes and account emails).'],
]), 'ms', [
  ['dan rekod keselamatan (log masuk yang gagal, kod sekali guna yang tamat tempoh).',
   'dan rekod keselamatan (log masuk yang gagal, kod sekali guna yang tamat tempoh, dan alamat internet (IP) anda, untuk mengehadkan kekerapan cubaan mendaftar, log masuk dan menetapkan semula kata laluan).'],
  ['**Penyedia perkhidmatan:** pembekal AI kami (Groq) dan perkhidmatan e-mel kami, hanya untuk mengendalikan SkillMap.',
   '**Penyedia perkhidmatan**, hanya untuk mengendalikan SkillMap: **Google Cloud** (menempatkan SkillMap dan menyimpan datanya), pembekal AI kami (**Groq**, dan **Gemini** untuk iklan pekerjaan) dan perkhidmatan e-mel kami (**Brevo**, yang menghantar kod pendaftaran dan e-mel akaun).'],
])
SECTIONS_1127 = addItems(SECTIONS_1127, 'en', 'abroad', [
  'SkillMap and all its data are stored on **Google Cloud servers in Singapore**. Connections to SkillMap are encrypted (HTTPS).',
  'Emails (your name, your email address and the message, such as a one-time code) are sent through **Brevo**, an email service in the **European Union (France)**.',
], true)
SECTIONS_1127 = addItems(SECTIONS_1127, 'ms', 'abroad', [
  'SkillMap dan semua datanya disimpan pada **pelayan Google Cloud di Singapura**. Sambungan ke SkillMap disulitkan (HTTPS).',
  'E-mel (nama anda, alamat e-mel anda dan mesejnya, seperti kod sekali guna) dihantar melalui **Brevo**, perkhidmatan e-mel di **Kesatuan Eropah (Perancis)**.',
], true)
SECTIONS_1127 = addItems(SECTIONS_1127, 'en', 'keep', [
  'Counts of requests per internet (IP) address are deleted automatically after two days; a failed sign-in record is deleted when you next sign in, reset your password or delete your account.',
])
SECTIONS_1127 = addItems(SECTIONS_1127, 'ms', 'keep', [
  'Kiraan permintaan bagi setiap alamat internet (IP) dipadam secara automatik selepas dua hari; rekod log masuk yang gagal dipadam apabila anda log masuk semula, menetapkan semula kata laluan atau memadam akaun anda.',
])

// 30 Nov 2026 version (audit): the notice offered every role "Account settings -> Delete account", but only students
// have it; employers ask the career office, which removes their details (admin.py delete_employer). And the security
// records' retention now matches the daily tidy (auth.py delete_old_codes): failed sign-ins after a day.
const SECTIONS_1130 = revise(revise(SECTIONS_1127, 'en', [
  ['**Delete** your account and its data: Account settings → Delete account.',
   '**Delete** your account and its data. **Students:** Account settings → Delete account. **Employers:** email the career office at {contact}; they remove your name, email, website and SSM number and close your open jobs. Your company name stays on past job ads and on students’ application records, so their history still makes sense.'],
  ['a failed sign-in record is deleted when you next sign in, reset your password or delete your account.',
   'a failed sign-in record is deleted after one day, or sooner when you sign in, reset your password or delete your account. Your AI usage counts are deleted with your account.'],
]), 'ms', [
  ['**Memadam** akaun anda dan datanya: Tetapan Akaun → Padam akaun.',
   '**Memadam** akaun anda dan datanya. **Pelajar:** Tetapan Akaun → Padam akaun. **Majikan:** e-mel pejabat kerjaya di {contact}; mereka akan membuang nama, e-mel, laman web dan nombor SSM anda serta menutup kerja anda yang masih dibuka. Nama syarikat anda kekal pada iklan kerja lama dan rekod permohonan pelajar, supaya sejarah mereka masih jelas.'],
  ['rekod log masuk yang gagal dipadam apabila anda log masuk semula, menetapkan semula kata laluan atau memadam akaun anda.',
   'rekod log masuk yang gagal dipadam selepas satu hari, atau lebih awal apabila anda log masuk, menetapkan semula kata laluan atau memadam akaun anda. Kiraan penggunaan AI anda dipadam bersama akaun anda.'],
])

// 5 Dec 2026 version (her review: the server's request log): the backend and nginx write one line per request, with the
// visitor's internet (IP) address, to the server's container log (docker-compose.prod.yml caps it at 3 files of 10 MB,
// oldest lines overwritten). The notice said IP addresses were kept only for the usage limits, so it now says so.
let SECTIONS_1205 = revise(SECTIONS_1130, 'en', [
  ['used to limit how often sign-up, sign-in and password resets can be tried).',
   'used to limit how often sign-up, sign-in and password resets can be tried), and a short **technical log of requests** to SkillMap\'s server (the time, the page or action asked for, and the internet (IP) address it came from).'],
])
SECTIONS_1205 = revise(SECTIONS_1205, 'ms', [
  ['untuk mengehadkan kekerapan cubaan mendaftar, log masuk dan menetapkan semula kata laluan).',
   'untuk mengehadkan kekerapan cubaan mendaftar, log masuk dan menetapkan semula kata laluan), dan **log teknikal permintaan** yang ringkas kepada pelayan SkillMap (masa, halaman atau tindakan yang diminta, dan alamat internet (IP) asalnya).'],
])
SECTIONS_1205 = addItems(SECTIONS_1205, 'en', 'keep', [
  'The technical log of requests is used only to keep SkillMap secure and to find and fix faults. It has a fixed size limit, so the oldest entries are overwritten by new ones.',
  // 5 Dec (audit: the sign-in token moved from the browser's storage to an httpOnly cookie)
  'SkillMap uses **one cookie**, only to keep you signed in. It is needed for the site to work, so it is not asked for separately; it holds a coded sign-in key, is not used for tracking or advertising, and ends when you sign out or your sign-in expires. Your browser also keeps a note of your account number, so the app knows someone is signed in.',
])
SECTIONS_1205 = addItems(SECTIONS_1205, 'ms', 'keep', [
  'Log teknikal permintaan digunakan hanya untuk memastikan SkillMap selamat dan untuk mencari serta membaiki kerosakan. Saiznya terhad, jadi entri paling lama ditulis ganti oleh entri baharu.',
  'SkillMap menggunakan **satu kuki**, hanya untuk mengekalkan log masuk anda. Kuki ini diperlukan supaya laman berfungsi, jadi kebenaran tidak diminta secara berasingan; ia menyimpan kunci log masuk berkod, tidak digunakan untuk penjejakan atau pengiklanan, dan tamat apabila anda log keluar atau log masuk anda tamat tempoh. Pelayar anda juga menyimpan nota nombor akaun anda, supaya aplikasi tahu seseorang telah log masuk.',
])

// Every version of the notice, newest first (14 Oct, her question: are old versions kept and can they be seen?).
// A change adds a new entry on top with a short summary of what changed; older entries keep their own text, so
// /privacy?version=<date> still shows exactly what someone agreed to. users.privacy_version stores the date of the
// version a person accepted; backend/app/routers/auth.py PRIVACY_VERSION must equal VERSIONS[0].date (a test checks).
export const VERSIONS = [
  {
    date: '2026-12-05',
    label: { en: '5 December 2026', ms: '5 Disember 2026' },
    short: 'the server\'s technical log of requests, and the sign-in cookie.',
    changes: { en: 'The notice now says that SkillMap\'s server keeps a short technical log of requests (the time, the page or action asked for, and the internet (IP) address), used only for security and fixing faults; the oldest entries are overwritten. It also says that SkillMap uses one cookie, only to keep you signed in.',
               ms: 'Notis ini kini menyatakan bahawa pelayan SkillMap menyimpan log teknikal permintaan yang ringkas (masa, halaman atau tindakan yang diminta, dan alamat internet (IP)), yang digunakan hanya untuk keselamatan dan membaiki kerosakan; entri paling lama ditulis ganti. Ia juga menyatakan bahawa SkillMap menggunakan satu kuki, hanya untuk mengekalkan log masuk anda.' },
    text: { inShort: IN_SHORT_1127, table: DATA_TABLE_1127, sections: SECTIONS_1205 },
  },
  {
    date: '2026-11-30',
    label: { en: '30 November 2026', ms: '30 November 2026' },
    short: 'deleting an employer account, and how long sign-in records are kept.',
    changes: { en: 'Employers now delete their account by asking the career office, which removes their personal details; students still delete theirs in Account settings. Failed sign-in records are now deleted after one day.',
               ms: 'Majikan kini memadam akaun mereka dengan meminta pejabat kerjaya, yang akan membuang butiran peribadi mereka; pelajar masih memadam akaun sendiri dalam Tetapan Akaun. Rekod log masuk yang gagal kini dipadam selepas satu hari.' },
    text: { inShort: IN_SHORT_1127, table: DATA_TABLE_1127, sections: SECTIONS_1130 },
  },
  {
    date: '2026-11-27',
    label: { en: '27 November 2026', ms: '27 November 2026' },
    short: 'where your data is kept and our email service.',
    changes: { en: 'SkillMap now runs on Google Cloud servers in Singapore, and emails are sent through Brevo (France). Employers also give an SSM number and, optionally, a website. Your internet (IP) address is kept briefly to limit repeated sign-up and sign-in attempts.',
               ms: 'SkillMap kini beroperasi pada pelayan Google Cloud di Singapura, dan e-mel dihantar melalui Brevo (Perancis). Majikan juga memberikan nombor SSM dan, secara pilihan, laman web. Alamat internet (IP) anda disimpan seketika untuk mengehadkan cubaan mendaftar dan log masuk yang berulang.' },
    text: { inShort: IN_SHORT_1127, table: DATA_TABLE_1127, sections: SECTIONS_1127 },
  },
  {
    date: '2026-10-21',
    label: { en: '21 October 2026', ms: '21 Oktober 2026' },
    short: 'work experience, languages and CGPA.',
    changes: { en: 'Added work experience, activities, languages and an optional CGPA (shown to employers only if you switch it on).',
               ms: 'Ditambah pengalaman kerja, aktiviti, bahasa dan PNGK pilihan (ditunjukkan kepada majikan hanya jika anda menghidupkannya).' },
    note: { en: "All of these are optional. If you'd rather not share them, just leave them empty." },
    text: { inShort: IN_SHORT, table: DATA_TABLE_1021, sections: SECTIONS_1021 },
  },
  {
    date: '2026-10-14',
    label: { en: '14 October 2026', ms: '14 Oktober 2026' },
    changes: { en: 'First version.', ms: 'Versi pertama.' },
    text: { inShort: IN_SHORT, table: DATA_TABLE, sections: SECTIONS },
  },
]
