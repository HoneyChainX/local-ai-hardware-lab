"""Versioned stateless API, separately documented from persistent predictions."""

from fastapi import FastAPI
from lahl_simulation.schemas import SimulationRequest
from lahl_simulation.sdk import CompatibilityResult, assess_compatibility


def create_developer_app() -> FastAPI:
    app = FastAPI(
        title="LAHL Developer API",
        version="1.0.0",
        description="Experimental, stateless compatibility assessment; not verified execution.",
    )

    @app.post("/compatibility", response_model=CompatibilityResult)
    def compatibility(request: SimulationRequest):
        return assess_compatibility(request)

    return app
