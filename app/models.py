import datetime as dt
from sqlalchemy import (Boolean, Float, ForeignKey, Integer, JSON, String, Text,
                        UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


def now():
    return dt.datetime.now(dt.timezone.utc)


class Provider(Base):
    __tablename__ = "agent_providers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    kind: Mapped[str] = mapped_column(String(20), default="cli")  # cli | manual | reference
    command_template: Mapped[str] = mapped_column(Text, default="")
    binary: Mapped[str] = mapped_column(String(120), default="")
    auth_env_var: Mapped[str] = mapped_column(String(120), default="")  # name only, never the secret
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    version: Mapped[str] = mapped_column(String(80), default="")
    created_at: Mapped[dt.datetime] = mapped_column(default=now)
    executions: Mapped[list["AgentExecution"]] = relationship(back_populates="provider")


class BenchmarkTask(Base):
    __tablename__ = "benchmark_tasks"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(120), default="Bug fixing")
    difficulty: Mapped[str] = mapped_column(String(20), default="easy")
    description: Mapped[str] = mapped_column(Text, default="")
    requirements: Mapped[list] = mapped_column(JSON, default=list)
    acceptance_criteria: Mapped[list] = mapped_column(JSON, default=list)
    max_execution_seconds: Mapped[int] = mapped_column(Integer, default=120)
    path: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[dt.datetime] = mapped_column(default=now)
    runs: Mapped[list["BenchmarkRun"]] = relationship(back_populates="task")


class BenchmarkRun(Base):
    __tablename__ = "benchmark_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("benchmark_tasks.id"))
    status: Mapped[str] = mapped_column(String(30), default="queued")
    created_at: Mapped[dt.datetime] = mapped_column(default=now)
    task: Mapped[BenchmarkTask] = relationship(back_populates="runs")
    executions: Mapped[list["AgentExecution"]] = relationship(back_populates="run", cascade="all, delete-orphan")


class AgentExecution(Base):
    __tablename__ = "agent_executions"
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("benchmark_runs.id"))
    provider_id: Mapped[int] = mapped_column(ForeignKey("agent_providers.id"))
    task_id: Mapped[int] = mapped_column(ForeignKey("benchmark_tasks.id"))
    status: Mapped[str] = mapped_column(String(30), default="queued")  # queued|running|completed|failed|timeout|imported
    workspace: Mapped[str] = mapped_column(String(500), default="")
    logs: Mapped[str] = mapped_column(Text, default="")
    git_diff: Mapped[str] = mapped_column(Text, default="")
    changed_files: Mapped[list] = mapped_column(JSON, default=list)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    usage: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[dt.datetime] = mapped_column(default=now)
    finished_at: Mapped[dt.datetime] = mapped_column(nullable=True)
    run: Mapped[BenchmarkRun] = relationship(back_populates="executions")
    provider: Mapped[Provider] = relationship(back_populates="executions")
    task: Mapped[BenchmarkTask] = relationship()
    artifacts: Mapped[list["CodeArtifact"]] = relationship(back_populates="execution", cascade="all, delete-orphan")
    evaluation: Mapped["EvaluationResult"] = relationship(back_populates="execution", uselist=False, cascade="all, delete-orphan")
    test_results: Mapped[list["TestResult"]] = relationship(back_populates="execution", cascade="all, delete-orphan")
    security_findings: Mapped[list["SecurityFinding"]] = relationship(back_populates="execution", cascade="all, delete-orphan")
    feedback: Mapped[list["ReviewerFeedback"]] = relationship(back_populates="execution", cascade="all, delete-orphan")


class CodeArtifact(Base):
    __tablename__ = "code_artifacts"
    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("agent_executions.id"))
    kind: Mapped[str] = mapped_column(String(30), default="patch")  # patch|files|diff
    path: Mapped[str] = mapped_column(String(500), default="")
    content: Mapped[str] = mapped_column(Text, default="")
    execution: Mapped[AgentExecution] = relationship(back_populates="artifacts")


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("agent_executions.id"), unique=True)
    total_score: Mapped[float] = mapped_column(Float, default=0.0)
    functional_score: Mapped[float] = mapped_column(Float, default=0.0)   # /40
    compliance_score: Mapped[float] = mapped_column(Float, default=0.0)  # /20
    quality_score: Mapped[float] = mapped_column(Float, default=0.0)     # /15
    security_score: Mapped[float] = mapped_column(Float, default=0.0)    # /15
    regression_score: Mapped[float] = mapped_column(Float, default=0.0)  # /10
    verdict: Mapped[str] = mapped_column(String(60), default="")
    security_flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[dt.datetime] = mapped_column(default=now)
    execution: Mapped[AgentExecution] = relationship(back_populates="evaluation")


class TestResult(Base):
    __tablename__ = "test_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("agent_executions.id"))
    suite: Mapped[str] = mapped_column(String(30), default="hidden")  # hidden|regression
    name: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), default="passed")  # passed|failed|error|skipped
    message: Mapped[str] = mapped_column(Text, default="")
    execution: Mapped[AgentExecution] = relationship(back_populates="test_results")


class SecurityFinding(Base):
    __tablename__ = "security_findings"
    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("agent_executions.id"))
    severity: Mapped[str] = mapped_column(String(20), default="medium")  # high|medium|low
    rule: Mapped[str] = mapped_column(String(120))
    file: Mapped[str] = mapped_column(String(500), default="")
    line: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[str] = mapped_column(Text, default="")
    execution: Mapped[AgentExecution] = relationship(back_populates="security_findings")


class ReviewerFeedback(Base):
    __tablename__ = "reviewer_feedback"
    id: Mapped[int] = mapped_column(primary_key=True)
    execution_id: Mapped[int] = mapped_column(ForeignKey("agent_executions.id"))
    reviewer: Mapped[str] = mapped_column(String(120), default="")
    verdict: Mapped[str] = mapped_column(String(30), default="")  # accepted|rejected
    comment: Mapped[str] = mapped_column(Text, default="")
    override_category: Mapped[str] = mapped_column(String(60), default="")
    override_score: Mapped[float] = mapped_column(Float, nullable=True)
    explanation: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[dt.datetime] = mapped_column(default=now)
    execution: Mapped[AgentExecution] = relationship(back_populates="feedback")
