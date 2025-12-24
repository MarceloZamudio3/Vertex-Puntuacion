import os
import json
import glob

from google.oauth2 import service_account
import vertexai
from vertexai.preview.generative_models import GenerativeModel, Part

# =========================================================
# CONFIGURACION DE CREDENCIALES Y PROYECTO
# =========================================================

SERVICE_ACCOUNT_FILE = r"D:\EuroMotors\GeminiPDF\ClaveCarlos.json"

credentials = service_account.Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE
)

PROJECT_ID = "project-3275a620-9965-4a34-918"
LOCATION = "us-central1"

vertexai.init(
    project=PROJECT_ID,
    location=LOCATION,
    credentials=credentials
)

# =========================================================
# MODELO
# =========================================================

MODEL_NAME = "gemini-2.5-pro"

# =========================================================
# PROMPT BASE
# =========================================================

PROMPT_TEMPLATE = """
Lee el PDF adjunto como lo haria un humano, no como codigo.

El documento es una ficha tecnica visual de un vehiculo.
Puede contener tablas, simbolos, checks, puntos, guiones o espacios vacios.
Además puede haber versiones que compartan el mismo valor para una caracteristica.

CONTEXTO EXTERNO:
- La ficha tecnica pertenece a la marca: "{MARCA_DIRECTORIO}"
- Usa esta informacion solo como referencia si el PDF no contradice explicitamente la marca.

Tu tarea es TRANSFORMAR TODA la ficha tecnica completa en una representacion
estructurada en JSON, sin perder informacion.

REGLAS GENERALES:
- NO resumas
- NO elimines caracteristicas
- NO inventes informacion
- NO normalices nombres de caracteristicas
- NO completes campos faltantes
- NO mezcles informacion entre versiones
- Mantén el texto tal como aparece, solo interpreta simbolos

INTERPRETACION DE SIMBOLOS:
- Simbolos de afirmacion, Checks, cuadrados, "S", "SI", "■", "•", "√" significan "SI"
- Guiones "-", "--", "---", "x", celdas vacias, ausencia visual o simbolos que claramente indiquen un negativo significan "NO"

IDIOMA Y CLAVES:
- Usa SIEMPRE claves en español
- Usa EXACTAMENTE estas claves:
  "marca", "modelo", "versiones", "categorias"

ESTRUCTURA OBLIGATORIA DEL JSON:
{
  "marca": "...",
  "modelo": "...",
  "versiones": [
    {
      "nombre": "...",
      "categorias": {
        "NOMBRE_CATEGORIA": {
          "Caracteristica exacta del PDF": "SI | NO | texto"
        }
      }
    }
  ]
}

FORMATO DE SALIDA:
- Devuelve EXCLUSIVAMENTE JSON VALIDO
- NO incluyas texto fuera del JSON
"""

# =========================================================
# EXTRACCION DE UN PDF
# =========================================================

def extract_data_from_pdf(pdf_path: str, marca_directorio: str):

    try:
        with open(pdf_path, "rb") as f:
            pdf_bytes = f.read()

        pdf_part = Part.from_data(
            data=pdf_bytes,
            mime_type="application/pdf"
        )

    except Exception as e:
        print(f"ERROR cargando PDF {pdf_path}: {e}")
        return None

    prompt = PROMPT_TEMPLATE.replace("{MARCA_DIRECTORIO}", marca_directorio)

    try:
        model = GenerativeModel(MODEL_NAME)

        response = model.generate_content(
            [prompt, pdf_part],
            generation_config={
                "response_mime_type": "application/json",
                "temperature": 0.0
            }
        )

        if not response.text:
            print(f"ERROR: Respuesta vacia para {pdf_path}")
            return None

        data = json.loads(response.text)
        return data

    except Exception as e:
        print(f"ERROR Gemini procesando {pdf_path}: {e}")
        return None

# =========================================================
# PROCESAMIENTO EN BATCH POR MARCA
# =========================================================

def batch_process_pdfs(root_pdf_directory: str):

    all_results = []

    for marca in os.listdir(root_pdf_directory):

        marca_path = os.path.join(root_pdf_directory, marca)

        if not os.path.isdir(marca_path):
            continue

        pdf_files = glob.glob(os.path.join(marca_path, "*.pdf"))

        if not pdf_files:
            continue

        print(f"\nINFO: Procesando marca: {marca} ({len(pdf_files)} archivos)")

        for pdf_path in pdf_files:

            file_name = os.path.basename(pdf_path)
            print(f"INFO: Procesando {marca}/{file_name}")

            extracted_data = extract_data_from_pdf(pdf_path, marca)

            if not extracted_data:
                print(f"ERROR: Extraccion fallida para {file_name}")
                continue

            # =====================================================
            # NORMALIZACION CRITICA DE RESPUESTA
            # =====================================================

            # Caso: Gemini devuelve lista
            if isinstance(extracted_data, list):
                if len(extracted_data) == 1:
                    extracted_data = extracted_data[0]
                else:
                    print(f"ERROR: Respuesta lista multiple en {file_name}")
                    continue

            # Caso: formato invalido
            if not isinstance(extracted_data, dict):
                print(f"ERROR: Formato invalido en {file_name}")
                continue

            # Agregar archivo fuente
            extracted_data["archivo_fuente"] = file_name

            all_results.append(extracted_data)

    if not all_results:
        print("ERROR: No se pudo extraer datos de ningun archivo.")
        return

    # =====================================================
    # GUARDAR JSON FINAL
    # =====================================================

    output_filename = "resultado_fichas_tecnicas_completo.json"

    with open(output_filename, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)

    print("\n--- PROCESAMIENTO FINALIZADO ---")
    print(f"Archivo generado: {output_filename}")

# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":

    PDF_INPUT_DIRECTORY = r"D:\EuroMotors\GeminiPDF\PDFS"

    batch_process_pdfs(PDF_INPUT_DIRECTORY)
