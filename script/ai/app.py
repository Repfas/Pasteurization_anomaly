import streamlit as st
from google import genai

from ai.chat import ask  # importing chat also loads config into os.environ

st.set_page_config(page_title="HTST Assistant", page_icon="🥛")
st.title("HTST Pasteurization Assistant")


@st.cache_resource
def get_client():
    return genai.Client()


# Streamlit re-runs this whole file on every interaction, so anything that
# must survive between messages lives in session_state.
if "messages" not in st.session_state:
    st.session_state.messages = []  # what we show on screen
if "previous_id" not in st.session_state:
    st.session_state.previous_id = None  # Gemini's memory of the conversation

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# the chat box: replaces input() in the terminal version
if question := st.chat_input("Tanya soal batch pasteurisasi..."):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Mikir..."):
            answer, st.session_state.previous_id = ask(
                get_client(), question, st.session_state.previous_id
            )
        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
