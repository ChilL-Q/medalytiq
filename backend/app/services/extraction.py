import io
from pathlib import Path
from typing import Any, Dict, List, Union

from fastapi.concurrency import run_in_threadpool


async def prepare_content_for_llm(file_paths: List[Path]) -> List[Dict[str, Any]]:
    """
    Convert files into a list of content parts for Google Gemini (Multimodal).
    
    - PDFs are converted to a series of images (one per page).
    - Images are loaded as raw bytes.
    - Text files are read as text.
    """
    content_parts: List[Dict[str, Any]] = []

    for path in file_paths:
        suffix = path.suffix.lower()

        try:
            if suffix == ".pdf":
                # Render PDF pages to images
                parts = await run_in_threadpool(_pdf_to_image_parts, path)
                content_parts.extend(parts)
            
            elif suffix in {".png", ".jpg", ".jpeg", ".webp"}:
                # Load image raw bytes
                part = await run_in_threadpool(_load_image_part, path, suffix)
                content_parts.append(part)
            
            elif suffix in {".txt", ".md"}:
                # Load text
                text = path.read_text(encoding="utf-8", errors="ignore")
                content_parts.append({"text": f"--- File: {path.name} ---\n{text}"})
            
            else:
                print(f"Skipping unsupported file for multimodal: {path.name}")

        except Exception as exc:
            print(f"Failed to process {path.name}: {exc}")
            # We silently skip failed files or pages to keep the rest intact

    return content_parts


def _pdf_to_image_parts(path: Path) -> List[Dict[str, Any]]:
    """Use pypdfium2 to render PDF pages as high-res images."""
    try:
        import pypdfium2 as pdfium
    except ImportError:
        print("pypdfium2 not installed via requirement, falling back or erroring.")
        return []

    parts = []
    pdf = pdfium.PdfDocument(str(path))
    
    # Iterate through pages
    for i in range(len(pdf)):
        page = pdf[i]
        # Render to a PIL bitmap at 2x scale (144 dpi) for better legibility
        bitmap = page.render(scale=2.0)
        pil_image = bitmap.to_pil()
        
        # Convert to bytes
        buf = io.BytesIO()
        pil_image.save(buf, format="JPEG", quality=85)
        byte_data = buf.getvalue()

        parts.append({
            "mime_type": "image/jpeg",
            "data": byte_data
        })
    
    return parts


def _load_image_part(path: Path, suffix: str) -> Dict[str, Any]:
    """Read image file bytes."""
    mime_type = "image/jpeg"
    if suffix == ".png":
        mime_type = "image/png"
    elif suffix == ".webp":
        mime_type = "image/webp"
    
    return {
        "mime_type": mime_type,
        "data": path.read_bytes()
    }
