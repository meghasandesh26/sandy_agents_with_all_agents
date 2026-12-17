
from utils.geocoding import get_coordinates

result = get_coordinates(
    village="Siddapura",
    district="Shivamogga",
    state="Karnataka",
    taluk="Bhadravati"
)

print("Status:", result["status"])

if result["status"] == "success":

    for place in result["results"]:

        print("\nPlace:", place.get("name"))
        print("District:", place.get("admin2"))
        print("State:", place.get("admin1"))
        print("Latitude:", place.get("latitude"))
        print("Longitude:", place.get("longitude"))

elif result["status"] == "not_found":

    print("No matching location found.")

else:

    print(result["message"])
