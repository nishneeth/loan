import os
from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import shutil
from agents import extractor, researcher, scorer

load_dotenv()
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/upload")
async def upload(files: list[UploadFile] = File(...)):
    import traceback
    saved_files = []
    try:
        print(f"Received files: {[file.filename for file in files]}")
        docs_folder = os.path.join(os.getcwd(), "documents")
        print(f"Saving files to: {docs_folder}")
        os.makedirs(docs_folder, exist_ok=True)
        for file in files:
            file_path = os.path.join(docs_folder, file.filename)
            try:
                with open(file_path, "wb") as f:
                    shutil.copyfileobj(file.file, f)
                saved_files.append(file.filename)
                print(f"Saved file: {file_path}")
            except Exception as fe:
                print(f"Failed to save file {file.filename}: {fe}")
                traceback.print_exc()
        if saved_files:
            return {"message": f"{len(saved_files)} files uploaded", "files": saved_files}
        else:
            return JSONResponse(status_code=500, content={"error": "No files saved. Check backend logs for details."})
    except Exception as e:
        print(f"Upload failed: {e}")
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/analyze")
async def analyze(request: Request):
    try:
        data = await request.json()
        company_name = data.get("company_name", "")
        promoter_name = data.get("promoter_name", "")
        sector = data.get("sector", "")
        officer_notes = data.get("officer_notes", "")
        loan_amount = float(data.get("loan_amount", 0))
        # Step 1: Extraction
        master_data = extractor.run_extraction("backend/documents/")
        master_data["financial_data"]["loan_amount"] = loan_amount
        # Step 2: Research
        research_data = researcher.run_research(company_name, promoter_name, sector)
        # Step 3: Scoring
        scoring_result = scorer.calculate_score(master_data, research_data, officer_notes)
        # Step 4: CAM Report
        cam_report_path = scorer.generate_cam_report(master_data, research_data, scoring_result, officer_notes)
        result = {
            "status": "complete",
            "score": scoring_result.get("total_score", 0),
            "decision": scoring_result.get("decision", ""),
            "recommended_amount": scoring_result.get("recommended_amount", 0),
            "interest_rate": scoring_result.get("interest_rate", 0),
            "explanation": scoring_result.get("explanation", ""),
            "fraud_signals": master_data.get("fraud_signals", []),
            "research_findings": research_data,
            "cam_report_path": cam_report_path,
            "five_cs": scoring_result.get("five_cs", {})
        }
        return result
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.get("/download/{filename}")
def download(filename: str):
    file_path = os.path.join("backend", "outputs", filename)
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", filename=filename)
    else:
        return JSONResponse(status_code=404, content={"error": "File not found"})

@app.get("/health")
def health():
    return {"status": "ok", "message": "Intelli-Credit is running"}
