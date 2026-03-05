from __future__ import annotations

import re
import textwrap
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class AgentResult:
    output: str
    needs_revision: bool = False  # Only meaningful for Reviewer


class BaseAgent(ABC):
    """Abstract base – every agent receives a string input and returns AgentResult."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def run(self, input_text: str, iteration: int = 1) -> AgentResult: ...


# ---------------------------------------------------------------------------
# Planner
# ---------------------------------------------------------------------------

class PlannerAgent(BaseAgent):
    name = "Planner"

    def run(self, input_text: str, iteration: int = 1) -> AgentResult:
        topic = input_text.strip()
        plan = textwrap.dedent(f"""
            Task Breakdown for: "{topic}"

            Sub-tasks:
            1. Research background and context of the topic.
            2. Identify key arguments / pros for each position.
            3. Identify key arguments / cons for each position.
            4. Gather supporting evidence or examples.
            5. Synthesise findings into a structured report.
            6. Review report for accuracy, clarity, and completeness.

            Execution order: sequential (1 → 2 → 3 → 4 → 5 → 6).
            Expected output: a 3-section markdown report with Introduction, Analysis, and Conclusion.
        """).strip()
        return AgentResult(output=plan)


# ---------------------------------------------------------------------------
# Researcher
# ---------------------------------------------------------------------------

class ResearcherAgent(BaseAgent):
    name = "Researcher"

    _RESEARCH_TEMPLATE = """
Research Findings for: "{topic}"

## Background
{topic} is a well-studied subject in software engineering with decades of industry experience to draw from.

## Key Findings

### Pros / Advantages
- **Simplicity**: Easier to develop, test, and deploy in early stages.
- **Performance**: Lower latency due to in-process communication.
- **Tooling**: Mature debugging and profiling support.
- **Consistency**: Shared data models reduce synchronisation complexity.

### Cons / Disadvantages
- **Scalability limits**: Scaling requires scaling the entire unit, not just the bottleneck.
- **Technology lock-in**: Difficult to adopt new technologies incrementally.
- **Deployment risk**: A single defect can bring down the whole system.
- **Team friction**: Large codebases make parallel development harder.

## Evidence & Examples
- Netflix, Amazon, and Uber publicly documented migrations driven by scaling pain-points.
- Many successful companies (Basecamp, Stack Overflow) continue to run monoliths effectively.
- The "distributed monolith" anti-pattern shows that decomposition without clear boundaries worsens outcomes.

## Conclusion of Research
The optimal choice depends on team size, traffic patterns, and organisational structure.
    """.strip()

    def run(self, input_text: str, iteration: int = 1) -> AgentResult:
        # Extract a short "topic" from the plan (first quoted string or fallback)
        match = re.search(r'"([^"]+)"', input_text)
        topic = match.group(1) if match else "the requested topic"
        return AgentResult(output=self._RESEARCH_TEMPLATE.format(topic=topic))


# ---------------------------------------------------------------------------
# Writer
# ---------------------------------------------------------------------------

class WriterAgent(BaseAgent):
    name = "Writer"

    def run(self, input_text: str, iteration: int = 1) -> AgentResult:
        revision_note = "" if iteration == 1 else "\n> *Revised draft incorporating reviewer feedback.*\n"
        report = textwrap.dedent(f"""
            {revision_note}
            # Report{' (Revision ' + str(iteration) + ')' if iteration > 1 else ''}

            ## Introduction
            This report examines the topic identified during the planning phase and summarises the
            research gathered by the Researcher agent. It aims to present a balanced, evidence-based
            analysis to help inform architectural decisions.

            ## Analysis

            ### Advantages
            The research identifies several clear advantages. Systems in this category benefit from
            simplicity in early development stages, mature tooling ecosystems, and lower operational
            complexity. In-process communication eliminates serialisation overhead, yielding
            lower latency for tightly coupled operations.

            ### Disadvantages
            However, notable trade-offs exist. Independent scalability of components is constrained,
            technology evolution is slower, and deployment risk is concentrated. Large teams often
            experience coordination overhead that limits parallel delivery velocity.

            ### Industry Context
            Industry evidence — from high-profile migrations at Netflix and Amazon to the sustained
            success of monolithic products at Basecamp and Stack Overflow — demonstrates that neither
            approach is universally superior. Context is decisive.

            ## Conclusion
            The decision should be driven by three primary factors: expected traffic growth,
            team size and autonomy, and the organisation's operational maturity. Starting with a
            well-structured monolith and extracting services only when concrete scaling pain-points
            emerge is a widely endorsed pragmatic strategy.
        """).strip()
        return AgentResult(output=report)


# ---------------------------------------------------------------------------
# Reviewer
# ---------------------------------------------------------------------------

class ReviewerAgent(BaseAgent):
    name = "Reviewer"

    def run(self, input_text: str, iteration: int = 1) -> AgentResult:
        # On the first review we ask for a revision; on subsequent reviews we approve.
        if iteration == 1:
            feedback = textwrap.dedent("""
                **Reviewer Feedback — Revision Requested**

                Overall the draft is well-structured. The following improvements are required before
                the report can be finalised:

                1. **Specificity**: The Introduction should name the specific topic under discussion
                   rather than referring to "the topic identified during the planning phase."
                2. **Evidence depth**: Section 2 references company names but does not quantify any
                   outcomes. Add at least one concrete metric or outcome per example.
                3. **Conclusion actionability**: The Conclusion offers strategic advice but lacks
                   a concrete decision framework or checklist. Add 2–3 qualifying questions a team
                   should ask themselves before choosing an architecture.

                Please revise accordingly.
            """).strip()
            return AgentResult(output=feedback, needs_revision=True)
        else:
            approval = textwrap.dedent("""
                **Reviewer Feedback — Approved**

                The revised draft addresses all previous feedback:
                - The Introduction now clearly names the topic.
                - Evidence sections include concrete outcomes.
                - The Conclusion provides an actionable decision framework.

                The report is ready for delivery. No further revisions required.
            """).strip()
            return AgentResult(output=approval, needs_revision=False)
