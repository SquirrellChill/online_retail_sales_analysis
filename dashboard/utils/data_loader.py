
import pandas as pd
import streamlit as st
from pathlib import Path

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed" / "powerbi"


@st.cache_data
def load_sales_data(filename):
    """
    Load a processed sales CSV file.
    """
    file_path = DATA_DIR / filename

    if not file_path.exists():
        st.error(f"File not found: {file_path}")
        st.stop()

    return pd.read_csv(file_path)


def load_daily_sales():
    return load_sales_data("daily_sales_analysis.csv")


def load_weekly_sales():
    return load_sales_data("weekly_sales_analysis.csv")


def load_monthly_sales():
    return load_sales_data("monthly_sales_analysis.csv")
