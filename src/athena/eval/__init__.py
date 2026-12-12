"""Athena evaluation primitives: Pareto gate, plugin scorers, and reproducibility manifests."""

from athena.eval.pareto_gate import (
    EvalContext,
    ManifestVerification,
    ParetoVerdict,
    ReproduceResult,
    Score,
    Scorer,
    build_reproduce_manifest,
    evaluate_pareto,
    load_profile,
    load_scorer,
    reproduce_from_manifest,
    run_profile,
    sha256_file,
    verify_manifest,
)

__all__ = [
    "EvalContext",
    "ManifestVerification",
    "ParetoVerdict",
    "ReproduceResult",
    "Score",
    "Scorer",
    "build_reproduce_manifest",
    "evaluate_pareto",
    "load_profile",
    "load_scorer",
    "reproduce_from_manifest",
    "run_profile",
    "sha256_file",
    "verify_manifest",
]
