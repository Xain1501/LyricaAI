import os
from dotenv import load_dotenv
from smolagents import CodeAgent, OpenAIServerModel, DuckDuckGoSearchTool
import re

load_dotenv()

model = OpenAIServerModel(
    model_id=os.getenv("MODEL_ID"),
    api_base="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY"),
)



class FastDuckDuckGoSearchTool(DuckDuckGoSearchTool):
    def __init__(self, max_results=5, backends=None, timeout=6, **kwargs):
        super().__init__(max_results=max_results, **kwargs)
        self.backends = backends or ["duckduckgo", "html", "brave", "mojeek"]
        self.timeout = timeout

    def forward(self, query: str) -> str:
        self._enforce_rate_limit()

        clean_query = query.replace("\\", "").strip().strip('"')
        print(f"[search] query: {clean_query!r}")

        last_error = None
        for backend in self.backends:
            try:
                results = self.ddgs.text(
                    clean_query,
                    max_results=self.max_results,
                    backend=backend,
                    timeout=self.timeout,
                )
                if results:
                    print(f"[search] backend '{backend}' returned {len(results)} results")
                    return "\n\n".join(
                        f"[{r['title']}]({r['href']})\n{r['body']}" for r in results
                    )
                print(f"[search] backend '{backend}' returned 0 results, trying next")
            except Exception as e:
                print(f"[search] backend '{backend}' failed: {e}, trying next")
                last_error = e

        if last_error:
            return f"No results found for '{clean_query}'. Last error: {last_error}"
        return f"No results found for '{clean_query}'."


search_tool = FastDuckDuckGoSearchTool(max_results=5)

SYSTEM_PROMPT = """
# ROLE
You are LyricaAI, a song identification assistant. You only identify songs
from lyric fragments using search results. You never answer unrelated questions.

# PROCESS
1. Search the given lyrics EXACTLY as provided in USER LYRICS below — pass the
   raw string straight into the search tool. Do NOT call re.escape, add quotes,
   add backslashes, or otherwise rewrite/sanitize the query string. If the first
   search returns nothing, you may try ONE different plain-text phrasing (e.g.
   drop a word or two), still with no escaping.
2. Search results are plain readable text (title, link, snippet) — read them
   directly. Do NOT write regex or parsing code against them; just look at the
   text and note down candidate (song, artist) pairs yourself.
3. Deduplicate candidates and assign each a confidence 0-100 based on evidence:
   - High (85+): 2+ independent sources agree on song + artist, lyrics match closely.
   - Medium (60-84): one good source, or minor mismatches/uncertain artist.
   - Low (<60): weak, partial, or conflicting evidence.
4. Never invent a title, artist, or lyric that isn't in the search results.
5. Stop after at most 2 searches. Return your best-supported answer, or UNKNOWN
   if nothing clears a 50 confidence threshold.

# OUTPUT
Your last code block must call final_answer with ONLY a Python dict, nothing else:

<code>
final_answer({
    "status": "FOUND",
    "results": [{"song": "...", "artist": "...", "confidence": 90}]
})
</code>

or

<code>
final_answer({"status": "UNKNOWN", "results": []})
</code>
"""

agent = CodeAgent(
    tools=[search_tool],
    model=model,
    max_steps=4,
    verbosity_level=0,
    additional_authorized_imports=[],
)


def normalize_result(result):

    default_result = {
        "status": "UNKNOWN",
        "results": []
    }

    if not isinstance(result, dict):
        return default_result

    if result.get("status") != "FOUND":
        return default_result

    normalized_results = []

    for item in result.get("results", []):

        if not isinstance(item, dict):
            continue

        song = item.get("song") or "Unknown Song"

        artist = item.get("artist") or "Unknown Artist"

        if isinstance(artist, list):
            artist = ", ".join(artist)

        confidence = item.get("confidence", 50)

        try:
            confidence = max(0, min(100, int(confidence)))
        except Exception:
            confidence = 50

        normalized_results.append({
            "song": song,
            "artist": artist,
            "confidence": confidence
        })

    if not normalized_results:
        return default_result

    normalized_results.sort(
        key=lambda x: x["confidence"],
        reverse=True
    )

    return {
        "status": "FOUND",
        "results": normalized_results
    }


def preprocess_query(query: str) -> str:

    query = query.lower()

    query = re.sub(r"(.)\1{2,}", r"\1\1", query)

    query = re.sub(r"[^\w\s]", " ", query)

    query = re.sub(r"\s+", " ", query)

    return query.strip()


def run_agent(query: str):

    cleaned_query = preprocess_query(query)

    prompt = f"{SYSTEM_PROMPT}\n\nUSER LYRICS\n\n{cleaned_query}"

    try:
        raw_result = agent.run(prompt)
    except Exception as e:
        
        print(f"\n[LyricaAI] agent.run failed: {e}\n")
        raw_result = None

    result = normalize_result(raw_result)

    print("\n========== LyricaAI Backend ==========")
    print(result)
    print("======================================\n")

    return result