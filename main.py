
import streamlit as st

from agents.user_entry import UserEntryAgent
from tools.speech_to_text import SpeechToText


st.set_page_config(
    page_title="AgriAgent",
    page_icon="🌱",
    layout="centered"
)


agent = UserEntryAgent()


LANGUAGES = {
    "English": "en",
    "Kannada": "kn",
    "Hindi": "hi",
    "Tamil": "ta",
    "Telugu": "te",
    "Malayalam": "ml",
    "Marathi": "mr",
    "Bengali": "bn",
    "Gujarati": "gu",
    "Punjabi": "pa",
    "Urdu": "ur",
    "Odia": "or",
    "Assamese": "as",
    "Nepali": "ne"
}


st.title("🌱 AgriAgent")

st.subheader(
    "An Agentic Multimodal Framework for Adaptive "
    "Agricultural Decision Support Using Satellite "
    "and Weather Intelligence"
)

st.write(
    "Welcome to AgriAgent! Ask your agricultural "
    "questions in your preferred language."
)

st.divider()


# 1. TEXT INPUT

st.header("1. Text Input")

user_query = st.text_area(
    "Enter your agricultural question",
    placeholder="Example: How much water does paddy need?"
)

if st.button("Submit Text Question"):

    if not user_query.strip():

        st.warning("Please enter your question.")

    else:

        result = agent.detect_language(user_query)

        if result["status"] == "success":

            detected_language = result.get(
                "language",
                result.get("language_code", "")
            )

            if detected_language in LANGUAGES.values():

                st.success("Text question received successfully!")

                st.write(
                    "**Detected language:**",
                    result["language_name"]
                )

                st.write("**Original question:**", result["query"])

                st.write(
                    "**Detection method:**",
                    result["language_source"]
                )

                st.session_state["confirmed_language"] = (
                    result["language_name"]
                )

                st.session_state["confirmed_query"] = (
                    result["query"]
                )

            else:

                st.warning(
                    "We could not identify a supported language. "
                    "Please select your preferred language."
                )

                selected_language = st.selectbox(
                    "Select your language",
                    list(LANGUAGES.keys()),
                    key="text_language"
                )

                if st.button(
                    "Confirm Text Language",
                    key="confirm_text_language"
                ):

                    st.session_state["confirmed_language"] = (
                        selected_language
                    )

                    st.session_state["confirmed_query"] = user_query

                    st.success(
                        f"Selected language: {selected_language}"
                    )

        else:

            st.error(result["message"])


st.divider()


# 2. VOICE INPUT

st.header("2. Voice Input")

st.write(
    "Record your agricultural question. "
    "AgriAgent will automatically detect the spoken language."
)

audio_data = st.audio_input("Record your question")


if audio_data is not None:

    st.audio(audio_data)

    if st.button("Transcribe Voice"):

        try:

            speech_agent = SpeechToText()

            with st.spinner("Detecting language and transcribing..."):

                result = speech_agent.transcribe_audio(audio_data)

            if result["status"] == "success":

                st.success("Voice transcribed successfully!")

                st.write(
                    "**Detected language:**",
                    result["language_name"]
                )

                st.write(
                    "**Language code:**",
                    result["detected_language"]
                )

                st.write(
                    "**Transcribed question:**",
                    result["transcribed_text"]
                )

                st.write(
                    "**Detection method:**",
                    result["language_source"]
                )

                if result["language_supported"]:

                    st.session_state["confirmed_language"] = (
                        result["language_name"]
                    )

                    st.session_state["confirmed_query"] = (
                        result["transcribed_text"]
                    )

                    st.info(
                        f"Language identified: {result['language_name']}"
                    )

                else:

                    st.warning(
                        "We could not identify a supported language. "
                        "Please select your preferred language."
                    )

                    selected_voice_language = st.selectbox(
                        "Select your preferred language",
                        list(LANGUAGES.keys()),
                        key="voice_language"
                    )

                    if st.button(
                        "Confirm Voice Language",
                        key="confirm_voice_language"
                    ):

                        st.session_state["confirmed_language"] = (
                            selected_voice_language
                        )

                        st.session_state["confirmed_query"] = (
                            result["transcribed_text"]
                        )

                        st.success(
                            f"Selected language: "
                            f"{selected_voice_language}"
                        )

            else:

                st.error(result["message"])

                st.warning(
                    "Please try recording again."
                )

        except Exception as e:

            st.error(f"Voice processing failed: {e}")


st.divider()


# FOOTER

st.caption(
    "AgriAgent | Multilingual Agricultural "
    "Decision Support System"
)
