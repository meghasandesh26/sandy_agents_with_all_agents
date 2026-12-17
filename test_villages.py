
from utils.location_data import get_villages

try:
    # Bhadravathi sub-district LGD code
    subdistrict_code = "5521"

    villages = get_villages(subdistrict_code)

    print("Total villages found:", len(villages))
    print("\nVillages:")

    for village in villages:
        print(village["name"], "-", village["code"])

except Exception as e:
    print("Error:", e)

