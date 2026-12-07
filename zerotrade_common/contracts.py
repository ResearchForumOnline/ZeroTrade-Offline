from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import StrEnum


class TradingMode(StrEnum):
    DEMO = "demo"
    REPLAY = "replay"
    PAPER = "paper"
    LIVE = "live"


class Edition(StrEnum):
    CORE = "core"
    PRO = "pro"
    LAB = "lab"


class OrderSide(StrEnum):
    BUY = "buy"
    SELL = "sell"


class Severity(StrEnum):
    INFO = "info"
    WARN = "warn"
    BLOCK = "block"


class ServiceStatus(StrEnum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"
    SIMULATED = "simulated"
    OFFLINE = "offline"


class LicenseStatus(StrEnum):
    UNKNOWN = "unknown"
    ACTIVE = "active"
    GRACE = "grace"
    EXPIRED = "expired"
    ERROR = "error"


class RiskProfile(StrEnum):
    STANDARD = "standard"
    TINY_WALLET = "tiny_wallet"
    DEMO_GUARDRAILS = "demo_guardrails"
    REPLAY_GUARDRAILS = "replay_guardrails"


@dataclass(slots=True)
class ModeCapabilities:
    mode: TradingMode
    description: str
    live_orders_allowed: bool
    market_data_live: bool
    replay_data_required: bool
    execution_simulated: bool
    remote_uplink_allowed: bool = False


MODE_CAPABILITIES: dict[TradingMode, ModeCapabilities] = {
    TradingMode.DEMO: ModeCapabilities(
        mode=TradingMode.DEMO,
        description="Offline demo label; no market session engine is included.",
        live_orders_allowed=False,
        market_data_live=False,
        replay_data_required=False,
        execution_simulated=False,
    ),
    TradingMode.REPLAY: ModeCapabilities(
        mode=TradingMode.REPLAY,
        description="Offline replay summaries of caller-supplied steps.",
        live_orders_allowed=False,
        market_data_live=False,
        replay_data_required=True,
        execution_simulated=False,
    ),
    TradingMode.PAPER: ModeCapabilities(
        mode=TradingMode.PAPER,
        description="Offline research representation; no market data feed or execution is included.",
        live_orders_allowed=False,
        market_data_live=False,
        replay_data_required=False,
        execution_simulated=False,
    ),
    TradingMode.LIVE: ModeCapabilities(
        mode=TradingMode.LIVE,
        description="Live mode is unavailable in this offline edition.",
        live_orders_allowed=False,
        market_data_live=False,
        replay_data_required=False,
        execution_simulated=False,
    ),
}


def mode_capabilities(mode: TradingMode) -> ModeCapabilities:
    return MODE_CAPABILITIES[mode]


@dataclass(slots=True)
class ServiceRuntime:
    name: str
    status: ServiceStatus = ServiceStatus.HEALTHY
    detail: str = ""
    critical: bool = True
    last_seen_at: str = ""
    stale_after_seconds: int = 60
    latency_ms: int = 0
    restart_count: int = 0


@dataclass(slots=True)
class LicenseLeaseState:
    status: LicenseStatus = LicenseStatus.UNKNOWN
    account_id: str = ""
    license_id: str = ""
    valid_until: str = ""
    checked_at: str = ""
    reason: str = ""
    live_allowed: bool = False
    allowed_modes: tuple[str, ...] = ()
    license_term: str = ""
    perpetual: bool = False
    update_channel: str = "stable"
    payment_address_sol: str = ""
    signature: str = ""


@dataclass(slots=True)
class OrderDraft:
    node_id: str
    mode: TradingMode
    strategy_id: str
    symbol: str
    venue: str
    side: OrderSide
    quantity: float
    notional_usd: float
    expected_edge_bps: float
    predicted_slippage_bps: float = 0.0
    predicted_spread_bps: float = 0.0
    liquidity_score: float = 1.0
    volatility_score: float = 0.0
    data_age_ms: int = 0
    is_scale_in: bool = False
    tags: list[str] = field(default_factory=list)


@dataclass(slots=True)
class RiskPolicy:
    max_position_notional_usd: float = 200.0
    max_daily_loss_usd: float = 100.0
    max_drawdown_pct: float = 12.5
    max_slippage_bps: float = 40.0
    max_spread_bps: float = 50.0
    min_liquidity_score: float = 0.45
    max_volatility_score: float = 0.85
    max_data_age_ms: int = 4_000
    cooldown_after_loss_streak: int = 3
    max_concurrent_positions: int = 3
    instrument_allowlist: tuple[str, ...] = ()
    require_live_license: bool = True
    require_mode_match: bool = True
    tiny_wallet_enabled: bool = False
    tiny_wallet_expected_edge_bps: float = 45.0
    tiny_wallet_max_position_notional_usd: float = 25.0
    tiny_wallet_max_concurrent_positions: int = 1
    tiny_wallet_max_slippage_bps: float = 20.0
    tiny_wallet_max_spread_bps: float = 25.0


@dataclass(slots=True)
class RiskContext:
    license_valid: bool = False
    current_daily_loss_usd: float = 0.0
    current_drawdown_pct: float = 0.0
    current_positions: int = 0
    consecutive_losses: int = 0
    venue_healthy: bool = True
    wallet_healthy: bool = True
    data_feed_healthy: bool = True
    kill_switch_engaged: bool = False
    runtime_mode: TradingMode = TradingMode.PAPER
    live_mode_enabled: bool = False
    risk_profile: RiskProfile = RiskProfile.STANDARD


@dataclass(slots=True)
class RiskCheckReason:
    code: str
    severity: Severity
    message: str


@dataclass(slots=True)
class RiskCheckResult:
    approved: bool
    reasons: list[RiskCheckReason]
    evaluated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def as_dict(self) -> dict[str, object]:
        return asdict(self)
