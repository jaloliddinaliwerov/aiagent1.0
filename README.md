# Instagram Reels AI Agent - Telegram Control Panel

Ushbu loyiha yordamida siz o'zingizning shaxsiy Instagram AI Agentingizni boshqarishingiz mumkin. Agent Telegram bot orqali ishlaydi, so'ralgan mavzuda o'zbekcha Reels ssenariysi, unga mos fon rasmi va o'zbekcha ovoz (Microsoft edge-tts) yaratadi. Tayyor bo'lgan videoni sizga Telegram'da ko'rsatadi va tasdiqlaganingizdan so'ng Instagram Reels'ga yuklaydi.

## 🚀 Imkoniyatlar
- 🤖 **Gemini AI**: O'zbekcha ssenariy, rasm uchun prompt va Instagram caption/hashtaglar yaratadi.
- 🎨 **Pollinations AI**: Ssenariyga mos keladigan 9:16 vertical formatdagi rasmlar generatsiya qiladi.
- 🎙️ **O'zbekcha Ovoz (TTS)**: Microsoft edge-tts yordamida ssenariyni yuqori sifatli o'zbek nutqiga o'giradi (`uz-UZ-MadinaNeural`).
- 🎥 **Video Yig'ish**: Pillow (subtitrlar yozish) va MoviePy orqali tayyor videoni birlashtiradi.
- 📤 **Instagram Upload**: `instagrapi` orqali videoni avtomatik tarzda Instagram Reels'ga joylaydi (xavfsiz sessiya boshqaruvi bilan).
- 🛡️ **Xavfsizlik**: Bot faqat ruxsat etilgan foydalanuvchilar (adminlar) uchun ishlaydi.

---

## 🛠️ Loyihani sozlash va ishga tushirish

Birinchi navbatda `.env.example` faylini `.env` deb o'zgartiring va undagi sozlamalarni to'ldiring:

```env
# Telegram sozlamalari
TELEGRAM_BOT_TOKEN=sizning_telegram_bot_tokeningiz
ALLOWED_ADMIN_IDS=sizning_telegram_idingiz (agar bir nechta bo'lsa, vergul bilan ajrating)

# Google Gemini API sozlamasi
GEMINI_API_KEY=sizning_gemini_api_kalitingiz

# Instagram sozlamalari
INSTAGRAM_USERNAME=instagram_akkaunt_loginingiz
INSTAGRAM_PASSWORD=instagram_akkaunt_parolingiz
# Agar proxy kerak bo'lsa (ixtiyoriy):
# INSTAGRAM_PROXY=http://username:password@host:port
```

> 💡 *Siz o'z Telegram ID'ingizni `@userinfobot` orqali bilib olishingiz mumkin.*

---

## 🐳 1-Usul: Docker orqali ishga tushirish (Tavsiya etiladi - Server uchun)

Docker orqali loyihani serverda (yoki local) hech qanday qo'shimcha paketlar (masalan, `ffmpeg`) o'rnatmasdan osongina ishga tushirish mumkin:

### Tizimda Docker va Docker Compose o'rnatilgan bo'lishi kerak.

1. **Konteynerni build qilish va fonda (background) ishga tushirish**:
   ```bash
   docker compose up --build -d
   ```

2. **Konteyner holatini tekshirish**:
   ```bash
   docker compose ps
   ```

3. **Loglarni (ish jarayonini) kuzatish**:
   ```bash
   docker compose logs -f
   ```

4. **Botni to'xtatish**:
   ```bash
   docker compose down
   ```

---

## 🐍 2-Usul: Local kompyuterda (Python orqali) ishga tushirish

1. **Virtual muhit yaratish va uni faollashtirish**:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```

2. **Kerakli kutubxonalarni o'rnatish**:
   ```bash
   pip install -r requirements.txt
   ```

3. **FFmpeg dasturini o'rnatish**:
   - MoviePy ishlashi uchun kompyuteringizda `ffmpeg` o'rnatilgan bo'lishi lozim.
   - Mac: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`
   - Windows: FFmpeg yuklab olib, tizim PATH o'zgaruvchisiga qo'shilishi kerak.

4. **Botni ishga tushirish**:
   ```bash
   python bot.py
   ```

---

## 🖥️ Serverga (VPS/VDS) o'rnatish yo'riqnomasi

Agar siz botni uzoqdagi serverda (masalan, Ubuntu server) 24/7 ishlatmoqchi bo'lsangiz:

1. **Serverga SSH orqali ulaning**:
   ```bash
   ssh root@your_server_ip
   ```

2. **Docker'ni o'rnating (agar o'rnatilmagan bo'lsa)**:
   ```bash
   sudo apt update
   sudo apt install docker.io docker-compose -y
   sudo systemctl start docker
   sudo systemctl enable docker
   ```

3. **Loyiha fayllarini serverga yuklang** (Git orqali yoki SCP/SFTP yordamida).
   ```bash
   git clone <loyiha_linki>
   cd <loyiha_papka_nomi>
   ```

4. **Muhit faylini yarating**:
   `nano .env` buyrug'i orqali yuqoridagi parametrlar bilan `.env` faylini yarating va saqlang (`Ctrl+O`, so'ng `Enter`, chiqish uchun `Ctrl+X`).

5. **Docker Compose orqali ishga tushiring**:
   ```bash
   docker compose up --build -d
   ```
   *Tayyor! Bot serveringizda fonda muvaffaqiyatli ishlamoqda.*

---

## 🤖 Botdan foydalanish qo'llanmasi

1. Telegram botingizga kiring va `/start` tugmasini bosing.
2. Bot sizga buyruqlar ro'yxatini ko'rsatadi.
3. Yangi Reels tayyorlash uchun:
   - `/reel Dunyo okeanlari haqida 3 ta qiziqarli fakt` deb yozing.
   - Bot ssenariyni Gemini orqali yozadi, o'zbekcha ovoz hosil qiladi va fonga rasm generatsiya qilib, subtitrlar bilan video holatida sizga yuboradi.
4. Video ostidagi inline tugmalar orqali uni boshqaring:
   - **Instagram'ga yuklash 🚀**: Videoni siz kiritgan akkauntga joylaydi.
   - **Qayta yaratish 🔄**: Matn va rasmni boshqadan generatsiya qiladi.
   - **Bekor qilish ❌**: Loyihani o'chiradi va temp fayllarni tozalaydi.
5. Shuningdek, bot bilan shunchaki suhbatlashishingiz yoki unga rasm yuborib savollar so'rashingiz mumkin.
