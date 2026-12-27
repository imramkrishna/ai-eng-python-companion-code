from fastapi import FastAPI

app = FastAPI(title="Hello Pulse")


@app.get("/hello/{name}")
async def hello(name: str, excited: bool = False) -> dict[str, str]:
    greeting = f"Namaste, {name}" + ("!" if excited else ".")
    return {"message": greeting}
