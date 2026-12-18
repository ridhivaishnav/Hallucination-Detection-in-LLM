from flask import Flask, render_template, request
from groq import Groq
import wikipediaapi
import re
import json
import os
import requests
from duckduckgo_search import DDGS
from dotenv import load_dotenv

ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(ENV_PATH)

app = Flask(__name__)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
GROQ_MODEL = "openai/gpt-oss-120b"
client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None


def get_groq_client():
    """Return an initialized Groq client or raise a clear configuration error."""
    global client
    if client is None:
        load_dotenv(ENV_PATH)
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY is not set. Please configure it in your .env file.")
        client = Groq(api_key=api_key)
    return client

# ── Source 1: Wikipedia ──────────────────────────────────────────────
def get_wikipedia_context(query, max_chars=800):
    try:
        wiki = wikipediaapi.Wikipedia(user_agent="HallucinationDetector/1.0", language="en")
        stopwords = {"what","is","are","the","a","an","of","in","on","at","to","for","how","why","who","when","where","was","were","did","do","does","tell","me","about","explain","describe"}
        words = [w for w in re.findall(r'\b\w+\b', query.lower()) if w not in stopwords]
        candidates = [" ".join(words)]
        for i in range(len(words)):
            for j in range(i+1, len(words)+1):
                candidates.append(" ".join(words[i:j]))
        for q in candidates:
            if len(q) < 3:
                continue
            page = wiki.page(q.title())
            if page.exists():
                return f"[Wikipedia: {page.title}]\n{page.summary[:max_chars]}"
    except Exception as e:
        print(f"Wikipedia error: {e}")
    return None

# ── Source 2: DuckDuckGo Web Search ─────────────────────────────────
def get_duckduckgo_context(query, max_results=3):
    try:
        results = []
        ddgs = DDGS()
        for r in ddgs.text(query, max_results=max_results):
            results.append(f"• {r['title']}: {r['body']}")
        if results:
            return "[DuckDuckGo Web Search]\n" + "\n".join(results)
    except Exception as e:
        print(f"DuckDuckgo error: {e}")
    return None

# ── Source 3: NewsAPI ────────────────────────────────────────────────
def get_news_context(query, max_chars=800):
    load_dotenv(ENV_PATH)
    news_api_key = os.getenv("NEWS_API_KEY")
    if not news_api_key:
        return None
    try:
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": query,
            "apiKey": news_api_key,
            "pageSize": 3,
            "sortBy": "relevancy",
            "language": "en"
        }
        response = requests.get(url, params=params, timeout=5)
        data = response.json()
        if data.get("articles"):
            articles = []
            for a in data["articles"][:3]:
                title = a.get("title", "")
                desc = a.get("description", "")
                if title and desc:
                    articles.append(f"• {title}: {desc}")
            if articles:
                return "[Recent News]\n" + "\n".join(articles)
    except Exception as e:
        print(f"NewsAPI error: {e}")
    return None

# ── Source 4: Wikidata ───────────────────────────────────────────────
def get_wikidata_context(query, max_chars=600):
    try:
        search_url = "https://www.wikidata.org/w/api.php"
        params = {
            "action": "wbsearchentities",
            "search": query,
            "language": "en",
            "format": "json",
            "limit": 1
        }
        res = requests.get(search_url, params=params, timeout=5)
        data = res.json()
        if not data.get("search"):
            return None
        entity_id = data["search"][0]["id"]
        entity_url = "https://www.wikidata.org/wiki/Special:EntityData/" + entity_id + ".json"
        entity_res = requests.get(entity_url, timeout=5)
        entity_data = entity_res.json()
        entity = entity_data["entities"][entity_id]
        description = entity.get("descriptions", {}).get("en", {}).get("value", "")
        label = entity.get("labels", {}).get("en", {}).get("value", "")
        if label or description:
            return f"[Wikidata Facts]\n{label}: {description}"
    except Exception as e:
        print(f"Wikidata error: {e}")
    return None

# ── Source 5: Open Library ───────────────────────────────────────────
def get_openlibrary_context(query, max_chars=600):
    try:
        url = "https://openlibrary.org/search.json"
        params = {"q": query, "limit": 2, "fields": "title,author_name,first_publish_year,subject"}
        res = requests.get(url, params=params, timeout=5)
        data = res.json()
        if data.get("docs"):
            results = []
            for doc in data["docs"][:2]:
                title = doc.get("title", "")
                authors = ", ".join(doc.get("author_name", [])[:2])
                year = doc.get("first_publish_year", "")
                if title:
                    results.append(f"• '{title}' by {authors} ({year})")
            if results:
                return "[Open Library]\n" + "\n".join(results)
    except Exception as e:
        print(f"Open Library error: {e}")
    return None

# ── Combine all sources ──────────────────────────────────────────────
def get_all_context(prompt):
    sources = []
    print("Fetching context from multiple sources...")

    wiki = get_wikipedia_context(prompt)
    if wiki:
        sources.append(wiki)
        print("✅ Wikipedia")

    ddg = get_duckduckgo_context(prompt)
    if ddg:
        sources.append(ddg)
        print("✅ DuckDuckGo")

    news = get_news_context(prompt)
    if news:
        sources.append(news)
        print("✅ NewsAPI")

    wikidata = get_wikidata_context(prompt)
    if wikidata:
        sources.append(wikidata)
        print("✅ Wikidata")

    openlibrary = get_openlibrary_context(prompt)
    if openlibrary:
        sources.append(openlibrary)
        print("✅ Open Library")

    if sources:
        return "\n\n".join(sources)
    return "No context found from any source."

# ── Word highlighting ────────────────────────────────────────────────
def highlight_words(text, hallucinated_words):
    if not hallucinated_words:
        return text
    result = text
    for word in sorted(hallucinated_words, key=len, reverse=True):
        word = word.strip()
        if not word:
            continue
        pattern = re.compile(re.escape(word), re.IGNORECASE)
        result = pattern.sub(
            f'<mark style="background:#ff4444;color:white;padding:1px 4px;border-radius:3px;">{word}</mark>',
            result
        )
    return result

# ── Groq hallucination detection ─────────────────────────────────────
def detect_hallucinations(prompt, context, response):
    system_prompt = """You are an expert hallucination detection system.
Analyze the AI response against the provided context from multiple sources and your knowledge.
Return ONLY a valid JSON object with this exact structure, no markdown, no extra text:
{
    "hallucination_detected": true or false,
    "severity": 0.0 to 1.0,
    "sentences": [
        {
            "text": "full sentence text here",
            "hallucinated": true or false,
            "reason": "why this is or isn't hallucinated"
        }
    ],
    "hallucinated_words": ["word1", "word2", "phrase1"],
    "hallucinated_claims": ["full claim 1", "full claim 2"],
    "summary": "brief overall summary of findings"
}
For hallucinated_words, include specific words, numbers, names, or short phrases that are factually wrong."""

    user_msg = f"""Prompt: {prompt}

Context from multiple sources:
{context}

AI Response to check: {response}

Analyze every sentence and every key claim for hallucinations. Return JSON only."""

    chat = get_groq_client().chat.completions.create(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg}
        ],
        model=GROQ_MODEL,
        temperature=0.1
    )

    raw = chat.choices[0].message.content.strip()
    raw = re.sub(r"```json|```", "", raw).strip()
    return json.loads(raw)

# ── Generate answer using Groq ───────────────────────────────────────
def generate_answer(prompt):
    chat = get_groq_client().chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model=GROQ_MODEL,
        temperature=0.7
    )
    return chat.choices[0].message.content.strip()

# ── Flask routes ─────────────────────────────────────────────────────
@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    prompt = ""
    response = ""
    context_used = None
    context_mode = "auto"
    manual_context_text = ""
    highlighted_response = None
    error = None
    chatgpt_response = ""
    chatgpt_result = None
    chatgpt_highlighted = None

    if request.method == "POST":
        prompt = request.form["prompt"]
        response = request.form.get("response", "")
        chatgpt_response = request.form.get("chatgpt_response", "")
        context_mode = request.form.get("context_mode", "auto")
        manual_context_text = request.form.get("manual_context_text", "")

        try:
            # Auto-generate Groq answer if left blank
            if not response.strip():
                response = generate_answer(prompt)

            if context_mode == "manual":
                context_used = manual_context_text
            else:
                context_used = get_all_context(prompt)

            result = detect_hallucinations(prompt, context_used, response)
            highlighted_response = highlight_words(response, result.get("hallucinated_words", []))

            if chatgpt_response.strip():
                chatgpt_result = detect_hallucinations(prompt, context_used, chatgpt_response)
                chatgpt_highlighted = highlight_words(chatgpt_response, chatgpt_result.get("hallucinated_words", []))
        except Exception as e:
            error = f"Error during detection: {str(e)}"

    return render_template("index.html",
        result=result,
        prompt=prompt,
        response=response,
        context_used=context_used,
        context_mode=context_mode,
        manual_context_text=manual_context_text,
        highlighted_response=highlighted_response,
        error=error,
        chatgpt_response=chatgpt_response,
        chatgpt_result=chatgpt_result,
        chatgpt_highlighted=chatgpt_highlighted
    )

if __name__ == "__main__":
    app.run(debug=True, port=5001)
