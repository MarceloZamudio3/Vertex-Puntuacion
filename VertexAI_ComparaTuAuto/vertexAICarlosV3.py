import os
import json
import glob

from google.oauth2 import service_account
import vertexai
from vertexai.preview.generative_models import GenerativeModel, Part

# =========================================================
# CONFIGURACION
# =========================================================

SERVICE_ACCOUNT_FILE = r"D:\EuroMotors\GeminiPDF\ClaveCarlos.json"
PROJECT_ID = "project-3275a620-9965-4a34-918"
LOCATION = "us-central1"
MODEL_NAME = "gemini-2.5-pro"

credentials = service_account.Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE
)

vertexai.init(
    project=PROJECT_ID,
    location=LOCATION,
    credentials=credentials
)

# =========================================================
# PROMPT 
# =========================================================
PROMPT_TEMPLATE = """
Lee el PDF adjunto como lo haria un humano, no como codigo.

El documento es una ficha tecnica visual de un vehiculo.
Puede contener tablas, simbolos, checks, puntos, guiones o espacios vacios.
Puede haber versiones que compartan visualmente el mismo valor para una caracteristica.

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
- NO asumas valores porque otras versiones los tengan
- Mantén el texto tal como aparece; solo interpreta simbolos visuales

INTERPRETACION DE SIMBOLOS:
- Simbolos de afirmacion (✔, ■, •, √, SI, S) significan "SI"
- Guiones "-", "--", "---", "x" y celdas vacias significan "NO"

REGLA CRITICA PARA EL VALOR "SI":
- Usa "SI" UNICAMENTE cuando el simbolo afirmativo sea claramente visible,
  bien alineado con la version correcta y sin ambiguedad visual.
- Si el simbolo es pequeno, esta borroso, compartido entre versiones
  o la alineacion no es clara, NO uses "SI".
- Ante cualquier duda visual, utiliza "NO".

REGLA IMPORTANTE:
- No asumas que una caracteristica esta presente solo porque otras versiones la tengan.
- No infieras presencia por contexto general del modelo o del vehiculo.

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

        return json.loads(response.text)

    except Exception as e:
        print(f"ERROR Gemini procesando {pdf_path}: {e}")
        return None

# =========================================================
# PROCESAMIENTO POR MARCA (UN JSON POR CARPETA)
# =========================================================

def process_brand_folder(brand_path: str, brand_name: str):

    results = []
    pdf_files = glob.glob(os.path.join(brand_path, "*.pdf"))

    if not pdf_files:
        return

    print(f"\nINFO: Procesando marca {brand_name} ({len(pdf_files)} PDFs)")

    for pdf_path in pdf_files:
        file_name = os.path.basename(pdf_path)
        print(f"INFO: {brand_name}/{file_name}")

        data = extract_data_from_pdf(pdf_path, brand_name)

        if not data or not isinstance(data, dict):
            print(f"ERROR: Fallo extraccion {file_name}")
            continue

        data["archivo_fuente"] = file_name
        results.append(data)

    if not results:
        print(f"ERROR: No se genero data valida para {brand_name}")
        return

    output_path = os.path.join(
        brand_path,
        f"{brand_name}_fichas_tecnicas.json"
    )

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"OK: JSON generado -> {output_path}")

# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":

    ROOT_PDF_DIRECTORY = r"D:\EuroMotors\GeminiPDF\PDFS"

    for brand in os.listdir(ROOT_PDF_DIRECTORY):

        brand_path = os.path.join(ROOT_PDF_DIRECTORY, brand)

        if os.path.isdir(brand_path):
            process_brand_folder(brand_path, brand)

    print("\n--- PROCESAMIENTO COMPLETO FINALIZADO ---")
