# PhishGuard

[Try the scanner](https://ml-based-phishing-url-detector.vercel.app) · [API reference](#api-reference) · [Portfolio](https://portfolio-nu-smoky-34.vercel.app) · [LinkedIn](https://linkedin.com/in/abhinav-gupta99109)

PhishGuard estimates phishing risk from a URL. A Flask API extracts 12 features, scores the URL and returns the prediction with the signals behind it.

Try a public URL and inspect the feature breakdown. A low risk score does not guarantee a safe website. Avoid submitting private links or tokens.

## How a URL scan works

The diagram illustrates a proposed **Random Forest** classifier. The [current implementation](backend/model.py) uses a different tree ensemble.

```mermaid
flowchart TD
    A["Submit URL to Flask"] --> B{"Valid input?"}
    B -->|No| C["Return HTTP 400"]
    B -->|Yes| D["Extract 12 URL features"]
    D --> E["Random Forest classifier"]
    E --> M["Average the trees’ phishing probabilities"]
    M --> F{"Phishing probability ≥ 0.5?"}
    F -->|Yes| G["Phishing"]
    F -->|No| H["Safe"]
    G --> I["Calculate label confidence"]
    H --> I
    I -.-> J[("SQLite scan history")]
    I --> K["Display verdict, confidence and features"]
    classDef positive fill:#dcfce7,stroke:#15803d,color:#14532d
    classDef warning fill:#fee2e2,stroke:#b91c1c,color:#7f1d1d
    class H positive
    class G warning
```

The dotted arrow shows a separate history write. If SQLite is unavailable, the API still returns the prediction.

## Features

- **URL Scanner** — paste any URL, get an instant Safe / Phishing verdict
- **Confidence Score** — estimated probability of the predicted class
- **Feature Breakdown** — see the 12 signals extracted from each URL
- **Scan History** — all checks persisted in SQLite, viewable in the dashboard
- **Stats Sidebar** — live count of total scans and threats detected

---

## Project Structure

```
ML_Based_Phishing_URL_Detector/
│
├── backend/
│   ├── app.py               # Flask app factory + static file serving
│   ├── routes.py            # API blueprints (/predict, /history, /health)
│   ├── model.py             # Load classifier, predict_url()
│   ├── feature_extractor.py # 12-feature extraction from raw URLs
│   ├── database.db          # SQLite database (auto-created)
│   └── classifier.json      # Exported classifier
│
├── frontend/
│   ├── index.html           # Single-page UI (3 panels)
│   ├── style.css            # Industrial dark theme
│   └── script.js            # Fetch calls, DOM rendering, navigation
│
├── data/
│   └── dataset.csv          # Labelled URL dataset (0=safe, 1=phishing)
│
├── requirements.txt
└── README.md
```

---

## How the Model Works

1. **Feature Extraction** (`feature_extractor.py`)  
   Twelve numeric signals are derived from the raw URL string:

   | Feature | Why it matters |
   |---|---|
   | URL Length | Phishing URLs tend to be long and complex |
   | @ Symbol | Tricks browsers into treating the real domain as credentials |
   | Dot Count | Extra dots signal suspicious subdomain chains |
   | HTTPS | Transport encryption alone cannot establish legitimacy |
   | Hyphen in Domain | e.g. `paypal-secure.com` — spoofing pattern |
   | Suspicious Keywords | `login`, `verify`, `bank`, `confirm`, etc. |
   | Subdomain Depth | Deep subdomain chains used to fake trusted domains |
   | IP Address Used | Raw IP instead of domain is a classic red flag |
   | Path Depth | Very deep paths used for obfuscation |
   | Suspicious TLD | `.tk`, `.ml`, `.ga`, `.cf` — free TLDs abused by attackers |
   | Digits in Domain | Legitimate domains rarely contain many numbers |
   | Special Characters | Unusual chars to evade simple filters |

2. **Random Forest classifier (proposed)**
   - Each tree estimates phishing probability from the same 12 URL features. The forest averages those estimates and flags a URL when the result reaches 50%.

   **Current classifier** (`model.py`)
   - 65 decision trees, max depth 4
   - Trained on a curated dataset of legitimate and phishing URLs
   - Outputs a binary label (0 = Safe, 1 = Phishing) plus confidence

3. **REST API** (`routes.py`)  
   - `POST /api/predict` — accepts `{"url": "..."}`, returns label + features
   - `GET  /api/history` — returns paginated scan history from SQLite
   - `GET  /api/health` — health check

---

## Setup & Running

### Prerequisites

- Python 3.9+
- pip

### 1. Install dependencies

```bash
git clone https://github.com/nmit-1nt23cs006/ML_Based_Phishing_URL_Detector.git
cd ML_Based_Phishing_URL_Detector
pip install -r requirements.txt
```

### 2. Optional retraining

Production loads the checked-in JSON model. To reproduce training with Python 3.12, run from the repository root.

```bash
pip install -r requirements-train.txt
curl -fL https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip -o phiusiil.zip
python backend/train.py phiusiil.zip
```

Source: Prasad and Chandra, [PhiUSIIL Phishing URL (Website), UCI](https://archive.ics.uci.edu/dataset/967), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Training reverses UCI labels, combines with the local CSV, filters malformed and conflicting URLs, deduplicates and extracts the same 12 lexical features as inference. Domains are grouped before augmenting legitimate training hosts with navigation paths. The validation split informed tuning and cannot establish real-world accuracy. Vercel stores scan history per instance in temporary storage.

### 3. Start the Flask server

```bash
cd backend
python app.py
```

The server starts at **http://127.0.0.1:5000**

### 4. Open the frontend

Navigate to **http://127.0.0.1:5000** in your browser.  
Flask serves the frontend files automatically — no separate web server needed.

---

## API Reference

### POST /api/predict

```json
// Request
{ "url": "http://paypal-login-verify.xyz/secure" }

// Response
{
  "url": "http://paypal-login-verify.xyz/secure",
  "label": "Phishing",
  "confidence": 94.0,
  "features": {
    "url_length": 42,
    "has_at_symbol": 0,
    "dot_count": 2,
    "uses_https": 0,
    "has_hyphen_in_domain": 1,
    "suspicious_keyword_count": 2,
    "subdomain_count": 0,
    "has_ip_address": 0,
    "path_depth": 1,
    "has_suspicious_tld": 1,
    "digit_count_in_domain": 0,
    "special_char_count": 0
  },
  "timestamp": "2024-01-15 10:32:11"
}
```

### GET /api/history?limit=50

```json
{
  "history": [
    { "id": 3, "url": "...", "label": "Safe", "confidence": 98.0, "timestamp": "..." }
  ],
  "count": 1
}
```

---

## Extending the Project

- **Better dataset** — replace `dataset.csv` with a larger dataset (e.g. PhishTank, OpenPhish) and retrain
- **More features** — WHOIS age, DNS lookup, page content analysis
- **User accounts** — add Flask-Login + personal history
- **Deployment** — Dockerise and deploy to Railway / Render / Fly.io
