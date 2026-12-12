"""
pareto_gate.py — Multi-Objective Pareto Evaluation Gate & Reproducibility Manifests
===================================================================================

Clean-room stdlib-only evaluation engine inspired by:
  1. Dual-axis Target-vs-Anchor Pareto gating (prevents Goodharting one metric
     at the expense of capability or false-positive anchors).
  2. Dynamic single-method Scorer plugin loading (`path/to/file.py:ClassName` or
     `module.path:ClassName`) driven by declarative TOML profiles.
  3. Portable < 9 KB `reproduce.json` manifests with SHA-256 tamper & input-drift
     verification and deterministic `--reproduce` replay.
"""

from __future__ import annotations

import hashlib
import importlib
import importlib.util
import json
import platform
import subprocess
import sys
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

RoleType = Literal["target", "anchor"]
DirectionType = Literal["maximize", "minimize"]

SCHEMA_VERSION = "1.0.0"


@dataclass
class EvalContext:
    """Shared context passed across scorers in a single evaluation run."""

    project_root: Path
    cache: dict[Any, Any] = field(default_factory=dict)


def check_bounds(
    value: float,
    direction: DirectionType,
    floor: float | None = None,
    ceiling: float | None = None,
) -> bool:
    """Check whether value satisfies configured floor/ceiling bounds."""
    _ = direction
    if floor is not None and value < floor:
        return False
    return not (ceiling is not None and value > ceiling)


@dataclass
class Score:
    """Result emitted by a Scorer plugin."""

    name: str
    value: float
    direction: DirectionType
    role: RoleType
    floor: float | None = None
    ceiling: float | None = None
    passed: bool = True
    details: dict[str, Any] = field(default_factory=dict)
    input_hashes: dict[str, str] = field(default_factory=dict)
    plugin: str = ""
    config: dict[str, Any] = field(default_factory=dict)


@dataclass
class ParetoVerdict:
    """Outcome of Pareto dominance + anchor guard evaluation."""

    status: str
    passed: bool
    exit_code: int
    improved: list[str]
    regressed: list[str]
    anchor_failures: list[str]
    target_failures: list[str]
    deltas: dict[str, float]


@dataclass
class ManifestVerification:
    """Integrity, input-drift, and environment check results for a manifest."""

    ok: bool
    integrity_ok: bool
    input_drift: list[dict[str, Any]]
    env_warnings: list[str]


@dataclass
class ReproduceResult:
    """Result of verifying a manifest and re-running its declared scorers."""

    status: str
    verification: ManifestVerification
    score_diffs: dict[str, dict[str, float]]
    exit_code: int


class Scorer(ABC):
    """Abstract base class for pluggable Athena scorers."""

    def __init__(
        self,
        name: str | None = None,
        role: RoleType = "target",
        direction: DirectionType = "maximize",
        floor: float | None = None,
        ceiling: float | None = None,
        config: dict[str, Any] | None = None,
    ) -> None:
        self.name = name or self.__class__.__name__
        self.role: RoleType = role
        self.direction: DirectionType = direction
        self.floor = floor
        self.ceiling = ceiling
        self.config: dict[str, Any] = dict(config or {})

    @abstractmethod
    def get_score(self, ctx: EvalContext) -> Score:
        """Compute and return a Score against ctx."""


def sha256_file(path: Path) -> str:
    """Compute hex SHA-256 digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_manifest_hash(payload: dict[str, Any]) -> str:
    """Compute canonical SHA-256 over manifest fields excluding timestamp and self-hash."""
    filtered = {
        k: v
        for k, v in payload.items()
        if k not in ("timestamp_utc", "manifest_sha256")
    }
    encoded = json.dumps(filtered, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _is_file_plugin_spec(target: str) -> bool:
    return target.endswith(".py") or "/" in target or "\\" in target


def load_scorer(
    spec: str,
    *,
    project_root: Path | None = None,
    **kwargs: Any,
) -> Scorer:
    """Dynamically load a Scorer from `path/to/plugin.py:Class` or `pkg.mod:Class`."""
    if ":" in spec:
        module_or_path, class_name = spec.rsplit(":", 1)
        if _is_file_plugin_spec(module_or_path):
            plugin_path = Path(module_or_path)
            if not plugin_path.is_absolute():
                base = project_root or Path.cwd()
                plugin_path = base / plugin_path
            if not plugin_path.exists():
                raise FileNotFoundError(f"Scorer plugin file not found: {plugin_path}")
            mod_id = (
                "athena_eval_plugin_"
                + hashlib.sha256(str(plugin_path.resolve()).encode("utf-8")).hexdigest()[:12]
            )
            mod_spec = importlib.util.spec_from_file_location(mod_id, plugin_path)
            if mod_spec is None or mod_spec.loader is None:
                raise ImportError(f"Cannot load plugin spec from {plugin_path}")
            module = importlib.util.module_from_spec(mod_spec)
            mod_spec.loader.exec_module(module)
        else:
            module = importlib.import_module(module_or_path)
    elif "." in spec:
        module_name, class_name = spec.rsplit(".", 1)
        module = importlib.import_module(module_name)
    else:
        raise ValueError(
            f"Invalid scorer plugin spec {spec!r}: expected 'path/to/file.py:ClassName' "
            "or 'module.path:ClassName'"
        )

    if not hasattr(module, class_name):
        raise ImportError(f"Class {class_name!r} not found in scorer spec {spec!r}")

    cls = getattr(module, class_name)
    if not isinstance(cls, type) or not issubclass(cls, Scorer):
        raise TypeError(f"{spec!r} resolved to {cls!r}, which does not inherit from Scorer")

    return cls(**kwargs)


def load_profile(toml_path: Path, project_root: Path) -> dict[str, Any]:
    """Load and validate a declarative TOML evaluation profile."""
    resolved = toml_path if toml_path.is_absolute() else project_root / toml_path
    with resolved.open("rb") as f:
        data = tomllib.load(f)

    profile_meta = data.get("profile", {})
    scorers = data.get("scorers", [])
    if not isinstance(scorers, list) or not scorers:
        raise ValueError(f"Profile {resolved} must define at least one [[scorers]] entry")

    return {
        "profile": {
            "name": str(profile_meta.get("name", resolved.stem)),
            "description": str(profile_meta.get("description", "")),
            "tolerance": float(profile_meta.get("tolerance", 1e-9)),
        },
        "scorers": scorers,
        "path": resolved,
    }


def run_profile(
    profile_data: dict[str, Any],
    project_root: Path,
) -> tuple[EvalContext, list[Score]]:
    """Execute all scorers declared in a loaded profile against project_root."""
    ctx = EvalContext(project_root=project_root)
    scores: list[Score] = []

    for entry in profile_data.get("scorers", []):
        plugin_spec = str(entry["plugin"])
        config = dict(entry.get("config", {}))
        scorer = load_scorer(
            plugin_spec,
            project_root=project_root,
            name=entry.get("name"),
            role=entry.get("role", "target"),
            direction=entry.get("direction", "maximize"),
            floor=entry.get("floor"),
            ceiling=entry.get("ceiling"),
            config=config,
        )
        score = scorer.get_score(ctx)
        score.plugin = plugin_spec
        score.config = config
        score.passed = bool(
            score.passed
            and check_bounds(score.value, score.direction, score.floor, score.ceiling)
        )
        scores.append(score)

    return ctx, scores


def _extract_baseline_map(baseline: dict[str, Any]) -> dict[str, float]:
    if "scorers" in baseline and isinstance(baseline["scorers"], list):
        return {
            str(item["name"]): float(item["value"])
            for item in baseline["scorers"]
            if "name" in item and "value" in item
        }
    return {str(k): float(v) for k, v in baseline.items() if isinstance(v, (int, float))}


def evaluate_pareto(
    scores: list[Score],
    baseline: dict[str, Any] | None = None,
    tolerance: float = 1e-9,
    strict_pareto: bool = False,
) -> ParetoVerdict:
    """Evaluate hard target/anchor bounds and Pareto dominance vs optional baseline."""
    anchor_failures: list[str] = []
    target_failures: list[str] = []
    improved: list[str] = []
    regressed: list[str] = []
    deltas: dict[str, float] = {}

    for s in scores:
        ok = bool(s.passed and check_bounds(s.value, s.direction, s.floor, s.ceiling))
        if not ok:
            if s.role == "anchor":
                anchor_failures.append(s.name)
            else:
                target_failures.append(s.name)

    baseline_map = _extract_baseline_map(baseline) if baseline else {}
    anchor_names = {s.name for s in scores if s.role == "anchor"}

    for s in scores:
        if s.name not in baseline_map:
            continue
        delta = s.value - baseline_map[s.name]
        deltas[s.name] = round(delta, 12)
        if s.direction == "maximize":
            if delta > tolerance:
                improved.append(s.name)
            elif delta < -tolerance:
                regressed.append(s.name)
        else:
            if delta < -tolerance:
                improved.append(s.name)
            elif delta > tolerance:
                regressed.append(s.name)

    if anchor_failures:
        status, passed, exit_code = "ANCHOR_VIOLATION", False, 2
    elif target_failures:
        status, passed, exit_code = "TARGET_VIOLATION", False, 2
    elif any(name in anchor_names for name in regressed):
        status, passed, exit_code = "ANCHOR_REGRESSION", False, 2
    elif regressed:
        if improved:
            status = "PARETO_TRADEOFF"
            passed = not strict_pareto
            exit_code = 2 if strict_pareto else 0
        else:
            status, passed, exit_code = "DOMINATED_REGRESSION", False, 2
    elif improved:
        status, passed, exit_code = "PARETO_IMPROVEMENT", True, 0
    else:
        status, passed, exit_code = "PARETO_NEUTRAL", True, 0

    return ParetoVerdict(
        status=status,
        passed=passed,
        exit_code=exit_code,
        improved=improved,
        regressed=regressed,
        anchor_failures=anchor_failures,
        target_failures=target_failures,
        deltas=deltas,
    )


def collect_environment(project_root: Path) -> dict[str, Any]:
    """Capture minimal deterministic environment fingerprint."""
    git_commit = "unknown"
    git_dirty = False
    try:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if head.returncode == 0 and head.stdout.strip():
            git_commit = head.stdout.strip()
        porcelain = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if porcelain.returncode == 0:
            git_dirty = bool(porcelain.stdout.strip())
    except Exception:
        pass

    return {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "git_commit": git_commit,
        "git_dirty": git_dirty,
    }


def build_reproduce_manifest(
    profile_name: str,
    scores: list[Score],
    verdict: ParetoVerdict,
    project_root: Path,
    profile_path: Path | None = None,
    tolerance: float = 1e-9,
) -> dict[str, Any]:
    """Assemble a compact (< 9 KB) self-verifying reproduce.json manifest."""
    merged_inputs: dict[str, str] = {}
    compact_scorers: list[dict[str, Any]] = []

    for s in scores:
        merged_inputs.update(s.input_hashes)
        entry: dict[str, Any] = {
            "name": s.name,
            "plugin": s.plugin,
            "role": s.role,
            "direction": s.direction,
            "value": s.value,
            "passed": s.passed,
        }
        if s.floor is not None:
            entry["floor"] = s.floor
        if s.ceiling is not None:
            entry["ceiling"] = s.ceiling
        if s.config:
            entry["config"] = s.config
        compact_scorers.append(entry)

    profile_sha = sha256_file(profile_path) if (profile_path and profile_path.exists()) else ""
    manifest: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "profile": profile_name,
        "profile_sha256": profile_sha,
        "tolerance": tolerance,
        "environment": collect_environment(project_root),
        "input_hashes": dict(sorted(merged_inputs.items())),
        "scorers": compact_scorers,
        "verdict": asdict(verdict),
    }
    manifest["manifest_sha256"] = canonical_manifest_hash(manifest)
    return manifest


def verify_manifest(manifest_path: Path, project_root: Path) -> ManifestVerification:
    """Verify manifest SHA-256 integrity, input file hashes, and environment drift."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    recorded_hash = manifest.get("manifest_sha256", "")
    integrity_ok = bool(recorded_hash) and (recorded_hash == canonical_manifest_hash(manifest))

    input_drift: list[dict[str, Any]] = []
    for rel_path, expected_hash in manifest.get("input_hashes", {}).items():
        target = Path(rel_path)
        if not target.is_absolute():
            target = project_root / target
        if not target.exists():
            input_drift.append(
                {
                    "path": rel_path,
                    "reason": "missing",
                    "expected": expected_hash,
                    "actual": None,
                }
            )
            continue
        actual_hash = sha256_file(target)
        if actual_hash != expected_hash:
            input_drift.append(
                {
                    "path": rel_path,
                    "reason": "hash_mismatch",
                    "expected": expected_hash,
                    "actual": actual_hash,
                }
            )

    env_warnings: list[str] = []
    recorded_env = manifest.get("environment", {})
    live_env = collect_environment(project_root)

    rec_py = str(recorded_env.get("python_version", ""))
    live_py = str(live_env.get("python_version", ""))
    if rec_py and live_py and rec_py.split(".")[:2] != live_py.split(".")[:2]:
        env_warnings.append(f"Python minor version changed: {rec_py} -> {live_py}")

    if recorded_env.get("platform") and recorded_env.get("platform") != live_env.get("platform"):
        env_warnings.append(
            f"Platform changed: {recorded_env.get('platform')} -> {live_env.get('platform')}"
        )

    rec_commit = recorded_env.get("git_commit")
    live_commit = live_env.get("git_commit")
    if rec_commit and live_commit and rec_commit != "unknown" and rec_commit != live_commit:
        env_warnings.append(f"Git HEAD changed: {rec_commit[:8]} -> {live_commit[:8]}")

    if live_env.get("git_dirty"):
        env_warnings.append("Working tree has uncommitted changes")

    ok = bool(integrity_ok and len(input_drift) == 0)
    return ManifestVerification(
        ok=ok,
        integrity_ok=integrity_ok,
        input_drift=input_drift,
        env_warnings=env_warnings,
    )


def reproduce_from_manifest(
    manifest_path: Path,
    project_root: Path,
    tolerance: float | None = None,
) -> ReproduceResult:
    """Verify a manifest and re-execute every recorded scorer to detect drift."""
    verification = verify_manifest(manifest_path, project_root)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    tol = float(tolerance if tolerance is not None else manifest.get("tolerance", 1e-9))

    ctx = EvalContext(project_root=project_root)
    score_diffs: dict[str, dict[str, float]] = {}

    for entry in manifest.get("scorers", []):
        scorer = load_scorer(
            str(entry["plugin"]),
            project_root=project_root,
            name=entry.get("name"),
            role=entry.get("role", "target"),
            direction=entry.get("direction", "maximize"),
            floor=entry.get("floor"),
            ceiling=entry.get("ceiling"),
            config=entry.get("config", {}),
        )
        live_score = scorer.get_score(ctx)
        recorded_val = float(entry["value"])
        delta = live_score.value - recorded_val
        if abs(delta) > tol:
            score_diffs[scorer.name] = {
                "recorded": recorded_val,
                "actual": live_score.value,
                "delta": round(delta, 12),
            }

    if score_diffs:
        status = "SCORE_DRIFT"
        exit_code = 2
    elif not verification.ok:
        status = "VERIFICATION_FAILED"
        exit_code = 2
    else:
        status = "EXACT_MATCH"
        exit_code = 0

    return ReproduceResult(
        status=status,
        verification=verification,
        score_diffs=score_diffs,
        exit_code=exit_code,
    )
