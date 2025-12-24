from google import genai
import sys
print("Python:", sys.version)
client = genai.Client(vertexai=True)
print("OK: Cliente Vertex AI creado")
