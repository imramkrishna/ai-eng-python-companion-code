import pytest
from agents.analyst_pai import AnalystDeps
from pydantic_ai import models

from agents import sql_tools

models.ALLOW_MODEL_REQUESTS = False  # a test that reaches a real provider fails


@pytest.fixture
def deps(tmp_path, monkeypatch):
    monkeypatch.setattr("agents.analyst_pai.REPORTS_DIR", tmp_path)
    return AnalystDeps(user_id="test", engine=sql_tools.make_reader_engine())
