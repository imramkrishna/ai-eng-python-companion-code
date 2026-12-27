def find_problems(reading: dict, problems: list[str] = []) -> list[str]:
    """Append a message for each missing field and return the list."""
    for field in ("temperature_2m", "pm2_5"):
        if reading.get(field) is None:
            problems.append(f"{reading['city']}: {field} missing")
    return problems


first = find_problems({"city": "Dharan", "temperature_2m": 16.6, "pm2_5": None})
second = find_problems({"city": "Pokhara", "temperature_2m": 9.2, "pm2_5": 21.0})
print("first: ", first)
print("second:", second)
print("same list?", first is second)
print("defaults:", find_problems.__defaults__)
