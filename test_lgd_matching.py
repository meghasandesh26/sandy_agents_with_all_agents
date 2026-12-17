
import streamlit as st
import pandas as pd
from pathlib import Path
from difflib import SequenceMatcher
import re

st.set_page_config(
    page_title="AgriAgent LGD Matching Test",
    page_icon="🌾",
    layout="wide"
)

st.title("🌾 AgriAgent - LGD Village Code Matching")

# Location identified in the previous test
state_input = "Karnataka"
district_input = "Shimoga"
taluk_input = "Bhadravati taluk"
village_input = "Hosa Siddapura"

st.subheader("Detected Location")

st.write("**State:**", state_input)
st.write("**District:**", district_input)
st.write("**Taluk:**", taluk_input)
st.write("**Village:**", village_input)


# Normalize names to handle spelling and spacing variations
def normalize_name(value):
    if pd.isna(value):
        return ""

    value = str(value).lower().strip()
    value = re.sub(r"\b(taluk|taluka|tehsil)\b", "", value)
    value = re.sub(r"[^a-z0-9]", "", value)

    return value


# Compare two names
def similarity(name1, name2):
    a = normalize_name(name1)
    b = normalize_name(name2)

    if not a or not b:
        return 0

    if a == b:
        return 1.0

    if a in b or b in a:
        return 0.90

    return SequenceMatcher(None, a, b).ratio()


# Locate the existing LGD dataset
file_path = Path(__file__).parent / "data" / "lgd_villages.parquet"

st.divider()

if not file_path.exists():
    st.error(f"LGD dataset not found: {file_path}")
    st.info(
        "Check whether lgd_villages.parquet is present "
        "inside the data folder."
    )
    st.stop()

try:
    df = pd.read_parquet(file_path)

    required_columns = [
        "state_name",
        "district_name",
        "subdistrict_name",
        "village_name",
        "village_code"
    ]

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        st.error(f"Missing columns in LGD dataset: {missing}")
        st.stop()

    st.success("LGD dataset loaded successfully!")

    # Compare administrative names
    df["state_score"] = df["state_name"].apply(
        lambda x: similarity(state_input, x)
    )

    df["district_score"] = df["district_name"].apply(
        lambda x: similarity(district_input, x)
    )

    df["taluk_score"] = df["subdistrict_name"].apply(
        lambda x: similarity(taluk_input, x)
    )

    # First restrict results to the detected state,
    # district and taluk.
    filtered = df[
        (df["state_score"] >= 0.80) &
        (df["district_score"] >= 0.55) &
        (df["taluk_score"] >= 0.55)
    ].copy()

    if filtered.empty:
        st.warning(
            "No matching administrative area was found. "
            "Please check the dataset names."
        )
        st.stop()

    # Compare village names only within the selected taluk
    filtered["village_score"] = filtered["village_name"].apply(
        lambda x: similarity(village_input, x)
    )

    filtered["match_score"] = (
        filtered["state_score"] * 0.15 +
        filtered["district_score"] * 0.20 +
        filtered["taluk_score"] * 0.25 +
        filtered["village_score"] * 0.40
    )

    # Show the closest village candidates
    candidates = (
        filtered[
            filtered["village_score"] >= 0.45
        ]
        .sort_values("match_score", ascending=False)
        .drop_duplicates(subset=["village_code"])
        .head(10)
        .copy()
    )

    st.subheader("Matching LGD Village Candidates")

    if candidates.empty:
        st.warning(
            "No village name matched closely enough. "
            "The LGD dataset may use a different village name."
        )
        st.stop()

    display_columns = [
        "state_name",
        "district_name",
        "subdistrict_name",
        "village_name",
        "village_code",
        "village_score"
    ]

    st.dataframe(
        candidates[display_columns].reset_index(drop=True),
        use_container_width=True
    )

    st.subheader("Confirm the Correct Village")

    options = candidates.to_dict("records")

    selected = st.selectbox(
        "Select the village that matches your location:",
        options,
        format_func=lambda x: (
            f"{x['village_name']} "
            f"(LGD Code: {x['village_code']})"
        )
    )

    if st.button("Confirm LGD Village", use_container_width=True):

        st.success("Village candidate selected!")

        st.write("**LGD State:**", selected["state_name"])
        st.write("**LGD District:**", selected["district_name"])
        st.write("**LGD Taluk:**", selected["subdistrict_name"])
        st.write("**LGD Village:**", selected["village_name"])
        st.write("**LGD Village Code:**", selected["village_code"])

        st.info(
            "This is only a matching test. "
            "The selected village has not been saved to Supabase."
        )

except Exception as error:
    st.error(f"Error while matching LGD data: {error}")
