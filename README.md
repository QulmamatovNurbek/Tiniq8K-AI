# Tiniq8K AI 🚀

> **Dunyodagi eng kuchli ochiq manbali AI rasm super-aniqlash vosita.**
> Eng past sifatli rasmni (144p, pixellangan, xira) bir zumda kristal aniq **8K** ga aylantiring.

![Tiniq8K AI](https://img.shields.io/badge/Tiniq8K-AI-7c3aed?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python)
![Flask](https://img.shields.io/badge/Flask-3.1-black?style=for-the-badge&logo=flask)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

---

## ✨ Imkoniyatlar

| | Xususiyat |
|---|---|
| 🤖 | **Real-ESRGAN AI** — Dunyodagi eng kuchli super-aniqlash modeli |
| 🔢 | **32× kattalashtirish** — 144p → 8K (7680×4320px) |
| 🔤 | **Matn tiklanishi** — Logolar, yozuvlar, raqamlar aniq qayta yaratiladi |
| 🔊 | **Shovqin tozalash** — Upscale dan oldin avtomatik pre-processing |
| 🎨 | **Rang korreksiyasi** — Avtomatik white-balance va level adjustment |
| 🛡️ | **100% Xavfsiz** — Rasmlar 24 soatda o'chadi |
| 🌙 | **Ultra-premium UI** — Glassmorphism, dark mode, micro-animations |
| 🇺🇿 | **To'liq O'zbek tili** — Barcha interfeys o'zbek tilida |

---

## 🏗️ Loyiha Tuzilishi

```
tiniq8k-ai/
├── app/
│   ├── __init__.py       # App factory
│   ├── config.py         # Konfiguratsiya (dev/prod/test)
│   ├── routes.py         # Barcha route handlerlar
│   ├── utils.py          # AI super-resolution engine
│   └── errors.py         # Custom error handlerlar
├── templates/
│   ├── base.html         # Asosiy layout (navbar + footer)
│   ├── index.html        # Bosh sahifa (hero + upload)
│   ├── result.html       # Natija sahifasi (before/after slider)
│   └── error.html        # Xato sahifasi
├── static/
│   ├── css/main.css      # Premium design system
│   ├── js/main.js        # Upload + progress + animations
│   └── js/slider.js      # Before/After comparison slider
├── uploads/              # Foydalanuvchi yuklagan rasmlar
├── outputs/              # AI ishlangan 8K rasmlar
├── weights/              # Real-ESRGAN model fayllari (manual yuklash)
├── .env.example          # Environment variables namunasi
├── .gitignore
├── requirements.txt
├── run.py                # Dev server
├── wsgi.py               # Production WSGI
├── vercel.json           # Vercel deployment config
└── README.md
```

---

## 🚀 Mahalliy O'rnatish (Local Setup)

### 1. Repozitoriyani klonlash

```bash
git clone https://github.com/YOUR_USERNAME/tiniq8k-ai.git
cd tiniq8k-ai
```

### 2. Virtual muhit yaratish

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Paketlarni o'rnatish

```bash
pip install -r requirements.txt
```

### 4. Environment variables sozlash

```bash
cp .env.example .env
# .env faylini oching va SECRET_KEY ni o'zgartiring
```

### 5. Ilovani ishga tushirish

```bash
python run.py
```

Brauzerni oching: **http://localhost:5000**

---

## 🤖 Real-ESRGAN Modelini O'rnatish (Ixtiyoriy — Eng Yaxshi Sifat)

Real-ESRGAN o'rnatilmasa ham ilova ishlaydi (Pillow LANCZOS fallback bilan).
Maksimal sifat uchun:

### PyTorch + Real-ESRGAN o'rnatish

```bash
# CPU uchun
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

# NVIDIA GPU uchun (CUDA 12.1)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121

# Real-ESRGAN
pip install basicsr realesrgan facexlib gfpgan
```

### Model fayllarini yuklash

```bash
mkdir weights
# RealESRGAN_x4plus.pth (67 MB)
curl -L "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth" \
     -o weights/RealESRGAN_x4plus.pth

# RealESRGAN_x2plus.pth (67 MB)
curl -L "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth" \
     -o weights/RealESRGAN_x2plus.pth
```

requirements.txt dagi AI qatorlarini uncommenting qiling va qayta o'rnating.

---

## 🐙 GitHub ga Push Qilish

```bash
# 1. Git boshlash
git init
git add .
git commit -m "feat: Tiniq8K AI — initial production release"

# 2. GitHub repozitoriyasi yaratish (GitHub.com da)
# Keyin:
git remote add origin https://github.com/YOUR_USERNAME/tiniq8k-ai.git
git branch -M main
git push -u origin main
```

---

## ▲ Vercel ga Deploy Qilish

### Usul 1: Vercel CLI (tavsiya etiladi)

```bash
# Vercel CLI o'rnatish
npm install -g vercel

# Login qilish
vercel login

# Deploy qilish (loyiha papkasida)
vercel

# Production deploy
vercel --prod
```

### Usul 2: Vercel Dashboard

1. [vercel.com](https://vercel.com) ga kiring
2. **New Project** → **Import Git Repository**
3. GitHub repozitoriyangizni tanlang
4. **Environment Variables** qo'shing:
   - `SECRET_KEY` = `your-super-secret-key`
   - `FLASK_ENV` = `production`
5. **Deploy** tugmasini bosing ✅

> **Muhim eslatma:** Vercel serverless muhiti tufayli Real-ESRGAN (PyTorch) Vercel da ishlamaydi — bu juda katta model. Vercel faqat **Pillow LANCZOS** bilan ishlaydi. To'liq AI kuchi uchun Railway, Render yoki VPS ishlatish tavsiya etiladi.

---

## 🚂 Railway / Render Da Deploy (To'liq AI)

Real-ESRGAN bilan to'liq AI kuchini ishlatish uchun:

### Railway

```bash
# Railway CLI
npm install -g @railway/cli
railway login
railway init
railway up
```

`Procfile` yarating:
```
web: gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 2 --timeout 300
```

### Render

1. [render.com](https://render.com) → **New Web Service**
2. GitHub reposini ulang
3. **Build Command:** `pip install -r requirements.txt`
4. **Start Command:** `gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 2 --timeout 300`
5. Environment variables qo'shing

---

## ⚙️ Konfiguratsiya

| Variable | Default | Tavsif |
|---|---|---|
| `SECRET_KEY` | (majburiy) | Flask session kalit |
| `FLASK_ENV` | `development` | Muhit turi |
| `REALESRGAN_MODEL` | `RealESRGAN_x4plus` | Model nomi |
| `REALESRGAN_WEIGHTS_DIR` | `weights` | Model fayllari papkasi |

---

## 📋 API Endpointlar

| Method | URL | Tavsif |
|---|---|---|
| `GET` | `/` | Bosh sahifa |
| `POST` | `/upload` | Rasm yuklash (multipart/form-data) |
| `GET` | `/status/<job_id>` | Job holati (JSON) |
| `GET` | `/result/<job_id>` | Natija sahifasi |
| `GET` | `/download/<filename>` | 8K PNG yuklash |
| `GET` | `/preview/<filename>` | Thumbnail ko'rish |

---

## 🛡️ Xavfsizlik

- Fayl turi va hajmi validatsiyasi (50 MB limit)
- `secure_filename()` bilan path traversal oldini olish
- UUID asosida noyob fayl nomlari
- Rasmlar vaqtinchalik saqlanadi

---

## 📄 Litsenziya

MIT License — ko'proq ma'lumot uchun `LICENSE` faylini ko'ring.

---

<div align="center">
  <strong>Tiniq8K AI</strong> — Real-ESRGAN · PyTorch · Flask bilan qurilgan<br/>
  <em>Har bir pikseli mukammal. Har doim.</em>
</div>
