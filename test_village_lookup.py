
import streamlit as st
import requests
import json

st.set_page_config(
    page_title="AgriAgent Village Identification Test",
    page_icon="📍",
    layout="wide"
)

st.title("📍 AgriAgent - Village Identification Test")

st.write(
    "This test identifies the administrative location "
    "from the coordinates selected on the satellite map."
)

# Coordinates captured in the previous satellite map test
latitude = st.number_input(
    "Latitude",
    value=13.834037935636609,
    format="%.12f"
)

longitude = st.number_input(
    "Longitude",
    value=75.67559147254119,
    format="%.12f"
)

if st.button("Identify My Location", use_container_width=True):

    with st.spinner("Identifying your location..."):

        url = "https://nominatim.openstreetmap.org/reverse"

        params = {
            "lat": latitude,
            "lon": longitude,
            "format": "jsonv2",
            "addressdetails": 1,
            "zoom": 18
        }

        headers = {
            "User-Agent": "AgriAgent-Location-Test/1.0"
        }

        try:
            response = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=30
            )

            response.raise_for_status()
            result = response.json()

            address = result.get("address", {})

            # Extract possible administrative names
            state = address.get("state", "")

            district = (
                address.get("state_district")
                or address.get("district")
                or ""
            )

            taluk = (
                address.get("county")
                or address.get("subdistrict")
                or ""
            )

            village = (
                address.get("village")
                or address.get("hamlet")
                or address.get("isolated_dwelling")
                or address.get("town")
                or address.get("suburb")
                or address.get("neighbourhood")
                or ""
            )

            st.success("Location information received!")

            st.subheader("Detected Location")

            col1, col2 = st.columns(2)

            with col1:
                st.write("**State:**", state or "Not identified")
                st.write("**District:**", district or "Not identified")

            with col2:
                st.write("**Taluk / Subdistrict:**", taluk or "Not identified")
                st.write("**Village / Locality:**", village or "Not identified")

            st.subheader("Full Address")
            st.write(result.get("display_name", "Address unavailable"))

            st.subheader("Raw Address Components")
            st.json(address)

        except requests.exceptions.RequestException as error:
            st.error(f"Location service error: {error}")

        except Exception as error:
            st.error(f"Unexpected error: {error}")
