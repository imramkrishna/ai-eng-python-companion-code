violations = {
    "humidity outside 0-100 %": df["relative_humidity_2m"].lt(0)
    | df["relative_humidity_2m"].gt(100),
    "negative precipitation": df["precipitation"].lt(0),
    "wind above 150 km/h": df["wind_speed_10m"].gt(150),
    "temperature outside -30..50 C": df["temperature_2m"].lt(-30)
    | df["temperature_2m"].gt(50),
    "negative pm2_5": df["pm2_5"].lt(0),
    "pm10 below pm2_5": df["pm10"].lt(df["pm2_5"]),
}
print(pd.Series({rule: int(mask.sum()) for rule, mask in violations.items()}))
