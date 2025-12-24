from google import genai
import os

client = genai.Client(api_key="AIzaSyDVonXJY4BDx-2vLLklhJGVc3B0zP1dkf4")

for m in client.models.list():
    print(m.name)
