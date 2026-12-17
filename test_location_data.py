from utils.location_data import fetch_data, get_states

try:
    raw_states = fetch_data("states")

    print("First state record from API:")
    print(raw_states[0] if raw_states else "No records found")

    states = get_states()

    print("\nTotal states found:", len(states))
    print("\nFirst 10 states:")

    for state in states[:10]:
        print(state["name"], "-", state["code"])

except Exception as e:
    print("Location API test failed:")
    print(e)