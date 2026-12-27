import sys, math
from typing import Dict, List, Optional

MissingValue = -999
validCities = ["Kathmandu", "Pokhara", "Biratnagar", "Bharatpur", "Dharan"]

def parseWind(windText, problems=[]):
    if windText == None or windText == "ERR":
        problems.append("wind missing")
        return None
    parts = windText.split(" ")
    Value = float(parts[0])
    if parts[1] == "km/h":
        return Value
    elif parts[1] == "m/s":
        return Value * 3.6
    else:
        problems.append("unknown unit " + parts[1])
        return None

def celsiusToFahrenheit(tempC) -> float:
    if type(tempC) == str:
        tempC = float(tempC)
    return tempC * 9 / 5 + 32

def isValid(reading: Dict) -> bool:
    if not reading["temp"]:
        return False
    if reading["temp"] == MissingValue:
        return False
    if reading["temp"] < -40 or reading["temp"] > 50:
        return False
    if reading["city"].title() in validCities == False:
        return False
    return True

def uniqueCities(readings: List[Dict]) -> List[str]:
    result = []
    for i in range(len(readings)):
        name = readings[i]["city"].strip().title()
        if not name in result:
            result.append(name)
    return result
