# Bot admini uchun qo'llanma

Bu qo'llanmada botni ishga tushirgandan keyin nimalarni sozlash kerakligi va har kuni bot bilan qanday ishlash tushuntirilgan.

---

## Bot nima qiladi

Userlar botga kirib, avval kanalingizga obuna bo'lishadi. Keyin quyidagi bo'limlarni ko'rishadi:

| Bo'lim | Nima bo'ladi |
|---|---|
| 🎧 **Listening Marafon** | User Day 1 ni bir marta bepul sinab ko'radi. Sotib olsa, yopiq marafon kanaliga qo'shiladi. |
| 📘 **Speaking Grammar Book** | User kitobni sotib oladi yoki 10 ta do'stini taklif qilib bepul oladi. |
| 🎁 **Maxsus taklif** | Marafon va kitob birga, bitta narxda. |
| 🌐 **Saytlar** | Ikkita sayt uchun havola tugmalari. |

To'lov qo'lda tekshiriladi: user kartangizga pul o'tkazib chek yuboradi, siz botda **tasdiqlaysiz** yoki **rad etasiz**.

Bot yuborgan kontentni (video, PDF, kitob) userlar **forward qila olmaydi, saqlay olmaydi va nusxa ko'chira olmaydi**.

---

## 1. Admin panelni ochish

Botga `/start` yozing. Pastda **«🛠 Admin panel»** tugmasi paydo bo'ladi. Shundan keyin u doim o'sha joyda turadi.

Tugmani bossangiz, admin menyusi ochiladi:

```
🧾 Kutilayotgan cheklar
📦 Mahsulotlar        📢 Kanallar
💳 Karta ma'lumotlari  🎁 Bepul sinov (Day 1)
🌐 Saytlar            👥 Referral maqsadi
📊 Statistika         📁 Userlar (Excel)
```

> 💡 Biror qiymat kiritayotganda fikringizdan qaytsangiz, **«❌ Bekor qilish»** yoki **«🛠 Admin panel»** tugmasini bosing.

---

## 2. Birinchi sozlash (bir marta qilinadi)

Quyidagi qadamlarni **tartib bilan** bajaring.

### ✅ 2.1. Botni ikkala kanalga admin qilish

Sizda ikkita kanal bor:
- **Majburiy kanal**: asosiy kanalingiz. Botga kirgan har bir user shu kanalga obuna bo'lishi shart. Referral uchun do'stlar ham shu kanalga qo'shilgan bo'lishi kerak.
- **Marafon kanali**: yopiq kanal. Bu yerga faqat marafonni sotib olganlar kiradi.

Har bir kanal uchun quyidagilarni bajaring:

1. Kanalni oching, uning nomiga bosing va **Administratorlar** → **Admin qo'shish** ni tanlang.
2. Qidiruvga bot nomini yozing va botni tanlang.
3. Botga albatta **«Havola orqali foydalanuvchi qo'shish» / «Invite users via link»** huquqini bering. Boshqa huquqlar shart emas.
4. Saqlang.

> ⚠️ Bot kanalda admin bo'lmasa, obunani tekshira olmaydi va marafon uchun link yarata olmaydi.

### ✅ 2.2. Kanallarni botga ulash

**🛠 Admin panel → 📢 Kanallar**

1. **«📢 Majburiy kanal»** ni bosing.
2. Majburiy kanalingizdan **istalgan bitta postni** botga **forward** qiling.
3. Bot kanalni tekshiradi va «saqlandi» deb javob beradi.
4. Xuddi shunday **«🎧 Marafon kanal»** ni bosib, marafon kanalidan bitta post forward qiling.

Agar marafon kanalida forward taqiqlangan bo'lsa, post o'rniga kanal ID'sini (`-100...` bilan boshlanadi) yoki `@username` ini yuboring.

> 💡 Marafon kanali bitta va doim o'sha kanal bo'lib qoladi. Kanal nomini (masalan, oy nomini) o'zgartirsangiz, botda qayta ulash shart emas. Marafonni bir marta sotib olgan user istalgan vaqtda shu kanalga kira oladi.

### ✅ 2.3. Karta ma'lumotlari

**🛠 Admin panel → 💳 Karta ma'lumotlari → ✏️ O'zgartirish**

Userga to'lov paytida ko'rsatiladigan matnni yuboring, masalan:

```
💳 8600 1234 5678 9012
👤 Ism Familiya
```

> ⚠️ Karta ma'lumotlari kiritilmaguncha userlar hech narsa sotib ola olmaydi.

### ✅ 2.4. Mahsulotlar

**🛠 Admin panel → 📦 Mahsulotlar** → mahsulotni tanlang.

Uchta mahsulotning har birida quyidagilarni sozlang:

| Tugma | Nima qiladi |
|---|---|
| ✏️ **Tavsif** | User mahsulotni ochganda ko'radigan matn: kurs haqida, nimalar o'rganiladi, mundarija. **Qalin**, *kursiv* va havolalar saqlanadi. |
| 💰 **Narx** | Faqat raqam yuboring, masalan: `59000` |
| 🖼 **Rasmlar** | Muqova rasmlari, 1 tadan 10 tagacha. Fayl emas, **rasm** sifatida yuboring (albom qilib ham yuborsa bo'ladi), keyin **«💾 Saqlash»** ni bosing. Eski rasmlar almashtiriladi. |
| 🗑 **Rasmlarni o'chirish** | Barcha rasmlarni olib tashlaydi. |
| 👁 **User ko'rinishida** | Mahsulot userga qanday ko'rinishini ko'rsatadi. «⬅️ Orqaga» sizni admin sahifasiga qaytaradi. |

> 💡 **Rasm va tavsif qanday ko'rinadi:**
> - **1 ta rasm** bo'lsa: rasm, uning ostida tavsif va tugmalar, hammasi **bitta xabarda** chiqadi.
> - **Bir nechta rasm** bo'lsa: avval rasmlar albom bo'lib chiqadi, keyin tavsif va tugmalar alohida xabarda keladi. Telegram albomga tugma qo'shishga ruxsat bermaydi.
> - Telegram rasm ostiga ko'pi bilan **1024 belgi** qo'yishga ruxsat beradi. Tavsif bundan uzun bo'lsa, bot sizni ogohlantiradi va tavsif alohida xabarda chiqadi.

#### 📄 Kitob fayli (faqat Speaking Grammar Book uchun)

**📦 Mahsulotlar → 📘 Speaking Grammar Book → 📄 Kitob fayli**

1. Kitob faylini (PDF, DOCX va h.k.) botga yuboring. Bir nechta fayl ham yuborish mumkin.
2. Har bir fayldan keyin bot «✅ Qo'shildi» deb javob beradi.
3. Oxirida **«💾 Saqlash»** ni bosing.

User kitobni sotib olganda yoki 10 ta do'stini taklif qilganda bot aynan shu fayllarni yuboradi.

> ⚠️ Har safar «Kitob fayli» ni bosib saqlaganingizda **eski fayllar to'liq almashtiriladi**.

### ✅ 2.5. Bepul sinov (Day 1)

**🛠 Admin panel → 🎁 Bepul sinov (Day 1) → ✏️ Yangilash**

1. Day 1 videosini va PDF'ini botga yuboring yoki kanaldan forward qiling. Matn ham yuborish mumkin.
2. **«💾 Saqlash»** ni bosing.
3. **«👁 Ko'rish»** orqali userga qanday borishini tekshiring.

Har bir user Day 1 ni **faqat bir marta** oladi. Undan keyin unga marafonni sotib olish taklif qilinadi.

### ✅ 2.6. Saytlar

**🛠 Admin panel → 🌐 Saytlar** → 1-sayt yoki 2-sayt.

Quyidagi formatda yuboring:

```
IELTS Mocks Boost | https://sayt-manzili.com
```

- Faqat havola yuborsangiz, tugma nomi o'zgarmaydi.
- `-` yuborsangiz, tugma menyudan yashiriladi.

### ✅ 2.7. Referral maqsadi

**🛠 Admin panel → 👥 Referral maqsadi**

Kitobni bepul olish uchun nechta do'st taklif qilish kerakligi. Hozir **10**. Zarur bo'lsa, o'zgartiring.

### ✅ 2.8. Oxirgi tekshiruv

Boshqa akkauntdan (yoki do'stingizdan iltimos qilib) botga kiring va quyidagilarni sinab ko'ring:

- [ ] `/start` bosilganda kanalga obuna so'raladi
- [ ] Obunadan keyin menyu chiqadi
- [ ] Listening Marafon → bepul sinov → Day 1 keladi
- [ ] Sotib olishda karta ma'lumotlari ko'rinadi
- [ ] Chek yuborilganda u sizga keladi

---

## 3. Har kungi ishlar

### 🧾 To'lov cheklari

User chek yuborishi bilan bot sizga kartochka yuboradi:

```
🧾 Yangi to'lov #12
👤 Ali Valiyev (@ali)
🆔 123456789
📦 🎧 Listening Marafon
💰 59 000 so'm
[✅ Tasdiqlash] [❌ Rad etish]
```

1. Kartangizga shu summa haqiqatan tushganini tekshiring.
2. **✅ Tasdiqlash** bosilsa, bot o'zi:
   - **Marafon** uchun userga kanalga kirish linkini yuboradi;
   - **Kitob** uchun kitob faylini yuboradi;
   - **Maxsus taklif** uchun ikkalasini ham yuboradi.
3. **❌ Rad etish** bosilsa, userga «To'lovingiz rad etildi» degan xabar boradi va u qaytadan to'lov qilib, yangi chek yuborishi mumkin.

> 💡 Biror chekni o'tkazib yuborgan bo'lsangiz, **🧾 Kutilayotgan cheklar** tugmasi tekshirilmagan barcha cheklarni qaytadan yuboradi.
>
> 💡 Bitta chekni ikki marta tasdiqlab bo'lmaydi, shuning uchun xavotir olmang.

### ❓ Ustozga savollar

Kanalga obuna bo'lgan **har bir user** pastdagi «❓ Ustozga savol» tugmasi orqali sizga savol yuborishi mumkin (hech narsa sotib olishi shart emas): matn, rasm, ovozli xabar, dumaloq video xabar, video yoki fayl. Savol sizga kartochka bo'lib keladi:

```
❓ Ustozga savol #7
👤 Ali Valiyev (@ali)
━━━━━━━━━━━━
"Present perfect qachon ishlatiladi?"
[✍️ Javob berish]
```

Javob berishning **ikki usuli** bor:
1. **«✍️ Javob berish»** ni bosing va javobingizni yuboring.
2. Yoki kartochkaga oddiy **Reply** qiling (xabarni chapga suring).

Javob matn, ovozli xabar, rasm, video, xullas istalgan ko'rinishda bo'lishi mumkin. Javob berilgandan keyin kartochkadagi tugma «✅ Javob berilgan» ga o'zgaradi.

### 📊 Statistika

**🛠 Admin panel → 📊 Statistika** quyidagilarni ko'rsatadi:
- jami userlar soni va bugun qo'shilganlar;
- kim nimani olgani (to'lov yoki referral orqali);
- cheklar: kutilayotgan, tasdiqlangan (jami summa bilan) va rad etilgan;
- referrallar va savollar soni.

### 📁 Userlar ro'yxati

**🛠 Admin panel → 📁 Userlar (Excel)**

Bot sizga `.xlsx` fayl yuboradi. Unda ikkita varaq bor:

- **Userlar**: ID, username, ismi, qachon qo'shilgani, kim taklif qilgani, bepul sinovdan foydalanganmi, nechta do'st taklif qilgani, marafon va kitobni qanday olgani (to'lov yoki referral orqali) va **qachon olgani**.
- **To'lovlar**: har bir chek uchun raqami, user, mahsulot, summa, holati (kutilmoqda, tasdiqlangan yoki rad etilgan), chek yuborilgan va ko'rib chiqilgan vaqt.

Barcha vaqtlar Toshkent vaqtida ko'rsatiladi.

---

## 4. Bilish foydali

- **Marafon linki** bir martalik va 24 soat amal qiladi. Uni boshqalarga tarqatib bo'lmaydi. User linkni yo'qotib qo'ysa yoki muddati o'tib ketsa, botda **Listening Marafon → 🔗 Kanalga kirish linkini olish** orqali yangisini o'zi oladi. Sizga murojaat qilishi shart emas.
- **Referral qanday hisoblanadi:** do'st userning havolasi orqali botga **birinchi marta** kirishi va majburiy kanalga obuna bo'lishi kerak. Botda avval bo'lgan odamlar hisoblanmaydi. Kitob berilishidan oldin bot do'stlarning hali ham kanalda ekanini qayta tekshiradi.
- **Kitobni referral orqali olgan user** «Maxsus taklif» ni ochsa, unga faqat marafon alohida narxda taklif qilinadi.
- **Narx o'zgarsa,** yangi narx darhol hamma joyda ko'rinadi. Allaqachon yuborilgan cheklar eski narxda qoladi.
- **Majburiy obunani** vaqtincha o'chirish kerak bo'lsa: **📢 Kanallar → 🗑 Majburiy obunani o'chirish**.

---

## 5. Muammo bo'lsa

| Muammo | Yechim |
|---|---|
| Bot «Kanal topilmadi» yoki «Bot admin emas» deydi | Botni kanalga admin qiling (2.1-bo'lim) va qayta urinib ko'ring. |
| Bot sizga «Marafon linkini yaratib bo'lmadi» deb yozdi | Botda marafon kanalida «Invite users via link» huquqi yo'q yoki kanal ulanmagan. 2.1 va 2.2 bo'limlarni tekshiring. Keyin userga linkni o'zi olishini ayting (4-bo'lim). |
| Bot «Kitob fayli yuklanmagan» deb yozdi | Kitob faylini yuklang (2.4-bo'lim). Keyin userga **📘 → 📥 Kitobni qayta olish** ni bosishini ayting. |
| User «To'lov vaqtincha mavjud emas» deydi | Karta ma'lumotlari kiritilmagan (2.3-bo'lim). |
| User «Bepul sinov tez orada qo'shiladi» deydi | Day 1 kontenti yuklanmagan (2.5-bo'lim). |
| Pastdagi «🛠 Admin panel» tugmasi yo'qolib qoldi | Botga `/start` yozing. |

Boshqa muammo bo'lsa, dasturchiga murojaat qiling.
