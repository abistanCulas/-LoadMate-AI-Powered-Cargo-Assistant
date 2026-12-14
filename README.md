# 🚚 LoadMate AI Agent
### Multilingual AI-Powered Cargo Assistant

LoadMate is an AI-powered cargo assistance system designed to simplify cargo information collection and processing through natural-language conversations. It uses Large Language Models (LLMs) and an intelligent agent workflow to understand user messages, extract cargo details, validate information, and request clarification when necessary.

The system aims to support logistics-related interactions in **English, Sinhala, and Tamil**, making cargo information processing more accessible and efficient.

---

## 🌟 Key Features

- **Multilingual Communication:** Supports English, Sinhala, and Tamil cargo requests.
- **AI-Powered Information Extraction:** Uses Google Gemini to understand natural-language cargo descriptions and extract structured information.
- **Intelligent AI Agent:** Uses LangGraph to manage the cargo processing workflow.
- **Cargo Information Validation:** Uses Pydantic schemas to validate extracted cargo information.
- **Smart Clarification:** Identifies missing or invalid information and determines when additional user input is required.
- **REST API Backend:** Uses FastAPI to expose backend functionality.
- **Automated Testing:** Includes tests for multilingual cargo extraction and validation workflows.

## 🧠 AI Agent Architecture

LoadMate uses a LangGraph-based decision workflow to process cargo requests.

### Agent Workflow

The agent follows a five-node workflow:

1. **Extract Cargo Node** – Extracts cargo information from the user's natural-language message using an LLM.
2. **Validate Cargo Node** – Validates the extracted information against the defined Pydantic schema.
3. **Decision Node** – Determines the next action based on the validation results.
4. **Clarification Node** – Handles missing or incomplete information by preparing clarification requests.
5. **Ready Node** – Handles cargo requests that satisfy the required validation conditions.

### Workflow Diagram

```mermaid
flowchart TD
    A[User Message] --> B[Extract Cargo Node]
    B --> C[Validate Cargo Node]
    C --> D{Decision Node}
    D -->|Missing Information| E[Clarification Node]
    D -->|Valid Cargo Data| F[Ready Node]
    E --> A
    F --> G[Structured Cargo Request]
```

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Google Gemini API | LLM-powered cargo information extraction |
| LangGraph | AI agent workflow and decision-making |
| FastAPI | Backend REST API |
| Pydantic | Data validation and structured schemas |
| Pytest | Automated testing |
| Uvicorn | ASGI server |

## 🌍 Supported Languages

| Language | Code |
|---|---|
| English | `en` |
| Sinhala | `si` |
| Tamil | `ta` |
| Unknown / Unsupported | `unknown` |

## 📁 Project Structure

```text
loadmate-ai-agent/
│
├── app/
│   ├── schemas/
│   │   └── cargo.py
│   │
│   ├── services/
│   │   └── gemini_extractor.py
│   │
│   └── ...
│
├── tests/
│   └── ...
│
├── scripts/
│   └── test_live_gemini.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd loadmate-ai-agent
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment:

**macOS / Linux**

```bash
source .venv/bin/activate
```

**Windows**

```bash
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

```env
GEMINI_API_KEY=your_gemini_api_key
```

Get your Gemini API key from:

https://aistudio.google.com/apikey

**Important:** Never commit your `.env` file or expose your API key in public repositories.

### 5. Run the Application

Start the FastAPI application using the actual application entry point:

```bash
uvicorn app.main:app --reload
```

If your FastAPI instance uses a different module or variable name, update the command accordingly.

Once running, access the API documentation at:

```text
http://127.0.0.1:8000/docs
```

## 🧪 Testing

Run the automated test suite:

```bash
pytest
```

Run the live Gemini integration test:

```bash
python scripts/test_live_gemini.py
```

The live integration test requires a valid Gemini API key and network access.

## 🔐 Environment and Security

- Store API credentials in environment variables.
- Keep `.env` excluded from Git.
- Validate structured cargo information before processing.
- Handle API errors and incomplete AI responses safely.

## 🚀 Future Enhancements

- Telegram bot integration.
- Interactive web dashboard.
- Real-time cargo status tracking.
- Improved multilingual conversational experience.
- Advanced cargo recommendation and decision support.
- Integration with logistics and transportation services.

## 🎯 Project Vision

Our vision is to make cargo management more accessible through conversational AI, intelligent automation, and multilingual communication.

LoadMate aims to bridge the gap between traditional cargo information processing and modern AI-powered logistics solutions.

---

**Built with Python, Google Gemini, LangGraph, and FastAPI.**
