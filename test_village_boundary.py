
import requests

url = (
    "https://livingatlas.esri.in/server/rest/services/"
    "IAB2024/IAB_Village_2024/MapServer/0/query"
)

params = {
    "where": "lgd_villagecode=938581",
    "outFields": "*",
    "returnGeometry": "true",
    "outSR": "4326",
    "f": "json"
}

try:
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    data = response.json()

    features = data.get("features", [])

    print("Status:", "success" if features else "not_found")

    for feature in features:
        print("\nVillage details:")
        for key, value in feature.get("attributes", {}).items():
            print(f"{key}: {value}")

        print("\nGeometry available:", bool(feature.get("geometry")))

    if not features:
        print("No village boundary found for LGD code 938581.")

except Exception as e:
    print("Error:", e)
