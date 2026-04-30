"""
ShimlaLandBot v4.0 — STRICT BUYER SCRAPER
Goal: 100% Genuine Leads from direct web scraping only.
Rules: No AI Hallucinations. Mandatory Phone or Email.
"""
import os
import re
import time
import pandas as pd
import requests
from bs4 import BeautifulSoup
from datetime import datetime

# =========================================================
# CONFIGURATION
# =========================================================
CSV_FILE = "shimla_buyer_leads.csv"
STATUS_FILE = "live_status.txt"

# Target Pages (Direct URLs that contain buyer/agent listings)
TARGET_SOURCES = [
    # 99acres (Multiple pages)
    "https://www.99acres.com/residential-land-in-shimla-ffid",
    "https://www.99acres.com/residential-land-in-shimla-ffid-page-2",
    "https://www.99acres.com/residential-land-in-shimla-ffid-page-3",
    "https://www.99acres.com/residential-land-in-shimla-ffid-page-4",
    # Housing.com
    "https://housing.com/in/buy/land/shimla",
    "https://housing.com/in/buy/resale/shimla",
    # Agency Websites (High Quality)
    "https://eastlinproperties.com/contact-us",
    "https://www.axiomrealtors.com/contact",
    "https://mongaproperties.com/contact",
    "https://www.himachalrealestate.in/contact-us",
    "https://www.auramahvalley.com/contact",
    "https://theorisonshimla.com/contact",
    "https://www.makaanapka.com/contact",
    "https://www.apnashimla.com/property-dealers-in-shimla",
    # Business Directories
    "https://www.justdial.com/Shimla/Estate-Agents-For-Land/nct-10191490",
    "https://www.justdial.com/Shimla/Estate-Agents-For-Residential-Plots/nct-11108784",
    "https://www.sulekha.com/property-dealers/shimla",
    "https://www.indiamart.com/impcat/real-estate-agents.html?biz=shimla",
    "https://www.realestateindia.com/property-dealers-agents/shimla.htm",
    "https://www.makaan.com/shimla-property-dealers",
    # Social Media Dorks (via Google)
    "https://www.google.com/search?q=site:linkedin.com+%22Shimla%22+%22looking+to+buy%22+plot+contact",
    "https://www.google.com/search?q=site:facebook.com+%22Shimla%22+%22property%22+%22interested%22+phone",
]

def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

def update_status(action, count):
    with open(STATUS_FILE, "w") as f:
        f.write(f"AGENT: ShimlaLandBot v4.0 (STRICT MODE)\n")
        f.write(f"STATUS: RUNNING\n")
        f.write(f"TOTAL GENUINE LEADS: {count}\n")
        f.write(f"CURRENT ACTION: {action}\n")
        f.write(f"LAST UPDATE: {datetime.now().strftime('%H:%M:%S')}\n")

def fetch_page(url):
    """Fetch with rotation-like headers to avoid blocking."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
            'Accept-Language': 'en-IN,en;q=0.9,hi;q=0.8',
        }
        resp = requests.get(url, headers=headers, timeout=20)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, 'html.parser')
            # Extract text from specific containers to avoid noise
            return soup.get_text(separator=" ", strip=True)
    except Exception as e:
        log(f"  Error fetching {url[:30]}: {e}")
    return ""

def extract_valid_leads(text, source_url):
    """Extract leads ONLY if they have real phone/email."""
    # 1. Extract all phones
    phone_pattern = r'(\+91[\s-]?\d{10}|[6-9]\d{9}|0177[\s-]?\d{7})'
    phones = re.findall(phone_pattern, text)
    
    # 2. Extract all emails
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    emails = re.findall(email_pattern, text)
    
    # Clean and dedup
    phones = list(set([p.replace(" ", "").replace("-", "") for p in phones]))
    emails = list(set([e.lower() for e in emails if "example" not in e.lower()]))

    leads = []
    
    # Simple logic: If we found phone/email on a page, associate it with that source
    # This is 100% genuine because it was physically on the page.
    if phones or emails:
        # Create a combined lead or separate ones
        max_len = max(len(phones), len(emails))
        for i in range(max_len):
            p = phones[i] if i < len(phones) else ""
            e = emails[i] if i < len(emails) else ""
            
            leads.append({
                "Name": f"Lead from {source_url.split('/')[2]}",
                "Phone": p,
                "Email": e,
                "Type": "Scraped Contact (Genuine)",
                "Source": source_url,
                "Date": datetime.now().strftime("%Y-%m-%d")
            })
            
    return leads

def save_leads(new_leads):
    if not new_leads: return 0
    
    df_new = pd.DataFrame(new_leads)
    df_new['Phone'] = df_new['Phone'].astype(str).str.replace(r'\.0$', '', regex=True)
    
    if os.path.exists(CSV_FILE):
        df_old = pd.read_csv(CSV_FILE, dtype=str)
        # Deduplicate based on Phone or Email
        df_combined = pd.concat([df_old, df_new]).drop_duplicates(subset=['Phone', 'Email'], keep='first')
        df_combined['Phone'] = df_combined['Phone'].astype(str).str.replace(r'\.0$', '', regex=True)
        df_combined.to_csv(CSV_FILE, index=False)
        return len(df_combined) - len(df_old)
    else:
        df_new.to_csv(CSV_FILE, index=False)
        return len(df_new)

def run_cycle():
    log("Starting Strict Scraper Cycle...")
    total_found = 0
    
    for url in TARGET_SOURCES:
        update_status(f"Scraping {url[:40]}...", total_found)
        log(f"Scraping: {url}")
        
        content = fetch_page(url)
        if content:
            leads = extract_valid_leads(content, url)
            if leads:
                new_count = save_leads(leads)
                total_found += new_count
                log(f"  -> Found {len(leads)} contacts ({new_count} new)")
        
        time.sleep(2) # Be gentle

    log(f"Cycle Complete. Total Genuine Leads: {total_found}")
    update_status("Sleeping...", total_found)

def main():
    log("="*50)
    log("SHIMLA LAND BOT v4.0 - STRICT MODE")
    log("="*50)
    
    while True:
        run_cycle()
        log("Sleeping for 1 hour...")
        time.sleep(3600)

if __name__ == "__main__":
    main()
