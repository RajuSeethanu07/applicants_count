import re
from google import genai
from config import MODEL_NAME
from scrapers.naukri_scraper import scrape_naukri
from scrapers.linkedin_scraper import scrape_linkedin

client = genai.Client()

def extract_parameters(prompt):
    """Extract role, location, skills, experience, and CTC ranges from user prompt"""
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=f"""
        Extract the following from the user prompt:
        role
        location
        skills (comma separated)
        ctc (salary or LPA if mentioned, allow range)
        experience (years if mentioned, allow range)

        From:
        {prompt}

        Strict Output Format:
        role:
        location:
        skills:
        ctc:
        experience:
        """
    )

    text = response.text

    role = re.search(r"role:\s*(.*)", text, re.IGNORECASE)
    location = re.search(r"location:\s*(.*)", text, re.IGNORECASE)
    skills = re.search(r"skills:\s*(.*)", text, re.IGNORECASE)
    ctc = re.search(r"ctc:\s*(.*)", text, re.IGNORECASE)
    experience = re.search(r"experience:\s*(.*)", text, re.IGNORECASE)

    # Parse ranges
    def parse_range(val):
        if not val:
            return (0, 0)
        nums = re.findall(r'\d+', val)
        if len(nums) == 1:
            return (int(nums[0]), int(nums[0]))
        elif len(nums) >= 2:
            return (int(nums[0]), int(nums[1]))
        return (0, 0)

    return {
        "role": role.group(1).strip() if role else "",
        "location": location.group(1).strip() if location else "",
        "skills": [s.strip() for s in skills.group(1).split(",")] if skills else [],
        "ctc_range": parse_range(ctc.group(1).strip()) if ctc else (0, 0),
        "exp_range": parse_range(experience.group(1).strip()) if experience else (0, 0)
    }


def react_agent(user_prompt):
    print("\n🚀 REACT AGENT STARTED\n")

    params = extract_parameters(user_prompt)
    print("🧠 Extracted:", params)

    print("\n🔍 Action → Naukri")
    naukri_total = scrape_naukri(
        role=params["role"],
        location=params["location"],
        skills=params["skills"],
        ctc_range=params["ctc_range"],
        exp_range=params["exp_range"]
    )

    print("\n🔍 Action → LinkedIn")
    linkedin_total = scrape_linkedin(
        role=params["role"],
        location=params["location"],
        skills=params["skills"],
        ctc_range=params["ctc_range"],
        exp_range=params["exp_range"]
    )

    final_total = naukri_total + linkedin_total
    

    print("\n==============================")
    print("✅ FINAL ANSWER")
    print("==============================")
    print(f"Role: {params['role']}")
    print(f"Location: {params['location']}")
    print(f"Skills: {params['skills']}")
    print(f"Experience Range: {params['exp_range']}")
    print(f"CTC Range: {params['ctc_range']}")
    print("--- Source Breakdown ---")
    print(f"Naukri Applicants: {naukri_total}")      
    print(f"LinkedIn Applicants: {linkedin_total}")  
    print("-------------------------")
    print(f"Total Combined Applicants: {final_total}")

    return final_total