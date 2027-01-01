from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Expectation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    min_count: int | None = Field(default=None, ge=0)
    exact_count: int | None = Field(default=None, ge=0)

class Step(BaseModel):
    model_config = ConfigDict(extra="forbid")
    op: Literal["list_tools"]
    expect: Expectation = Field(default_factory=Expectation)

class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["ailab.scenario.v1"]
    name: str = Field(min_length=1, max_length=120)
    protocol: Literal["mock", "mcp", "a2a"]
    steps: list[Step] = Field(min_length=1)

class StepResult(BaseModel):
    index: int
    operation: str
    status: Literal["passed", "failed", "skipped"]
    observed: dict[str, Any] = Field(default_factory=dict)
    message: str = ""
    error_category: Literal["assertion", "timeout", "transport", "protocol", "configuration"] | None = None

class RunReport(BaseModel):
    schema_version: Literal["ailab.report.v1"] = "ailab.report.v1"
    scenario: str
    protocol: str
    status: Literal["passed", "failed"]
    steps: list[StepResult]
    environment: dict[str, str] = Field(default_factory=dict)
    input_sha256: dict[str, str] = Field(default_factory=dict)
