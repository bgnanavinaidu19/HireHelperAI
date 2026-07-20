import logging
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Setup logging
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    handlers=[
        logging.FileHandler("app.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("HireHelperAI")
logger.setLevel(logging.INFO)

# Global configurations
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
LLM_MODEL = "openrouter/auto"  # Can fallback to "openai/gpt-4o-mini" if needed

DB_PATH = "data/history.db"

# Default weights for Hybrid Scorer
DEFAULT_WEIGHTS = {
    "semantic": 0.35,
    "skills": 0.40,
    "requirements": 0.20,
    "bonus": 0.05
}

# Ensure directory for DB exists
os.makedirs("data", exist_ok=True)
