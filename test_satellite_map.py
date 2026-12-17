
import streamlit as st
import folium
from streamlit_folium import st_folium

st.set_page_config(
    page_title="AgriAgent Satellite Map Test",
    page_icon="🛰️",
    layout="wide"
)

st.title("🛰️ AgriAgent - Satellite Map Test")

st.write(
    "Select your farm location using the satellite map. "
    "You can zoom, move the map and click on your farm."
)

# Default map location: Bhadravati, Shivamogga
default_latitude = 13.813708
default_longitude = 75.689340

st.subheader("1. Select Map Location")

# Search coordinates or enter latitude and longitude
with st.expander("Enter coordinates manually (optional)"):
    latitude_input = st.number_input(
        "Latitude",
        value=default_latitude,
        format="%.6f"
    )

    longitude_input = st.number_input(
        "Longitude",
        value=default_longitude,
        format="%.6f"
    )

    if st.button("Move Map to These Coordinates"):
        st.session_state["map_center"] = [
            latitude_input,
            longitude_input
        ]
        st.rerun()

# Maintain map center
if "map_center" not in st.session_state:
    st.session_state["map_center"] = [
        default_latitude,
        default_longitude
    ]

map_center = st.session_state["map_center"]

# Create satellite map
satellite_map = folium.Map(
    location=map_center,
    zoom_start=16,
    tiles=None,
    control_scale=True
)

# Satellite imagery layer
folium.TileLayer(
    tiles=(
        "https://server.arcgisonline.com/ArcGIS/rest/services/"
        "World_Imagery/MapServer/tile/{z}/{y}/{x}"
    ),
    attr="Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics",
    name="Satellite Imagery",
    overlay=False,
    control=True
).add_to(satellite_map)

# OpenStreetMap layer
folium.TileLayer(
    tiles="OpenStreetMap",
    name="Road Map",
    overlay=False,
    control=True
).add_to(satellite_map)

folium.LayerControl().add_to(satellite_map)

# Display interactive map
map_data = st_folium(
    satellite_map,
    width=None,
    height=550,
    returned_objects=["last_clicked"],
    key="agriagent_satellite_map"
)

st.subheader("2. Selected Farm Location")

if map_data and map_data.get("last_clicked"):

    selected_latitude = map_data["last_clicked"]["lat"]
    selected_longitude = map_data["last_clicked"]["lng"]

    st.success("Location selected successfully!")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Latitude", f"{selected_latitude:.6f}")

    with col2:
        st.metric("Longitude", f"{selected_longitude:.6f}")

    st.write("**Selected coordinates:**")
    st.code(
        f"Latitude: {selected_latitude}\n"
        f"Longitude: {selected_longitude}"
    )

    if st.button("Confirm Selected Location"):
        st.session_state["confirmed_location"] = {
            "latitude": selected_latitude,
            "longitude": selected_longitude
        }
        st.success("Farm location confirmed for this test!")

else:
    st.info(
        "Click anywhere on the satellite map to select your farm location."
    )

# Show confirmed location
if "confirmed_location" in st.session_state:
    st.subheader("Confirmed Location")

    confirmed = st.session_state["confirmed_location"]

    st.write("Latitude:", confirmed["latitude"])
    st.write("Longitude:", confirmed["longitude"])
