# 🎵 LyricaAI

An AI-powered lyric search agent that identifies songs from partial or remembered lyrics using intelligent web search, prompt-engineered reasoning, and confidence-based ranking.

LyricaAI demonstrates how modern LLM agents can be combined with search tools, preprocessing pipelines, structured outputs, and prompt guardrails to build a production-oriented AI application.

---

# ✨ Features

* 🎵 Identify songs from remembered or partial lyrics
* 🌐 AI-powered lyric search using DuckDuckGo
* 🧠 Prompt-engineered AI agent with strict guardrails
* 📊 Confidence-based ranking of candidate songs
* 🧹 Automatic lyric preprocessing for noisy user input
* ⚡ Fast multi-backend search fallback
* 🛡️ Safe structured outputs for frontend integration
* 🎨 Interactive Streamlit interface
* 🔄 Automatic response normalization and validation
* ❓ Graceful fallback when no reliable match is found

---

# 📸 Demo

<img width="957" height="981" alt="image" src="https://github.com/user-attachments/assets/6687d574-b06d-4576-81a6-0fa65acd975c" />


---

# 🏗️ System Architecture

```text
             User Input
                  │
                  ▼
        Lyric Preprocessing
                  │
                  ▼
        CodeAgent (SmolAgents)
                  │
                  ▼
     Custom DuckDuckGo Search Tool
                  │
                  ▼
     Candidate Evidence Collection
                  │
                  ▼
 Confidence Evaluation & Ranking
                  │
                  ▼
      Result Normalization Layer
                  │
                  ▼
        Streamlit User Interface
```

---

# 🚀 Tech Stack

## AI

* SmolAgents
* Groq API
* Llama 3.3 70B
* Prompt Engineering

## Backend

* Python
* DuckDuckGo Search
* python-dotenv
* Regular Expressions (Preprocessing)

## Frontend

* Streamlit

## Development

* Git
* GitHub

---

# 🧠 How It Works

1. The user enters remembered lyrics.
2. Input is cleaned before searching.
3. Repeated letters are normalized.
4. Punctuation is removed.
5. Extra whitespace is removed.
6. The processed lyrics are sent to an AI CodeAgent.
7. The agent searches multiple web sources.
8. Duplicate candidates are removed.
9. Songs are ranked by confidence.
10. The backend validates and normalizes the response before returning it to the UI.

---

# 🔍 Input Preprocessing

To improve search quality, LyricaAI automatically:

* Converts text to lowercase
* Normalizes repeated characters
* Removes punctuation
* Removes extra whitespace

Example

```text
Helloooo!!!!      from     the otherrrrr side!!!

↓

helloo from the otherr side
```

This makes lyric searches more tolerant of how users naturally remember or type songs.

---

# 🛡️ AI Guardrails

The agent is instructed to:

* Use only retrieved search evidence
* Never rely on model memory
* Never invent artists or song titles
* Stop searching after a limited number of attempts
* Rank candidates by confidence
* Return UNKNOWN when evidence is insufficient
* Return structured Python dictionaries through `final_answer()`

These guardrails improve reliability while keeping responses predictable for the frontend.

---

# 📊 Example Response

```python
{
    "status": "FOUND",
    "results": [
        {
            "song": "Baarishein",
            "artist": "Anuv Jain",
            "confidence": 98
        },
        {
            "song": "Another Song",
            "artist": "Another Artist",
            "confidence": 72
        }
    ]
}
```

---

# 📂 Project Structure

```text
LyricaAI
│
├── agent.py
├── streamlit_app.py
├── requirements.txt
├── .env
├── README.md
└── .gitignore
```

---

# ⚙️ Installation

Clone the repository.

```bash
git clone https://github.com/Xain1501/LyricaAI.git
cd LyricaAI
```

Create a virtual environment.

```bash
python -m venv .venv
```

Activate it.

### Windows

```bash
.venv\Scripts\activate
```

### Linux / macOS

```bash
source .venv/bin/activate
```

Install dependencies.

```bash
pip install -r requirements.txt
```

Create a `.env` file.

```env
MODEL_ID=your_model_name
GROQ_API_KEY=your_groq_api_key
```

Run the application.

```bash
streamlit run streamlit_app.py
```

---

# 📈 Version History

## v1.1

### New

* Confidence-based song ranking
* Input preprocessing pipeline
* Custom DuckDuckGo search tool
* Multi-backend search fallback
* Response normalization layer
* Improved prompt engineering
* Faster agent execution
* Better UI and search experience
* Structured backend responses
* More robust error handling

## v1.0

* Initial MVP
* AI-powered lyric identification
* DuckDuckGo search integration
* Streamlit frontend

---

# 🔮 Future Roadmap

* YouTube integration
* Spotify integration
* Album information
* Artist profiles
* Lyrics preview
* Search history
* Search caching
* Audio / humming support
* Multi-language lyric support
* Mobile-responsive interface

---

# 📚 What I Learned

This project focuses on practical AI engineering rather than simply making LLM API calls.

Key concepts explored include:

* Agentic AI workflows
* Prompt engineering
* Search tool integration
* Confidence scoring
* Input preprocessing
* Structured outputs
* Guardrail design
* Streamlit application development
* Production-oriented AI architecture

---

# 👨‍💻 Author

**Zain Saqib**

Computer Science Student • AI Engineer • Backend Developer

GitHub: https://github.com/Xain1501

---

# 📄 License

This project is licensed under the MIT License.
