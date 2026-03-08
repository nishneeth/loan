import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io
import json
import requests
import os
from dotenv import load_dotenv

load_dotenv()
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')

CLAUDE_SYSTEM_CONTEXT = (
    "You are an expert Indian corporate credit analyst with deep knowledge of: "
    "GSTR-2A vs GSTR-3B: 2A is auto-populated from suppliers, 3B is self-declared. Mismatch = fraud signal. "
    "DSCR threshold for Indian banks is minimum 1.5x. "
    "CIBIL CMR score: 1-10 scale where 1 is best. "
    "Indian fiscal year runs April to March. "
    "SARFAESI Act governs collateral enforcement in India. "
    "MCA21 is Ministry of Corporate Affairs filing portal. "
    "DGGI is Directorate General of GST Intelligence. "
    "Working capital in India = CC (Cash Credit) limit. "
    "Related party transactions are common fraud vector in Indian SMEs. "
    "Debt to Equity > 3x is high risk for Indian banks."
)


def extract_text_from_pdf(file_path):
    text = ""
    try:
        doc = fitz.open(file_path)
        for page_num in range(doc.page_count):
            page = doc.load_page(page_num)
            page_text = page.get_text()
            if page_text.strip():
                text += page_text + "\n"
            else:
                try:
                    pix = page.get_pixmap()
                    img_bytes = pix.tobytes()
                    img = Image.open(io.BytesIO(img_bytes))
                    ocr_text = pytesseract.image_to_string(img)
                    text += ocr_text + "\n"
                except Exception as e:
                    print(f"OCR failed on page {page_num}: {e}")
        doc.close()
    except Exception as e:
        print(f"PDF reading failed: {e}")
    return text


def extract_key_sections(text, document_type):
    import requests
    prompt = (
        f"{CLAUDE_SYSTEM_CONTEXT}\n"
        f"You are an Indian credit analyst. Extract key financial and risk information from this {document_type}. "
        "Return a JSON with:\n"
        "- summary: 2-3 sentence summary\n"
        "- key_figures: dict of important numbers found\n"
        "- red_flags: list of risk signals found\n"
        "- positive_signals: list of positive indicators\n"
        "- india_specific_flags: any India-specific concerns (GST issues, MCA concerns, regulatory flags)\n"
        "Return only valid JSON, no markdown."
    )
    headers = {
        "x-api-key": ANTHROPIC_API_KEY,
        "Content-Type": "application/json"
    }
    data = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 2048,
        "system": CLAUDE_SYSTEM_CONTEXT,
        "messages": [
            {"role": "user", "content": prompt + "\n" + text[:8000]}
        ]
    }
    try:
        response = requests.post(
            "https://api.anthropic.com/v1/messages", json=data, headers=headers, timeout=60
        )
        response.raise_for_status()
        result = response.json()
        completion = result.get("content", "")
        # Try to extract JSON from Claude's response
        try:
            # Claude sometimes returns code blocks, strip them
            completion = completion.strip()
            if completion.startswith("```"):
                completion = completion.split("```", 2)[1]
            parsed = json.loads(completion)
            return parsed
        except Exception as e:
            print(f"JSON parse error: {e}")
            return {
                "summary": "Extraction failed.",
                "key_figures": {},
                "red_flags": [],
                "positive_signals": [],
                "india_specific_flags": []
            }
    except Exception as e:
        print(f"Claude API error: {e}")
        return {
            "summary": "Claude API failed.",
            "key_figures": {},
            "red_flags": [],
            "positive_signals": [],
            "india_specific_flags": []
        }
