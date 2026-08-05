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


def transcribe_audio(audio_bytes: bytes, filename: str = "clip.wav", language: str = None) -> dict:
    """
    Send a recorded audio clip to Groq's Whisper endpoint. Returns a dict:
        {"text": str, "low_confidence": bool}
    "low_confidence" is a soft signal (short/mumbled/unclear clips) meant to
    prompt the user to double check the text, not a reason to discard it —
    even a rough guess is often still useful to the downstream search.
    Raises TranscriptionError only when there's truly nothing to work with.

    `language`: optional ISO-639-1 code (e.g. "en", "hi", "ur", "pa", "es").
    Whisper's auto language-detection runs off the first ~30s of audio; on
    short clips (a few seconds) there's barely enough signal for it to guess
    right, and it tends to default toward English. A wrong guess doesn't
    just mistranslate — it forces the model to spell foreign-language words
    using the wrong language's phonetics, turning real words into gibberish.
    Passing the language explicitly when known fixes this and is also
    faster. Leave as None to let Whisper auto-detect.
    """
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise TranscriptionError("GROQ_API_KEY is not set.")

    if not audio_bytes:
        raise TranscriptionError("No audio data received.")

    request_data = {
        "model": TRANSCRIPTION_MODEL,
        "response_format": "verbose_json",
        "temperature": 0,
        # NOTE: deliberately no "prompt" field. Whisper's prompt
        # param biases vocabulary/spelling, it is NOT an instruction
        # the model follows. On weak/ambiguous audio it can
        # hallucinate by echoing prompt text back verbatim.
    }
    if language:
        request_data["language"] = language

    try:
        response = requests.post(
            GROQ_TRANSCRIPTION_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            files={"file": (filename, audio_bytes, "audio/wav")},
            data=request_data,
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


# ---------------------------------------------------------------------------
# Universal Latin-script transliteration.
#
# The song-lyric search ecosystem is overwhelmingly Latin-script, even for
# songs whose actual language isn't (Hindi/Urdu/Arabic lyrics are almost
# always searched/indexed in Romanized form online). Whisper transcribes in
# whatever script matches the detected language, so Hindi audio comes back
# in Devanagari, Urdu in Nastaliq, etc. — a search engine tuned for how
# people actually type these lyrics online won't match well against that.
#
# This step is transliteration ONLY, never translation:
#   - Spanish/English/French/Portuguese (already Latin) -> passed through
#     untouched, no LLM call, no cost.
#   - Hindi/Urdu/Arabic/Russian/etc. (non-Latin) -> one narrow LLM call that
#     converts sound to Latin letters, preserving what was actually said.
# It must NOT "fix" or standardize spelling into some canonical
# Romanization scheme, and must NOT translate meaning into English.
# ---------------------------------------------------------------------------

_NON_LATIN_SCRIPT_RANGES = [
    (0x0370, 0x03FF),  # Greek
    (0x0400, 0x04FF),  # Cyrillic
    (0x0590, 0x05FF),  # Hebrew
    (0x0600, 0x06FF),  # Arabic
    (0x0700, 0x074F),  # Syriac
    (0x0750, 0x077F),  # Arabic Supplement
    (0x0900, 0x097F),  # Devanagari (Hindi, Marathi, ...)
    (0x0980, 0x09FF),  # Bengali
    (0x0A00, 0x0A7F),  # Gurmukhi (Punjabi)
    (0x0A80, 0x0AFF),  # Gujarati
    (0x0B00, 0x0B7F),  # Oriya
    (0x0B80, 0x0BFF),  # Tamil
    (0x0C00, 0x0C7F),  # Telugu
    (0x0C80, 0x0CFF),  # Kannada
    (0x0D00, 0x0D7F),  # Malayalam
    (0x0E00, 0x0E7F),  # Thai
    (0x3040, 0x30FF),  # Hiragana / Katakana
    (0x4E00, 0x9FFF),  # CJK Unified Ideographs
    (0xAC00, 0xD7A3),  # Hangul
    (0xFB50, 0xFDFF),  # Arabic Presentation Forms-A
    (0xFE70, 0xFEFF),  # Arabic Presentation Forms-B
]


def _is_non_latin_char(ch: str) -> bool:
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in _NON_LATIN_SCRIPT_RANGES)


def _needs_transliteration(text: str) -> bool:
    """True if the text is predominantly non-Latin script. Accented Latin
    (é, ñ, ü, ã, ç, ...) counts as already-Latin, so Spanish/French/
    Portuguese/etc. correctly skip this entirely."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    non_latin_count = sum(1 for c in letters if _is_non_latin_char(c))
    return (non_latin_count / len(letters)) > 0.3


GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"

TRANSLITERATION_SYSTEM_PROMPT = """
You are a transliteration engine. You convert text into Latin/Roman script
based on how it sounds. You are NOT a translator.

Rules:
1. Transliterate the sounds, do not translate the meaning. The output must
   represent the same words being spoken, just in Latin letters — never
   English meaning of those words.
2. Use simple, natural phonetic spelling — the kind an ordinary person
   would type casually online. Do NOT use academic transliteration systems
   with diacritics (no ā, ī, ṇ, ṣ, etc.) and do NOT "correct" or
   standardize the spelling into one official Romanization scheme.
3. Preserve word order, word boundaries, and repetition exactly as given.
4. Output ONLY the transliterated text. No explanation, no quotes, no
   preamble, nothing else.

Example:
Input: तुम ही हो
Output: tum hi ho

Example:
Input: تم سے ہی دن ہوتا ہے
Output: tum se hi din hota hai
""".strip()


def transliterate_to_latin(text: str) -> str:
    """Best-effort transliteration via a single narrow LLM call. Fails open
    (returns the original text) on any error, since a search on the
    original script is better than no search at all."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return text

    try:
        response = requests.post(
            GROQ_CHAT_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": os.getenv("MODEL_ID"),
                "messages": [
                    {"role": "system", "content": TRANSLITERATION_SYSTEM_PROMPT},
                    {"role": "user", "content": text},
                ],
                "temperature": 0,
                "max_tokens": 150,
            },
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()
        out = (data["choices"][0]["message"]["content"] or "").strip()
        return out if out else text
    except Exception as e:
        print(f"[transliterate] failed, falling back to original text: {e}")
        return text


def to_latin_query(text: str) -> str:
    """Entry point: pass Latin-script text through untouched (no cost),
    transliterate non-Latin script text to a searchable Latin form."""
    if not text or not _needs_transliteration(text):
        return text

    latin_text = transliterate_to_latin(text)
    print(f"[transliterate] {text!r} -> {latin_text!r}")
    return latin_text


def run_agent(query: str):

    latin_query = to_latin_query(query)

    cleaned_query = preprocess_query(latin_query)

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

    return 

# Haan yaad hai wo dosti ka har maza
# Muhabbatain, wo ronaqain, wo mastiyan
