"""Offline mapping of explicitly supplied model metadata, not artifact verification."""

import re

from .schemas import ModelArtifact, Provenance, Schema, Text

HF_LLAMA_SOURCE = "https://huggingface.co/docs/transformers/v4.49.0/model_doc/llama"


def import_hf_llama_config(
    config: dict,
    *,
    repo_id: str,
    revision: str,
    artifact_bytes: int | None = None,
    artifact_format: str | None = None,
    quantization: str | None = None,
    kv_dtype: str | None = None,
) -> ModelArtifact:
    """Map a supplied Llama config; revision and artifact claims remain user supplied."""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo_id):
        raise ValueError("expected namespace/model repository ID")
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("expected a full lowercase commit SHA")
    if config.get("model_type") != "llama":
        raise ValueError("only Llama configuration mapping is implemented")
    # Do not infer missing model geometry from generic defaults or model names.
    # In particular, the artifact and the KV dtype are not properties of config.json.
    return ModelArtifact(
        label=repo_id,
        revision=revision,
        architecture="llama",
        format=artifact_format,
        quantization=quantization,
        artifact_bytes=artifact_bytes,
        layers=config.get("num_hidden_layers"),
        attention_heads=config.get("num_attention_heads"),
        kv_heads=config.get("num_key_value_heads"),
        head_dim=config.get("head_dim"),
        kv_dtype=kv_dtype,
        provenance=Provenance(
            description="Caller-supplied Llama config and revision; artifact not verified."
        ),
    )


class MetadataImport(Schema):
    repo_id: Text
    revision: Text
    config: dict

    def to_model(self) -> ModelArtifact:
        return import_hf_llama_config(self.config, repo_id=self.repo_id, revision=self.revision)
