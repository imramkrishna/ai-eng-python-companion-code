from tour import login, reset_users

reset_users()
asha = login("asha")
root = asha.get("/api/v1/")
print(root.status_code, root.json())
schema = asha.get("/api/v1/schema/")
print(schema.status_code, schema.headers["Content-Type"])
print(schema.content.decode().splitlines()[:6])
print(asha.get("/api/v1/docs/").status_code)
