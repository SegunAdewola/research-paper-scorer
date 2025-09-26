"""
Configuration settings for the Research Paper Scorer
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# Processing Settings
BATCH_SIZE = int(os.getenv("BATCH_SIZE", 3))
MAX_WORKERS = int(os.getenv("MAX_WORKERS", 2))
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "gemini")

# Paths
BASE_DIR = Path(__file__).parent
DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))
TEMPLATES_DIR = Path(os.getenv("TEMPLATES_DIR", "./templates"))
LOGS_DIR = Path(os.getenv("LOGS_DIR", "./logs"))

# Data subdirectories
PENDING_DIR = DATA_DIR / "pending"
PROCESSING_DIR = DATA_DIR / "processing"
COMPLETED_DIR = DATA_DIR / "completed"
FAILED_DIR = DATA_DIR / "failed"
OUTPUTS_DIR = DATA_DIR / "outputs"

# Default output columns
DEFAULT_OUTPUT_COLUMNS = [
    "Paper_Name",
    "DOI",
    "Title",
    "Authors",
    "Year",
    "Journal",
    "Citations",
    "Summary",
    "Key_Findings",
    "DOI_Link",
    "Novelty_Score",
    "Novelty_Justification",
    "Methodology_Score",
    "Methodology_Justification",
    "Impact_Score",
    "Impact_Justification",
    "Clarity_Score",
    "Clarity_Justification",
    "Average_Score",
    "Processing_Date",
    "Model_Used"
]

# Create directories if they don't exist
def setup_directories():
    """Create all necessary directories"""
    directories = [
        DATA_DIR,
        PENDING_DIR,
        PROCESSING_DIR,
        COMPLETED_DIR,
        FAILED_DIR,
        OUTPUTS_DIR,
        LOGS_DIR,
        TEMPLATES_DIR / "scoring_prompts",
        TEMPLATES_DIR / "output_formats"
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)

if __name__ == "__main__":
    setup_directories()
    print("✅ Directory structure created")
