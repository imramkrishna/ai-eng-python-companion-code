from pulse.units import RawReading


def describe(reading: RawReading) -> str:
    return f"{reading['city']}: {reading['temprature_2m']} °C"


describe({"city": "Pokhara", "temperature_2m": 9.2, "pm2_5": 21.0})
