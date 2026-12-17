
from utils.location_data import get_states, get_districts

try:
    # Find Karnataka's state code
    states = get_states()

    karnataka = next(
        (state for state in states
         if state["name"].lower() == "karnataka"),
        None
    )

    if karnataka:
        print("State:", karnataka["name"])
        print("State code:", karnataka["code"])

        # Fetch Karnataka districts
        districts = get_districts(karnataka["code"])

        print("\nTotal districts found:", len(districts))
        print("\nDistricts:")

        for district in districts:
            print(district["name"], "-", district["code"])

    else:
        print("Karnataka not found.")

except Exception as e:
    print("Error:", e)
