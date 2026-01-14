import base64
import json
import os
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from openai import AsyncOpenAI

from .rag import retrieve_context

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = AsyncOpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None


async def call_llm(content_parts: List[Dict[str, Any]], metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Call OpenAI (GPT-4o) with multimodal input to generate a clinical report.
    """
    if not client:
        return _return_placeholder_error("OPENAI_API_KEY not found in environment variables.")

    # 1. Prepare messages for Chat Completion
    # We need to convert our generic 'content_parts' (raw bytes) into OpenAI's expected format.
    # OpenAI expects: {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,..."}}
    
    meta_str = json.dumps(metadata) if metadata else "None"
    
    # We strip "User:" / "Patient:" labels that might trigger safety filters
    user_content = []
    
    # Combined context string
    context_text = f"Metadata: {meta_str}\n\n"
    
    for part in content_parts:
        if "text" in part:
            text_context = part['text']
            context_text += f"Text Note: {text_context}\n"
            
            # --- RAG RETRIEVAL ---
            # Retrieve similar knowledge based on text input
            print(f"DEBUG: Retrieving RAG context for: {text_context[:50]}...")
            rag_info = retrieve_context(text_context)
            if rag_info:
                context_text += f"\n[RAG Knowledge Support]\n{rag_info}\n"
            # ---------------------

        elif "data" in part and "mime_type" in part:
             b64_str = base64.b64encode(part["data"]).decode("utf-8")
             user_content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:{part['mime_type']};base64,{b64_str}",
                    "detail": "high"
                }
            })

    # Add text context last
    user_content.append({"type": "text", "text": context_text})

    system_instruction = """
    You are an AI assistant helping to extract and structure clinical observations from medical documents.
    
    TASK:
    1. Read the text and visual data (tables, handwritten notes, scan images).
    2. Extract ALL relevant clinical findings, measurements, and doctor's observations.
    3. Categorize them into the JSON fields below.
    
    SAFETY GUIDELINES:
    - Do NOT make a definite new diagnosis (e.g., do not say "Patient has pneumonia"). 
    - DO report visible findings (e.g., say "Image shows consolidation in lower left lobe" or "Lungs appear clear").
    - DO report textual findings (e.g., "Notes mention fever and cough").
    - If values are within standard ranges, list them in 'strengths'.
    - If values are HI/LO or findings are abnormal, list them in 'problems'.

    Output Schema (JSON):
    {
        "summary": "Comprehensive summary of the case and main findings.",
        "strengths": ["List all normal findings, e.g., 'Normal cardiac silhouette', 'Hemoglobin within range'"],
        "problems": ["List all abnormal findings, flags (H/L), or reported symptoms"],
        "hypotheses": ["List differential diagnoses or impressions *only if mentioned in the text/images* or strongly suggested by standard medical knowledge of these findings"],
        "recommendations": ["List follow-up steps (labs, imaging) relevant to these findings"],
        "disclaimer": "This is an AI-generated prototype report for professional review only. It is not medical advice or a diagnosis. The final decision belongs to the clinician."
    }
    """

    print(f"DEBUG: sending {len(user_content)} parts to OpenAI")
    try:
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_content}
            ],
            response_format={"type": "json_object"},
            temperature=0.0,
        )

        print(f"DEBUG: Full OpenAI Response: {response.model_dump_json(indent=2)}")

        choice = response.choices[0]
        if hasattr(choice.message, 'refusal') and choice.message.refusal:
            print(f"DEBUG: Refusal: {choice.message.refusal}")
            raise ValueError(f"OpenAI Refused: {choice.message.refusal}")

        content_str = choice.message.content
        if not content_str:
            raise ValueError(f"Empty response from OpenAI. Finish reason: {choice.finish_reason}. Refusal: {getattr(choice.message, 'refusal', 'None')}")

        try:
            data = json.loads(content_str)
        except json.JSONDecodeError:
            # Fallback if model returned text but not valid JSON (e.g. strict text)
            print(f"DEBUG: Failed to parse JSON: {content_str}")
            data = {
                "summary": "Report generation failed parsing.",
                "raw_report": content_str,
                "strengths": [], "problems": [], "hypotheses": [], "recommendations": []
            }
        
        # Ensure disclaimer
        data["disclaimer"] = (
            "This is an AI-generated prototype report for professional review only. "
            "It is not medical advice or a diagnosis. The final decision belongs to the clinician."
        )

        # Reconstruct "raw_report"
        raw_report_lines = [
            f"SUMMARY: {data.get('summary', '')}",
            "\nSTRENGTHS:",
            *[f"- {item}" for item in data.get('strengths', [])],
            "\nPROBLEMS / RISKS:",
            *[f"- {item}" for item in data.get('problems', [])],
            "\nHYPOTHESES:",
            *[f"- {item}" for item in data.get('hypotheses', [])],
            "\nRECOMMENDATIONS:",
            *[f"- {item}" for item in data.get('recommendations', [])],
        ]
        data["raw_report"] = "\n".join(raw_report_lines)

        return data

    except Exception as e:
        return _return_placeholder_error(f"Error calling OpenAI API: {str(e)}")


def _return_placeholder_error(message: str) -> Dict[str, Any]:
    return {
        "summary": "System Error",
        "strengths": [],
        "problems": [message],
        "hypotheses": [],
        "recommendations": [],
        "raw_report": f"Error: {message}",
        "disclaimer": "System Error - output not valid."
    }
