"""Bounded local analytical workflow; no model is connected or simulated."""

from __future__ import annotations

from typing import Any, Literal

import pandas as pd
from pydantic import BaseModel, Field

from backend.app.analysis_tools import run_tool
from backend.app.knowledge import retrieve


class Step(BaseModel):
    tool: str
    parameters: dict[str, Any] = Field(default_factory=dict)


class WorkflowRequest(BaseModel):
    sheet: str | None = None
    question: str = Field(min_length=3, max_length=1000)
    mode: Literal["analyst", "thinking"] = "analyst"
    steps: list[Step] = Field(default_factory=list, max_length=4)


def execute_workflow(frame: pd.DataFrame, request: WorkflowRequest) -> dict:
    knowledge = retrieve(request.question, tools=[step.tool for step in request.steps], columns=list(frame.columns))
    evidence = []
    for step in request.steps:
        evidence.append(run_tool(frame, step.tool, step.parameters))
    prompts = ["What decision will this analysis inform?", "Which metric definition and time window should be used?"] if request.mode == "thinking" else []
    if not request.steps:
        prompts.append("Choose an analytical operation and relevant columns to calculate evidence.")
    return {
        "mode": request.mode,
        "provider_state": "unconfigured",
        "plan": [{"step": index + 1, "tool": step.tool, "parameters": step.parameters} for index, step in enumerate(request.steps)],
        "knowledge": knowledge,
        "evidence": evidence,
        "thinking_prompts": prompts,
        "interpretation": None,
        "limitations": ["No AI provider is connected; results are deterministic tool output only."] + (["No analytical steps were requested."] if not evidence else []),
    }
