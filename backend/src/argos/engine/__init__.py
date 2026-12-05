"""Pure calculation: normalization, aggregation, statistics, targets, diagnostics and
contributions (I-1; methodology M-1.0).

Imports nothing from the application, Flask or SQLAlchemy (import-linter contract).
Every calculation is exact (`Fraction`); values are rounded only for display.
"""

from argos.engine.configuration import (
    DEFAULT_CATEGORIES,
    DEFAULT_CONFIGURATION,
    METHODOLOGY_VERSION,
    Category,
    CategorySet,
    Configuration,
)
from argos.engine.contribution import Contribution, contribution
from argos.engine.diagnostic import Diagnostic, diagnostic
from argos.engine.evidence import (
    ConflictingEvidence,
    Dataset,
    Distribution,
    Mode,
    Pool,
    Source,
    distinct,
    pool,
)
from argos.engine.normalize import NonAssessable, Normalized, Scale, normalize
from argos.engine.numbers import (
    Number,
    exact,
    format_fixed,
    format_percent,
    parse_rational,
    rational_string,
    round_half_up,
)
from argos.engine.result import Coverage, OutcomeResult, Status, coverage, outcome_result, status
from argos.engine.statistics import (
    Statistics,
    at_or_above,
    describe,
    histogram,
    population_sd,
    population_variance,
    quantile,
)
from argos.engine.targets import CategoryShare, TargetEvaluation, category_shares, evaluate_targets

__all__ = [
    "DEFAULT_CATEGORIES",
    "DEFAULT_CONFIGURATION",
    "METHODOLOGY_VERSION",
    "Category",
    "CategorySet",
    "CategoryShare",
    "Configuration",
    "ConflictingEvidence",
    "Contribution",
    "Coverage",
    "Dataset",
    "Diagnostic",
    "Distribution",
    "Mode",
    "NonAssessable",
    "Normalized",
    "Number",
    "OutcomeResult",
    "Pool",
    "Scale",
    "Source",
    "Statistics",
    "Status",
    "TargetEvaluation",
    "at_or_above",
    "category_shares",
    "contribution",
    "coverage",
    "describe",
    "diagnostic",
    "distinct",
    "evaluate_targets",
    "exact",
    "format_fixed",
    "format_percent",
    "histogram",
    "normalize",
    "outcome_result",
    "parse_rational",
    "pool",
    "population_sd",
    "population_variance",
    "quantile",
    "rational_string",
    "round_half_up",
    "status",
]
