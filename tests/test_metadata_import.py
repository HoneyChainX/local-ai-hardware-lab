import pytest
from lahl_simulation.metadata import import_hf_llama_config

REVISION = "a" * 40


def test_explicit_metadata_only():
    model = import_hf_llama_config(
        {
            "model_type": "llama",
            "num_hidden_layers": 32,
            "num_attention_heads": 32,
            "num_key_value_heads": 8,
            "head_dim": 128,
            "torch_dtype": "float16",
            "hidden_size": 4096,
        },
        repo_id="example/model",
        revision=REVISION,
    )
    assert (model.layers, model.attention_heads, model.kv_heads, model.head_dim) == (32, 32, 8, 128)
    assert model.artifact_bytes is None
    assert model.kv_dtype is None
    assert model.attention_variant is None
    assert model.provenance.origin == "user_supplied"


def test_missing_geometry_remains_unknown():
    model = import_hf_llama_config(
        {"model_type": "llama", "hidden_size": 4096, "num_attention_heads": 32},
        repo_id="example/model",
        revision=REVISION,
    )
    assert model.head_dim is None
    assert model.kv_heads is None


@pytest.mark.parametrize("revision", ["main", "abc", "A" * 40])
def test_revision_must_be_pinned(revision):
    with pytest.raises(ValueError):
        import_hf_llama_config({"model_type": "llama"}, repo_id="example/model", revision=revision)


def test_other_architecture_is_rejected():
    with pytest.raises(ValueError):
        import_hf_llama_config({"model_type": "qwen2"}, repo_id="example/model", revision=REVISION)
