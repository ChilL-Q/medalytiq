import json
import os
from pathlib import Path
from datasets import load_dataset

# Configuration
OUTPUT_DIR = Path("backend/data")
OUTPUT_FILE = OUTPUT_DIR / "knowledge_base.json"

# Datasets to ingest
# 1. MedQuad: General Medical QA
DATASET_MEDQUAD = "keivalya/MedQuad-MedicalQnADataset"
# 2. ROCOv2: Radiology Captions (Visual grounding)
DATASET_ROCO = "eltorio/ROCOv2-radiology"

def ingest_knowledge():
    data = []
    
    # --- 1. Ingest FULL MedQuad ---
    print(f"Loading FULL dataset: {DATASET_MEDQUAD}...")
    try:
        ds_mq = load_dataset(DATASET_MEDQUAD, split="train", streaming=True)
        count_mq = 0
        for sample in ds_mq:
            # MedQuad usage: 'Question', 'Answer'
            question = sample.get("Question", "")
            answer = sample.get("Answer", "")
            
            # Skip very short useless entries
            if len(answer) < 20: 
                continue

            entry = {
                "title": question,
                "content": f"Q: {question}\n\nA: {answer}",
                "id": f"mq_{sample.get('id', count_mq)}",
                "source": "MedQuad"
            }
            data.append(entry)
            count_mq += 1
            if count_mq % 1000 == 0:
                print(f"Processed {count_mq} MedQuad articles...")
                
        print(f"Finished MedQuad. Total: {count_mq}")

    except Exception as e:
        print(f"Error loading MedQuad: {e}")

    # --- 2. Ingest ROCOv2 (Radiology Captions) ---
    # This gives the AI "visual intuition" by showing how doctors describe images.
    # We will limit this to ~5000 high quality captions to avoid noise.
    print(f"Loading Radiology Captions: {DATASET_ROCO}...")
    try:
        # ROCOv2 often has 'caption', 'sem_types', 'cuis'
        ds_roco = load_dataset(DATASET_ROCO, split="train", streaming=True)
        count_roco = 0
        max_roco = 5000
        
        for sample in ds_roco:
            if count_roco >= max_roco:
                break
            
            caption = sample.get("caption", "")
            if len(caption) < 30: # Skip junk
                continue
                
            entry = {
                "title": "Radiology Finding Case Example",
                "content": f"Clinical Image Description: {caption}",
                "id": f"roco_{sample.get('id', count_roco)}",
                "source": "ROCOv2"
            }
            data.append(entry)
            count_roco += 1
            if count_roco % 500 == 0:
                print(f"Processed {count_roco} Radiology captions...")
                
        print(f"Finished ROCOv2. Total: {count_roco}")

    except Exception as e:
        print(f"Error loading ROCOv2: {e}")

    # --- 3. MERGE MANUAL VISUAL CRITERIA ---
    visual_criteria_path = OUTPUT_DIR / "visual_criteria.json"
    if visual_criteria_path.exists():
        print(f"Found visual criteria file at {visual_criteria_path}")
        try:
            with open(visual_criteria_path, "r", encoding="utf-8") as f:
                manual_data = json.load(f)
                for i, item in enumerate(manual_data):
                    item["id"] = f"manual_visual_{i}"
                    item["source"] = "Manual_Criteria"
                    data.append(item)
                print(f"Merged {len(manual_data)} visual criteria entries.")
        except Exception as e:
            print(f"Error merging visual criteria: {e}")
            
    print(f"Saving TOTAL {len(data)} knowledge entries to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("Knowledge ingestion complete!")

if __name__ == "__main__":
    # Adjust path if running from inside backend dir
    if Path("data").exists() or Path("app").exists():
        # We are likely in backend/
        OUTPUT_DIR = Path("data")
        OUTPUT_FILE = OUTPUT_DIR / "knowledge_base.json"
    
    ingest_knowledge()
