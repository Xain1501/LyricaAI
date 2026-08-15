
# 🎵 LyricaAI

**AI-powered song identification from lyrics, singing, and remembered fragments.**

LyricaAI helps users identify songs when they remember only part of a lyric. Instead of requiring an exact song title or artist, users can provide the lyrics they remember, sing or speak them into a microphone, and let an AI-powered search and ranking pipeline find the most likely matches.

---

## ✨ What LyricaAI Does

LyricaAI accepts two forms of input:

* ✍️ **Typed lyrics** — enter the lyrics you remember.
* 🎤 **Voice input** — sing, hum, or speak a lyric fragment into the microphone.

The system then:

1. Processes the user's lyric input.
2. Transcribes voice input when necessary.
3. Converts non-Latin scripts into searchable Latin/Roman text when necessary.
4. Searches the web for matching lyric fragments.
5. Collects potential song and artist candidates.
6. Removes duplicate candidates.
7. Evaluates the available evidence.
8. Assigns confidence scores.
9. Ranks multiple possible songs.
10. Provides a direct YouTube search for each identified song.

The goal is not simply to return the first search result, but to compare available evidence and present the user with ranked possibilities.

---

# 🚀 Current Version — v1.3

v1.3 adds Docker support to LyricaAI, making the application runnable in an isolated and reproducible container environment.

The current release combines:

* Typed lyric identification
* Voice input
* Speech-to-text transcription
* Multilingual transliteration
* Web-based lyric search
* Evidence-based candidate ranking
* YouTube search links
* Docker containerization

---

# 🎤 Voice Input

Users can record themselves singing, humming, or speaking remembered lyrics.

The recording is sent to Groq's hosted Whisper API using:

```text
whisper-large-v3
````

The transcription is returned to the application and displayed to the user so they can correct any mistakes before searching.

The application also evaluates Whisper's segment-level signals to identify potentially low-confidence transcriptions.

Importantly, low-confidence transcription does **not** automatically prevent searching. The user is allowed to review and edit the transcription first.

---

# 🌍 Multilingual Search

A major limitation of lyric searching is that the language used in speech and the way lyrics are indexed online are not always the same.

For example, Hindi or Urdu songs may be transcribed into Devanagari or Nastaliq, while users commonly search for those lyrics using Romanized text.

LyricaAI therefore detects predominantly non-Latin scripts and performs a transliteration step before searching.

The process is:

```text
Voice
  ↓
Whisper transcription
  ↓
Detected script
  ↓
Latin/Roman transliteration when necessary
  ↓
Search preprocessing
  ↓
Web search
```

This is **transliteration, not translation**.

The objective is to preserve the original words and convert their representation into a form that better matches how lyrics are commonly searched online.

Latin-script languages such as English, Spanish, French, and Portuguese bypass this additional step.

---

# 🔎 Search

LyricaAI uses a custom `FastDuckDuckGoSearchTool`.

The search tool can attempt multiple available search backends if one fails or returns no results.

The system is intentionally limited to a small number of searches so that identification does not become an unnecessarily long autonomous process.

The current agent is limited to:

```text
Maximum searches: 2
Maximum agent steps: 4
```

This keeps the system focused on song identification rather than allowing the agent to repeatedly reformulate queries indefinitely.

---

# 🧠 Candidate Ranking

LyricaAI does not require a single perfect match.

Multiple candidates can be returned and ranked according to the evidence available in search results.

The current confidence interpretation is:

| Confidence | Meaning                               |
| ---------- | ------------------------------------- |
| 85–100     | High-confidence match                 |
| 60–84      | Medium-confidence match               |
| 50–59      | Low-confidence but potentially useful |
| Below 50   | Excluded                              |

Candidates are sorted from highest to lowest confidence.

This allows the application to handle cases where several songs contain similar lyrics instead of arbitrarily presenting one result.

---

# 🎬 YouTube Search

Each identified result includes a **Find on YouTube** button.

The application creates a YouTube search using:

```text
Song Title + Artist
```

No YouTube API is required.

The application does not attempt to decide which individual YouTube video is the correct one. Instead, YouTube performs the actual search and lets the user choose the appropriate result.

---

# 🐳 Docker

LyricaAI can also be run using Docker.

Docker packages the application and its Python dependencies into a container, allowing the project to run without manually configuring the Python environment.

### Build the Docker image

From the project directory:

```powershell
docker build -t lyricaai .
```

### Run the container

```powershell
docker run --rm --env-file .env -p 8501:8501 lyricaai
```

Then open:

```text
http://localhost:8501
```

The `.env` file is supplied to the container at runtime so API credentials are not included in the Docker image.

### Docker Files

```text
Dockerfile
.dockerignore
```

`Dockerfile` defines the Python environment, installs the required dependencies, copies the application files, and starts the Streamlit application.

`.dockerignore` prevents unnecessary files such as the local virtual environment, Git files, caches, and environment variables from being included in the Docker build context.

---

# 🏗️ Architecture

The current architecture is intentionally lightweight.

```text
                    ┌──────────────────┐
                    │    Streamlit UI  │
                    └────────┬─────────┘
                             │
              ┌──────────────┴──────────────┐
              │                             │
       Typed Lyrics                    Voice Input
              │                             │
              │                       Whisper STT
              │                             │
              └──────────────┬──────────────┘
                             │
                       Lyric Text
                             │
                             ▼
                  Non-Latin Detection
                             │
                  ┌──────────┴──────────┐
                  │                     │
              Latin text          Non-Latin text
                  │                     │
                  │             LLM Transliteration
                  │                     │
                  └──────────┬──────────┘
                             │
                       Preprocessing
                             │
                             ▼
                    LyricaAI CodeAgent
                             │
                             ▼
                  Fast Search Tool
                             │
                             ▼
                       Search Results
                             │
                             ▼
                  Candidate Evaluation
                             │
                             ▼
                    Confidence Ranking
                             │
                             ▼
                    Streamlit Result Cards
                             │
                             ▼
                    YouTube Search Links
```

---

# 🧩 Technology Stack

### Frontend

* Streamlit

### Agent Framework

* Hugging Face `smolagents`
* `CodeAgent`

### LLM

The project uses an OpenAI-compatible model endpoint through Groq.

The model is configured through:

```env
MODEL_ID=your-model-id
GROQ_API_KEY=your-groq-api-key
```

### Speech-to-Text

* Groq Audio Transcriptions API
* Whisper Large V3

### Search

* DuckDuckGo search
* Multiple search backends through the custom search tool

### Processing

* Python
* Regular expressions
* LLM-assisted transliteration

### External Search

* YouTube search URLs

### Containerization

* Docker
* Docker image
* Docker container

---

# 📁 Project Structure

```text
LyricaAI/
│
├── assets/
│   ├── LyricaAiUI_1.png
│   ├── LyricaAiUI_2.png
│   └── LyricaAiUI_3.png
│
├── agent.py
├── streamlit_app.py
├── Dockerfile
├── .dockerignore
├── requirements.txt
├── README.md
├── .env
└── .gitignore
```

> `.env` is used locally for API credentials and should never be committed to Git.

### `streamlit_app.py`

Responsible for:

* User interface
* Typed lyric input
* Voice recording
* Displaying transcriptions
* Input validation
* Calling the agent
* Displaying ranked results
* Confidence indicators
* YouTube search buttons

### `agent.py`

Responsible for:

* LLM configuration
* Search tool
* Search strategy
* Agent execution
* Speech-to-text
* Transcription confidence handling
* Query preprocessing
* Multilingual transliteration
* Result normalization
* Candidate ranking preparation

### `Dockerfile`

Responsible for:

* Defining the container environment
* Installing Python dependencies
* Copying the application into the image
* Starting the Streamlit application

### `.dockerignore`

Controls which local files are excluded from the Docker build context.

---

# 🔐 Environment Variables

Create a `.env` file:

```env
GROQ_API_KEY=your_groq_api_key
MODEL_ID=your_model_id
```

Do not commit `.env` to Git.

Your `.gitignore` should contain:

```gitignore
.env
.venv/
__pycache__/
*.pyc
```

---

# ⚙️ Installation

## Option 1 — Local Python Environment

Clone the repository:

```bash
git clone <your-repository-url>
cd LyricaAI
```

Create a virtual environment.

### Windows

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Create your `.env` file and add your Groq credentials.

Then run:

```powershell
streamlit run streamlit_app.py
```

---

## Option 2 — Docker

Make sure Docker Desktop is running, then:

```powershell
docker build -t lyricaai .
```

Run:

```powershell
docker run --rm --env-file .env -p 8501:8501 lyricaai
```

Open:

```text
http://localhost:8501
```

The Docker image contains the application's Python dependencies, so a local Python virtual environment is not required for the containerized version.

---

# 🎯 Design Philosophy

LyricaAI is built around a simple idea:

> You should not need to remember a song perfectly to find it.

People remember songs differently.

Someone may:

* remember only one line
* spell words incorrectly
* repeat letters while typing
* forget the exact wording
* sing instead of type
* remember a song in another language
* remember a Romanized version of lyrics
* mix up lyrics from similar songs

The system therefore tries to accommodate imperfect human memory rather than requiring perfectly formatted search queries.

---

# 🛡️ Reliability

LyricaAI intentionally avoids treating every search result as fact.

The agent is instructed to:

* Use retrieved evidence.
* Avoid inventing song titles or artists.
* Compare multiple sources.
* Deduplicate candidates.
* Assign confidence based on available evidence.
* Return multiple plausible candidates when appropriate.
* Return `UNKNOWN` when nothing reaches the required confidence threshold.

The application also normalizes malformed model output before it reaches the UI so that missing or incorrectly formatted fields do not directly crash the Streamlit interface.

---

# 📈 Project Evolution

## v1.0 — MVP

The original MVP focused on proving the core concept:

```text
Lyrics
   ↓
AI Agent
   ↓
Web Search
   ↓
Song Identification
```

The first version established the fundamental LyricaAI workflow and demonstrated that an AI agent could search the web and identify songs from lyric fragments.

---

## v1.1 — Improved Identification

v1.1 focused on making the MVP more reliable and usable.

Major improvements included:

* Query preprocessing
* Repeated-letter normalization
* Punctuation normalization
* Whitespace normalization
* Better search instructions
* Multiple candidate results
* Confidence scoring
* Result normalization
* Safer fallback behavior
* Reduced agent steps
* More controlled search behavior
* Improved Streamlit result presentation

The system moved from simply finding a song to **ranking possible songs based on evidence**.

---

## v1.2 — Multimodal & Multilingual Input

v1.2 added:

* 🎤 Voice input
* 📝 Editable speech transcription
* 🧠 Whisper Large V3
* 🌍 Non-Latin script detection
* 🔤 Latin/Roman transliteration
* 🎬 YouTube search links
* Multiple ranked candidates
* Improved multilingual lyric searching

The architecture consequently became:

```text
Human memory
     ↓
Text OR Voice
     ↓
Lyric representation
     ↓
Language/script adaptation
     ↓
Search
     ↓
Evidence
     ↓
Ranking
     ↓
Song discovery
```

---

## v1.3 — Docker Support

v1.3 adds containerized execution to the existing LyricaAI application.

Major additions include:

* 🐳 Docker containerization
* Reproducible application environment
* Docker image for LyricaAI
* `.dockerignore` for a cleaner build context
* Containerized dependency installation
* Runtime environment-variable configuration
* Streamlit application exposed through port `8501`

The application can now be run either through a local Python virtual environment or as a Docker container.

```text
Local Python
    ↓
Virtual Environment
    ↓
Dependencies
    ↓
Streamlit
```

or:

```text
Dockerfile
    ↓
Docker Image
    ↓
Docker Container
    ↓
Streamlit
    ↓
LyricaAI
```

---

# 🔮 Possible Future Development

Future versions could expand LyricaAI in several directions.

### Rich Song Information

Potential additions:

* Direct song links
* Lyrics source links
* Artist information
* Album information
* Release year
* Music platform links
* More detailed result cards

### Better Audio Understanding

Potential improvements:

* Better handling of humming
* Longer melodic fragments
* Background noise reduction
* Automatic language selection
* Audio preprocessing
* Multiple transcription attempts
* Comparison of transcription candidates

### Advanced Song Recognition

A larger architectural expansion could introduce dedicated audio/music recognition rather than relying primarily on speech transcription.

Possible capabilities:

* Melody recognition
* Humming recognition
* Audio fingerprinting
* Instrumental recognition
* Music similarity search
* Audio embeddings

---

# 📌 Current Limitations

LyricaAI is still primarily a **lyric-based identification system**.

Voice input is speech-to-text rather than true melody recognition. Whisper can struggle with:

* Very unclear singing
* Long sustained syllables
* Heavy background music
* Poor microphone quality
* Extremely short clips
* Strongly accented or unfamiliar speech
* Lyrics that differ significantly from the transcription

Multilingual transliteration improves search compatibility but does not guarantee that the transcription itself is correct.

Search quality also depends on what lyric information is available and indexed on the public web.

The YouTube feature performs a YouTube search rather than selecting or verifying a specific video.

---

# 👨‍💻 Author

**Zain Saqib**

LyricaAI was developed as an exploration of AI agents, web search, speech-to-text, multilingual processing, Docker containerization, and practical human-centered AI interfaces.

---

# 📜 Version

**LyricaAI v1.3**

Current release focus:

> **Multimodal lyric input + multilingual search + ranked song identification + Docker containerization**

---

## 🖥️ Frontend Preview

![LyricaAI Frontend](assets/LyricaAiUI_1.png)

![LyricaAI Frontend](assets/LyricaAiUI_2.png)

![LyricaAI Results](assets/LyricaAiUI_3.png)

```

