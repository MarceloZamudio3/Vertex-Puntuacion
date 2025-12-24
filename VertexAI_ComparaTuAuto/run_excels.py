import os
import json
import glob
from pathlib import Path

import pandas as pd
from google.oauth2 import service_account
import vertexai
from vertexai.preview.generative_models import GenerativeModel

# =========================
# CONFIG
# =========================
SERVICE_ACCOUNT_FILE = r"D:\HomeUse\azamudiob\Desktop\VERTEX IA\VertexAI_ComparaTuAuto\ClaveCarlos.json"

PROJECT_ID = "project-3275a620-9965-4a34-918"
LOCATION = "us-central1"
MODEL_NAME = "gemini-2.5-pro"

ROOT = Path(r"D:\HomeUse\azamudiob\Desktop\VERTEX IA\VertexAI_ComparaTuAuto")
INPUTS = ROOT / "inputs"
EXCELS_DIR = INPUTS / "excels_ordenados"
OUT_DIR = ROOT / "outputs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

JSON_MODELO_PATH = INPUTS / "json_modelo.json"
REGLAS_PATH = INPUTS / "reglas.json"

credentials = service_account.Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE)

vertexai.init(project=PROJECT_ID, location=LOCATION, credentials=credentials)
model = GenerativeModel(MODEL_NAME)

# =========================
# PROMPT
# =========================
PROMPT_TEMPLATE = """
Objetivo:
Genera un JSON de salida con EXACTAMENTE la misma estructura del JSON MODELO,
pero para los modelos contenidos en EXCEL INFO, aplicando el JSON DE REGLAS.

Reglas críticas:
- Mantén EXACTAMENTE la estructura del JSON MODELO (mismas claves y niveles).
- Reemplaza "modelo_version" por el nombre del modelo/versión del Excel.
- "items" SOLO contiene valores (sin nombres).
- El orden de "items" debe ser EXACTAMENTE el orden definido en JSON DE REGLAS.
- Si un campo está vacío o dice "NO ESPECIFICA" => null.
- No omitas ningún valor: todos los campos deben aparecer aunque sean null.
- Los nombres no coinciden exactamente: aplica mapeo/fuzzy matching e infiere correspondencias.

FORMATO DE SALIDA:
- Devuelve EXCLUSIVAMENTE JSON válido.
- No incluyas texto fuera del JSON.

JSON MODELO (estructura de referencia):
{JSON_MODELO}

JSON DE REGLAS:
{JSON_REGLAS}

EXCEL INFO (contenido tabular):
{EXCEL_TEXT}
"""

def load_json_text(path: Path) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

JSON_MODELO_TEXT = load_json_text(JSON_MODELO_PATH)
REGLAS_TEXT = load_json_text(REGLAS_PATH)

def excel_to_text(excel_path: Path, max_rows: int = 5000) -> str:
    """
    Convierte el Excel a un texto tipo CSV (sin índices).
    Si es enorme, truncamos filas para evitar prompts gigantes.
    """
    df = pd.read_excel(excel_path, engine="openpyxl")
    if len(df) > max_rows:
        df = df.head(max_rows)
    # separador tab para que sea más legible que coma si hay comas en texto
    return df.to_csv(index=False, sep="\t")

def run_one_excel(excel_path: Path) -> dict | None:
    excel_text = excel_to_text(excel_path)

    prompt = PROMPT_TEMPLATE.format(
        JSON_MODELO=JSON_MODELO_TEXT,
        JSON_REGLAS=REGLAS_TEXT,
        EXCEL_TEXT=excel_text
    )

    try:
        resp = model.generate_content(
            [prompt],
            generation_config={
                "response_mime_type": "application/json",
                "temperature": 0.0
            }
        )
        if not resp.text:
            print(f"ERROR: respuesta vacía -> {excel_path.name}")
            return None
        return json.loads(resp.text)
    except Exception as e:
        print(f"ERROR Gemini -> {excel_path.name}: {e}")
        return None

def main():
    excel_files = sorted(glob.glob(str(EXCELS_DIR / "*.xlsx")))
    if not excel_files:
        print(f"No hay excels en: {EXCELS_DIR}")
        return

    print(f"Encontrados {len(excel_files)} excels.")

    for x in excel_files:
        excel_path = Path(x)
        print(f"\nProcesando: {excel_path.name}")

        out_json = run_one_excel(excel_path)
        if out_json is None:
            continue

        out_path = OUT_DIR / f"{excel_path.stem}_puntuado.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(out_json, f, ensure_ascii=False, indent=2)

        print(f"OK -> {out_path}")

    print("\n--- FINALIZADO ---")

if __name__ == "__main__":
    main()
