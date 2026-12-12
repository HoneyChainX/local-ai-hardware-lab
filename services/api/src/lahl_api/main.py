from contextlib import asynccontextmanager
from uuid import UUID, uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from lahl_simulation import ESTIMATOR_VERSION, estimate
from lahl_simulation.schemas import (
    CompareRequest,
    Estimate,
    ModelArtifact,
    Schema,
    SimulationRequest,
    Workload,
)
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from lahl_api import db
from lahl_api.boundary import LocalBoundary
from lahl_api.developer import create_developer_app


class PredictionResponse(Schema):
    prediction_id: UUID
    result: Estimate


class CompareResponse(Schema):
    comparison_id: UUID
    model: ModelArtifact
    workload: Workload
    predictions: list[PredictionResponse]


class HealthResponse(Schema):
    status: str
    database: str
    estimator_version: str
    telemetry_enabled: bool = False


def create_app(engine=None) -> FastAPI:
    owned_engine = engine is None
    engine = engine if engine is not None else db.make_engine()

    @asynccontextmanager
    async def lifespan(_app):
        yield
        if owned_engine:
            engine.dispose()

    app = FastAPI(
        title="Local AI Hardware Lab",
        version=ESTIMATOR_VERSION,
        lifespan=lifespan,
        description="Local, experimental memory estimates. No measured performance data.",
        middleware=[
            Middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"]),
            Middleware(LocalBoundary),
        ],
    )

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_request: Request, _error: SQLAlchemyError):
        # Do not leak connection strings, SQL parameters, or profile data in responses/logs.
        return JSONResponse(
            status_code=503,
            content={
                "detail": "Database unavailable or schema not ready. No prediction was saved."
            },
        )

    @app.get("/api/v1/health", response_model=HealthResponse)
    def health():
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            db.assert_schema_revision(connection)
            # Check every mapped column without scanning rows or mutating the schema.
            for table in db.Base.metadata.sorted_tables:
                connection.execute(table.select().limit(0))
        return HealthResponse(
            status="ok",
            database="ready",
            estimator_version=ESTIMATOR_VERSION,
        )

    @app.post("/api/v1/simulate", response_model=PredictionResponse)
    def simulate(request: SimulationRequest):
        result = estimate(request)
        with Session(engine) as session, session.begin():
            db.assert_schema_revision(session.connection())
            model = db.ModelArtifact(data=request.model.model_dump(mode="json"))
            workload = db.WorkloadProfile(data=request.workload.model_dump(mode="json"))
            session.add_all([model, workload])
            session.flush()
            prediction_id = db.record_prediction(session, result, model, workload)
        return PredictionResponse(prediction_id=prediction_id, result=result)

    @app.post("/api/v1/compare", response_model=CompareResponse)
    def compare(request: CompareRequest):
        comparison_id = uuid4()
        results = [
            estimate(
                SimulationRequest(
                    configuration=config,
                    model=request.model,
                    workload=request.workload,
                )
            )
            for config in request.configurations
        ]
        predictions = []
        with Session(engine) as session, session.begin():
            db.assert_schema_revision(session.connection())
            model = db.ModelArtifact(data=request.model.model_dump(mode="json"))
            workload = db.WorkloadProfile(data=request.workload.model_dump(mode="json"))
            session.add_all([model, workload])
            session.flush()
            for result in results:
                prediction_id = db.record_prediction(
                    session, result, model, workload, comparison_id
                )
                predictions.append(PredictionResponse(prediction_id=prediction_id, result=result))
        return CompareResponse(
            comparison_id=comparison_id,
            model=request.model,
            workload=request.workload,
            predictions=predictions,
        )

    app.mount("/api/developer/v1", create_developer_app())
    return app


app = create_app()
