from __future__ import annotations

import math
from dataclasses import fields

from .contracts import (
    OrderDraft,
    RiskCheckReason,
    RiskCheckResult,
    RiskContext,
    RiskPolicy,
    RiskProfile,
    Severity,
    TradingMode,
)


def evaluate_order(
    draft: OrderDraft, policy: RiskPolicy, context: RiskContext
) -> RiskCheckResult:
    reasons: list[RiskCheckReason] = []

    def block(code: str, message: str) -> None:
        reasons.append(RiskCheckReason(code=code, severity=Severity.BLOCK, message=message))

    def warn(code: str, message: str) -> None:
        reasons.append(RiskCheckReason(code=code, severity=Severity.WARN, message=message))

    # This extracted edition deliberately has no live-order support. Validate
    # every numeric input before comparisons: NaN can otherwise bypass limits.
    if not isinstance(draft.mode, TradingMode) or not isinstance(context.runtime_mode, TradingMode):
        block("invalid_mode", "Trading mode must be a recognised enum value.")
        return RiskCheckResult(approved=False, reasons=reasons)
    numeric_draft = ("quantity", "notional_usd", "expected_edge_bps", "predicted_slippage_bps",
                     "predicted_spread_bps", "liquidity_score", "volatility_score", "data_age_ms")
    numeric_policy = tuple(f.name for f in fields(RiskPolicy) if f.name not in
                           ("instrument_allowlist", "require_live_license", "require_mode_match", "tiny_wallet_enabled"))
    numeric_context = ("current_daily_loss_usd", "current_drawdown_pct", "current_positions", "consecutive_losses")
    def valid_nonnegative_number(value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        try:
            return math.isfinite(value) and value >= 0
        except (TypeError, OverflowError):
            return False

    for obj, names in ((draft, numeric_draft), (policy, numeric_policy), (context, numeric_context)):
        for name in names:
            value = getattr(obj, name)
            if not valid_nonnegative_number(value):
                block("invalid_numeric_input", f"{name} must be a finite, non-negative number.")
                return RiskCheckResult(approved=False, reasons=reasons)
    if draft.quantity <= 0 or draft.notional_usd <= 0 or draft.liquidity_score > 1 or draft.volatility_score > 1:
        block("invalid_numeric_input", "Quantity and notional must be positive and scores must be between zero and one.")
        return RiskCheckResult(approved=False, reasons=reasons)
    if draft.mode is TradingMode.LIVE or context.runtime_mode is TradingMode.LIVE:
        block("live_unavailable", "This offline research edition does not support live execution.")

    if context.kill_switch_engaged:
        block("kill_switch", "Global kill switch is engaged.")
    if policy.require_mode_match and draft.mode is not context.runtime_mode:
        block(
            "mode_mismatch",
            f"Order draft mode {draft.mode.value} does not match runtime mode {context.runtime_mode.value}.",
        )
    if draft.mode is TradingMode.LIVE and not context.live_mode_enabled:
        block("live_disabled", "Runtime live mode enablement is not armed.")
    if not context.venue_healthy:
        block("venue_unhealthy", "Execution venue health check failed.")
    if not context.wallet_healthy:
        block("wallet_unhealthy", "Wallet or broker account health check failed.")
    if not context.data_feed_healthy:
        block("data_feed_unhealthy", "Market data feed is stale or unavailable.")
    if draft.mode is TradingMode.LIVE and policy.require_live_license and not context.license_valid:
        block("license_invalid", "Live trading requires a valid license heartbeat.")
    if policy.instrument_allowlist and draft.symbol not in policy.instrument_allowlist:
        block("instrument_not_allowed", f"{draft.symbol} is not in the instrument allowlist.")
    if draft.notional_usd > policy.max_position_notional_usd:
        block(
            "max_position_notional",
            f"Draft notional {draft.notional_usd:.2f} exceeds policy max {policy.max_position_notional_usd:.2f}.",
        )
    if draft.predicted_slippage_bps > policy.max_slippage_bps:
        block(
            "slippage_limit",
            f"Predicted slippage {draft.predicted_slippage_bps:.1f}bps exceeds max {policy.max_slippage_bps:.1f}bps.",
        )
    if draft.predicted_spread_bps > policy.max_spread_bps:
        block(
            "spread_limit",
            f"Predicted spread {draft.predicted_spread_bps:.1f}bps exceeds max {policy.max_spread_bps:.1f}bps.",
        )
    if draft.liquidity_score < policy.min_liquidity_score:
        block(
            "liquidity_limit",
            f"Liquidity score {draft.liquidity_score:.2f} is below min {policy.min_liquidity_score:.2f}.",
        )
    if draft.volatility_score > policy.max_volatility_score:
        block(
            "volatility_limit",
            f"Volatility score {draft.volatility_score:.2f} exceeds max {policy.max_volatility_score:.2f}.",
        )
    if draft.data_age_ms > policy.max_data_age_ms:
        block(
            "stale_data",
            f"Market snapshot age {draft.data_age_ms}ms exceeds max {policy.max_data_age_ms}ms.",
        )
    if context.current_daily_loss_usd >= policy.max_daily_loss_usd:
        block(
            "daily_loss_limit",
            f"Current daily loss {context.current_daily_loss_usd:.2f} exceeds or matches max {policy.max_daily_loss_usd:.2f}.",
        )
    if context.current_drawdown_pct >= policy.max_drawdown_pct:
        block(
            "drawdown_limit",
            f"Current drawdown {context.current_drawdown_pct:.2f}% exceeds or matches max {policy.max_drawdown_pct:.2f}%.",
        )
    if context.current_positions >= policy.max_concurrent_positions:
        block(
            "max_positions",
            f"Current open positions {context.current_positions} exceed or match max {policy.max_concurrent_positions}.",
        )
    if context.consecutive_losses >= policy.cooldown_after_loss_streak:
        block(
            "loss_cooldown",
            f"Loss streak {context.consecutive_losses} triggered cooldown threshold {policy.cooldown_after_loss_streak}.",
        )

    if policy.tiny_wallet_enabled:
        if draft.expected_edge_bps < policy.tiny_wallet_expected_edge_bps:
            block(
                "tiny_wallet_edge",
                f"Expected edge {draft.expected_edge_bps:.1f}bps is below tiny-wallet threshold {policy.tiny_wallet_expected_edge_bps:.1f}bps.",
            )
        if draft.notional_usd > policy.tiny_wallet_max_position_notional_usd:
            block(
                "tiny_wallet_position_size",
                f"Draft notional {draft.notional_usd:.2f} exceeds tiny-wallet max {policy.tiny_wallet_max_position_notional_usd:.2f}.",
            )
        if context.current_positions >= policy.tiny_wallet_max_concurrent_positions:
            block(
                "tiny_wallet_position_count",
                "Tiny-wallet mode allows only one position at a time by default.",
            )
        if draft.predicted_slippage_bps > policy.tiny_wallet_max_slippage_bps:
            block(
                "tiny_wallet_slippage",
                f"Predicted slippage {draft.predicted_slippage_bps:.1f}bps exceeds tiny-wallet cap {policy.tiny_wallet_max_slippage_bps:.1f}bps.",
            )
        if draft.predicted_spread_bps > policy.tiny_wallet_max_spread_bps:
            block(
                "tiny_wallet_spread",
                f"Predicted spread {draft.predicted_spread_bps:.1f}bps exceeds tiny-wallet cap {policy.tiny_wallet_max_spread_bps:.1f}bps.",
            )
        if draft.is_scale_in:
            block("tiny_wallet_scale_in", "Tiny-wallet mode forbids scale-in and averaging-down behavior.")

    if not reasons:
        warn("approved", "Order draft passed the deterministic risk policy.")
    elif context.risk_profile is RiskProfile.TINY_WALLET:
        warn("tiny_wallet_profile", "Tiny-wallet profile applied to this evaluation.")

    approved = all(reason.severity != Severity.BLOCK for reason in reasons)
    return RiskCheckResult(approved=approved, reasons=reasons)
