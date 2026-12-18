# AI Hallucination Detector

A lightweight Flask web application for detecting factual hallucinations in Large Language Model (LLM) responses. It cross-checks AI-generated answers against live multi-source web/knowledge context (or user-provided context) using the Groq API and highlights hallucinated words, claims, and sentence-level explanations.

## Features

- **Auto-Generated or Custom Responses**: Automatically generate an answer to your prompt using Groq (`openai/gpt-oss-120b`), paste your own response, or compare a pasted response from ChatGPT, Gemini, Claude, or any other LLM.
- **Multi-Source Fact Verification (`auto` mode)**: Automatically retrieves grounding context from 5 sources:
  - Wikipedia (`wikipediaapi`)
  - DuckDuckGo Web Search (`duckduckgo_search`)
  - NewsAPI
  - Wikidata
  - Open Library
- **Manual Context Mode**: Paste your own reference text or ground-truth document to verify responses against custom knowledge.
- **Granular Hallucination Breakdown**:
  - Overall hallucination status (`Hallucination Detected` / `No Hallucinations Detected`)
  - Severity score (`0%`–`100%`) with visual progress bar
  - Word-level highlighting (`<mark>`) of inaccurate words, numbers, names, or phrases
  - Sentence-by-sentence verification with per-sentence reasons
  - Extracted list of hallucinated claims and overall summary

## Technologies Used

- **Backend**: Python, Flask
- **LLM Inference & Evaluation**: Groq Python SDK (`groq`)
- **Context Retrieval**: `Wikipedia-API`, `duckduckgo_search`, `requests` (NewsAPI, Wikidata, Open Library)
- **Configuration**: `python-dotenv`
- **Frontend**: HTML (Jinja2 templates), CSS, vanilla JavaScript

## Project Structure

```text
.
├── fast_app.py          # Main Flask application, context fetchers, and Groq detector
├── start.bat            # Windows launcher script (creates/activates venv and starts app)
├── requirements.txt     # Python dependencies
├── .env.example         # Template for required environment variables
├── .gitignore           # Excludes secrets, virtual environments, and cache files
├── README.md            # Project documentation
├── static/
│   └── style.css        # Application styles
└── templates/
    └── index.html       # Web UI template
```

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/<your-username>/<your-repo-name>.git
   cd <your-repo-name>
   ```

2. **Create and activate a virtual environment**
   - On Windows (Command Prompt):
     ```cmd
     python -m venv venv
     venv\Scripts\activate
     ```
   - On macOS / Linux:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Configuring API Keys (`.env`)

1. Copy `.env.example` to `.env`:
   - Windows:
     ```cmd
     copy .env.example .env
     ```
   - macOS / Linux:
     ```bash
     cp .env.example .env
     ```

2. Open `.env` and add your API keys:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   NEWS_API_KEY=your_news_api_key_here
   ```
   - `GROQ_API_KEY` (required): Obtain from the [Groq Console](https://console.groq.com/).
   - `NEWS_API_KEY` (optional): Obtain from [NewsAPI](https://newsapi.org/). If omitted or left blank, the NewsAPI context source is skipped while Wikipedia, DuckDuckGo, Wikidata, and Open Library remain active.

> **Security Note**: Never commit your `.env` file to version control. It is excluded by `.gitignore`.

## How to Run

### Option 1: Windows Launcher (`start.bat`)
Double-click `start.bat` (or run `start.bat` from Command Prompt). It will activate `venv` (creating it and installing `requirements.txt` if needed), open `http://127.0.0.1:5001` in your default browser, and start the Flask server.

### Option 2: Run Directly with Python
With your virtual environment activated:
```bash
python fast_app.py
```
Then open **http://127.0.0.1:5001** in your browser.

## Screenshots

### Main Interface
![Main Interface Placeholder](docs/screenshots/main-interface.png)

### Hallucination Analysis & Word Highlighting
![Analysis Results Placeholder](docs/screenshots/analysis-results.png)
