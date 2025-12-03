from fastapi import FastAPI, UploadFile, File, Form
import pytesseract
from PIL import Image
import io
import re

app = FastAPI(title="AI-Powered Amount Detection Service")


# ---------------- STEP 1: OCR + RAW TOKEN EXTRACTION ---------------- #

def extract_text_from_image(image_bytes):
    try:
        image = Image.open(io.BytesIO(image_bytes))
        text = pytesseract.image_to_string(image)
        return text
    except Exception:
        return ""


def extract_raw_tokens(text):
    tokens = re.findall(r"\d+\.?\d*%?", text)
    currency_hint = "INR" if "INR" in text or "Rs" in text or "₹" in text else None
    confidence = 0.70 if len(tokens) > 0 else 0

    if not tokens:
        return {
            "status": "no_amounts_found",
            "reason": "document too noisy"
        }

    return {
        "raw_tokens": tokens,
        "currency_hint": currency_hint,
        "confidence": confidence,
        "text": text
    }


# ---------------- STEP 2: NORMALIZATION ---------------- #

def normalize_digits(raw_tokens):
    corrected = []
    for t in raw_tokens:
        t = t.replace("O", "0").replace("o", "0").replace("l", "1").replace("I", "1")
        if "%" not in t:
            corrected.append(int(re.sub(r"\D", "", t)))
    return {
        "normalized_amounts": corrected,
        "normalization_confidence": 0.82
    }


# ---------------- STEP 3: CONTEXT CLASSIFICATION ---------------- #

def classify_amounts(text, amounts):
    mapping = []

    # Split text into segments by | or newline
    segments = re.split(r"[|\n]", text.lower())
    segments = [s.strip() for s in segments if s.strip()]

    for amount in amounts:
        assigned = False
        for seg in segments:
            # Extract all numbers in this segment
            nums_in_seg = re.findall(r"\d+", seg)
            # Check if the exact number exists
            if str(amount) in nums_in_seg:
                if "total" in seg:
                    mapping.append({"type": "total_bill", "value": amount})
                    assigned = True
                    break
                elif "paid" in seg:
                    mapping.append({"type": "paid", "value": amount})
                    assigned = True
                    break
                elif "due" in seg:
                    mapping.append({"type": "due", "value": amount})
                    assigned = True
                    break
        if not assigned:
            mapping.append({"type": "unknown", "value": amount})

    return {"amounts": mapping, "confidence": 0.95}



# ---------------- STEP 4: FINAL OUTPUT ---------------- #

def build_final_output(classified, text, currency):
    final = []
    for amt in classified["amounts"]:
        value = amt["value"]
        amt_type = amt["type"]

        # Extract sentence containing the amount
        match = re.search(rf".*?{value}.*", text)
        source = f"text: '{match.group(0)}'" if match else "unknown"

        final.append({
            "type": amt_type,
            "value": value,
            "source": source
        })

    return {
        "currency": currency or "INR",
        "amounts": final,
        "status": "ok"
    }


# ---------------- API ENDPOINTS ---------------- #

@app.post("/process/text")
def process_text(text: str = Form(...)):
    raw = extract_raw_tokens(text)
    if "status" in raw:
        return raw

    normalized = normalize_digits(raw["raw_tokens"])
    classified = classify_amounts(raw["text"], normalized["normalized_amounts"])
    final = build_final_output(classified, raw["text"], raw["currency_hint"])
    return final


@app.post("/process/image")
async def process_image(file: UploadFile = File(...)):
    image_bytes = await file.read()
    text = extract_text_from_image(image_bytes)

    raw = extract_raw_tokens(text)
    if "status" in raw:
        return raw

    normalized = normalize_digits(raw["raw_tokens"])
    classified = classify_amounts(raw["text"], normalized["normalized_amounts"])
    final = build_final_output(classified, raw["text"], raw["currency_hint"])
    return final
