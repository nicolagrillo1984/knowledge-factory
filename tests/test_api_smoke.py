from fastapi.testclient import TestClient

from knowledge_factory.api.app import create_app
from knowledge_factory.wiki.store import WikiStore


def make_client(tmp_path):
    store = WikiStore(tmp_path / "wiki")
    proposal = store.propose(topic="t1", title="T1", body="body", source_event_id="E-1")
    store.apply_proposal(proposal.id, approved_by="seed")
    return TestClient(create_app(store))


def test_list_pages(tmp_path):
    client = make_client(tmp_path)
    res = client.get("/api/pages")
    assert res.status_code == 200
    assert res.json()[0]["topic"] == "t1"


def test_get_page(tmp_path):
    client = make_client(tmp_path)
    res = client.get("/api/pages/t1")
    assert res.status_code == 200
    assert "t1" in res.json()["markdown"]
    assert client.get("/api/pages/does-not-exist").status_code == 404


def test_metrics(tmp_path):
    client = make_client(tmp_path)
    res = client.get("/api/metrics")
    assert res.status_code == 200
    assert res.json()["active_pages"] == 1


def test_search(tmp_path):
    client = make_client(tmp_path)
    res = client.post("/api/search", json={"query": "body", "k": 3})
    assert res.status_code == 200
