
import streamlit as st
import folium
import requests
import pandas as pd
import re

from pathlib import Path
from difflib import SequenceMatcher
from streamlit_folium import st_folium

st.set_page_config(
    page_title="AgriAgent Location Test",
    page_icon="🌾",
    layout="wide"
)

st.title("🌾 AgriAgent - Complete Farm Location Test")

st.write(
    "Select your administrative area, locate your farm on the "
    "satellite map and identify its LGD village code."
)

# --------------------------------------------------
# 1. SELECT ADMINISTRATIVE AREA
# --------------------------------------------------

st.subheader("1. Select Your Administrative Area")

col1, col2, col3 = st.columns(3)

with col1:
    state = st.text_input(
        "State",
        value="Karnataka"
    )

with col2:
    district = st.text_input(
        "District",
        value="Shivamogga"
    )

with col3:
    taluk = st.text_input(
        "Taluk",
        value="Bhadravati"
    )

# --------------------------------------------------
# 2. SATELLITE MAP
# --------------------------------------------------

st.subheader("2. Select Your Farm Location")

st.info(
    "Zoom into the map and click on the exact location "
    "of your agricultural land."
)

default_latitude = 13.813708
default_longitude = 75.689340

if "selected_coordinates" not in st.session_state:
    st.session_state.selected_coordinates = None

if "location_result" not in st.session_state:
    st.session_state.location_result = None

if "lgd_candidates" not in st.session_state:
    st.session_state.lgd_candidates = None

if "confirmed_lgd" not in st.session_state:
    st.session_state.confirmed_lgd = None

satellite_map = folium.Map(
    location=[default_latitude, default_longitude],
    zoom_start=15,
    tiles=None,
    control_scale=True
)

folium.TileLayer(
    tiles=(
        "https://server.arcgisonline.com/ArcGIS/rest/services/"
        "World_Imagery/MapServer/tile/{z}/{y}/{x}"
    ),
    attr="Tiles © Esri, Maxar, Earthstar Geographics",
    name="Satellite Imagery",
    overlay=False
).add_to(satellite_map)

folium.TileLayer(
    tiles="OpenStreetMap",
    name="Road Map",
    overlay=False
).add_to(satellite_map)

# Show previously selected point
if st.session_state.selected_coordinates:
    selected = st.session_state.selected_coordinates

    folium.Marker(
        location=[
            selected["latitude"],
            selected["longitude"]
        ],
        tooltip="Selected Farm Location",
        popup="Selected Farm Location",
        icon=folium.Icon(color="green", icon="leaf")
    ).add_to(satellite_map)

folium.LayerControl().add_to(satellite_map)

map_data = st_folium(
    satellite_map,
    width=None,
    height=550,
    returned_objects=["last_clicked"],
    key="complete_location_map"
)

if map_data and map_data.get("last_clicked"):

    clicked = map_data["last_clicked"]

    new_coordinates = {
        "latitude": float(clicked["lat"]),
        "longitude": float(clicked["lng"])
    }

    if new_coordinates != st.session_state.selected_coordinates:
        st.session_state.selected_coordinates = new_coordinates
        st.session_state.location_result = None
        st.session_state.lgd_candidates = None
        st.session_state.confirmed_lgd = None

# --------------------------------------------------
# 3. DISPLAY SELECTED COORDINATES
# --------------------------------------------------

if st.session_state.selected_coordinates:

    coordinates = st.session_state.selected_coordinates

    st.success("Farm location selected!")

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Latitude",
            f"{coordinates['latitude']:.8f}"
        )

    with col2:
        st.metric(
            "Longitude",
            f"{coordinates['longitude']:.8f}"
        )

    # --------------------------------------------------
    # 4. REVERSE GEOCODING
    # --------------------------------------------------

    if st.button(
        "Identify Village and LGD Code",
        use_container_width=True
    ):

        with st.spinner("Identifying village..."):

            try:
                url = "https://nominatim.openstreetmap.org/reverse"

                params = {
                    "lat": coordinates["latitude"],
                    "lon": coordinates["longitude"],
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "zoom": 18
                }

                headers = {
                    "User-Agent": "AgriAgent-Location-Test/1.0"
                }

                response = requests.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=30
                )

                response.raise_for_status()

                result = response.json()
                address = result.get("address", {})

                detected = {
                    "state": address.get("state", ""),
                    "district": (
                        address.get("state_district")
                        or address.get("district")
                        or ""
                    ),
                    "taluk": (
                        address.get("county")
                        or address.get("subdistrict")
                        or ""
                    ),
                    "village": (
                        address.get("village")
                        or address.get("hamlet")
                        or address.get("isolated_dwelling")
                        or address.get("town")
                        or address.get("suburb")
                        or address.get("neighbourhood")
                        or ""
                    ),
                    "full_address": result.get("display_name", "")
                }

                st.session_state.location_result = detected

                # ------------------------------------------
                # 5. LOAD LGD DATASET
                # ------------------------------------------

                file_path = (
                    Path(__file__).parent
                    / "data"
                    / "lgd_villages.parquet"
                )

                df = pd.read_parquet(file_path)

                required_columns = [
                    "state_name",
                    "district_name",
                    "subdistrict_name",
                    "village_name",
                    "village_code"
                ]

                missing = [
                    c for c in required_columns
                    if c not in df.columns
                ]

                if missing:
                    st.error(f"Missing LGD columns: {missing}")
                    st.stop()

                def normalize_name(value):
                    if pd.isna(value):
                        return ""

                    value = str(value).lower().strip()
                    value = re.sub(
                        r"\b(taluk|taluka|tehsil)\b",
                        "",
                        value
                    )
                    return re.sub(r"[^a-z0-9]", "", value)

                def similarity(name1, name2):
                    a = normalize_name(name1)
                    b = normalize_name(name2)

                    if not a or not b:
                        return 0

                    if a == b:
                        return 1.0

                    if a in b or b in a:
                        return 0.90

                    return SequenceMatcher(
                        None, a, b
                    ).ratio()

                # Compare selected administrative area
                state_to_match = state or detected["state"]
                district_to_match = district or detected["district"]
                taluk_to_match = taluk or detected["taluk"]

                df["state_score"] = df["state_name"].apply(
                    lambda x: similarity(state_to_match, x)
                )

                df["district_score"] = df["district_name"].apply(
                    lambda x: similarity(district_to_match, x)
                )

                df["taluk_score"] = df["subdistrict_name"].apply(
                    lambda x: similarity(taluk_to_match, x)
                )

                # Filter by state, district and taluk
                filtered = df[
                    (df["state_score"] >= 0.80)
                    & (df["district_score"] >= 0.55)
                    & (df["taluk_score"] >= 0.55)
                ].copy()

                if filtered.empty:
                    st.session_state.lgd_candidates = []
                else:
                    village_name = detected["village"]

                    filtered["village_score"] = (
                        filtered["village_name"].apply(
                            lambda x: similarity(
                                village_name, x
                            )
                        )
                    )

                    candidates = filtered[
                        filtered["village_score"] >= 0.45
                    ].copy()

                    candidates["match_score"] = (
                        candidates["state_score"] * 0.15
                        + candidates["district_score"] * 0.20
                        + candidates["taluk_score"] * 0.25
                        + candidates["village_score"] * 0.40
                    )

                    candidates = (
                        candidates
                        .sort_values(
                            "match_score",
                            ascending=False
                        )
                        .drop_duplicates(
                            subset=["village_code"]
                        )
                        .head(10)
                    )

                    st.session_state.lgd_candidates = (
                        candidates[
                            required_columns + [
                                "village_score",
                                "match_score"
                            ]
                        ].to_dict("records")
                    )

            except Exception as error:
                st.error(f"Location identification failed: {error}")

# --------------------------------------------------
# 6. DISPLAY DETECTED LOCATION
# --------------------------------------------------

if st.session_state.location_result:

    detected = st.session_state.location_result

    st.divider()
    st.subheader("3. Detected Location")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**State:**", detected["state"] or "Not identified")
        st.write("**District:**", detected["district"] or "Not identified")

    with col2:
        st.write("**Taluk:**", detected["taluk"] or "Not identified")
        st.write("**Village:**", detected["village"] or "Not identified")

    st.write("**Full Address:**", detected["full_address"])

    # ----------------------------------------------
    # 7. DISPLAY LGD MATCHING CANDIDATES
    # ----------------------------------------------

    st.divider()
    st.subheader("4. LGD Village Code Matching")

    candidates = st.session_state.lgd_candidates

    if candidates:

        candidate_df = pd.DataFrame(candidates)

        st.dataframe(
            candidate_df,
            use_container_width=True
        )

        selected_candidate = st.selectbox(
            "Confirm the correct LGD village:",
            candidates,
            format_func=lambda x: (
                f"{x['village_name']} "
                f"(LGD Code: {x['village_code']})"
            ),
            key="selected_lgd_candidate"
        )

        if st.button(
            "Confirm and Display Final Location",
            use_container_width=True
        ):

            st.session_state.confirmed_lgd = selected_candidate

    else:
        st.warning(
            "No matching LGD village was found. "
            "Please check the selected area or verify the village manually."
        )

# --------------------------------------------------
# 8. FINAL CONFIRMATION
# --------------------------------------------------

if st.session_state.confirmed_lgd:

    final = st.session_state.confirmed_lgd
    coordinates = st.session_state.selected_coordinates
    detected = st.session_state.location_result

    st.divider()
    st.subheader("5. Confirmed Farm Location")

    st.success("Village candidate confirmed!")

    st.write("**State:**", final["state_name"])
    st.write("**District:**", final["district_name"])
    st.write("**Taluk:**", final["subdistrict_name"])
    st.write("**LGD Village:**", final["village_name"])
    st.write("**LGD Village Code:**", final["village_code"])

    st.write("**Latitude:**", coordinates["latitude"])
    st.write("**Longitude:**", coordinates["longitude"])

    st.info(
        "This is a test confirmation only. "
        "No information has been saved to Supabase."
    )
