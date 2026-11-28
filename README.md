# English with Bekhruz bot

Ustozning kurslarini sotadigan Telegram bot: Listening Marafon (yopiq kanal), Speaking Grammar Book (sotib olish yoki 10 ta do'st taklif qilish evaziga), Maxsus taklif (ikkalasi birga).

Stack: Python 3.13, aiogram 3, aiosqlite, uv, Docker.

## Ishga tushirish

```bash
cp .env.example .env   # BOT_TOKEN va ADMIN_ID ni to'ldiring
```

Lokal:

```bash
uv sync
uv run python -m app
```

Docker:

```bash
docker compose up -d --build
```

Baza fayli `data/bot.db` da saqlanadi.

## Birinchi sozlash (admin)

1. Botni **majburiy kanal** va **marafon kanal**ga admin qiling («Invite users via link» huquqi bilan).
2. Botga `/admin` yozing:
   - 📢 **Kanallar**: har bir kanaldan bitta postni forward qiling.
   - 💳 **Karta ma'lumotlari**: to'lov uchun karta raqami va egasi.
   - 🎁 **Bepul sinov (Day 1)**: Day 1 videosi va PDF faylini yuboring, keyin «Saqlash» tugmasini bosing.
   - 📦 **Mahsulotlar**: tavsif, narx, rasm; kitob uchun alohida 📄 **Kitob fayli**.
   - 🌐 **Saytlar**: ikkita sayt tugmasining nomi va URL manzili.

## Tuzilma

```
app/
├── __main__.py         # kirish nuqtasi, bot va dispatcher
├── config.py           # .env sozlamalari
├── texts.py            # user uchun barcha matnlar
├── ui.py               # menyu va mahsulot ekranlari
├── states.py           # FSM holatlari
├── db/                 # schema.sql, aiosqlite ulanish, repository'lar
├── handlers/user/      # start, mahsulotlar, to'lov, referral, ustozga savol
├── handlers/admin/     # panel, cheklar, savollarga javob, sozlamalar
├── services/           # obuna tekshiruvi, yetkazib berish, referral, admin kartochkalari
├── keyboards/          # inline/reply klaviaturalar va callback data
├── middlewares/        # user ro'yxatga olish, majburiy obuna
└── filters/            # IsAdmin
```

## Muhim

- Bot yuborgan barcha xabarlarda `protect_content=True` yoqilgan, ya'ni ularni forward qilish, saqlash va nusxalash taqiqlangan. Faqat referral havolasi bundan mustasno, chunki user uni do'stlariga yuborishi kerak.
- Marafon kanaliga kirish uchun har bir userga **bir martalik** link beriladi (24 soat amal qiladi).
- Referral faqat botga havola orqali **birinchi marta** kirib, majburiy kanalga obuna bo'lgan userlar uchun hisoblanadi. Kitob berilishidan oldin do'stlar hali ham kanalda ekani qayta tekshiriladi.
