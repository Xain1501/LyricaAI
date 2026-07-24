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
    "Enter a few lyrics from a song and let the AI identify it."
)

st.divider()


lyrics = st.text_area(
    "Enter Lyrics",
    placeholder="Example: hello from the other side...",
    height=120
)

if st.button("🔍 Search", use_container_width=True):

    if not lyrics.strip():
        st.warning("Please enter some lyrics.")

    else:

        with st.spinner("Searching..."):

            result = run_agent(lyrics)

        st.success("Search Complete!")

        st.markdown("## Result")

        st.write(result)
st.divider()

st.caption("Version 1.0 • LyricAi Built By Zain Saqib")