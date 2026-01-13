import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import shutil
import tempfile
from typing import List, Optional
from services.gemini_extractor import process_pdf

app = FastAPI(title="Antimath API", version="0.1.0")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "Welcome to Antimath API"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/upload")
async def upload_pdf(file: UploadFile = File(...)):
    print(
        f"=== Upload request received: {file.filename}, content_type: {file.content_type} ==="
    )
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400, detail="Invalid file type. Only PDF allowed."
        )

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
            shutil.copyfileobj(file.file, tmp_file)
            tmp_path = tmp_file.name
            print(f"=== Temp file created: {tmp_path} ===")

        try:
            # Process the PDF using Gemini
            # Limiting to 3 pages for now as per previous logic, can be parameterized later
            print(f"=== Starting PDF processing ===")
            result = process_pdf(tmp_path, max_pages=3)
            print(
                f"=== PDF processing complete. Problems extracted: {len(result.get('problems', []))} ==="
            )
            print(f"=== Page images: {len(result.get('page_images', []))} ===")
            return {
                "filename": file.filename,
                "problems": result["problems"],
                "page_images": result["page_images"],
            }
        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    except Exception as e:
        print(f"=== ERROR during processing: {str(e)} ===")
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
