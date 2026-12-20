from knowledge_factory.ingestion.connectors import events_from_csv
from knowledge_factory.schemas import Outcome


def test_events_from_csv_parses_rows_and_steps(tmp_path):
    csv_path = tmp_path / "export.csv"
    csv_path.write_text(
        "id,topic,description,steps,outcome,agent_id\n"
        "T-1,refund_promo,Customer wants a refund,verify order;apply refund,resolved,op-1\n"
        "T-2,shipping_delay,Late shipment,,escalated,op-2\n",
        encoding="utf-8",
    )
    events = list(events_from_csv(csv_path))
    assert len(events) == 2
    assert events[0].source_id == "T-1"
    assert events[0].resolution_steps == ["verify order", "apply refund"]
    assert events[0].outcome == Outcome.RESOLVED
    assert events[1].outcome == Outcome.ESCALATED
    assert events[1].resolution_steps == []
