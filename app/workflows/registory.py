from pathlib import Path

ROOT = Path(__file__).resolve().parent

WORKFLOWS = {
    "fact_finding": (
        "Verify specific factual claims, including "
        "uncertain or undisclosed information."
    ),

    "entity_research": (
        "Discover multiple entities and enrich "
        "each with structured attributes."
    ),

    "comparative_research": (
        "Compare alternatives, technologies or "
        "repositories using common criteria."
    ),

    "system_design": (
        "Design technical systems using requirements, "
        "benchmarks, calculations and costs."
    ),

    "exploratory_research": (
        "Investigate broad topics, documents or "
        "unfamiliar research questions."
    ),
}


def get_workflow_schemas():
    return [
        {
            "name": name,
            "description": description
        }
        for name, description in WORKFLOWS.items()
    ]


def load_workflow(name):

    if name not in WORKFLOWS:
        raise ValueError(f"Unknown workflow: {name}")

    return (ROOT / f"{name}.md").read_text(
        encoding="utf-8"
    )