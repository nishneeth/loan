import os
from utils import pdf_reader, excel_reader

def run_extraction(documents_folder):
    master_data = {
        "company_name": "Kitex Garments Limited",
        "documents_processed": [],
        "financial_data": {},
        "fraud_signals": [],
        "document_summaries": {},
        "raw_texts": {}
    }
    gst_data = None
    bank_data = None
    try:
        print(f"Checking documents folder path: {documents_folder}")
        files = os.listdir(documents_folder)
        print(f"Files found: {files}")
        for fname in files:
            fpath = os.path.join(documents_folder, fname)
            print(f"Reading file: {fname} at {fpath}")
            master_data["documents_processed"].append(fname)
            if fname.lower().endswith('.pdf'):
                text = pdf_reader.extract_text_from_pdf(fpath)
                print(f"Extracted text from {fname}: {text[:200]}...")
                master_data["raw_texts"][fname] = text
                # Detect document_type
                if "annual" in fname.lower():
                    doc_type = "annual_report"
                elif "bank" in fname.lower():
                    doc_type = "bank_statement"
                elif "court" in fname.lower() or "legal" in fname.lower():
                    doc_type = "court_order"
                elif any(x in fname.lower() for x in ["rating", "icra", "crisil"]):
                    doc_type = "credit_rating"
                elif "news" in fname.lower():
                    doc_type = "news_article"
                else:
                    doc_type = "general"
                summary = pdf_reader.extract_key_sections(text, doc_type)
                print(f"Summary for {fname}: {summary}")
                master_data["document_summaries"][fname] = summary
                if doc_type == "annual_report":
                    master_data["financial_data"].update(summary.get("key_figures", {}))
                master_data["fraud_signals"] += summary.get("red_flags", [])
            elif fname.lower().endswith(('.xlsx', '.csv')):
                print(f"Reading Excel/CSV file: {fname}")
                if "gst" in fname.lower():
                    gst_data = excel_reader.read_gst_returns(fpath)
                    print(f"GST data for {fname}: {gst_data}")
                    master_data["financial_data"].update(gst_data)
                    master_data["fraud_signals"] += gst_data.get("fraud_signals", [])
                elif "bank" in fname.lower():
                    bank_data = excel_reader.read_bank_statement(fpath)
                    print(f"Bank data for {fname}: {bank_data}")
                    master_data["financial_data"].update(bank_data)
                elif "mca" in fname.lower():
                    try:
                        import pandas as pd
                        df = pd.read_excel(fpath)
                        directors = df['Director'].tolist() if 'Director' in df else []
                        charges = df['Charge'].tolist() if 'Charge' in df else []
                        master_data["financial_data"]["directors"] = directors
                        master_data["financial_data"]["charges"] = charges
                        print(f"MCA data for {fname}: directors={directors}, charges={charges}")
                    except Exception as e:
                        print(f"MCA Excel reading failed: {e}")
        if gst_data and bank_data:
            cross_check = excel_reader.cross_check_gst_vs_bank(gst_data, bank_data)
            print(f"Cross-check GST vs Bank: {cross_check}")
            master_data["financial_data"].update(cross_check)
            master_data["fraud_signals"] += cross_check.get("fraud_signals", [])
    except Exception as e:
        print(f"Extraction failed: {e}")
    return master_data
