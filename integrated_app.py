from pathlib import Path

from dotenv import load_dotenv
import streamlit as st


ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
st.navigation([
    st.Page(str(ROOT / "auth_app.py"), title="Farmer portal", icon=":material/home:"),
], position="hidden").run()