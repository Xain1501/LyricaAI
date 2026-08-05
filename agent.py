import os
import requests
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
5. Stop after at most 2 searches. Return EVERY candidate that clears a 50
   confidence threshold, sorted from highest to lowest confidence — not just
   your single best guess. It is normal and expected for "results" to contain
   2-4 entries when several plausible songs came up in search. Only return
   "status": "UNKNOWN" with an empty "results" list if literally nothing
   clears 50.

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
    verbosity_level=1,
    additional_authorized_imports=[],
)

# ---------------------------------------------------------------------------
# Speech-to-text: transcribe a sung/hummed/spoken clip into lyric text using
# Groq's hosted Whisper endpoint. Reuses the same GROQ_API_KEY already
# configured for the LLM, so no extra credentials are needed.
# ---------------------------------------------------------------------------

GROQ_TRANSCRIPTION_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
# Full model, not "-turbo". The turbo variant is distilled for speed and is
# noticeably more prone to falling back on generic captions ("person
# singing", etc.) when the audio is melodic/pitch-shifted instead of
# straightforward speech. Full large-v3 is slower but meaningfully better
# on singing.
TRANSCRIPTION_MODEL = "whisper-large-v3"

# Thresholds Whisper's own decoder uses internally to flag a segment as
# likely-no-speech / low-confidence. We reuse them here instead of guessing
# off keyword matching. These are soft signals, not a reject filter — most
# users of this app only remember a few half-sung words, so short/imperfect
# clips are the expected case, not something to block.
NO_SPEECH_PROB_THRESHOLD = 0.6
AVG_LOGPROB_THRESHOLD = -1.0


class TranscriptionError(Exception):
    """Raised only when transcription genuinely produced nothing usable
    (empty audio, empty text, request failure) — not for low-confidence
    results, which are surfaced to the user instead of blocked."""


def transcribe_audio(audio_bytes: bytes, filename: str = "clip.wav") -> dict:
    """
    Send a recorded audio clip to Groq's Whisper endpoint. Returns a dict:
        {"text": str, "low_confidence": bool}
    "low_confidence" is a soft signal (short/mumbled/unclear clips) meant to
    prompt the user to double check the text, not a reason to discard it —
    even a rough guess is often still useful to the downstream search.
    Raises TranscriptionError only when there's truly nothing to work with.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise TranscriptionError("GROQ_API_KEY is not set.")

    if not audio_bytes:
        raise TranscriptionError("No audio data received.")

    try:
        response = requests.post(
            GROQ_TRANSCRIPTION_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            files={"file": (filename, audio_bytes, "audio/wav")},
            data={
                "model": TRANSCRIPTION_MODEL,
                "response_format": "verbose_json",
                "temperature": 0,
                # NOTE: deliberately no "prompt" field. Whisper's prompt
                # param biases vocabulary/spelling, it is NOT an instruction
                # the model follows. On weak/ambiguous audio it can
                # hallucinate by echoing prompt text back verbatim.
            },
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        raise TranscriptionError(f"Transcription request failed: {e}") from e
    except ValueError as e:
        raise TranscriptionError(f"Unexpected response from transcription API: {e}") from e

    text = (data.get("text") or "").strip()
    segments = data.get("segments") or []

    low_confidence = False
    if not segments:
        # No segment-level detail returned — can't score confidence, so be
        # conservative and flag it rather than assume it's clean.
        low_confidence = True
    else:
        no_speech_probs = [s.get("no_speech_prob", 0) for s in segments]
        avg_logprobs = [s.get("avg_logprob", 0) for s in segments]
        mean_no_speech = sum(no_speech_probs) / len(no_speech_probs)
        mean_logprob = sum(avg_logprobs) / len(avg_logprobs)
        low_confidence = (
            mean_no_speech > NO_SPEECH_PROB_THRESHOLD
            or mean_logprob < AVG_LOGPROB_THRESHOLD
        )
        print(
            f"[transcribe] text={text!r} mean_no_speech_prob={mean_no_speech:.2f} "
            f"mean_avg_logprob={mean_logprob:.2f} low_confidence={low_confidence}"
        )

    if not text:
        raise TranscriptionError(
            "Didn't catch any words in that clip — try getting a bit closer "
            "to the mic, or singing a touch louder."
        )

    return {"text": text, "low_confidence": low_confidence}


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