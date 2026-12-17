
import streamlit as st
from streamlit_geolocation import streamlit_geolocation

st.set_page_config(
    page_title="AgriAgent Location Test",
    page_icon="📍"
)

st.title("📍 AgriAgent - Current Location Test")

st.write(
    "Click the location button and allow your browser "
    "to access your current location."
)

location = streamlit_geolocation()

if isinstance(location, dict):

    latitude = location.get("latitude")
    longitude = location.get("longitude")
    accuracy = location.get("accuracy")

    if latitude is not None and longitude is not None:

        st.success("Current location received successfully!")

        st.write("**Latitude:**", latitude)
        st.write("**Longitude:**", longitude)

        if accuracy is not None:
            st.write(f"**Accuracy:** {accuracy:.2f} metres")

        st.subheader("Your Location on Map")

        st.map({
            "latitude": [latitude],
            "longitude": [longitude]
        })

    else:
        st.info("Click the location button to get your coordinates.")

else:
    st.info("Waiting for location. Please click the location button.")
