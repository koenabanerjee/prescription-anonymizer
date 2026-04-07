from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import cv2
import numpy as np
import os
import easyocr
import re
import json
import google.generativeai as genai
from difflib import SequenceMatcher

# 🔑 ADD YOUR NEW API KEY
genai.configure(api_key="AIzaSyCbjya47OgcNlb7aGCy-UO4BkdGTl5LzPQ")

model = genai.GenerativeModel("gemini-2.5-flash")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

reader = easyocr.Reader(['en'])

OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)


# 🔥 FUZZY MATCH FUNCTION
def is_similar(a, b):
    return SequenceMatcher(None, a, b).ratio() > 0.7


# 🔥 GEMINI FUNCTION (STRICT)
def get_sensitive_data(text):
    prompt = f"""
Extract ONLY patient personal identifiers.

STRICT RULES:
- Include ONLY:
  - Patient Name
  - Phone number
- DO NOT include:
  - Address
  - Registration numbers
  - Card numbers
  - Hospital info
  - Medicines
  - Diagnosis

Return ONLY JSON list.

TEXT:
{text}
"""
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        print("Gemini error:", e)
        return "[]"


# 🔥 MAIN FUNCTION
def anonymize_image(image_bytes, filename):
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    results = reader.readtext(img)

    # Combine text for Gemini
    full_text = " ".join([res[1] for res in results])

    # 🔥 Get Gemini output
    sensitive_output = get_sensitive_data(full_text)

    print("Gemini Output:", sensitive_output)

    # 🔹 Parse JSON
    try:
        sensitive_list = json.loads(sensitive_output)
    except:
        sensitive_list = []

    # 🔥 FILTER BAD DETECTIONS
    filtered_pii = []
    for item in sensitive_list:
        item_lower = item.lower()

        # ❌ remove reg no / codes
        if any(x in item_lower for x in ["blda", "reg", "card"]):
            continue

        # ❌ remove long address-like strings
        if len(item.split()) > 4:
            continue

        filtered_pii.append(item)

    print("Filtered PII:", filtered_pii)

    # 🔥 MASKING
    for (bbox, text, prob) in results:
        text_lower = text.lower()

        for sensitive in filtered_pii:
            sensitive_lower = sensitive.lower()

            if (
                sensitive_lower in text_lower or
                any(word in text_lower for word in sensitive_lower.split()) or
                is_similar(sensitive_lower, text_lower)
            ):
                (top_left, _, bottom_right, _) = bbox
                x1, y1 = map(int, top_left)
                x2, y2 = map(int, bottom_right)

                padding = 5
                x1 = max(0, x1 - padding)
                y1 = max(0, y1 - padding)
                x2 = min(img.shape[1], x2 + padding)
                y2 = min(img.shape[0], y2 + padding)

                cv2.rectangle(img, (x1, y1), (x2, y2), (0, 0, 0), -1)

    # 🔥 SAVE OUTPUT
    output_path = os.path.join(OUTPUT_DIR, filename)
    cv2.imwrite(output_path, img)

    return output_path


# 🚀 API ROUTE
@app.post("/upload/")
async def upload_images(files: List[UploadFile] = File(...)):
    output_files = []

    for file in files:
        content = await file.read()
        output_path = anonymize_image(content, file.filename)
        output_files.append(output_path)

    return {
        "message": "Anonymization complete",
        "files": output_files
    }