"""Central settings. Override any of them in a .env file."""
import os

from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME", "openai/gpt-oss-120b")   # served by Groq
TEMPERATURE = float(os.getenv("TEMPERATURE", "0"))
MAX_LLM_CALLS = int(os.getenv("MAX_LLM_CALLS", "8"))          # loop guard per question
ARTICLE_CHARS = int(os.getenv("ARTICLE_CHARS", "3000"))       # keeps within free-tier token limits
# Wikimedia asks API clients to identify themselves.
USER_AGENT = os.getenv("WIKI_USER_AGENT", "MSSE-ResearchAgent/1.0 (university coursework)")
