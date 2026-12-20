import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def api(monkeypatch):
    pipeline = ModuleType("src.pipeline")
    pipeline.run_pipeline = Mock(return_value={"answer": "test answer"})
    monkeypatch.setitem(sys.modules, "src.pipeline", pipeline)
    spec = importlib.util.spec_from_file_location(
        "api_under_test", Path(__file__).resolve().parents[1] / "api.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_health(api):
    assert TestClient(api.app).get("/health").json()["status"] == "ok"


def test_document_required(api):
    response = TestClient(api.app).post("/ask", json={"question": "Example?"})
    assert response.status_code == 400
    api.run_pipeline.assert_not_called()


@pytest.mark.parametrize("params", [{"top_k": 0}, {"top_k": 6}, {"min_score": -0.1}, {"min_score": 1.1}])
def test_invalid_parameters(api, params):
    response = TestClient(api.app).post(
        "/ask-file", data={"question": "Example?", **params},
        files={"file": ("sample.txt", b"evidence", "text/plain")},
    )
    assert response.status_code == 422
    api.run_pipeline.assert_not_called()


def test_blank_question(api):
    response = TestClient(api.app).post(
        "/ask-file", data={"question": "   "},
        files={"file": ("sample.txt", b"evidence", "text/plain")},
    )
    assert response.status_code == 422
    api.run_pipeline.assert_not_called()


def test_upload_limit(api):
    response = TestClient(api.app).post(
        "/ask-file", data={"question": "Example?"},
        files={"file": ("large.txt", b"x" * (10 * 1024 * 1024 + 1), "text/plain")},
    )
    assert response.status_code == 413
    api.run_pipeline.assert_not_called()


def test_valid_upload_and_cleanup(api):
    def answer(**kwargs):
        assert kwargs["question"] == "Example?"
        assert kwargs["top_k"] == 2
        assert kwargs["min_score"] == 0.5
        assert kwargs["uploaded_files"][0].read() == b"evidence"
        return {"answer": "test answer"}

    api.run_pipeline.side_effect = answer
    response = TestClient(api.app).post(
        "/ask-file", data={"question": "Example?", "top_k": 2, "min_score": 0.5},
        files={"file": ("sample.txt", b"evidence", "text/plain")},
    )
    assert response.status_code == 200
    assert response.json() == {"answer": "test answer"}
    assert api.run_pipeline.call_args.kwargs["uploaded_files"][0].file.closed
