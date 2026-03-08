# Intelli-Credit

AI-Powered Corporate Credit Appraisal Engine

## Setup Instructions

1. Install dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```
2. Add your API keys to `backend/.env`:
   - ANTHROPIC_API_KEY=your_anthropic_api_key_here
   - TAVILY_API_KEY=your_tavily_api_key_here
3. Start the backend server:
   ```bash
   cd backend
   uvicorn main:app --reload --port 8000
   ```
4. Open `frontend/index.html` in your browser.
5. Upload documents, fill out the form, and click **Run Analysis**.
6. Download the generated CAM report.

## Folder Structure

```
intelli-credit/
├── backend/
│   ├── documents/               # User uploads go here
│   ├── outputs/                 # Generated CAM reports
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── extractor.py         # PDF/Excel extraction
│   │   ├── researcher.py        # Web research agent
│   │   └── scorer.py            # Scoring + CAM generation
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── pdf_reader.py        # PDF OCR/text extraction
│   │   ├── excel_reader.py      # GST/Bank Excel parsing
│   │   └── report_generator.py  # Word CAM report generation
│   ├── main.py                  # FastAPI server
│   ├── .env                     # API keys
│   └── requirements.txt         # Python dependencies
├── frontend/
│   └── index.html               # Complete upload + results UI
└── README.md                    # Setup instructions
```

## How to Run

1. `pip install -r requirements.txt`
2. Add API keys to `backend/.env`
3. `cd backend && uvicorn main:app --reload --port 8000`
4. Open `frontend/index.html` in browser
5. Upload documents, fill form, click Run Analysis
6. Download the generated CAM report
