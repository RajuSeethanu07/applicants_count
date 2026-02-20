import re
import time
import random
from difflib import SequenceMatcher
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from config import CHROME_DRIVER_PATH, HEADLESS, MAX_JOBS_PER_SOURCE


# -------------------- HELPER: THE MASTER TECH DICTIONARY --------------------

def fuzzy_match(a, b, threshold=0.85):
    return SequenceMatcher(None, a, b).ratio() >= threshold


def matches_skills_relaxed(description, skills):
    """
    Advanced Matching:
    - Uses synonym dictionary
    - Uses fuzzy matching
    - Requires 60% skills match
    - Minimum 2 skills rule
    """
    if not skills:
        return True

    desc_lower = description.lower()
    match_count = 0

    # 🌍 UNIVERSAL TAXONOMY
    synonyms = {

        # DATA SCIENCE, AI, ML
        "machine learning": ["ml", "machine learning", "scikit", "sklearn", "xgboost", "predictive"],
        "deep learning": ["dl", "deep learning", "pytorch", "tensorflow", "keras", "neural networks"],
        "nlp": ["nlp", "natural language processing", "bert", "transformers", "llm", "genai"],
        "python": ["python", "py", "pandas", "numpy", "flask", "django", "fastapi"],
        "sql": ["sql", "mysql", "postgresql", "postgres", "nosql", "mongodb", "db"],

        # FULL STACK
        "java": ["java", "spring boot", "springboot", "hibernate", "microservices", "j2ee"],
        "javascript": ["js", "javascript", "typescript", "ts", "es6"],
        "react": ["react", "reactjs", "redux", "nextjs"],
        "node": ["node", "nodejs", "express", "npm"],
        "angular": ["angular", "angularjs", "rxjs"],
        "html/css": ["html", "css", "tailwind", "bootstrap", "sass"],

        # DEVOPS, CLOUD
        "devops": ["devops", "sre", "ci/cd", "jenkins", "gitlab", "pipelines"],
        "kubernetes": ["k8s", "kubernetes", "helm", "eks", "gke", "aks", "docker"],
        "terraform": ["terraform", "iac", "ansible", "cloudformation", "pulumi"],
        "aws": ["aws", "amazon", "ec2", "s3", "lambda", "rds", "cloud"],
        "azure": ["azure", "aks", "microsoft cloud"],
        "gcp": ["gcp", "google cloud", "bigquery"],

        # QA, CYBER, DATA ENG
        "qa automation": ["qa", "automation", "selenium", "cypress", "playwright", "testing"],
        "cybersecurity": ["cyber", "infosec", "security", "pentest", "soc", "siem"],
        "data engineering": ["etl", "data pipeline", "spark", "hadoop", "kafka", "redshift"],
        "technical support": ["support", "helpdesk", "troubleshooting", "jira", "servicenow", "sla"]
    }

    for s in skills:
        s_clean = s.lower().strip()
        targets = synonyms.get(s_clean, [s_clean])

        skill_matched = False

        for target in targets:
            target = target.lower()

            # Word boundary check for short words
            if len(target) <= 2:
                if re.search(rf"\b{re.escape(target)}\b", desc_lower):
                    skill_matched = True
                    break
            else:
                if target in desc_lower:
                    skill_matched = True
                    break

            # 🔥 Fuzzy fallback
            if fuzzy_match(target, desc_lower):
                skill_matched = True
                break

        if skill_matched:
            match_count += 1

    # 🔥 60% Rule + Minimum 2 Rule
    total_skills = len(skills)

    if total_skills == 1:
        required_matches = 1
    else:
        required_matches = max(2, int(0.6 * total_skills))

    print(f"🧠 Skill Match Score: {match_count}/{total_skills} (Required: {required_matches})")

    return match_count >= required_matches


# -------------------- MAIN SCRAPER --------------------

def scrape_linkedin(role, location, skills, ctc_range=(0,0), exp_range=(0,0)):
    options = Options()
    if HEADLESS:
        options.add_argument("--headless=new")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")

    driver = webdriver.Chrome(service=Service(CHROME_DRIVER_PATH), options=options)
    wait = WebDriverWait(driver, 15)

    search_role = role.replace(',', ' OR').replace(' or ', ' OR ').replace(' OR OR ', ' OR ')
    search_location = location.split(',')[0].strip()

    min_exp = exp_range[0]
    exp_code = "1,2,3" if min_exp < 3 else "3,4" if min_exp < 8 else "5,6"

    search_url = (
        f"https://www.linkedin.com/jobs/search/?"
        f"keywords={search_role.replace(' ', '%20')}&"
        f"location={search_location.replace(' ', '%20')}&"
        f"f_TPR=r2592000&f_E={exp_code}&distance=10&sortBy=DD"
    )

    print(f"🌐 LinkedIn URL: {search_url}")

    driver.get(search_url)
    main_window = driver.current_window_handle
    total_applicants = 0
    matched_jobs = 0

    try:
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".base-card")))
        driver.execute_script("window.scrollBy(0, 600);")
        time.sleep(2)

        cards = driver.find_elements(By.CLASS_NAME, "base-card")
        print(f"📋 Found {len(cards)} cards. Validating...")

        for card in cards:
            if matched_jobs >= MAX_JOBS_PER_SOURCE:
                break

            try:
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", card)
                time.sleep(0.5)

                job_title_el = card.find_element(By.CLASS_NAME, "base-search-card__title")
                job_title = job_title_el.text.lower().strip()

                if not job_title:
                    time.sleep(0.5)
                    job_title = job_title_el.text.lower().strip()

                is_perfect_title = any(r.lower().strip() in job_title for r in role.split(','))

                link_el = card.find_element(By.TAG_NAME, "a")
                job_url = link_el.get_attribute("href").split('?')[0]

                driver.execute_script(f"window.open('{job_url}', '_blank');")
                driver.switch_to.window(driver.window_handles[-1])
                time.sleep(random.uniform(3, 5))

                desc_path = "//div[contains(@class,'show-more-less-html__markup')] | //section[contains(@class,'description')]"
                desc_text = wait.until(
                    EC.presence_of_element_located((By.XPATH, desc_path))
                ).text

                is_skill_match = matches_skills_relaxed(desc_text, skills)

                if is_skill_match or is_perfect_title:

                    if is_perfect_title and not is_skill_match:
                        print(f"🧡 Title-Only Fallback Accepted: {job_title.upper()}")
                    else:
                        print(f"🎯 Processing Match: {job_title.upper()}")

                    try:
                        app_text = driver.find_element(By.CLASS_NAME, "num-applicants__caption").text
                    except:
                        app_text = driver.find_element(By.XPATH, "//*[contains(text(),'applicant')]").text

                    count = 0
                    match = re.search(r'(\d+)', app_text.replace(",", ""))
                    if match:
                        count = int(match.group(1))

                    total_applicants += count
                    matched_jobs += 1

                    print(f"✅ Match #{matched_jobs}: {count} applicants")

                driver.close()
                driver.switch_to.window(main_window)

            except Exception:
                if len(driver.window_handles) > 1:
                    driver.close()
                    driver.switch_to.window(main_window)
                continue

    except Exception as e:
        print(f"❌ Scraper Error: {e}")

    finally:
        driver.quit()
        return total_applicants