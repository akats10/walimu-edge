import pytest
from app import semantic

@pytest.fixture(autouse=True)
def isolate_local_vector_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(semantic, 'INDEX', tmp_path / 'test-vector-index.json')
