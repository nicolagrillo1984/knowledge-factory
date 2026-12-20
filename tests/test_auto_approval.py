from knowledge_factory.agents.knowledge.auto_approval import AutoApprovalPolicy
from knowledge_factory.schemas import Proposal


def _proposal(topic: str, action: str = "update") -> Proposal:
    return Proposal(id="p1", topic=topic, action=action, diff="", rendered_page="", source_event_id="E-1")


def test_disabled_policy_never_auto_approves():
    policy = AutoApprovalPolicy.disabled()
    assert policy.should_auto_approve(_proposal("anything")) is False


def test_policy_matches_trusted_topic_and_action():
    policy = AutoApprovalPolicy(trusted_topics={"shipping_delay"}, trusted_actions={"update"})
    assert policy.should_auto_approve(_proposal("shipping_delay", "update")) is True
    assert policy.should_auto_approve(_proposal("shipping_delay", "create")) is False
    assert policy.should_auto_approve(_proposal("other_topic", "update")) is False


def test_load_missing_path_is_disabled(tmp_path):
    policy = AutoApprovalPolicy.load(tmp_path / "does-not-exist.yaml")
    assert policy.should_auto_approve(_proposal("x")) is False


def test_load_parses_yaml_policy(tmp_path):
    path = tmp_path / "policy.yaml"
    path.write_text("trusted_topics: [shipping_delay]\ntrusted_actions: [update]\n", encoding="utf-8")
    policy = AutoApprovalPolicy.load(path)
    assert policy.should_auto_approve(_proposal("shipping_delay")) is True
