import streamlit as st
from agent import run_agent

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
    "Paste a lyric below and LyricaAI will search, compare, and rank the most likely matches."
)

st.divider()

lyrics = st.text_area(
    "Lyrics",
    placeholder="Example: 'hello from the other side...' or type the lyrics as you remember them.",
    height=140,
    max_chars=MAX_CHARS,
    label_visibility="collapsed"
)

search = st.button(
    "🎵 Identify Song",
    use_container_width=True,
    type="primary"
)

if search:

    cleaned = lyrics.strip()

    if not cleaned:
        st.warning("Please enter a few lyrics before searching.")

    elif len(cleaned) < MIN_CHARS:
        st.info(
            "For the best results, enter at least one complete lyric line (around 15+ characters)."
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

st.caption("LyricaAI v1.1 • Built by Zain Saqib")