import os
from dotenv import load_dotenv

# Load environment variables from a .env file if it exists
load_dotenv()

# --- MODEL SETTINGS ---
MODEL_NAME = "gemini-2.5-pro"  # Use your specific model tier

# --- SCRAPING LIMITS ---
# Stop after finding this many jobs that match your Experience/CTC/Skills
MAX_JOBS_PER_SOURCE = 15  

# Maximum number of pages to navigate (Safety break)
MAX_PAGES = 5             

# Number of times to scroll down to trigger "Lazy Loading" of job cards
MAX_SCROLL_ATTEMPTS = 3   

# --- BROWSER SETTINGS ---
# Set to True to run without a visible window once testing is done
HEADLESS = False  

# Path to your ChromeDriver (Ensure this matches your local folder structure)
CHROME_DRIVER_PATH = r"drivers\chromedriver.exe"

# --- STEALTH & SAFETY ---
# Randomized delay range between actions to avoid bot detection (seconds)
MIN_DELAY = 3.0
MAX_DELAY = 6.0
