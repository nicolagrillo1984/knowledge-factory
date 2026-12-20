from knowledge_factory.ingestion import normalize
from knowledge_factory.schemas import Outcome


def test_normalize_maps_known_fields():
    event = normalize({
        "source": "ticket",
        "id": "T-10423",
        "topic": "refund_promo",
        "description": "Customer wants a refund",
        "steps": ["verify", "refund", "notify"],
        "outcome": "risolto",
        "agent_id": "op-1",
        "channel": "chat",
    })
    assert event.source_id == "T-10423"
    assert event.outcome == Outcome.RESOLVED
    assert event.operator_id == "op-1"
    assert event.extra == {"channel": "chat"}


def test_normalize_defaults_outcome_to_unresolved():
    event = normalize({"problem": "something broke"})
    assert event.outcome == Outcome.UNRESOLVED
