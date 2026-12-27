import datetime as dt

from flask import (
    Blueprint,
    Flask,
    abort,
    current_app,
    g,
    jsonify,
    render_template,
    request,
)
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from pulse_api.db import Alert, Base, DailyStat
from pulse_api.schemas import AlertIn, AlertOut, City, DailyStatOut

api = Blueprint("api", __name__, url_prefix="/v1")
pages = Blueprint("pages", __name__)


def get_session() -> Session:
    """Lazily open one session per request and keep it on flask.g."""
    if "session" not in g:
        g.session = current_app.extensions["session_factory"]()
    return g.session


def city_or_404(name: str) -> City:
    try:
        return City(name)
    except ValueError:
        abort(404, description=f"Unknown city {name!r}")


@api.get("/cities/<city>/daily")
def daily_stats(city: str):
    start = request.args.get("start", "2025-01-01", type=dt.date.fromisoformat)
    limit = min(request.args.get("limit", 31, type=int), 366)
    stmt = (
        select(DailyStat)
        .where(DailyStat.city == city_or_404(city), DailyStat.date >= start)
        .order_by(DailyStat.date)
        .limit(limit)
    )
    rows = get_session().scalars(stmt).all()
    out = [DailyStatOut.model_validate(r).model_dump(mode="json") for r in rows]
    return jsonify(out)


@api.post("/alerts")
def create_alert():
    try:
        payload = AlertIn.model_validate(request.get_json(force=True))
    except ValidationError as exc:
        return jsonify(detail=exc.errors(include_url=False)), 422
    alert = Alert(owner="anonymous", **payload.model_dump())
    session = get_session()
    session.add(alert)
    session.commit()
    return jsonify(AlertOut.model_validate(alert).model_dump(mode="json")), 201


@pages.get("/cities/<city>")
def city_page(city: str):
    stmt = (
        select(DailyStat)
        .where(DailyStat.city == city_or_404(city))
        .order_by(DailyStat.pm25_mean.desc().nulls_last())
        .limit(3)
    )
    return render_template("city.html", city=city, days=get_session().scalars(stmt))


def create_app(database_url: str) -> Flask:
    app = Flask(__name__)
    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine, tables=[Alert.__table__])
    app.extensions["session_factory"] = sessionmaker(engine, expire_on_commit=False)

    @app.teardown_appcontext
    def close_session(exc: BaseException | None) -> None:
        session = g.pop("session", None)
        if session is not None:
            session.close()

    app.register_blueprint(api)
    app.register_blueprint(pages)
    return app
