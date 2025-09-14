
import requests
from pymongo import MongoClient
import re
import time
import random
from bs4 import BeautifulSoup
import os
from dotenv import load_dotenv

load_dotenv()


# ==== CONFIG ====
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
LOCATION = "bangalore"

# Structured domains with keywords
DOMAINS = {
    "frontend developer": {
        "bio_keywords": ["frontend", "react", "angular", "vue", "svelte"],
        "repo_keywords": ["react", "angular", "vue", "svelte"],
        "languages": ["JavaScript", "TypeScript", "HTML", "CSS"]
    },
    "backend developer": {
        "bio_keywords": ["backend", "node", "django", "spring", "express", "flask"],
        "repo_keywords": ["node", "django", "spring", "express", "flask"],
        "languages": ["Python", "Java", "Go", "PHP", "Ruby", "C#"]
    },
    "software engineer": {
        "bio_keywords": ["software engineer", "developer", "programmer", "engineer"],
        "repo_keywords": [], "languages": []
    },
    "full stack developer": {
        "bio_keywords": ["full stack", "mern", "mean", "lamp", "developer"],
        "repo_keywords": ["mern", "mean", "lamp", "full stack"],
        "languages": ["JavaScript", "TypeScript", "Java", "Python", "PHP"]
    },
    "ui/ux": {
        "bio_keywords": ["ui", "ux", "user interface", "user experience", "designer"],
        "repo_keywords": ["ui", "ux", "design"],
        "languages": ["JavaScript", "CSS", "HTML"]
    },
    "artificial intelligence": {
        "bio_keywords": ["ai", "artificial intelligence", "ml", "machine learning", "deep learning"],
        "repo_keywords": ["tensorflow", "pytorch", "scikit-learn", "machine learning"],
        "languages": ["Python", "R", "Julia"]
    },
    "devops engineer": {
        "bio_keywords": ["devops", "infrastructure", "automation", "kubernetes", "docker", "ci/cd"],
        "repo_keywords": ["devops", "infrastructure", "kubernetes", "docker", "terraform"],
        "languages": ["Shell", "Python", "Go"]
    },
    "machine learning": {
        "bio_keywords": ["machine learning", "ml", "deep learning", "ai", "data science"],
        "repo_keywords": ["machine learning", "tensorflow", "pytorch", "scikit-learn"],
        "languages": ["Python", "R", "Julia"]
    },
    "data scientist": {
        "bio_keywords": ["data scientist", "data science", "analytics", "data analyst"],
        "repo_keywords": ["data science", "pandas", "numpy", "scikit-learn"],
        "languages": ["Python", "R", "SQL"]
    },
    "cloud engineer": {
        "bio_keywords": ["cloud", "aws", "azure", "gcp", "devops"],
        "repo_keywords": ["aws", "azure", "gcp", "cloud"],
        "languages": ["Python", "Go", "Java"]
    }
}

MAX_TOTAL = 50
MAX_PER_DOMAIN = 5
LINKEDIN_DOMAIN_MAX = 4


# ==== MONGO CONNECT ====
MONGO_URI = os.getenv("MONGO_URI")
client = MongoClient(MONGO_URI)
db = client["domain_expert_platform"]
experts = db["experts"]

HEADERS_API = {
    "Authorization": f"token {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json"
}
HEADERS_HTML = {"User-Agent": "Mozilla/5.0"}

# ==== HELPERS ====
def extract_linkedin_regex(text):
    if not text:
        return ""
    match = re.search(r'https?://(www\.)?linkedin\.com/in/[A-Za-z0-9\-\_/%]+', text)
    return match.group(0) if match else ""

def extract_linkedin_from_html(username):
    """Scrape GitHub profile page HTML to find LinkedIn link."""
    url = f"https://github.com/{username}"
    res = requests.get(url, headers=HEADERS_HTML)
    if res.status_code != 200:
        return ""
    soup = BeautifulSoup(res.text, 'html.parser')
    for a in soup.find_all('a', href=True):
        if "linkedin.com/in/" in a["href"]:
            return a["href"]
    return ""

def search_users(domain, per_page=20):
    """Search GitHub users by location and domain keyword with random page."""
    page = random.randint(1, 5)  # Different results each run
    query = f"location:{LOCATION} {domain}"
    url = f"https://api.github.com/search/users?q={query}&per_page={per_page}&page={page}"
    r = requests.get(url, headers=HEADERS_API)
    if r.status_code != 200:
        print(f"[ERROR] Search {domain}: {r.status_code} {r.text}")
        return []
    return r.json().get("items", [])

def get_user_details(username):
    """Fetch detailed profile info from GitHub API."""
    url = f"https://api.github.com/users/{username}"
    r = requests.get(url, headers=HEADERS_API)
    if r.status_code != 200:
        return None
    return r.json()

# ==== MAIN ====
def main():
    seen_usernames = set()
    total_saved = 0

    for domain, params in DOMAINS.items():
        if total_saved >= MAX_TOTAL:
            break
        print(f"\n🔍 Domain: {domain}")
        users = search_users(domain, per_page=20)
        random.shuffle(users)

        domain_linkedin_count = 0
        domain_github_count = 0

        # Pass 1: LinkedIn
        for user in users:
            if total_saved >= MAX_TOTAL or domain_linkedin_count >= LINKEDIN_DOMAIN_MAX:
                break
            if user["login"] in seen_usernames or experts.find_one({"username": user["login"]}):
                continue

            details = get_user_details(user["login"])
            if not details:
                continue

            linkedin_url = ""
            if details.get("blog") and "linkedin.com" in details.get("blog").lower():
                linkedin_url = details["blog"].strip()
            if not linkedin_url:
                linkedin_url = extract_linkedin_from_html(details["login"])

            if linkedin_url:
                expert_doc = {
                    "name": details.get("name") or user["login"],
                    "username": user["login"],
                    "location": details.get("location") or "",
                    "profile_url": details.get("html_url"),
                    "avatar": details.get("avatar_url"),
                    "domain": domain,
                    "linkedin_url": linkedin_url,
                    "about": details.get("bio") or ""  # about added
                }
                experts.update_one({"username": user["login"]}, {"$set": expert_doc}, upsert=True)
                print(f"✅ LinkedIn: {user['login']}")

                seen_usernames.add(user["login"])
                total_saved += 1
                domain_linkedin_count += 1
                time.sleep(1)

        # Pass 2: GitHub-only
        for user in users:
            if total_saved >= MAX_TOTAL or (domain_linkedin_count + domain_github_count) >= MAX_PER_DOMAIN:
                break
            if user["login"] in seen_usernames or experts.find_one({"username": user["login"]}):
                continue

            details = get_user_details(user["login"])
            if not details:
                continue

            linkedin_url = ""
            if details.get("blog") and "linkedin.com" in details.get("blog").lower():
                linkedin_url = details["blog"].strip()
            if not linkedin_url:
                linkedin_url = extract_linkedin_from_html(details["login"])

            if not linkedin_url:
                expert_doc = {
                    "name": details.get("name") or user["login"],
                    "username": user["login"],
                    "location": details.get("location") or "",
                    "profile_url": details.get("html_url"),
                    "avatar": details.get("avatar_url"),
                    "domain": domain,
                    "linkedin_url": "",
                    "about": details.get("bio") or ""  # about added
                }
                experts.update_one({"username": user["login"]}, {"$set": expert_doc}, upsert=True)
                print(f"✅ GitHub-only: {user['login']}")

                seen_usernames.add(user["login"])
                total_saved += 1
                domain_github_count += 1
                time.sleep(1)

        print(f"📊 {domain}: {domain_linkedin_count} LinkedIn, {domain_github_count} GitHub-only")

    print(f"\n🎯 Done! Total profiles stored: {total_saved}")

if __name__ == "__main__":
    main()
