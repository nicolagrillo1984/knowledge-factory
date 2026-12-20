"""Chains the SDLC roles into one agentic pipeline: a change request goes in,
a spec, a plan, patch proposals, a review, tests and a release note come out.
Every code change still lands as a pending patch — the orchestrator automates
the hand-offs between roles, not the approval."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from knowledge_factory.agents.base import build_agent, run_agent
from knowledge_factory.agents.sdlc.repo_tools import RepoSandbox, make_repo_tools
from knowledge_factory.agents.sdlc.roles import ROLES, SDLCRole

DEFAULT_PIPELINE = [
    "product_manager",
    "architect",
    "engineer",
    "code_reviewer",
    "qa_engineer",
    "security_reviewer",
    "technical_writer",
    "release_engineer",
]


@dataclass
class StageResult:
    role: str
    title: str
    output: str


@dataclass
class SDLCRunReport:
    change_request: str
    stages: list[StageResult] = field(default_factory=list)

    def as_markdown(self) -> str:
        lines = [f"# SDLC run: {self.change_request}", ""]
        for stage in self.stages:
            lines += [f"## {stage.title}", "", stage.output, ""]
        return "\n".join(lines)


class SDLCOrchestrator:
    def __init__(self, repo_root: Path, pipeline: list[str] | None = None, **agent_kwargs):
        self.sandbox = RepoSandbox(repo_root)
        self.pipeline = pipeline or DEFAULT_PIPELINE
        self._agent_kwargs = agent_kwargs

    def _build(self, role: SDLCRole):
        tools = make_repo_tools(self.sandbox, role=role.key)
        return build_agent(role.system_prompt, tools, name=role.key, **self._agent_kwargs)

    def run_role(self, role_key: str, input_text: str) -> str:
        role = ROLES[role_key]
        agent = self._build(role)
        return run_agent(agent, input_text)

    def run(self, change_request: str) -> SDLCRunReport:
        report = SDLCRunReport(change_request=change_request)
        context = change_request
        for role_key in self.pipeline:
            role = ROLES[role_key]
            output = self.run_role(role_key, context)
            report.stages.append(StageResult(role=role_key, title=role.title, output=output))
            context = (
                f"Original change request:\n{change_request}\n\n"
                f"Output of the previous stage ({role.title}):\n{output}\n\n"
                "Continue the work for your own role above."
            )
        return report
