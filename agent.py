import streamlit as st
from agent import run_agent

st.set_page_config(
    page_title="LyricaAI",
    page_icon="🎵",
    layout="centered"
)

st.title("🎵 LyricaAI")
st.subheader("AI-Powered Lyric Search Agent")

st.markdown(
    "Enter a few lyrics from a song and let LyricaAI identify it using intelligent web search and confidence-based ranking."
)

st.divider()

lyrics = st.text_area(
    "Enter Lyrics",
    placeholder="Example: hello from the other side...",
    height=140
)

if st.button("🔍 Search", use_container_width=True, type="primary"):

    if not lyrics.strip():
        st.warning("Please enter some lyrics.")

    else:

        with st.spinner("Searching..."):
            result = run_agent(lyrics)

        st.divider()

        if result["status"] == "FOUND":

            confidence = result["confidence"]

            with st.container(border=True):

                left, right = st.columns([4, 1])

                with left:
                    st.markdown(f"### 🎵 {result['song']}")
                    st.write(f"**Artist:** {result['artist']}")

                with right:
                    st.metric(
                        "Confidence",
                        f"{confidence}%"
                    )

                st.progress(confidence / 100)

                if confidence >= 90:
                    st.success("Very High Confidence")

                elif confidence >= 70:
                    st.warning("High Confidence")

                elif confidence >= 50:
                    st.info("Moderate Confidence")

                else:
                    st.error("Low Confidence")

        else:

            with st.container(border=True):

                st.markdown("### ❌ No Reliable Match Found")

                st.write(
                    "LyricaAI couldn't confidently identify the song from the provided lyrics."
                )

                st.info(
                    "Try entering a longer or more distinctive lyric for better results."
                )

st.divider()

st.caption("LyricaAI v1.2 • Built by Zain Saqib")