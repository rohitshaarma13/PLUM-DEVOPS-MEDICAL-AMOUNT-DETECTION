# AI-Powered Amount Detection from Medical Bills

This backend service extracts, normalizes, classifies, and returns financial 
amounts from medical bills (text or image).

## Features
✔ OCR extraction (image → text)  
✔ Raw numeric token extraction  
✔ Currency detection  
✔ OCR digit correction (Normalization)  
✔ Context-based classification  
✔ Final JSON with provenance  
✔ Guardrails: noisy documents handled  

## Endpoints

### /process/text
POST Form input:
- text: raw string

### /process/image
POST multipart:
- file: medical bill image

## How to Run
- pip install -r requirements.txt
- uvicorn main:app --reload