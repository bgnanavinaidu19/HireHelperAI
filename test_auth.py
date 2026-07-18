import os
from dotenv import load_dotenv

load_dotenv()

print("API Key:", os.getenv("GOOGLE_API_KEY")[:12])

print("GOOGLE_API_KEY env exists:", os.getenv("GOOGLE_API_KEY") is not None)
print("GOOGLE_API_KEY starts with:", os.getenv("GOOGLE_API_KEY")[:3])