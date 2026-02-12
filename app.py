import streamlit as st
import os
from dotenv import load_dotenv
from typing import Tuple

# Load API key (unchanged)
load_dotenv()
import google.generativeai as genai
genai.configure(api_key="AIzaSyDWuczct_xfnMgVBXXCjX9kn5SmTfKXyr8")

# Try to import newspaper; if not available, we'll fallback
USE_NEWSPAPER = False
try:
    from newspaper import Article
    USE_NEWSPAPER = True
except Exception as e:
    # newspaper (or its dependency lxml_html_clean) failed to import
    print("Warning: newspaper3k unavailable or failed to import:", e)
    USE_NEWSPAPER = False

# Fallback extraction using requests + BeautifulSoup
def extract_with_bs4(url: str) -> Tuple[str, str]:
    """
    Returns (title, text) extracted via requests + BeautifulSoup fallback.
    """
    import requests
    from bs4 import BeautifulSoup
    try:
        resp = requests.get(url, timeout=12)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

        # attempt to get title
        title = ""
        if soup.title and soup.title.string:
            title = soup.title.string.strip()

        # join textual content from paragraphs
        paragraphs = soup.find_all("p")
        text = "\n\n".join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
        if not text:
            # fallback: try article tag
            article_tag = soup.find("article")
            if article_tag:
                text = article_tag.get_text(separator="\n\n").strip()
        return title, text
    except Exception as ex:
        return "", ""

def extract_article_text(url: str) -> Tuple[str, str]:
    """
    Unified extractor: tries newspaper first (if available), otherwise fallback.
    Returns (title, text) - text may be empty on failure.
    """
    if USE_NEWSPAPER:
        try:
            article = Article(url)
            article.download()
            article.parse()
            title = article.title if hasattr(article, "title") else ""
            text = article.text if hasattr(article, "text") else ""
            # sometimes newspaper's nlp() will help with authors/summary, but optional
            return title, text
        except Exception as e:
            # If newspaper fails for this URL, fall back
            print("newspaper3k failed to extract, falling back to bs4:", e)
            return extract_with_bs4(url)
    else:
        return extract_with_bs4(url)

# Streamlit UI
st.set_page_config(page_title="Fake News Detector for Students", layout="wide")
st.title("📰 Fake News Detector for Students")
st.write("Analyze online articles for credibility, authenticity, and reliability using Google Gemini AI.")

option = st.radio("Choose Input Type:", ["Paste Text", "Enter URL"])

article_text = ""
extracted_title = ""
if option == "Enter URL":
    url = st.text_input("Enter article URL:")
    if st.button("Extract Content"):
        if not url:
            st.warning("Please enter a URL.")
        else:
            with st.spinner("Extracting article..."):
                title, text = extract_article_text(url)
                if not text:
                    st.error("Failed to extract article text. (Try the 'Paste Text' option or check the URL.)")
                else:
                    extracted_title = title
                    article_text = text
                    st.success("✅ Article extracted successfully!")
                    if title:
                        st.markdown(f"**Title:** {title}")
                    st.text_area("Extracted Article Content:", article_text, height=300)

else:
    article_text = st.text_area("Paste your article or news content below:", height=300)

# Analyze
if st.button("🔍 Analyze Credibility"):
    if not article_text or article_text.strip() == "":
        st.warning("Please provide article content before analysis.")
    else:
        with st.spinner("Analyzing credibility using Gemini..."):
            # Build the prompt
            prompt = f"""
You are an expert fact-checker and fake news detection assistant for students.
Analyze the following article and return a JSON-like structured response with:
- credibility_score: integer between 0 and 100 (higher = more credible)
- short_summary: 2-3 lines summary
- reasons: 3 bullet points describing why the score was assigned
- verification_steps: 3 simple steps a student can do to verify similar news
Keep the response concise and student-friendly.

Article:
{article_text}
"""

            try:
                
               model = genai.GenerativeModel("gemini-2.5-pro")
               response = model.generate_content(prompt)
               result_text = response.text
            except Exception as e:
                result_text = f"Error calling Gemini API: {e}\n\n(Ensure your GOOGLE_API_KEY is set and network is available.)"

        st.subheader("🧾 Analysis Result")
        st.write(result_text)

# Sidebar info
st.sidebar.header("ℹ️ About")
st.sidebar.write(
    "This app analyzes article text for credibility using Google Gemini. "
    "If newspaper3k isn't available, the app uses a basic BeautifulSoup fallback to extract text from the URL."
)
st.sidebar.markdown("**Developer:**Sangram datta")
