import streamlit as st
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Online Retail Sales Dashboard",
    page_icon="Group 3",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load custom CSS
css_path = Path(__file__).parent / "assets" / "style.css"

if css_path.exists():
    with open(css_path, "r", encoding="utf-8") as file:
        st.markdown(f"<style>{file.read()}</style>", unsafe_allow_html=True)


# Main page
st.title("Online Retail Sales Dashboard")

st.markdown("""
Welcome to the **Online Retail Sales Analysis Dashboard**.

This dashboard presents an analysis of the UCI Online Retail Dataset
from December 2010 to December 2011.

Explore the different sections to understand:
- Overall sales performance
- Sales trends over time
- Product performance
- Sales distribution across countries
""")

st.info("Select a dashboard section from the sidebar to explore the analysis.")
