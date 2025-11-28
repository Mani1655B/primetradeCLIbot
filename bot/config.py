from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

@dataclass
class AppConfig:
    api_key: str
    api_secret: str
    base_url: str = "https://testnet.binancefuture.com"

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
else:
    load_dotenv()  # Fallback to any existing env

def load_config() -> AppConfig:
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    if not api_key or not api_secret:
        raise ValueError("Missing BINANCE_API_KEY or BINANCE_API_SECRET environment variables.")
    return AppConfig(api_key=api_key, api_secret=api_secret)
