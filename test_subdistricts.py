
from utils.location_data import get_subdistricts

try:
    # Shivamogga district LGD code
    district_code = "547"

    subdistricts = get_subdistricts(district_code)

    print("Total sub-districts found:", len(subdistricts))
    print("\nSub-districts:")

    for item in subdistricts:
        print(item["name"], "-", item["code"])

except Exception as e:
    print("Error:", e)
