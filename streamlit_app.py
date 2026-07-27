import time
import streamlit as st
from agent import run_agent

st.set_page_config(
    page_title="LyricaAI",
    page_icon="🎵",
    layout="centered"
)

st.title("🎵 LyricaAI")
st.caption("Identify songs from just a few lyrics using AI-powered search and confidence-based ranking.")

st.write("Paste a lyric below and LyricaAI will search, compare, and rank the most likely matches.")

st.divider()

lyrics = st.text_area(
    "Lyrics",
    placeholder="Paste a lyric or type what you remember...",
    height=140,
    label_visibility="collapsed"
)

search = st.button(
    "🎵 Identify Song",
    use_container_width=True,
    type="primary"
)

if search:

    if not lyrics.strip():
        st.warning("Please enter a few lyrics before searching.")

    else:

        status = st.empty()

        status.info("🔎 Searching lyrics...")
        time.sleep(0.3)

        status.info("🌐 Finding matching songs...")

        result = run_agent(lyrics)

        status.info("📊 Ranking candidates...")
        time.sleep(0.3)

        status.success("✅ Search Complete")

        st.divider()

        if result["status"] == "FOUND":

            results = sorted(
                result["results"],
                key=lambda x: x["confidence"],
                reverse=True
            )

            st.subheader(f"Ranked Matches ({len(results)})")

            if len(results) > 1 and (
                results[0]["confidence"] - results[1]["confidence"] <= 5
            ):
                st.warning("⚠ Multiple strong matches were found.")

            medals = ["🥇", "🥈", "🥉"]

            for index, song in enumerate(results):

                confidence = song["confidence"]

                if confidence >= 95:
                    label = "Verified Match"
                    badge = "🟢"

                elif confidence >= 80:
                    label = "Strong Match"
                    badge = "🔵"

                elif confidence >= 65:
                    label = "Possible Match"
                    badge = "🟠"

                else:
                    label = "Weak Match"
                    badge = "🔴"

                medal = medals[index] if index < 3 else f"#{index+1}"

                with st.container(border=True):

                    left, right = st.columns([5,1])

                    with left:

                        st.markdown(
                            f"### {medal} {song['song']}"
                        )

                        st.write(song["artist"])

                    with right:

                        st.metric(
                            "Confidence",
                            f"{confidence}%"
                        )

                    st.progress(confidence / 100)

                    st.markdown(
                        f"**{badge} {label}**"
                    )

                    if st.button(
                        "View Details",
                        key=f"details_{index}",
                        use_container_width=True
                    ):
                        st.info(
                            "Song details will be available in Version 1.3."
                        )

        else:

            with st.container(border=True):

                st.markdown("## ❌ No Match Found")

                st.write(
                    "We couldn't confidently identify a song using the provided lyrics."
                )

                st.info(
                    "Try entering a longer lyric or a more distinctive line."
                )

st.divider()

st.caption("LyricaAI v1.2 • Built by Zain Saqib")