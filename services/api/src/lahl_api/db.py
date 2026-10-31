import os
from datetime import datetime
from uuid import UUID, uuid4

from lahl_simulation.schemas import Estimate
from sqlalchemy import DateTime, ForeignKey, String, create_engine, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

DEFAULT_DATABASE_URL = "postgresql+psycopg://lab:lab@127.0.0.1:5432/lab"
SCHEMA_REVISION = "0002_snapshot_guards"


def assert_schema_revision(connection):
    revisions = connection.execute(text("SELECT version_num FROM alembic_version")).scalars()
    if set(revisions) != {SCHEMA_REVISION}:
        raise SQLAlchemyError("Database migration revision does not match the application")


def database_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)


def make_engine(url: str | None = None):
    return create_engine(
        url or database_url(),
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        hide_parameters=True,
        connect_args={"connect_timeout": 3},
    )


class Base(DeclarativeBase):
    pass


class Snapshot(Base):
    __abstract__ = True
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    schema_version: Mapped[int] = mapped_column(default=1)
    data: Mapped[dict] = mapped_column(JSONB)


class HardwareProfile(Snapshot):
    __tablename__ = "hardware_profiles"


class ModelArtifact(Snapshot):
    __tablename__ = "model_artifacts"


class RuntimeProfile(Snapshot):
    __tablename__ = "runtime_profiles"


class WorkloadProfile(Snapshot):
    __tablename__ = "workload_profiles"


class Prediction(Snapshot):
    __tablename__ = "predictions"
    comparison_id: Mapped[UUID | None] = mapped_column(index=True)
    hardware_id: Mapped[UUID] = mapped_column(ForeignKey("hardware_profiles.id"), index=True)
    model_id: Mapped[UUID] = mapped_column(ForeignKey("model_artifacts.id"), index=True)
    runtime_id: Mapped[UUID] = mapped_column(ForeignKey("runtime_profiles.id"), index=True)
    workload_id: Mapped[UUID] = mapped_column(ForeignKey("workload_profiles.id"), index=True)
    estimator_version: Mapped[str] = mapped_column(String(40))
    evidence_level: Mapped[str] = mapped_column(String(20), default="experimental")


def record_prediction(
    session: Session,
    result: Estimate,
    model: ModelArtifact,
    workload: WorkloadProfile,
    comparison_id: UUID | None = None,
) -> UUID:
    config = result.inputs.configuration
    hardware = HardwareProfile(data=config.hardware.model_dump(mode="json"))
    runtime = RuntimeProfile(data=config.runtime.model_dump(mode="json"))
    session.add_all([hardware, runtime])
    session.flush()
    prediction = Prediction(
        comparison_id=comparison_id,
        hardware_id=hardware.id,
        runtime_id=runtime.id,
        model_id=model.id,
        workload_id=workload.id,
        estimator_version=result.estimator_version,
        evidence_level=result.evidence.level,
        data=result.model_dump(mode="json"),
    )
    session.add(prediction)
    session.flush()
    return prediction.id
