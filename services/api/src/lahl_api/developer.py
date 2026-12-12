"""Versioned stateless API, separately documented from persistent predictions."""

from fastapi import FastAPI, HTTPException
from lahl_simulation.decisions import (
    ConfigurationCandidates,
    ConfigurationDecision,
    ModelCandidates,
    ModelDecision,
    optimize,
    recommend,
)
from lahl_simulation.metadata import MetadataImport
from lahl_simulation.passport import HardwarePassport, build_passport
from lahl_simulation.schemas import ModelArtifact, SimulationRequest
from lahl_simulation.sdk import CompatibilityResult, assess_compatibility
from lahl_simulation.value import CostResult, CostScenario, ownership_cost


def create_developer_app() -> FastAPI:
    app = FastAPI(
        title="LAHL Developer API",
        version="1.0.0",
        description="Experimental, stateless decision tools; not verified execution.",
    )

    @app.post("/compatibility", response_model=CompatibilityResult)
    def compatibility(request: SimulationRequest):
        return assess_compatibility(request)

    @app.post("/models/recommend", response_model=list[ModelDecision])
    def model_candidates(request: ModelCandidates):
        return recommend(request)

    @app.post("/configurations/optimize", response_model=list[ConfigurationDecision])
    def configuration_candidates(request: ConfigurationCandidates):
        return optimize(request)

    @app.post("/cost", response_model=CostResult)
    def cost(request: CostScenario):
        return ownership_cost(request)

    @app.post("/passport", response_model=HardwarePassport)
    def passport(request: SimulationRequest):
        return build_passport(request)

    @app.post("/models/import", response_model=ModelArtifact)
    def import_model(request: MetadataImport):
        try:
            return request.to_model()
        except ValueError:
            raise HTTPException(
                status_code=422, detail="Invalid or unsupported metadata."
            ) from None

    return app
