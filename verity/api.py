"""FastAPI service + web dashboard."""
from __future__ import annotations

import hmac
import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__, model as modelmod
from .datagen import LABELS
from .engine import Engine
from .store import Store

STATIC = Path(__file__).parent / "static"


def default_home() -> Path:
    return Path(os.environ.get("VERITY_HOME", "verity_data")).resolve()


class AnalyzeIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    explain: bool = True


class BatchIn(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=100)


class FeedbackIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    predicted: str
    correct_label: str


def create_app(home: Path | None = None) -> FastAPI:
    home = Path(home) if home else default_home()
    state: dict = {}
    lock = threading.Lock()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        pipe, meta = modelmod.ensure_model(home / "model")
        state["engine"] = Engine(pipe, meta)
        state["store"] = Store(home / "verity.db")
        yield

    app = FastAPI(title="Verity AI", version=__version__,
                  description="Explainable scam & phishing detection for English, "
                              "Roman Urdu and Urdu messages.", lifespan=lifespan)

    def auth(x_api_key: str | None = Header(default=None)) -> None:
        required = os.environ.get("VERITY_API_KEY")
        if required and not hmac.compare_digest(x_api_key or "", required):
            raise HTTPException(401, "Invalid or missing X-API-Key")

    @app.get("/api/health")
    def health():
        return {"status": "ok", "version": __version__,
                "model_version": state["engine"].meta.get("version")}

    @app.get("/api/model", dependencies=[Depends(auth)])
    def model_info():
        meta = dict(state["engine"].meta)
        meta["metrics"] = {k: v for k, v in meta.get("metrics", {}).items() if k != "report"}
        return meta

    @app.post("/api/analyze", dependencies=[Depends(auth)])
    def analyze(body: AnalyzeIn):
        try:
            result = state["engine"].analyze(body.text, explain=body.explain)
        except ValueError as e:
            raise HTTPException(422, str(e))
        state["store"].log_event(body.text, result)
        return result

    @app.post("/api/analyze/batch", dependencies=[Depends(auth)])
    def analyze_batch(body: BatchIn):
        out = []
        for t in body.texts:
            if not t.strip() or len(t) > 5000:
                out.append({"error": "empty or too long"})
                continue
            r = state["engine"].analyze(t, explain=False)
            state["store"].log_event(t, r)
            out.append(r)
        return {"results": out}

    @app.post("/api/feedback", dependencies=[Depends(auth)])
    def feedback(body: FeedbackIn):
        if body.correct_label not in LABELS:
            raise HTTPException(422, f"correct_label must be one of {LABELS}")
        fid = state["store"].add_feedback(body.text, body.predicted, body.correct_label)
        return {"id": fid, "message": "Thanks! This will improve the next retrain."}

    @app.get("/api/stats", dependencies=[Depends(auth)])
    def stats():
        return state["store"].stats()

    @app.post("/api/stats/reset", dependencies=[Depends(auth)])
    def reset_stats():
        return {"cleared": state["store"].reset_events()}

    @app.post("/api/retrain", dependencies=[Depends(auth)])
    def retrain():
        """Retrain with human-verified feedback and hot-swap the live model."""
        with lock:
            extra = state["store"].feedback_rows()
            pipe, meta = modelmod.train(extra=extra)
            modelmod.save(pipe, meta, home / "model")
            state["engine"] = Engine(pipe, meta)
        m = meta["metrics"]
        return {"version": meta["version"], "feedback_used": len(extra),
                "macro_f1": m["macro_f1"], "scam_recall": m["scam_recall"]}

    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(STATIC / "index.html")

    return app


app = create_app()
