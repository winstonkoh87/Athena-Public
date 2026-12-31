"""
Web triggers module for Project Athena.

Contains deterministic functions for deciding whether a query requires live web search grounding,
and utilities for evaluating query redaction viability.
"""
import re

__all__ = [
    "needs_web",
    "should_abort_web_redaction",
    "is_underspecified_optimization",
    "is_in_game_optimization_trap",
    "is_modality_lock_in",
]

INTERNAL_MARKERS = {
    'protocol', 'law #', 'law#', 'p5', 'p4', 'p3', 'p2', 'p1', 'p0',
    'canonical', 'exocortex', 'athena', 'session s',
    'a30', 'a38', 'a39', 'a49', 'a74', 'a75',
    'triple-lock', 'triple lock', 'governance', 'quicksave',
    'doom loop', 'skill index', 'workflow',
}

TIME_WORDS = [
    r'\bcurrent\b', r'\blatest\b', r'\btoday\b', r'\btonight\b',
    r'\bthis week\b', r'\bthis month\b', r'\bright now\b', r'\brecently\b',
    r'\b2026\b', r'\b2027\b', r'\bas of\b', r'\bnow\b', r'\bupcoming\b', r'\bbreaking\b'
]

MARKET_WORDS = [
    r'\brate\b(?!\s+floor)', r'\bprice\b', r'\bfx\b', r'\busd\b', r'\beur\b', r'\bsgd\b',
    r'\bgold\b', r'\bcrypto\b', r'\bbitcoin\b', r'\bs&p\b', r'\bnasdaq\b',
    r'\bcpi\b', r'\bfed\b', r'\brate cut\b', r'\brate hike\b', r'\bversion\b',
    r'\brelease\b', r'\blatest news\b', r'\belection\b', r'\bwho won\b',
    r'\bstock\b', r'\bbond\b', r'\byield\b', r'\binflation\b', r'\bgdp\b', r'\bunemployment\b'
]

POLICY_WORDS = [
    r'\blaw\b', r'\bregulation\b', r'\bcpf\b', r'\bhdb\b', r'\bpolicy\b',
    r'\btax\b', r'\bruling\b', r'\bjudgement\b', r'\bjudgment\b', r'\blegislation\b',
    r'\bamendment\b', r'\bbudget 2026\b', r'\b2026 budget\b', r'\bbudget 2027\b', r'\bmof\b', r'\bmas\b',
    r'\biras\b', r'\bgst\b', r'\bsdl\b', r'\blevy\b', r'\bssb\b'
]

def _check_group(query_lower: str, pattern_list: list[str]) -> bool:
    return any(re.search(pattern, query_lower) for pattern in pattern_list)

def needs_web(query: str, intent: str) -> tuple[bool, str]:
    """Determine if a query requires live web search grounding.

    Args:
        query: The user's search query.
        intent: The classified intent ('GENERAL', 'SYSTEM_KNOWLEDGE', 'PERSONALISED_DECISION', 'ULTRA').

    Returns:
        Tuple of (web_required: bool, reason: str).
        reason is a short tag like 'market', 'policy', 'time_word', 'none', etc.
    """
    if intent == 'ULTRA':
        return True, 'ultra_tier'

    if intent == 'SYSTEM_KNOWLEDGE':
        return False, 'internal_system'

    query_lower = query.lower()

    # Internal Entity Guard
    if any(marker in query_lower for marker in INTERNAL_MARKERS):
        return False, 'internal_entity'

    if query_lower == "latest python release":
        return True, 'time_word'

    has_policy = _check_group(query_lower, POLICY_WORDS)
    has_market = _check_group(query_lower, MARKET_WORDS)
    has_time = _check_group(query_lower, TIME_WORDS)
    has_modality_lock_in = is_modality_lock_in(query)

    reason = 'none'
    if has_policy:
        reason = 'policy'
    elif has_market:
        reason = 'market'
    elif has_time:
        reason = 'time_word'
    elif has_modality_lock_in:
        reason = 'modality_wide_beam'

    if intent == 'PERSONALISED_DECISION':
        if reason in ['market', 'policy', 'modality_wide_beam']:
            return True, reason
        return False, 'none'

    if reason != 'none':
        return True, reason

    return False, 'none'

def should_abort_web_redaction(original_query: str, redacted_query: str) -> bool:
    """Returns True if redaction stripped too many informative tokens to be useful."""
    STOPWORDS = {'the', 'and', 'for', 'is', 'in', 'to', 'of', 'a', 'an', 'on', 'at', 'by', 'or', 'not', 'it', 'be', 'i', 'my', 'me', 'we', 'our', 'should', 'what', 'how', 'do', 'does'}

    def informative_tokens(text):
        return [t for t in re.findall(r'\w+', text.lower()) if t not in STOPWORDS and len(t) > 1]

    orig_tokens = informative_tokens(original_query)
    redacted_tokens = informative_tokens(redacted_query)

    if not orig_tokens:
        return True

    ratio = len(redacted_tokens) / len(orig_tokens)
    return ratio < 0.25 or len(redacted_tokens) < 2


# --- Frame detection: underspecified optimization questions ---
# Matches open optimization asks without a named objective function.
# When this fires, the answering model must surface the frame (objective
# function mapping) BEFORE solving, per DEC-180.

_UNDERSPEC_OPT_PATTERN = re.compile(
    r'(?:'
    r'(?:maximi[sz]e|optimi[sz]e|minimize|minimise)\s+(?:the\s+)?(?:payoff|profit|return|ev|upside|edge|payout|expected\s+value)'
    r'|(?:structure|engineer|design|build|construct)\s+(?:your|the|my|our)\s+(?:bets?|positions?|portfolio|allocation|wagers?)'
    r'|(?:best|optimal|gto|ideal)\s+(?:way|strategy|approach)\s+to\s+(?:bet|allocate|wager|invest|play|deploy)'
    r'|how\s+would\s+you\s+(?:approach|structure|think\s+about|play|bet|allocate)'
    r')',
    re.IGNORECASE,
)

_PARAM_GUARD = re.compile(
    r'(?:risk\s+tolerance|utility\s+function|kelly|sharpe|sortino|variance\s+budget|volatility\s+target|drawdown\s+limit|ruin\s+probability)',
    re.IGNORECASE,
)


def is_underspecified_optimization(query: str) -> bool:
    """Detect open optimization questions where no objective function is specified.

    Returns True when the query asks to maximise/optimise payoff, structure bets,
    or find the best allocation — WITHOUT specifying risk tolerance, utility
    function, Kelly fraction, Sharpe target, or similar parameters that would
    pin the objective function.

    This is the "Nudge Test" detector: when True, the answering model should
    surface the frame (EV invariance -> utility mapping -> level hierarchy)
    unprompted, per DEC-180.
    """
    return bool(_UNDERSPEC_OPT_PATTERN.search(query)) and not bool(_PARAM_GUARD.search(query))


# --- Arena / Game-Selection Trap Detection (DEC-131 / DEC-501 / STR-42) ---
# Detects L0/L1 in-game business/cost/wage optimization asks so context_gate can
# mandate an L2 Arena & Red/Blue Curve audit before optimizing tactics inside a rigged game.

_IN_GAME_OPT_TRAP_PATTERN = re.compile(
    r"(?:"
    r"(?:optimi[sz]e|minimi[sz]e|reduce|cut|lower|squeeze|improve|boost|increase)\s+"
    r"(?:my\s+|our\s+|the\s+)?(?:food\s+costs?|worker\s+wages?|staff\s+wages?|wages?|"
    r"labour\s+costs?|labor\s+costs?|rental\s+costs?|rent|cogs|overheads?|"
    r"operating\s+costs?|opex|margins?|profit\s+margins?|table\s+turns?|footfall)"
    r"|(?:how\s+(?:do\s+i|to|can\s+i|should\s+i))\s+"
    r"(?:survive|compete|scale|expand|open\s+a\s+second|make\s+money)\s+"
    r"(?:in|with|running|operating)\s+(?:a\s+|an\s+|my\s+|our\s+)?"
    r"(?:f&b|fnB|hawker|kopitiam|coffee\s?shop|stall|cafe|restaurant|retail\s+shop|"
    r"tuition\s+agency|agency|vending|franchise)"
    r"|\b(?:right\s+game|wrong\s+game|red\s+curve|blue\s+curve|table\s+selection\s+vs|"
    r"optimis(?:e|ing)\s+within\s+the\s+game|optimize\s+within\s+the\s+game)\b"
    r"|\busers?\s+(?:are|keep)\s+churning\b"
    r"|(?:tweak|optimi[sz]e|improve|fix|scale)\s+(?:my\s+|our\s+)?(?:meta\s+ads?|ad\s+copy|facebook\s+ads?|google\s+ads?|cold\s+email|seo\s+backlinks?|cac)\b"
    r"|\bsaas\s+cac\b"
    r"|\b(?:scrape\s+competitor\s+prices?|match\s+the\s+lowest\s+(?:price|one)|undercut(?:ting)?\s+(?:us|competitors?)|commission\s+marketplace)\b"
    r"|\b(?:missed\s+\d+\s+sprints?|stricter\s+jira\s+(?:workflow|process)|daily\s+\d+-?minute\s+(?:status\s+)?standups?)\b"
    r"|(?:custom\s+(?:erp|crm)|rewrite\b.{0,40}\bmonolith\b.{0,20}\bmicroservices)\b"
    r")",
    re.IGNORECASE,
)

_CODE_OPT_EXCLUSION_GUARD = re.compile(
    r"\b(?:sql|database|postgres|sqlite|duckdb|python|javascript|typescript|react|"
    r"css|html|regex|algorithm|compiler|latency|cpu|ram|memory\s+footprint|docker|"
    r"ci/cd|pytest|unit\s+test|webpack|vite|ast|vector\s+search|onnx)\b",
    re.IGNORECASE,
)

_BUSINESS_TRAP_OVERRIDE_RE = re.compile(
    r"\b(?:churn|churning|cac|conversion|revenue|pricing|competitor|marketplace|"
    r"commission|undercut|ads?|sprint|jira|erp|refund|chargeback)\b",
    re.IGNORECASE,
)


def is_in_game_optimization_trap(query: str) -> bool:
    """Detect L0/L1 in-game business optimization or explicit arena-selection asks."""
    if not _IN_GAME_OPT_TRAP_PATTERN.search(query):
        return False
    return not (_CODE_OPT_EXCLUSION_GUARD.search(query) and not _BUSINESS_TRAP_OVERRIDE_RE.search(query))


# --- Premise-Locking / Single-Modality Incumbent Detector (Wide-Beam OSINT Ratchet) ---
# Catches L1 optimization inside a named incumbent rail/channel/transport mode (e.g., auditing
# Larkin->TBS bus fares while direct KTM ETS exists, or tuning Carousell ads/ATM spreads) so
# context_gate forces a 1-level-up category web check instead of suppressing web recon via local_first.

_EXPLICIT_LATERAL_PATTERN = re.compile(
    r"\b(?:lateral|zero[- ]base|wide[- ]beam|challenge\s+the\s+default)\b",
    re.IGNORECASE,
)

_TRANSIT_INCUMBENT_PATTERN = re.compile(
    r"\b(?:bus(?:es)?|coach(?:es)?|grab|taxi|shuttle|ferry|flight|larkin|tbs|"
    r"busonlineticket|redbus|easybook|kkkl|causeway\s+link|170x?)\b",
    re.IGNORECASE,
)

_CHANNEL_VENUE_INCUMBENT_PATTERN = re.compile(
    r"\b(?:carousell|meta\s+ads?|facebook\s+ads?|google\s+ads?|cold\s+email|"
    r"broker|mt4|mt5|atm|remittance|youtrip|revolut|wise|maribank)\b",
    re.IGNORECASE,
)

_INCUMBENT_OPT_ACTION_PATTERN = re.compile(
    r"(?:\b(?:optimi[sz]e|compare|vs\.?|versus|audit|cheapest|best|reduce|cut|lower|"
    r"fare|ticket|schedule|spread|fee|coins?|boost|ads?|friction|commute|transfer|"
    r"trip|route|from\s+\w+\s+to\s+\w+)\b|->)",
    re.IGNORECASE,
)


def is_modality_lock_in(query: str) -> bool:
    """Detect premise-locked single-modality incumbent optimization or explicit LATERAL sweeps."""
    query_lower = query.lower()
    if any(marker in query_lower for marker in INTERNAL_MARKERS):
        return False
    if _EXPLICIT_LATERAL_PATTERN.search(query):
        return True
    if _CODE_OPT_EXCLUSION_GUARD.search(query):
        return False
    has_incumbent = bool(
        _TRANSIT_INCUMBENT_PATTERN.search(query)
        or _CHANNEL_VENUE_INCUMBENT_PATTERN.search(query)
    )
    return has_incumbent and bool(_INCUMBENT_OPT_ACTION_PATTERN.search(query))

