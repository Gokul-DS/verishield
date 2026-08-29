# VeriShield - AI-Based Fake Identity & Document Screening System

> **Preliminary Risk Assessment System for Student Hackathons**
> *Final verification requires authorized human/official verification.*

---

## 1. Project Overview

**VeriShield** is a web-based document and identity screening prototype developed for organizations, admissions offices, and event hosts that need an automated **first-line screening assistant**.

When a user submits identity metadata alongside an uploaded identity document (such as a Passport, Driving Licence, PAN, or Aadhaar), VeriShield performs multi-layered forensic and consistency checks to identify **potentially suspicious indicators** and generates a transparent, explainable **risk score (0–100)** with actionable recommendations.

### Important Ethical & Legal Disclaimer
This application is designed as an educational hackathon prototype. It must **NEVER** claim to:
- Officially authenticate or certify an identity.
- Legally verify a person's government records.
- Guarantee that a document is authentic or fraudulent.
- Replace authorized human officers or official government databases.

---

## 2. Key Features

1. **Candidate Identity Intake**: Form validation for Full Name, Date of Birth, Gender, Document Type, and Document Number.
2. **Document Upload & Instant Preview**: Drag-and-drop file upload with client-side format & size validation (max 5 MB) and instant image preview.
3. **Computer Vision Forensics (OpenCV / Pillow)**: Analyzes image dimensions, flags undersized images (<400x300px), and calculates Laplacian blur variance.
4. **OCR Extraction (Tesseract + Fail-Safe Demo Mode)**: Extracts document text via pytesseract. If Tesseract is unavailable on the host machine, gracefully triggers **Demo Mode** without halting.
5. **Cross-Field Consistency Verification**: Verifies whether the entered candidate name and document number appear in the extracted document text.
6. **Semantic Keyword Detection**: Checks for generic document keywords (e.g. "PASSPORT", "DRIVING LICENCE", "UNION OF INDIA").
7. **Duplicate Detection**: Real-time database queries flag recurring document numbers across submissions.
8. **Explainable Risk Scoring**: Computes a transparent 0–100 penalty score categorized into **LOW RISK**, **MEDIUM RISK**, and **HIGH RISK**.
9. **Role-Protected Dashboard & History**: Filterable screening history and account security management.

---

## 3. Technology Stack

- **Backend**: Python 3, Flask
- **Frontend**: Vanilla HTML5, CSS3 (Custom Responsive Design System), Vanilla JavaScript
- **Database**: MySQL with `mysql-connector-python` (with automatic SQLite fallback for offline demo safety)
- **Computer Vision & OCR**: Pillow, OpenCV (`opencv-python-headless`), `pytesseract`
- **Security**: Werkzeug password hashing (`scrypt` / `pbkdf2`), Flask sessions, Parameterized SQL queries, Secure filename sanitization

---

## 4. Architecture & Workflow

```
[ Browser Client ]
        | (Multipart Form POST: Metadata + Image)
        v
[ Flask Controller: /screening ]
        |
        +--> [ Input Validation ] ---> (Missing fields, abnormal lengths)
        +--> [ Image Forensics ]  ---> (OpenCV Laplacian blur, resolution)
        +--> [ OCR Subsystem ]    ---> (Tesseract / Demo Mode Fallback)
        +--> [ Cross-Matching ]   ---> (Name & Doc number match)
        +--> [ Duplicate Check ]  ---> (SQL Query past submissions)
        +--> [ Risk Engine ]      ---> (Additive penalty matrix capped at 100)
        |
        v
[ Database Persistence ] ---> (users, screenings, screening_results, risk_indicators)
        |
        v
[ Render Report: /result/<id> ] ---> (Visual Risk Gauge, Indicator Breakdown, Recommendation)
```

---

## 5. Project Folder Structure

```text
verishield/
|
|-- app.py                  # Main Flask application, routing, session management, filters
|-- config.py               # Application configuration and environment loader
|-- database.py             # Parameterized SQL database abstraction layer
|-- database.sql            # MySQL database schema, relationships, and demo user seed
|-- requirements.txt        # Python package dependencies
|-- .env                    # Environment variables (Database credentials & secret keys)
|-- .env.example            # Template for environment variables
|-- .gitignore              # Git ignore configuration
|-- README.md               # Comprehensive project documentation
|
|-- screening/              # Core screening logic subsystem
|   |-- __init__.py         # Module exports
|   |-- analyzer.py         # Image quality checks, keyword matching, full screening pipeline
|   |-- ocr.py              # Tesseract OCR extraction with fail-safe Demo Mode
|   `-- risk_engine.py      # Explainable rule-based scoring and risk classification
|
|-- templates/              # Jinja2 HTML Templates
|   |-- base.html           # Master layout with top disclaimer bar, nav, alerts, footer
|   |-- index.html          # Public landing page with hero, features, workflow
|   |-- about.html          # Problem, architecture, limitations, and future ML roadmap
|   |-- login.html          # Staff authentication form with quick demo credentials
|   |-- dashboard.html      # Metrics summary cards and recent screenings table
|   |-- screening.html      # Candidate metadata form + drag-and-drop document upload
|   |-- result.html         # Screening report (Risk gauge, indicator breakdown, OCR text)
|   |-- history.html        # Searchable and filterable screening history table
|   `-- settings.html       # Profile view, password change form, system diagnostics
|
|-- static/                 # Static Frontend Assets
|   |-- css/
|   |   `-- style.css       # Clean, modern, responsive CSS design system (No external frameworks)
|   |-- js/
|   |   `-- script.js       # Live image preview, validation, loading states, animations
|   `-- demo/
|       `-- sample_id.png   # Synthetic demonstration specimen (clearly watermarked)
|
`-- uploads/                # Directory storing uploaded document images
```

---

## 6. Windows 11 Installation & Setup Guide

### Step 1: Clone or Navigate to Project Directory
```powershell
cd C:\Users\Gokul\.gemini\antigravity\scratch\verishield
```

### Step 2: Create a Python Virtual Environment
```powershell
python -m venv venv
```
*Why?* A virtual environment isolates project dependencies from your global Python installation.

### Step 3: Activate the Virtual Environment
```powershell
venv\Scripts\activate
```

### Step 4: Install Dependencies
```powershell
pip install -r requirements.txt
```

---

## 7. MySQL Setup via MySQL Workbench

1. Launch **MySQL Workbench** and connect to your local MySQL instance (usually `localhost:3306`).
2. Open the file `database.sql` located inside the project directory.
3. Click the Execute icon (or press `Ctrl + Shift + Enter`) to run the entire script.
4. Verify that the `verishield` database and 4 tables (`users`, `screenings`, `screening_results`, `risk_indicators`) are created.
5. Configure your database credentials in the `.env` file:
   ```ini
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=your_actual_mysql_password
   DB_NAME=verishield
   ```

*(Note: If MySQL is not running on your machine, VeriShield automatically switches to SQLite fallback mode so your demonstration continues without errors).*

---

## 8. Tesseract OCR Setup (Optional)

1. Download and install Tesseract OCR for Windows from:
   `https://github.com/UB-Mannheim/tesseract/wiki`
2. If Tesseract is installed in the default location (`C:\Program Files\Tesseract-OCR\tesseract.exe`), add it to your system PATH or uncomment the line in `.env`:
   ```ini
   TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
   ```
3. **If Tesseract is NOT installed**: The application automatically activates **Demo Mode**, utilizing synthetic OCR parsing so that all document workflows can still be tested and demonstrated.

---

## 9. Running the Application

Make sure your virtual environment is active, then execute:

```powershell
python app.py
```

Open your web browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 10. Demo Credentials for Judges

- **Username**: `admin`
- **Password**: `admin123`

*(On the login page, you can also click the **Auto-fill Demo Login** button for instant access).*

---

## 11. How Risk Scoring Works

VeriShield uses a transparent, explainable additive penalty matrix:

| Screening Check | Trigger Condition | Score Penalty |
| :--- | :--- | :---: |
| **Input Validation** | Missing required input fields | **+10** |
| **Input Validation** | Unusual name or document number length | **+10** |
| **Consistency Check** | Document number NOT found in extracted text | **+30** |
| **Consistency Check** | Candidate name NOT found in extracted text | **+25** |
| **Semantic Check** | Missing expected document-type generic keywords | **+7** |
| **System Integrity** | Duplicate document number in prior screenings | **+20** |
| **Image Forensics** | Low resolution image (<400x300px) | **+10** |
| **Image Forensics** | High blur detected (Laplacian variance < 100) | **+10** |

### Risk Level Categorization:
- **0 - 29 (LOW RISK)**: Green badge -> *Continue to manual verification.*
- **30 - 59 (MEDIUM RISK)**: Orange badge -> *Additional verification recommended.*
- **60 - 100 (HIGH RISK)**: Red badge -> *Manual investigation required.*

---

## 12. 3-Minute Hackathon Judge Demo Script

1. **Introduction (30s)**:
   > "Good morning judges! We are presenting VeriShield, an AI-ready preliminary identity and document screening system. Organizations receive hundreds of identity submissions daily. Manual verification is slow and prone to overlooking basic discrepancies. VeriShield serves as an automated first-line screening assistant."
2. **Login & Dashboard (30s)**:
   > "Logging in as a screening officer (`admin` / `admin123`), we see the dashboard with real-time risk distribution metrics and historical logs pulled directly from our database."
3. **Live Screening Demo (60s)**:
   > "Let's start a new screening. We can fill in candidate information or click 'Auto-fill Demo Data' for Alex Morgan. We can attach our synthetic driving licence specimen. Notice the drag-and-drop dropzone with instant client-side preview. Clicking 'Analyze Document' initiates the pipeline: image quality analysis, OpenCV blur variance, OCR text extraction, cross-field consistency matching, and duplicate checking."
4. **Report & Explainability (45s)**:
   > "The result page shows a clear 0-100 risk meter and an itemized indicator breakdown explaining exactly why penalties were or were not applied. It provides actionable recommendations for human officers while maintaining strict ethical boundaries."
5. **Conclusion (15s)**:
   > "VeriShield requires zero paid APIs, runs 100% locally, and is architected to integrate trained machine learning models in future iterations."
