import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import time
import concurrent.futures

# ============== Email Extractor Function ==============
def extract_emails_from_url(url, max_pages=3, delay=1):
    emails = set()
    visited = set()
    to_visit = [url]

    for _ in range(max_pages):
        if not to_visit:
            break

        current_url = to_visit.pop(0)
        if current_url in visited:
            continue

        visited.add(current_url)
        time.sleep(delay)

        try:
            if not current_url.startswith("http"):
                current_url = "http://" + current_url

            response = requests.get(current_url, timeout=10)
            if response.status_code != 200:
                continue

            html = response.text
            soup = BeautifulSoup(html, "html.parser")

            # Find emails on page
            found_emails = set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", html))
            emails.update(found_emails)

            # Find other internal links
            for a_tag in soup.find_all("a", href=True):
                href = a_tag["href"]
                if href.startswith("/") or url in href:
                    if href.startswith("/"):
                        href = url.rstrip("/") + href
                    if href not in visited and href not in to_visit:
                        to_visit.append(href)

        except Exception:
            continue

    return list(emails)

# ============== Streamlit UI ==============
st.set_page_config(page_title="Pro Email Hunter", layout="wide")

st.title("📧 Pro Email Hunter Tool")
st.markdown("Find emails from any website list easily — powered by Python + Streamlit.")

# Sidebar settings
st.sidebar.header("Settings")
max_pages = st.sidebar.slider("Max pages to crawl per domain", 1, 10, 3)
delay = st.sidebar.slider("Delay between requests (seconds)", 0.0, 3.0, 1.0)
workers = st.sidebar.slider("Concurrent threads", 1, 10, 4)

# Input methods
st.subheader("Enter website list")
input_type = st.radio("Choose input method:", ["Paste domains manually", "Upload txt file"])

urls = []

if input_type == "Paste domains manually":
    text_input = st.text_area("Paste domains (one per line):")
    if text_input.strip():
        urls = [u.strip() for u in text_input.splitlines() if u.strip()]
else:
    uploaded_file = st.file_uploader("Upload a .txt file containing URLs")
    if uploaded_file:
        urls = [u.decode("utf-8").strip() for u in uploaded_file.readlines() if u.strip()]

if st.button("🚀 Start Email Hunting") and urls:
    st.info(f"Scanning {len(urls)} websites... please wait ⏳")
    progress = st.progress(0)
    all_results = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(extract_emails_from_url, url, max_pages, delay): url for url in urls}
        total = len(futures)
        for i, future in enumerate(concurrent.futures.as_completed(futures)):
            site = futures[future]
            try:
                emails = future.result()
                if emails:
                    for e in emails:
                        all_results.append({"Website": site, "Email": e})
                else:
                    all_results.append({"Website": site, "Email": "❌ Not Found"})
            except Exception as e:
                all_results.append({"Website": site, "Email": f"Error: {e}"})

            progress.progress((i + 1) / total)

    df = pd.DataFrame(all_results)
    st.success("✅ Scan Completed!")
    st.dataframe(df)

    # Download CSV
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("📥 Download Results (CSV)", data=csv, file_name="emails_found.csv", mime="text/csv")

elif st.button("🚀 Start Email Hunting") and not urls:
    st.warning("⚠️ Please provide some domains first.")
