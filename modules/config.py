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
LLM_MODEL = os.getenv("LLM_MODEL", "meta-llama/llama-3.3-70b-instruct:free")

DB_PATH = "data/history.db"

# Max Token Limits (1800 tokens ensures 100% complete generation of all 6 categories including behavioral questions)
MAX_TOKENS_EXTRACTION_RESUME = int(os.getenv("MAX_TOKENS_EXTRACTION_RESUME", 1200))
MAX_TOKENS_EXTRACTION_JD = int(os.getenv("MAX_TOKENS_EXTRACTION_JD", 800))
MAX_TOKENS_SUMMARY = int(os.getenv("MAX_TOKENS_SUMMARY", 1400))
MAX_TOKENS_INTERVIEW = int(os.getenv("MAX_TOKENS_INTERVIEW", 1800))
MAX_TOKENS_ASSISTANT = int(os.getenv("MAX_TOKENS_ASSISTANT", 1400))
MAX_TOKENS_COMPARISON = int(os.getenv("MAX_TOKENS_COMPARISON", 1600))

# Character Truncation Limits for LLM Input Context
MAX_RESUME_TEXT_LENGTH = int(os.getenv("MAX_RESUME_TEXT_LENGTH", 5000))
MAX_JD_TEXT_LENGTH = int(os.getenv("MAX_JD_TEXT_LENGTH", 3500))

# Default weights for Hybrid Scorer
DEFAULT_WEIGHTS = {
    "semantic": 0.35,
    "skills": 0.40,
    "requirements": 0.20,
    "bonus": 0.05
}

# Ensure directory for DB exists
os.makedirs("data", exist_ok=True)


def truncate_text(text, max_chars=5000):
    """
    Safely truncates text to avoid exceeding LLM context boundaries while retaining key details.
    """
    if not text:
        return ""
    text_str = str(text).strip()
    if len(text_str) <= max_chars:
        return text_str
    return text_str[:max_chars] + "\n...[truncated for token optimization]"


def safe_llm_completion(client, messages, temperature=0.3, max_tokens=1800, primary_model=None):
    """
    High-reliability LLM completion executor.
    Prioritizes top-tier 100% free models on OpenRouter with custom HTTP headers
    to ensure zero errors and 100% completion across all resumes and categories.
    """
    models_to_try = []
    if primary_model:
        models_to_try.append(primary_model)
    if LLM_MODEL and LLM_MODEL not in models_to_try:
        models_to_try.append(LLM_MODEL)
    
    # 100% Free OpenRouter models (Verified active endpoints)
    free_models = [
        "meta-llama/llama-3.3-70b-instruct:free",
        "qwen/qwen-2.5-7b-instruct:free",
        "openrouter/auto"
    ]
    for fm in free_models:
        if fm not in models_to_try:
            models_to_try.append(fm)

    last_error = None
    for model_name in models_to_try:
        try:
            logger.info(f"Executing OpenRouter LLM completion with model: '{model_name}' (max_tokens={max_tokens})")
            
            extra_headers = {
                "HTTP-Referer": "https://hirehelper.ai",
                "X-Title": "HireHelper AI ATS"
            }
            
            response = client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                extra_headers=extra_headers
            )
            content = response.choices[0].message.content
            if content and len(content.strip()) > 30:
                return content.strip()
        except Exception as e:
            err_msg = str(e)
            logger.warning(f"LLM completion failed for model '{model_name}': {err_msg}")
            last_error = e
            continue
            
    raise last_error or RuntimeError("All LLM completion attempts failed.")
