"""
Dynamic pricing — adjusts session prices based on demand, booking timing,
and whether it's a peak period (school holidays etc).
"""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class PricingConfig:
    base_price: float = 30.00
    min_price: float = 15.00
    max_price: float = 60.00
    high_demand_threshold: float = 0.75
    low_demand_threshold: float = 0.30
    high_demand_multiplier: float = 1.35
    low_demand_multiplier: float = 0.80
    early_bird_days: int = 14
    early_bird_discount: float = 0.85
    last_minute_days: int = 2
    last_minute_multiplier: float = 1.20
    peak_multiplier: float = 1.25


@dataclass
class PricingInput:
    session_date: datetime
    current_bookings: int
    max_capacity: int
    is_peak_period: bool = False
    booking_date: Optional[datetime] = None


@dataclass
class PricingResult:
    final_price: float
    base_price: float
    demand_factor: float
    time_factor: float
    peak_factor: float
    explanation: str

    def to_dict(self) -> dict:
        return {
            "final_price": round(self.final_price, 2),
            "base_price": round(self.base_price, 2),
            "factors": {
                "demand": round(self.demand_factor, 3),
                "time": round(self.time_factor, 3),
                "peak": round(self.peak_factor, 3),
            },
            "explanation": self.explanation,
        }


class DynamicPricingEngine:

    def __init__(self, config: Optional[PricingConfig] = None):
        self.config = config or PricingConfig()

    def _demand_factor(self, booked: int, capacity: int) -> float:
        if capacity == 0:
            return 1.0

        util = booked / capacity
        cfg = self.config

        if util >= cfg.high_demand_threshold:
            intensity = (util - cfg.high_demand_threshold) / (1 - cfg.high_demand_threshold)
            return 1.0 + (cfg.high_demand_multiplier - 1.0) * intensity
        elif util <= cfg.low_demand_threshold:
            intensity = 1 - (util / cfg.low_demand_threshold)
            return 1.0 - (1.0 - cfg.low_demand_multiplier) * intensity

        return 1.0

    def _time_factor(self, session_date: datetime, booking_date: datetime) -> float:
        days_until = (session_date - booking_date).days

        if days_until >= self.config.early_bird_days:
            return self.config.early_bird_discount
        elif days_until <= self.config.last_minute_days:
            return self.config.last_minute_multiplier

        return 1.0

    def _peak_factor(self, is_peak: bool) -> float:
        return self.config.peak_multiplier if is_peak else 1.0

    def calculate_price(self, inp: PricingInput) -> PricingResult:
        booking_date = inp.booking_date or datetime.now()

        demand = self._demand_factor(inp.current_bookings, inp.max_capacity)
        time = self._time_factor(inp.session_date, booking_date)
        peak = self._peak_factor(inp.is_peak_period)

        raw = self.config.base_price * demand * time * peak
        final = max(self.config.min_price, min(self.config.max_price, raw))

        # build explanation
        reasons = []
        if demand > 1.05:
            reasons.append("high demand")
        elif demand < 0.95:
            reasons.append("low demand discount")
        if time < 0.95:
            reasons.append("early bird discount")
        elif time > 1.05:
            reasons.append("last-minute booking")
        if peak > 1.0:
            reasons.append("peak period")

        explanation = (
            f"Price adjusted for: {', '.join(reasons)}"
            if reasons else "Standard pricing applied"
        )

        return PricingResult(
            final_price=round(final, 2),
            base_price=self.config.base_price,
            demand_factor=demand,
            time_factor=time,
            peak_factor=peak,
            explanation=explanation,
        )