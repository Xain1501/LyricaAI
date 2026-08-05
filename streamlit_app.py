import streamlit as st
import urllib.parse
from agent import run_agent, transcribe_audio, TranscriptionError

MAX_CHARS = 250
MIN_CHARS = 15

st.set_page_config(
    page_title="LyricaAI",
    page_icon="🎵",
    layout="centered"
)

st.title("🎵 LyricaAI")

st.caption(
    "Identify songs from just a few lyrics using AI-powered search and confidence-based ranking."
)

st.write(
    "Type a lyric, or sing/hum it into your mic, and LyricaAI will search, compare, and rank the most likely matches."
)

st.divider()

# Shared state: whichever input method is used, the final lyric text lands
# here so the rest of the app (search, ranking, display) doesn't need to
# know or care where it came from.
if "lyrics_text" not in st.session_state:
    st.session_state.lyrics_text = ""

type_tab, sing_tab = st.tabs(["✍️ Type Lyrics", "🎤 Sing Lyrics"])


def _sync_from_typed():
    st.session_state.lyrics_text = st.session_state.typed_lyrics_area


def _sync_from_sung():
    st.session_state.lyrics_text = st.session_state.sung_lyrics_area


with type_tab:
    if "typed_lyrics_area" not in st.session_state:
        st.session_state.typed_lyrics_area = st.session_state.lyrics_text

    st.text_area(
        "Lyrics",
        placeholder="Example: 'hello from the other side...' or type the lyrics as you remember them.",
        height=140,
        max_chars=MAX_CHARS,
        label_visibility="collapsed",
        key="typed_lyrics_area",
        on_change=_sync_from_typed,
    )

with sing_tab:
    st.write(
        "Sing or say whatever bit of the lyrics you remember — even a few "
        "words is enough to try. No need for a full line."
    )

    audio_value = st.audio_input("Record a clip", label_visibility="collapsed")

    if audio_value is not None:
        # Only re-transcribe when a genuinely new clip comes in, so
        # switching tabs or re-rendering doesn't burn extra API calls.
        audio_bytes = audio_value.getvalue()
        clip_signature = hash(audio_bytes)

        if st.session_state.get("last_clip_signature") != clip_signature:
            with st.spinner("🎙️ Transcribing..."):
                try:
                    transcription = transcribe_audio(audio_bytes)
                    new_text = transcription["text"][:MAX_CHARS]
                    st.session_state.lyrics_text = new_text
                    # Seed the sung-text widget's own state too, since it's
                    # keyed separately (sung_lyrics_area) and won't pick up
                    # lyrics_text automatically once it already exists.
                    st.session_state.sung_lyrics_area = new_text
                    st.session_state.low_confidence = transcription["low_confidence"]
                    st.session_state.last_clip_signature = clip_signature
                except TranscriptionError as e:
                    st.error(str(e))

        if st.session_state.lyrics_text:
            if st.session_state.get("low_confidence"):
                st.warning(
                    "This one was hard to make out clearly — take a look and "
                    "fix anything that looks wrong before searching. Even an "
                    "imperfect guess is often enough."
                )
            else:
                st.success("Transcribed! Feel free to edit before searching:")

            if "sung_lyrics_area" not in st.session_state:
                st.session_state.sung_lyrics_area = st.session_state.lyrics_text

            st.text_area(
                "Transcribed lyrics",
                height=100,
                max_chars=MAX_CHARS,
                label_visibility="collapsed",
                key="sung_lyrics_area",
                on_change=_sync_from_sung,
            )

search = st.button(
    "🎵 Identify Song",
    use_container_width=True,
    type="primary"
)

if search:

    cleaned = st.session_state.lyrics_text.strip()

    if not cleaned:
        st.warning("Please enter or sing a few lyrics before searching.")

    elif len(cleaned) < MIN_CHARS:
        st.info(
            "For the best results, use at least one complete lyric line (around 15+ characters)."
        )

    else:

        with st.spinner("🎵 Identifying your song..."):

            result = run_agent(cleaned)

        st.divider()

        if result["status"] == "FOUND":

            results = sorted(
                result["results"],
                key=lambda x: x["confidence"],
                reverse=True
            )

            st.subheader(f"Ranked Matches ({len(results)})")

            if len(results) > 1:
                gap = results[0]["confidence"] - results[1]["confidence"]

                if gap <= 5:
                    st.warning(
                        "Multiple songs closely match these lyrics. Review the rankings below."
                    )

            medals = ["🥇", "🥈", "🥉"]

            for index, song in enumerate(results):

                confidence = song["confidence"]

                if confidence >= 95:
                    badge = "🟢"
                    label = "Verified Match"

                elif confidence >= 80:
                    badge = "🔵"
                    label = "Strong Match"

                elif confidence >= 65:
                    badge = "🟠"
                    label = "Possible Match"

                else:
                    badge = "🔴"
                    label = "Weak Match"

                medal = medals[index] if index < 3 else f"#{index + 1}"

                youtube_query = f"{song['song']} {song['artist']}"
                youtube_url = (
                    "https://www.youtube.com/results?search_query="
                    + urllib.parse.quote_plus(youtube_query)
                )

                with st.container(border=True):

                    left, right = st.columns([5, 1])

                    with left:
                        st.markdown(f"### {medal} {song['song']}")
                        st.caption(song["artist"])

                    with right:
                        st.metric(
                            "Confidence",
                            f"{confidence}%"
                        )

                    st.progress(confidence / 100)

                    st.markdown(f"**{badge} {label}**")

                    st.link_button(
                        "🎬 Find on YouTube",
                        youtube_url,
                        use_container_width=True
                    )

                    if index == 0:
                        st.success("Top Recommendation")

                    elif confidence >= 80:
                        st.info("Strong Alternative")

                    else:
                        st.caption("Lower-ranked candidate")

        else:

            with st.container(border=True):

                st.markdown("## ❌ No Reliable Match Found")

                st.write(
                    "LyricaAI couldn't confidently identify a song from the provided lyrics."
                )

                st.info(
                    "Try entering a longer or more distinctive lyric, preferably one or two complete lines."
                )

st.divider()

st.caption("LyricaAI v1.2 • Built by Zain Saqib")