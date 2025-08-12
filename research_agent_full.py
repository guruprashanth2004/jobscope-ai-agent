import os
import json
import argparse
import re
import time
import requests
from dotenv import load_dotenv
from serpapi import GoogleSearch

# =============================
# Load API Keys from .env
# =============================
load_dotenv()
SERPAPI_KEY = os.getenv("SERPAPI_KEY")


if not SERPAPI_KEY:
    raise ValueError("❌ SERPAPI_KEY not found in .env file. Please set it before running.")

# =============================
# Utility Functions
# =============================

def fetch_company_overview(company_name):
    """Fetch basic company info via Google Knowledge Graph search."""
    print(f"[INFO] Fetching company overview for: {company_name}")
    search = GoogleSearch({
        "engine": "google",
        "q": company_name,
        "api_key": SERPAPI_KEY
    })
    results = search.get_dict()
    knowledge = results.get("knowledge_graph", {})
    summary = knowledge.get("description", "")

    return {
        "summary": summary,
        "hq_line": knowledge.get("headquarters", None),
        "founded_line": knowledge.get("founded", None),
        "employee_line": knowledge.get("number_of_employees", None),
        "website_candidates": [knowledge.get("website")] if knowledge.get("website") else [],
        "knowledge_graph": knowledge
    }


def fetch_latest_news(company_name):
    """Fetch recent news about the company."""
    print(f"[INFO] Fetching news for: {company_name}")
    search = GoogleSearch({
        "engine": "google_news",
        "q": company_name,
        "num": 5,
        "api_key": SERPAPI_KEY
    })
    results = search.get_dict()
    news_results = results.get("news_results", [])

    news_items = []
    for news in news_results[:5]:
        news_items.append({
            "title": news.get("title", ""),
            "link": news.get("link", ""),
            "snippet": news.get("snippet", ""),
            "date": news.get("date", "Unknown date")
        })
    return news_items


def parse_skills_from_text(text):
    """Extract skills from job description using predefined + regex match."""
    predefined_skills = [
        "Python", "Java", "C++", "C#", "JavaScript", "TypeScript",
        "SQL", "NoSQL", "TensorFlow", "PyTorch", "Keras", "Scikit-learn",
        "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Linux", "Git"
    ]
    found_skills = set()

    # Match exact predefined skills (case-insensitive)
    for skill in predefined_skills:
        if re.search(rf"\b{re.escape(skill)}\b", text, re.IGNORECASE):
            found_skills.add(skill)

    return sorted(found_skills)


def parse_salary(text):
    """Parse salary estimates from text."""
    match = re.search(r"(\$|₹|£|€)\s?[\d,]+(\.\d+)?\s?(k|K|M|m)?", text)
    if match:
        return match.group()
    return None


def fetch_role_insights(company_name, role):
    """Fetch role-specific insights using Google Jobs search."""
    print(f"[INFO] Fetching role insights for: {role} at {company_name}")
    search = GoogleSearch({
        "engine": "google_jobs",
        "q": f"{role} {company_name}",
        "api_key": SERPAPI_KEY
    })
    results = search.get_dict()
    jobs = results.get("jobs_results", [])

    skills_found = set()
    years_experience = None
    salary_estimate = None

    for job in jobs:
        desc = job.get("description", "")
        skills_found.update(parse_skills_from_text(desc))

        # Years of experience
        exp_match = re.search(r"(\d+)\+?\s+years? of experience", desc, re.IGNORECASE)
        if exp_match:
            years_experience = exp_match.group(1) + "+ years"

        # Salary
        if not salary_estimate:
            salary_estimate = parse_salary(desc)

    return {
        "skills": sorted(list(skills_found)),
        "years_experience": years_experience,
        "salary_estimate": salary_estimate,
        "job_postings_sample": jobs[:3] if jobs else []
    }


def generate_final_summary(overview, news, role_insights):
    """Generate a final plain-text summary."""
    summary = []

    if overview.get("summary"):
        summary.append(f"{overview['summary']}")

    if overview.get("hq_line"):
        summary.append(f"Headquarters: {overview['hq_line']}")

    if overview.get("founded_line"):
        summary.append(f"Founded: {overview['founded_line']}")

    if overview.get("employee_line"):
        summary.append(f"Employees: {overview['employee_line']}")

    if role_insights.get("skills"):
        summary.append(f"Key Skills for this role: {', '.join(role_insights['skills'])}")

    if role_insights.get("years_experience"):
        summary.append(f"Experience Required: {role_insights['years_experience']}")

    if role_insights.get("salary_estimate"):
        summary.append(f"Estimated Salary: {role_insights['salary_estimate']}")

    if news:
        summary.append("Recent News Headlines:")
        for n in news:
            summary.append(f"- {n['title']} ({n['date']})")

    return "\n".join(summary)


def run_research_agent(company, role):
    """
    Main function to run research using SerpAPI and parsing functions.
    Returns a Python dict with the results.
    """
    if not SERPAPI_KEY:
        raise ValueError("SERPAPI_KEY not found in .env file")

    # 1. Fetch data
    overview = fetch_company_overview(company)
    news = fetch_latest_news(company)
    role_insights = fetch_role_insights(company, role)

    # 2. Generate final text summary
    final_summary = generate_final_summary(overview, news, role_insights)

    # 3. Return structured results
    return {
        "company": company,
        "role": role,
        "timestamp": time.time(),
        "overview": overview,
        "news": news,
        "role_insights": role_insights,
        "final_summary": final_summary
    }

# =============================
# Main CLI Logic
# =============================
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--company", required=True)
    parser.add_argument("--role", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    res = run_research_agent(args.company, args.role)
    print(json.dumps(res, indent=2))

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
