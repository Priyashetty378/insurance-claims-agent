# 🛡️ Autonomous Insurance Claims Processing Agent

A lightweight AI/automation agent that reads First Notice of Loss (FNOL) documents, extracts structured claim data, detects missing information, and intelligently routes each claim — all in Python.

---

## 📌 What It Does

| Step | Description |
|------|-------------|
| 1 | **Reads** TXT or PDF FNOL documents |
| 2 | **Extracts** 16 key fields using regex |
| 3 | **Detects** missing or incomplete fields |
| 4 | **Routes** the claim using business rules |
| 5 | **Outputs** structured JSON results |

---

## 📁 Project Structure

```
insurance-claims-agent/
│
├── data/
│   ├── sample1.txt        ← Fast-track claim (small collision)
│   ├── sample2.txt        ← Investigation Flag (suspicious keywords)
│   ├── sample2.pdf        ← PDF version (staged burglary)
│   ├── sample3.txt        ← Manual Review (missing asset_id)
│   └── sample4.txt        ← Manual Review (multiple missing fields)
│
├── extractor.py           ← Reads documents + extracts fields with regex
├── router.py              ← Applies routing rules in priority order
├── main.py                ← Main entry point — runs the full pipeline
├── requirements.txt       ← Python dependencies
├── output.json            ← Generated output (created after running)
└── README.md              ← This file
```

---

## 🚦 Routing Rules (Priority Order)

| Priority | Rule | Route |
|----------|------|-------|
| 1 | Description contains: `fraud`, `inconsistent`, `staged` | Investigation Flag |
| 2 | Any mandatory field is missing | Manual Review |
| 3 | Claim type = `Injury` | Specialist Queue |
| 4 | Estimated damage < $25,000 | Fast-track |
| 5 | Anything else | Manual Review (fallback) |

---

## 📋 Fields Extracted

**Policy:** Policy Number, Policyholder Name, Effective Dates

**Incident:** Date, Time, Location, Description

**Parties:** Claimant, Third Party, Contact Details

**Asset:** Asset Type, Asset ID, Estimated Damage

**Claim:** Claim Type, Attachments, Initial Estimate

---

## ⚙️ Installation

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/insurance-claims-agent.git
cd insurance-claims-agent
```

### 2. (Optional but recommended) Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

---

## ▶️ Running the Agent

### Process a single file:
```bash
python main.py data/sample1.txt
python main.py data/sample2.pdf
```

### Process all files in the data/ folder:
```bash
python main.py
```

Results are printed to the terminal **and** saved to `output.json`.

---

## 📤 Output Format

```json
{
    "file_processed": "data/sample1.txt",
    "processed_at": "2024-12-15 10:30:00",
    "extractedFields": {
        "policy_number": "POL-2024-78432",
        "policyholder_name": "John Michael Carter",
        "effective_dates": "2024-01-01 to 2024-12-31",
        "incident_date": "2024-11-15",
        "incident_time": "02:30 PM",
        "incident_location": "45 Maple Street, Springfield, IL 62701",
        "incident_description": "Rear-end collision at a traffic signal...",
        "claimant": "John Michael Carter",
        "third_party": "Sarah L. Thompson",
        "contact_details": "Phone: (312) 555-0198",
        "asset_type": "Automobile",
        "asset_id": "VIN-1HGCM82633A123456",
        "estimated_damage": 8500.0,
        "claim_type": "Collision",
        "attachments": "police_report.pdf, damage_photos.zip",
        "initial_estimate": 8500.0
    },
    "missingFields": [],
    "recommendedRoute": "Fast-track",
    "reasoning": "RULE TRIGGERED: Fast-track. The estimated damage ($8,500.00) is below the fast-track threshold of $25,000. All mandatory fields are present and no fraud indicators were detected."
}
```

---

## 🧪 Sample Documents & Expected Routes

| File | Scenario | Expected Route |
|------|----------|----------------|
| `sample1.txt` | Small collision, all fields complete | ✅ Fast-track |
| `sample2.txt` | Fire claim with "inconsistent" in description | 🔍 Investigation Flag |
| `sample2.pdf` | Burglary described as "staged" | 🔍 Investigation Flag |
| `sample3.txt` | Injury claim, missing asset_id | ⚠️ Manual Review |
| `sample4.txt` | Multiple missing fields | ⚠️ Manual Review |

---

## 🛠️ Tech Stack

| Tool | Purpose |
|------|---------|
| Python 3.8+ | Core language |
| `re` (built-in) | Regex field extraction |
| `json` (built-in) | JSON output generation |
| `pdfplumber` | PDF text extraction |
| `os`, `sys`, `datetime` | File/system utilities |

---

## 🐛 Common Errors & Fixes

| Error | Fix |
|-------|-----|
| `ModuleNotFoundError: pdfplumber` | Run `pip install pdfplumber` |
| `FileNotFoundError` | Check the file path is correct and file exists |
| `ValueError: Unsupported file type` | Only `.txt` and `.pdf` are supported |
| `No files found in data/` | Make sure you have files in the `data/` folder |

---

## 📤 Uploading to GitHub

```bash
# 1. Initialize git
git init

# 2. Add all files
git add .

# 3. Commit
git commit -m "Initial commit: Insurance Claims Processing Agent"

# 4. Add your GitHub remote (replace YOUR_USERNAME)
git remote add origin https://github.com/YOUR_USERNAME/insurance-claims-agent.git

# 5. Push
git push -u origin main
```

---

## ✅ Submission Checklist

- [x] `extractor.py` — Document reading + regex field extraction
- [x] `router.py` — Priority-based routing engine
- [x] `main.py` — Full pipeline with JSON output
- [x] `data/sample1.txt` — Fast-track sample
- [x] `data/sample2.txt` — Investigation Flag sample
- [x] `data/sample2.pdf` — PDF format sample
- [x] `data/sample3.txt` — Specialist Queue / Manual Review sample
- [x] `data/sample4.txt` — Missing fields sample
- [x] `requirements.txt` — Dependencies
- [x] `README.md` — Documentation
- [x] `output.json` — Generated after running `python main.py`

---

## 👨‍💻 Author

Built as a beginner-friendly demonstration of AI/automation concepts in insurance claims processing.
