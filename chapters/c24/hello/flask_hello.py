from flask import Flask

app = Flask(__name__)


@app.get("/hello/<name>")
def hello(name: str):
    return {"message": f"Namaste, {name}!"}  # dicts are converted to JSON
