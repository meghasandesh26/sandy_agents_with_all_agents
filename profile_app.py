"""AgriAgent farmer profile editor with optional GPS-assisted farm location."""

import profile
import re
import requests
import streamlit as st
import folium
from streamlit_folium import st_folium
from streamlit_geolocation import streamlit_geolocation

from utils.supabase_client import get_supabase_client
from utils.authentication import ensure_farmer_profile, get_current_farmer
from utils.translations import tr

NOMINATIM_REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"
NOMINATIM_HEADERS = {
    "User-Agent": "AgriAgent/1.0 (student agricultural decision-support project)"
}

LANGUAGES = [
    "English", "Kannada", "Hindi", "Tamil", "Telugu", "Malayalam",
    "Marathi", "Bengali", "Gujarati", "Punjabi", "Urdu", "Odia",
    "Assamese", "Nepali", "Other",
]
LAND_UNITS = ["Acres", "Hectares", "Guntas"]
SOIL_TYPES = [
    "Select", "Red Soil", "Black Soil", "Alluvial Soil", "Clay Soil",
    "Sandy Soil", "Laterite Soil", "Other",
]
IRRIGATION_METHODS = [
    "Select", "Rainfed", "Canal", "Drip Irrigation", "Sprinkler",
    "Borewell", "Open Well", "Other",
]


def reverse_geocode(latitude, longitude, display_language="English"):
    """Get English administrative names and a localized display address."""

    language_codes = {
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
        "Nepali": "ne",
    }

    params = {
        "lat": latitude,
        "lon": longitude,
        "format": "jsonv2",
        "addressdetails": 1,
        "zoom": 18,
    }

    # Get original English location names.
    response = requests.get(
        NOMINATIM_REVERSE_URL,
        params=params,
        headers={**NOMINATIM_HEADERS, "Accept-Language": "en"},
        timeout=20,
    )
    response.raise_for_status()

    result = response.json()
    address = result.get("address", {})

    if address.get("country_code", "").lower() != "in":
        return {
            "status": "outside_india",
            "message": "The detected point is outside India. Please enter the farm location manually.",
        }

    village = (
        address.get("village")
        or address.get("hamlet")
        or address.get("isolated_dwelling")
        or address.get("suburb")
        or address.get("neighbourhood")
        or address.get("town")
        or address.get("city")
        or address.get("municipality")
        or ""
    )

    taluk = (
        address.get("county")
        or address.get("municipality")
        or address.get("city_district")
        or ""
    )

    district = address.get("state_district") or address.get("district") or ""
    state = address.get("state") or ""

    # Get the address in the farmer's selected language.
    language_code = language_codes.get(display_language, "en")
    localized_display_name = result.get("display_name", "")

    if language_code != "en":
        try:
            localized_response = requests.get(
                NOMINATIM_REVERSE_URL,
                params={
                    **params,
                    "accept-language": language_code,
                },
                headers={
                    **NOMINATIM_HEADERS,
                    "Accept-Language": language_code,
                },
                timeout=20,
            )
            localized_response.raise_for_status()

            localized_result = localized_response.json()
            localized_display_name = (
                localized_result.get("display_name")
                or localized_display_name
            )

        except requests.RequestException:
            pass

    return {
        "status": "success",
        "village": village,
        "taluk": taluk,
        "district": district,
        "state": state,
        "display_name": result.get("display_name", ""),
        "localized_display_name": localized_display_name,
    }



def _set_default(key, value):
    if key not in st.session_state:
        st.session_state[key] = value if value is not None else ""


def _select_index(options, current_value):
    try:
        return options.index(current_value)
    except ValueError:
        return 0


def render_profile_page(user):
    """Render the profile editor inside the authenticated AgriAgent portal."""
    # Responsive styling: keep the existing profile workflow usable on phones.
    st.markdown(
        """
        <style>
          .block-container {
            max-width: 900px;
            padding-top: 1.1rem;
            padding-bottom: 2rem;
            padding-left: max(1rem, 3vw);
            padding-right: max(1rem, 3vw);
          }
          div.stButton > button,
          div.stFormSubmitButton > button {
            width: 100%;
            min-height: 3rem;
            border-radius: 12px;
            font-weight: 600;
          }
          div[data-testid="stTextInput"] input,
          div[data-testid="stNumberInput"] input,
          div[data-testid="stSelectbox"] div[role="combobox"] {
            min-height: 2.8rem;
            font-size: 1rem;
          }
          div[data-testid="stRadio"] label,
          div[data-testid="stCheckbox"] label {
            padding-top: 0.25rem;
            padding-bottom: 0.25rem;
          }
          @media (max-width: 768px) {
            .block-container {
              padding-top: 0.6rem;
              padding-left: 0.8rem;
              padding-right: 0.8rem;
            }
            h1 { font-size: 1.65rem !important; }
            h2 { font-size: 1.35rem !important; }
            h3 { font-size: 1.15rem !important; }
            div[data-testid="stHorizontalBlock"] {
              flex-wrap: wrap;
              gap: 0.5rem;
            }
            div[data-testid="stHorizontalBlock"] > div {
              min-width: 100% !important;
              flex: 1 1 100% !important;
            }
            iframe { max-width: 100% !important; }
          }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title(tr("🌱 Farmer Profile"))
    st.write(tr("Add your contact and farm details. Your profile can be updated whenever needed."))
    if st.session_state.pop("profile_saved_message", False):
        st.success(tr("Farmer profile saved successfully!"))

    if st.button(tr("← Back to Dashboard")):
        st.session_state["active_page"] = "dashboard"
        st.rerun()

    try:
        supabase = get_supabase_client()
        profile = ensure_farmer_profile(user) or {}
    except Exception as exc:
        st.error(f"{tr('Could not load your farmer profile')}: {exc}")
        return

    st.session_state["agriagent_selected_language"] = (
        st.session_state.get("agriagent_selected_language")
        or profile.get("preferred_language")
        or "English"
    )
    full_name = profile.get("full_name") or (getattr(user, "user_metadata", {}) or {}).get("full_name") or "Farmer"
    email = getattr(user, "email", "") or profile.get("email", "")
    preferred_language = profile.get("preferred_language") or "Not selected"

    st.text_input(tr("Full Name (from registration)"), value=full_name, disabled=True)
    st.text_input(tr("Email Address"), value=email, disabled=True)
    st.text_input(tr("Preferred Language (selected at the beginning)"), value=preferred_language, disabled=True)

    st.divider()
    st.subheader(tr("Farm Location"))
    st.write(tr("Use the location button to detect your device location. The detected place is only a suggestion. Check that it represents your farm before confirming it."))
    st.caption(tr("Your browser or phone will ask permission before sharing its location."))

    # The component displays its own location button. It returns None until the user presses it.
    try:
        gps_result = streamlit_geolocation()
    except Exception as exc:
        gps_result = None
        st.warning(f"{tr('The location component could not start')}: {exc}")

    if isinstance(gps_result, dict):
        latitude = gps_result.get("latitude")
        longitude = gps_result.get("longitude")
        if latitude is not None and longitude is not None:
            latitude = float(latitude)
            longitude = float(longitude)
            signature = f"{latitude:.6f},{longitude:.6f}"
            if st.session_state.get("profile_last_gps_signature") != signature:
                st.session_state["profile_last_gps_signature"] = signature
                st.session_state["profile_gps_latitude"] = latitude
                st.session_state["profile_gps_longitude"] = longitude
                st.session_state["profile_gps_accuracy"] = gps_result.get("accuracy")
                st.session_state["profile_confirm_gps"] = False
                try:
                    with st.spinner(tr("Finding the nearby village, taluk and district...")):
                        suggestion = reverse_geocode(
                            latitude,
                            longitude,
                            profile.get("preferred_language") or "English"
                        )
                    st.session_state["profile_gps_suggestion"] = suggestion
                    if suggestion.get("status") == "success":
                        # Fill the editable location fields with suggestions; the farmer can correct them.
                        for field in ("village", "taluk", "district", "state"):
                            suggested_value = suggestion.get(field)
                            if suggested_value:
                                st.session_state[f"profile_{field}"] = suggested_value
                except requests.RequestException as exc:
                    st.session_state["profile_gps_suggestion"] = {
                        "status": "error",
                        "message": f"Could not look up the address from GPS: {exc}",
                    }

    gps_lat = st.session_state.get("profile_gps_latitude")
    gps_lon = st.session_state.get("profile_gps_longitude")
    gps_suggestion = st.session_state.get("profile_gps_suggestion") or {}

    if gps_lat is not None and gps_lon is not None:
        accuracy = st.session_state.get("profile_gps_accuracy")
        st.success(f"{tr('Device location received: ')}{gps_lat:.6f}, {gps_lon:.6f}")
        if accuracy is not None:
            st.caption(f"{tr('Reported GPS accuracy: approximately ')}{float(accuracy):.0f} metres. {tr('metres. Actual accuracy may vary.')}")
        map_url = f"https://www.openstreetmap.org/?mlat={gps_lat}&mlon={gps_lon}#map=16/{gps_lat}/{gps_lon}"
        st.markdown(f"[{tr('[View detected point on OpenStreetMap]')}]({map_url})")
        if gps_suggestion.get("status") == "success":
            st.info(
                tr("Suggested address: ")
                + (
                    gps_suggestion.get("localized_display_name")
                    or gps_suggestion.get("display_name")
                    or tr("Address details found. Please verify below.")
                )
            )
            st.caption(tr("Address lookup uses OpenStreetMap data. Village or taluk names may be missing or approximate."))
        elif gps_suggestion.get("message"):
            st.warning(gps_suggestion["message"])

    # Initialize editable fields once, preserving edits across Streamlit reruns.
    for field in ("state", "district", "taluk", "village", "phone", "main_crop"):
        _set_default(f"profile_{field}", profile.get(field, ""))

    unit_default = profile.get("land_area_unit") or "Acres"
    soil_default = profile.get("soil_type") or "Select"
    irrigation_default = profile.get("irrigation_method") or "Select"

    st.subheader(tr("Confirm or Enter Farm Location"))
    location_method = st.radio(
        tr("How would you like to provide your farm location?"),
        [
            "Use detected GPS location",
            "Choose farm point on map",
            "Enter farm location manually",
        ],
        index=0 if gps_lat is not None else 2,
        horizontal=False,
        key="profile_location_method",
        format_func=tr,
    )

    map_lat = st.session_state.get("profile_map_latitude")
    map_lon = st.session_state.get("profile_map_longitude")

    if location_method == "Choose farm point on map":
        st.write(tr("Click the map at the actual location of your farm. You can zoom in and move the map before selecting the point."))
        if map_lat is not None and map_lon is not None:
            map_center = [map_lat, map_lon]
            zoom_level = 15
        elif profile.get("farm_latitude") is not None and profile.get("farm_longitude") is not None:
            map_center = [float(profile["farm_latitude"]), float(profile["farm_longitude"])]
            zoom_level = 13
        else:
            map_center = [22.5, 78.9]
            zoom_level = 5

        farm_map = folium.Map(location=map_center, zoom_start=zoom_level, control_scale=True)
        if map_lat is not None and map_lon is not None:
            folium.Marker([map_lat, map_lon], tooltip=tr("Selected farm location")).add_to(farm_map)
        map_output = st_folium(
            farm_map,
            height=320,
            width=None,
            key="profile_farm_location_map",
            returned_objects=["last_clicked"],
        )
        clicked_point = (map_output or {}).get("last_clicked")
        if clicked_point and clicked_point.get("lat") is not None and clicked_point.get("lng") is not None:
            new_map_lat = float(clicked_point["lat"])
            new_map_lon = float(clicked_point["lng"])
            map_signature = f"{new_map_lat:.6f},{new_map_lon:.6f}"
            if st.session_state.get("profile_last_map_signature") != map_signature:
                st.session_state["profile_last_map_signature"] = map_signature
                st.session_state["profile_map_latitude"] = new_map_lat
                st.session_state["profile_map_longitude"] = new_map_lon
                st.session_state["profile_confirm_map"] = False
                try:
                    with st.spinner(tr("Finding the selected village and district...")):
                        map_suggestion = reverse_geocode(
                            new_map_lat,
                            new_map_lon,
                            profile.get("preferred_language") or "English"
                        )
                    st.session_state["profile_map_suggestion"] = map_suggestion
                    if map_suggestion.get("status") == "success":
                        for field in ("village", "taluk", "district", "state"):
                            suggested_value = map_suggestion.get(field)
                            if suggested_value:
                                st.session_state[f"profile_{field}"] = suggested_value
                except requests.RequestException as exc:
                    st.session_state["profile_map_suggestion"] = {
                        "status": "error",
                        "message": f"Could not look up the selected address: {exc}",
                    }
                st.rerun()

        map_lat = st.session_state.get("profile_map_latitude")
        map_lon = st.session_state.get("profile_map_longitude")
        map_suggestion = st.session_state.get("profile_map_suggestion") or {}
        if map_lat is not None and map_lon is not None:
            st.success(f"{tr('Selected farm point: ')}{map_lat:.6f}, {map_lon:.6f}")
            map_url = f"https://www.openstreetmap.org/?mlat={map_lat}&mlon={map_lon}#map=16/{map_lat}/{map_lon}"
            st.markdown(f"[{tr('[View selected point on OpenStreetMap]')}]({map_url})")
            if map_suggestion.get("status") == "success":
                st.info(
                    tr("Suggested address: ")
                    + (
                        map_suggestion.get("localized_display_name")
                        or map_suggestion.get("display_name")
                        or tr("Address details found. Please verify below.")
                    )
                )            
        elif map_suggestion.get("message"):
            st.warning(map_suggestion["message"])

    confirm_location = False
    if location_method == "Use detected GPS location":
        if gps_lat is None or gps_lon is None:
            st.info(tr("Press the location button above first, or choose the map or manual option."))
        else:
            confirm_location = st.checkbox(
                tr("I confirm that this detected point represents my farm location."),
                key=f"profile_confirm_gps_{st.session_state.get('profile_last_gps_signature', 'none')}",
            )
    elif location_method == "Choose farm point on map":
        if map_lat is None or map_lon is None:
            st.info(tr("Click the map to select your farm location."))
        else:
            confirm_location = st.checkbox(
                tr("I confirm that the selected map point represents my farm location."),
                key=f"profile_confirm_map_{st.session_state.get('profile_last_map_signature', 'none')}",
            )

    with st.form("farmer_profile_edit_form"):
        st.markdown(tr("**Contact Details**"))
        phone = st.text_input(
            tr("Mobile Number (include country code if needed)"),
            key="profile_phone",
            placeholder="e.g. +91 9876543210",
        )

        st.markdown(tr("**Farm Address**"))
        state = st.text_input(tr("State"), key="profile_state")
        district = st.text_input(tr("District"), key="profile_district")
        taluk = st.text_input(tr("Taluk / Tehsil"), key="profile_taluk")
        village = st.text_input(tr("Village"), key="profile_village")

        st.markdown(tr("**Farm Details**"))
        land_area = st.number_input(
            tr("Land Area"),
            min_value=0.0,
            value=float(profile.get("land_area") or 0.0),
            step=0.1,
            format="%.2f",
        )
        land_area_unit = st.selectbox(
            tr("Land Area Unit"), LAND_UNITS,
            index=_select_index(LAND_UNITS, unit_default),
            format_func=tr,
        )
        main_crop = st.text_input(tr("Main Crop"), key="profile_main_crop")
        soil_type = st.selectbox(
            tr("Soil Type"), SOIL_TYPES,
            index=_select_index(SOIL_TYPES, soil_default),
            format_func=tr,
        )
        irrigation_method = st.selectbox(
            tr("Irrigation Method"), IRRIGATION_METHODS,
            index=_select_index(IRRIGATION_METHODS, irrigation_default),
            format_func=tr,
        )
        save_clicked = st.form_submit_button(tr("Save Farmer Profile"), use_container_width=True)

    if save_clicked:
        digits = re.sub(r"\D", "", phone or "")
        if not digits or len(digits) < 10 or len(digits) > 15:
            st.error(tr("Please enter a valid mobile number with 10 to 15 digits (country code is allowed)."))
            return

        if not state.strip() or not district.strip() or not village.strip():
            st.error(tr("Please provide at least the state, district and village of your farm."))
            return

        if location_method == "Use detected GPS location":
            if gps_lat is None or gps_lon is None:
                st.error(tr("Please detect your location first, or choose the map or manual option."))
                return
            if not confirm_location:
                st.error(tr("Please confirm that the detected point is your farm location before saving it."))
                return
            farm_latitude = gps_lat
            farm_longitude = gps_lon
        elif location_method == "Choose farm point on map":
            if map_lat is None or map_lon is None:
                st.error(tr("Please click the map to select your farm location."))
                return
            if not confirm_location:
                st.error(tr("Please confirm the selected map point before saving it."))
                return
            farm_latitude = map_lat
            farm_longitude = map_lon
        else:
            # Preserve old coordinates only when the saved administrative address is unchanged.
            old_address = [
                (profile.get("state") or "").strip().casefold(),
                (profile.get("district") or "").strip().casefold(),
                (profile.get("taluk") or "").strip().casefold(),
                (profile.get("village") or "").strip().casefold(),
            ]
            new_address = [
                state.strip().casefold(), district.strip().casefold(),
                taluk.strip().casefold(), village.strip().casefold(),
            ]
            if old_address == new_address:
                farm_latitude = profile.get("farm_latitude")
                farm_longitude = profile.get("farm_longitude")
            else:
                farm_latitude = None
                farm_longitude = None

        profile_data = {
            "id": user.id,
            "full_name": full_name,
            "email": email,
            "preferred_language": profile.get("preferred_language"),
            "phone": phone.strip(),
            "state": state.strip(),
            "district": district.strip(),
            "taluk": taluk.strip(),
            "village": village.strip(),
            "land_area": float(land_area),
            "land_area_unit": land_area_unit,
            "main_crop": main_crop.strip(),
            "soil_type": soil_type,
            "irrigation_method": irrigation_method,
            "farm_latitude": farm_latitude,
            "farm_longitude": farm_longitude,
        }

        try:
            supabase.table("farmer_profiles").upsert(
                profile_data, on_conflict="id"
            ).execute()
            st.session_state["profile_saved_message"] = True
            st.rerun()
        except Exception as exc:
            st.error(f"{tr('Unable to save your profile')}: {exc}")


if __name__ == "__main__":
    st.set_page_config(page_title="AgriAgent - Farmer Profile", page_icon="🌱", layout="centered")
    signed_in_user = get_current_farmer()
    if not signed_in_user:
        st.warning(tr("Please open the Farmer Profile from the AgriAgent dashboard after logging in."))
    else:
        render_profile_page(signed_in_user)
