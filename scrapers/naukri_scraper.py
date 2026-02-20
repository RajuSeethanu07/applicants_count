import re
import time
import random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from config import (
    CHROME_DRIVER_PATH,
    HEADLESS,
    MAX_PAGES,
    MAX_JOBS_PER_SOURCE,
    MIN_DELAY,
    MAX_DELAY,
    MAX_SCROLL_ATTEMPTS
)

# -------------------------------------------------
# Helper: Extract Applicant Count
# -------------------------------------------------
def parse_applicant_text(text):
    if not text:
        return 0

    text = text.replace(',', '').lower()

    match = re.search(r'applicants:\s*(\d+)', text)
    if not match:
        match = re.search(r'(\d+)\s*applicants', text)

    return int(match.group(1)) if match else 0


# -------------------------------------------------
# Helper: Range Matching
# -------------------------------------------------
def matches_range(value, value_range):
    if value_range == (0, 0) or value == 0:
        return True
    return value_range[0] <= value <= value_range[1]


# -------------------------------------------------
# Helper: Skill Matching with Score
# -------------------------------------------------
def skills_match(job_text, skills):
    """
    Returns:
        is_match (bool)
        matched_count (int)
        total_skills (int)
        match_percentage (float)
    """

    if not skills:
        return True, 0, 0, 0

    job_text = job_text.lower()
    skills = [s.lower().strip() for s in skills]

    matched_skills = [s for s in skills if s in job_text]

    matched_count = len(matched_skills)
    total_skills = len(skills)

    required_matches = max(1, total_skills // 2)

    match_percentage = round((matched_count / total_skills) * 100, 2)

    is_match = matched_count >= required_matches

    return is_match, matched_count, total_skills, match_percentage


# -------------------------------------------------
# Main Scraper
# -------------------------------------------------
def scrape_naukri(role, location, skills, ctc_range=(0, 0), exp_range=(0, 0)):

    print(f"\n🟡 Starting Limited Scan (Limit: {MAX_JOBS_PER_SOURCE} jobs)\n")

    options = Options()

    if HEADLESS:
        options.add_argument("--headless=new")

    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
    options.add_argument("--log-level=3")

    driver = webdriver.Chrome(
        service=Service(CHROME_DRIVER_PATH),
        options=options
    )

    url = f"https://www.naukri.com/{role.replace(' ', '-')}-jobs-in-{location}?experience={exp_range[0]}"
    driver.get(url)

    total_applicants = 0
    matched_jobs = 0
    current_page = 1

    while current_page <= MAX_PAGES and matched_jobs < MAX_JOBS_PER_SOURCE:

        print(f"📄 Page {current_page} - Loading and Scrolling...\n")

        # Scroll to load dynamic jobs
        for _ in range(MAX_SCROLL_ATTEMPTS):
            driver.execute_script("window.scrollBy(0, 1000);")
            time.sleep(1)

        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(1)

        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_all_elements_located(
                    (By.XPATH, "//div[contains(@class, 'srp-jobtuple')]")
                )
            )

            cards = driver.find_elements(
                By.XPATH, "//div[contains(@class, 'srp-jobtuple')]"
            )

            main_window = driver.current_window_handle

        except:
            print("🏁 No job cards detected on this page.")
            break

        for i in range(len(cards)):

            if matched_jobs >= MAX_JOBS_PER_SOURCE:
                break

            try:
                current_cards = driver.find_elements(
                    By.XPATH, "//div[contains(@class, 'srp-jobtuple')]"
                )

                card = current_cards[i]

                # --------------------------
                # Extract Experience
                # --------------------------
                try:
                    exp_text = card.find_element(
                        By.XPATH, ".//span[contains(@class, 'exp')]"
                    ).text.lower()

                    exp_numbers = [int(n) for n in re.findall(r'\d+', exp_text)]
                    job_exp = exp_numbers[0] if exp_numbers else 0

                except:
                    job_exp = 0

                # --------------------------
                # Extract Salary (CTC)
                # --------------------------
                try:
                    sal_text = card.find_element(
                        By.XPATH,
                        ".//span[contains(@class, 'sal') or contains(text(), 'Lacs')]"
                    ).text.lower()

                    sal_numbers = [int(n) for n in re.findall(r'\d+', sal_text)]
                    job_ctc = sal_numbers[0] if sal_numbers else 0

                except:
                    job_ctc = 0

                # --------------------------
                # Apply Filters
                # --------------------------
                if not matches_range(job_exp, exp_range):
                    continue

                if not matches_range(job_ctc, ctc_range):
                    continue

                # Skill Matching
                is_skill_match, matched_count, total_skills, match_percentage = skills_match(card.text, skills)

                if not is_skill_match:
                    print(f"   ❌ Skill Match Failed: {matched_count}/{total_skills} ({match_percentage}%)")
                    continue

                # --------------------------
                # Open Job Detail Page
                # --------------------------
                driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});",
                    card
                )

                time.sleep(1)

                job_link = card.find_element(
                    By.XPATH, ".//a[contains(@class, 'title')]"
                )

                driver.execute_script(
                    "arguments[0].click();",
                    job_link
                )

                time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))

                # Switch to new tab
                for handle in driver.window_handles:
                    if handle != main_window:
                        driver.switch_to.window(handle)
                        break

                try:
                    WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located(
                            (By.XPATH, "//*[contains(text(), 'Applicants')]")
                        )
                    )

                    page_text = driver.find_element(By.TAG_NAME, "body").text
                    count = parse_applicant_text(page_text)

                    total_applicants += count
                    matched_jobs += 1

                    print(
                        f"   ✅ Match {matched_jobs}/{MAX_JOBS_PER_SOURCE} | "
                        f"Applicants: {count} | "
                        f"Skills: {matched_count}/{total_skills} ({match_percentage}%)"
                    )

                except:
                    print("   ⚠️ Applicant stats not found.")

                # Close job tab
                driver.close()
                driver.switch_to.window(main_window)

            except Exception:
                # Clean up extra tabs if error
                while len(driver.window_handles) > 1:
                    driver.switch_to.window(driver.window_handles[-1])
                    driver.close()

                driver.switch_to.window(main_window)
                continue

        # --------------------------
        # Pagination
        # --------------------------
        if matched_jobs < MAX_JOBS_PER_SOURCE:
            try:
                next_btn = driver.find_element(
                    By.XPATH, "//a[contains(., 'Next')]"
                )

                driver.execute_script(
                    "arguments[0].click();",
                    next_btn
                )

                current_page += 1
                time.sleep(random.uniform(4, 6))

            except:
                break
        else:
            break

    driver.quit()

    print(f"\n🎯 Total Applicants (Matched Jobs): {total_applicants}\n")

    return total_applicants