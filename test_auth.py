import os
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("OPENROUTER_API_KEY")

if key:
    print("OPENROUTER_API_KEY exists:", True)
    print("Key prefix:", key[:12] + "...")
else:
    print("❌ OPENROUTER_API_KEY is missing from environment!")