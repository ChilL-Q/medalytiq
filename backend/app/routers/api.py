import json
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from ..models import AnalyzeResponse, GeneratedReport, PatientMetadata
from ..services.ai import call_llm
from ..services.extraction import prepare_content_for_llm
from ..services.storage import remove_files, save_uploads


router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    """Simple liveness probe."""
    return {"status": "ok"}


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    files: List[UploadFile] = File(default=[]),
    text: Optional[str] = Form(default=None),
    metadata: Optional[str] = Form(default=None),
) -> AnalyzeResponse:
    """
    Accept medical documents and return a structured AI-generated report.

    Now supports Multimodal Analysis:
    - Files (PDFs/Images) are converted to imagery for the LLM to 'see'.
    - Text is passed as context.
    """
    parsed_metadata = None
    if metadata:
        try:
            parsed_metadata = PatientMetadata(**json.loads(metadata))
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="metadata must be valid JSON (e.g. {'age': 42, 'sex': 'female'})",
            ) from exc

    stored_files = []
    content_parts = []
    
    try:
        # 1. Save uploaded files to disk
        stored_files = await save_uploads(files)
        
        # 2. Add manual text if present
        extracted_text_display = ""
        if text and text.strip():
            manual_text = text.strip()
            extracted_text_display += f"[Manual Note]\n{manual_text}\n\n"
            content_parts.append({"text": manual_text})

        # 3. Prepare file content (Images/PDFs -> Image Parts)
        if stored_files:
            file_parts = await prepare_content_for_llm(stored_files)
            content_parts.extend(file_parts)
            extracted_text_display += f"[Attached {len(stored_files)} file(s) for visual analysis]"

        if not content_parts:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No content provided; supply a file or text description.",
            )

        # 4. Call LLM (Multimodal)
        report_data = await call_llm(
            content_parts=content_parts,
            metadata=parsed_metadata.model_dump() if parsed_metadata else None,
        )
        generated_report = GeneratedReport(**report_data)

        # 5. Return response
        # Note: 'extracted_text' in the response is now just a summary string since 
        # we aren't doing raw OCR text extraction anymore.
        return AnalyzeResponse(
            extracted_text=extracted_text_display.strip(),
            metadata=parsed_metadata,
            report=generated_report,
        )
        
    finally:
        await remove_files(stored_files)
