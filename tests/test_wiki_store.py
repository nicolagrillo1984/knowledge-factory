from datetime import date, timedelta

import pytest

from knowledge_factory.schemas import PageStatus
from knowledge_factory.wiki.store import WikiStore


@pytest.fixture()
def store(tmp_path):
    return WikiStore(tmp_path / "wiki")


def test_propose_and_apply_creates_page(store):
    proposal = store.propose(
        topic="refund_promo",
        title="Refund on promo orders",
        body="## Problema\n...\n## Procedura\n1. ...",
        source_event_id="T-1",
        action="create",
    )
    assert store.read_page("refund_promo") is None
    assert len(store.list_proposals()) == 1

    meta = store.apply_proposal(proposal.id, approved_by="tester")
    assert meta.topic == "refund_promo"
    assert meta.status == PageStatus.ACTIVE
    assert store.read_page("refund_promo") is not None
    assert store.list_proposals() == []


def test_apply_rebuilds_index(store):
    proposal = store.propose(
        topic="shipping_delay", title="Shipping delay", body="body", source_event_id="T-2"
    )
    store.apply_proposal(proposal.id, approved_by="tester")
    assert "shipping_delay" in store.read_index()


def test_reject_discards_without_touching_page(store):
    proposal = store.propose(topic="x", title="X", body="b", source_event_id="T-3")
    store.reject_proposal(proposal.id)
    assert store.list_proposals() == []
    assert store.read_page("x") is None


def test_find_expired(store):
    today = date.today()
    proposal = store.propose(
        topic="promo",
        title="Promo",
        body="body",
        source_event_id="T-4",
        valid_until=(today - timedelta(days=1)).isoformat(),
    )
    store.apply_proposal(proposal.id, approved_by="tester")
    assert store.find_expired() == ["promo"]


def test_search_finds_relevant_page(store):
    proposal = store.propose(
        topic="refund_promo",
        title="Refund on promo orders",
        body="A customer wants a refund for an order placed during the World Cup promotion.",
        source_event_id="T-5",
    )
    store.apply_proposal(proposal.id, approved_by="tester")
    hits = store.search("refund during a promotion")
    assert hits and hits[0].topic == "refund_promo"
