import os, json
from google import genai

client = genai.Client(api_key="AIzaSyDVonXJY4BDx-2vLLklhJGVc3B0zP1dkf4")

pdf_path = "PDFS/AmarokV6_Volks.pdf"
# 1) Upload
f = client.files.upload(file=pdf_path)  # devuelve un file handle/id

# 2) Pregunta
prompt = "Cuantos airbags tiene y en que parte del documento lo indica? Responde corto."

resp = client.models.generate_content(
    model="gemini-2.0-flash",
    contents=[pdf_path, prompt]
)

print(resp.text)
