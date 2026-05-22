<div align="center">

# ✦ ShadeMatch

### Shop for Your Actual Skin, Not a Model's

**3 AI-powered beauty tools | DevNetwork AI/ML Hackathon 2026**

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-000?logo=flask)](https://flask.palletsprojects.com)
[![Perfect Corp](https://img.shields.io/badge/Perfect%20Corp-YouCam-8A2BE2)](https://yce.perfectcorp.com)
[![Claude AI](https://img.shields.io/badge/Claude-AI%20Verdicts-FF9900)](https://anthropic.com)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

</div>

---

## ✨ What It Does

ShadeMatch solves three real problems in beauty & skincare e-commerce:

| Feature | Problem | Solution |
|---------|---------|----------|
| **🎨 ShadeMatch** | 19% of fashion/beauty purchases are returned due to wrong shades | AI skin tone analysis + virtual try-on + undertone verdict engine |
| **🧴 RoutineGuard** | 75% of people use 3 or fewer products — routines are too complex | Ingredient conflict detection matrix + personalised AM/PM routine builder |
| **💁‍♀️ HairID** | 44% wish stylists better understood their hair type | AI hair profiling + product do's/don'ts + colour suggestions |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- A [Perfect Corp YouCam API](https://yce.perfectcorp.com) key (for live analysis)
- (Optional) An [Anthropic Claude API](https://anthropic.com) key (for AI-powered verdicts)

### Setup

```bash
# 1. Clone the repo
git clone https://github.com/MKarthik730/ShadeMatch.git
cd ShadeMatch

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your API keys (or leave blank to use mock mode)

# 5. Run the app
python app.py
```

Open **http://localhost:5000** in your browser.

> **No API keys? No problem.** The app auto-enables **mock mode** with realistic demo data so you can explore the full UI without any external services.

---

## 🏗 Architecture

```
ShadeMatch/
├── app.py                      # Flask routes (3 feature groups)
├── config.py                   # API keys, endpoints, settings
├── requirements.txt            # Python dependencies
├── services/
│   ├── perfectcorp.py          # Perfect Corp API client (upload → task → poll)
│   ├── shade_engine.py         # Undertone verdict engine + Claude AI wrapper
│   ├── ingredient_engine.py    # Skincare conflict detection + routine builder
│   └── hair_engine.py          # Hair profile builder + product matcher
├── static/
│   ├── css/style.css           # Dark-theme, gold-accent stylesheet
│   └── js/main.js              # Upload handling, drag-and-drop, loading states
└── templates/
    ├── base.html               # Base layout with nav + footer
    ├── index.html              # Landing page with feature cards
    ├── shade.html              # ShadeMatch (skin tone + try-on + verdict)
    ├── routine.html            # RoutineGuard (skin analysis + ingredients)
    └── hair.html               # HairID (type detection + recommendations)
```

### API Flow

All Perfect Corp API calls follow a standard **3-step async pattern**:

```
  Upload Image ──→ POST /file/{endpoint} ──→ Get file_id + S3 pre-signed URL
                       │
                       ▼
                  PUT image bytes to S3
                       │
                       ▼
  Start Task    ──→ POST /task/{endpoint} ──→ Get task_id
                       │
                       ▼
  Poll Results  ──→ GET /task/{endpoint}/{task_id} ──→ Results
```

The [`perfectcorp.py`](services/perfectcorp.py) module auto-selects between **live API** calls and **mock mode** based on whether `PERFECTCORP_API_KEY` is configured.

---

## 🎯 Features in Detail

### 1. ShadeMatch — Skin Tone Analysis + Virtual Try-On

- **AI skin tone detection** via Perfect Corp face-attr-analysis (hairColor, eyeColor, lipColor, eyebrowColor)
- **Virtual try-on** for lipstick, clothing, bags, scarves, and hats
- **Undertone verdict engine** — cross-references product colour against your undertone with:
  - ✅ Perfect Match / ⚠️ Use with Caution / ❌ Tone Mismatch verdicts
  - Depth-specific recommendations (light/medium/deep/rich)
  - Alternative colour suggestions
  - Optional Claude AI-powered natural language verdicts

### 2. RoutineGuard — Skincare Ingredient Checker

- **AI skin analysis** via Perfect Corp skin-analysis endpoint
- **Ingredient conflict detection matrix** covering:
  - 🔴 **Danger**: Retinol + AHA, Vitamin C + Retinol, Benzoyl Peroxide + Retinol, etc.
  - 🟡 **Caution**: AHA + BHA, Vitamin C + Niacinamide, Peptides + Vitamin C
  - 🟢 **Power Pairs**: Niacinamide + Hyaluronic Acid, Retinol + Niacinamide
- **Smart AM/PM routine builder** that avoids all conflicts
- **Redundancy detection** — warns when you're doubling up on the same concern
- Supports 8+ ingredient aliases and partial matching

### 3. HairID — Hair Type Profiler & Product Matcher

- **AI hair type detection** (straight/wavy/curly/coily), density (fine/medium/thick), and frizz level
- **Personalised product recommendations** — what your hair needs, what to avoid, ingredients to look for
- **Routine tips** specific to your exact hair type + density
- **Hairstyle compatibility** — which cuts/styles work for your texture
- **Hair colour suggestions** matched to your skin undertone (warm/cool/neutral)
- **Virtual try-on** for hairstyles and hair colours

---

## 🧪 Mock Mode

When no Perfect Corp API key is configured, the app returns realistic mock data:

| Endpoint | Sample Mock Data |
|----------|-----------------|
| Skin Tone | `{ undertone: "warm", depth: "medium", confidence: 0.92 }` |
| Skin Analysis | `{ skin_type: "combination", concerns: ["Pigmentation", "Pores", "Oiliness"] }` |
| Hair Type | `{ texture: "wavy", density: "medium", subtype: "2B" }` |
| Try-On | `{ image_url: "https://placehold.co/600x400/..." }` |

To force mock mode: `export SHADEMATCH_MOCK=true`

---

## 🔌 API Endpoints

| Route | Method | Description |
|-------|--------|-------------|
| `/` | GET | Landing page |
| `/shade` | GET | ShadeMatch feature page |
| `/routine` | GET | RoutineGuard feature page |
| `/hair` | GET | HairID feature page |
| `/api/analyze-skin-tone` | POST | Upload photo → return undertone + depth |
| `/api/tryon` | POST | Upload photo + product → return try-on image |
| `/api/shade-verdict` | POST | Undertone + product colour → return verdict |
| `/api/analyze-skin` | POST | Upload photo → return skin profile |
| `/api/check-ingredients` | POST | Ingredient list → return conflicts + routine |
| `/api/analyze-hair` | POST | Upload photo → return hair profile + recs |
| `/api/hairstyle-sim` | POST | Upload photo + style → return simulation |
| `/api/hair-color` | POST | Upload photo + colour → return try-on |
| `/api/hair-color-suggestions` | POST | Undertone → return colour recommendations |
| `/api/health` | GET | Health check |

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.12+, Flask 3.0 |
| **AI Vision** | Perfect Corp YouCam V2 S2S API |
| **AI Language** | Anthropic Claude (optional, for verdicts) |
| **Frontend** | Vanilla JS, CSS3 (dark theme, responsive) |
| **Typography** | Playfair Display + DM Sans (Google Fonts) |
| **HTTP Client** | `requests` library |

---

## 📸 Photo Tips (for Best Results)

For accurate analysis, upload a selfie where:
- **Face fills most of the frame** (shoulders to forehead)
- **Look straight at the camera** with good lighting
- **No sunglasses, heavy shadows, or extreme angles**
- **No makeup or heavy filters** (for base analysis)
- **Hair in natural state** (for hair type analysis)

---

## 📄 License

This project was created for the **DevNetwork AI/ML Hackathon 2026**.

---

<div align="center">
  
  Made with ✦ & ❤️ by [@MKarthik730](https://github.com/MKarthik730)
  
  *Stop guessing. Start glowing.*
  
</div>
