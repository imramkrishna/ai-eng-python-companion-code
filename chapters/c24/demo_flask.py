from flask_api.app import create_app

app = create_app("postgresql+psycopg://postgres:postgres@localhost:5432/c24")
client = app.test_client()

r = client.get("/v1/cities/Dharan/daily?start=2025-06-01&limit=2")
print(r.status_code, [(d["date"], d["pm25_mean"]) for d in r.get_json()])
r = client.post("/v1/alerts", json={"city": "Dharan", "pm25_threshold": -5,
                                     "email": "x@y.np"})
print(r.status_code, r.get_json()["detail"][0]["msg"])
r = client.post("/v1/alerts", json={"city": "Dharan", "pm25_threshold": 35.5,
                                     "email": "ram@pulselabs.np"})
print(r.status_code, sorted(r.get_json()))
print(client.get("/v1/cities/Lumbini/daily").status_code)
print(client.get("/cities/Kathmandu").get_data(as_text=True))
