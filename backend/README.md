# Medalytiq Backend

Prototype FastAPI backend for Medalytiq. Handles uploads, basic OCR/text extraction, and calls a stubbed AI function.

## Quick start

1. **Setup Environment**
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Ingest Knowledge Base (RAG)**
   *Required for first run to download medical datasets.*
   ```bash
   python ingest_knowledge.py
   ```
   *This will download ~21,000 medical records/captions to `backend/data/knowledge_base.json`.*

3. **Run Server**
   ```bash
   uvicorn app.main:app --reload --port 8002
   ```

4. **API Usage**
   - Health Check: `GET http://localhost:8002/api/health`
   - Analysis: `POST http://localhost:8002/api/analyze` (Form data: `files`, `text`, `metadata`)

## Features
- **Multimodal AI**: Accepts PDFs, Images (X-rays, scans), and Text.
- **RAG (Retrieval-Augmented Generation)**: Enriches prompts with data from:
  - `MedQuad` (Medical Q&A)
  - `ROCOv2` (Radiology Captions)
  - Custom Visual Diagnostic Criteria
- **OCR**: Uses `pytesseract` and `pdfplumber` for text extraction.
- **Safety**: Outputs always include a disclaimer and avoid returning a definitive diagnosis.
