import logging
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import APIRouter, FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from sqlalchemy import create_engine, text

from .graph.atlas_graph import build_atlas_graph
from .graph.routes import router as agent_router
from .settings import get_settings

__version__ = "0.3.0"
log = logging.getLogger("atlas_ai")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.engine = create_engine(settings.database_url, pool_pre_ping=True)
    async with AsyncExitStack() as stack:
        saver = await stack.enter_async_context(
            AsyncPostgresSaver.from_conn_string(settings.checkpoint_url)
        )
        await saver.setup()  # idempotent: creates/migrates the checkpoint tables
        app.state.atlas_graph = build_atlas_graph(checkpointer=saver)
        log.info("atlas_ai %s starting (%s)", __version__, settings.environment)
        yield
    app.state.engine.dispose()


ops = APIRouter(tags=["ops"])


@ops.get("/health")
def health() -> dict[str, str]:
    with app.state.engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok", "version": __version__}


def create_app() -> FastAPI:
    app = FastAPI(title="Atlas AI service", version=__version__, lifespan=lifespan)
    app.include_router(ops)
    app.include_router(agent_router)
    return app


app = create_app()
