import streamlit as st
from agent import run_agent

st.set_page_config(
    page_title="LyricaAI",
    page_icon="🎵",
    layout="centered",
)





st.title("🎵 LyricaAI")
st.caption("AI-Powered Song Identification")

st.markdown(
    """
Identify a song from just a few lyrics using AI-powered search and intelligent ranking.
"""
)

st.divider()




with st.container(border=True):

    st.subheader("Search Lyrics")

    lyrics = st.text_area(
        "Enter Lyrics",
        placeholder="Example: hello from the other side...",
        height=140,
        label_visibility="collapsed"
    )

    search = st.button(
        "🔍 Search",
        use_container_width=True,
        type="primary"
    )



if search:

    if not lyrics.strip():
        st.warning("Please enter some lyrics.")

    else:

        with st.spinner("Searching for the best match..."):
            result = run_agent(lyrics)

        st.divider()

        st.subheader("Result")


       

        song = "Perfect"
        artist = "Ed Sheeran"
        confidence = 96

        with st.container(border=True):

            left, right = st.columns([4,1])

            with left:
                st.markdown(f"### 🎵 {song}")
                st.write(f"**Artist:** {artist}")

            with right:
                st.metric(
                    "Confidence",
                    f"{confidence}%"
                )

            st.progress(confidence / 100)

            st.expander("More").write(result)

st.divider()

st.caption("LyricaAI v1.2 • Built by Zain Saqib")