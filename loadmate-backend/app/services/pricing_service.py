from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Any, Union
from app.core.config import settings


def to_decimal(val: Union[float, int, str, Decimal]) -> Decimal:
    return Decimal(str(val))


def quantize_currency(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class PricingService:
    def __init__(
        self,
        diesel_price_lkr: Union[float, Decimal] = settings.DIESEL_PRICE_LKR,
        driver_hourly_rate_lkr: Union[float, Decimal] = 300.0,
        base_handling_incentive_lkr: Union[float, Decimal] = 250.0,
        platform_fee_percent: Union[float, Decimal] = 0.05,
    ):
        self.diesel_price_lkr = to_decimal(diesel_price_lkr)
        self.driver_hourly_rate_lkr = to_decimal(driver_hourly_rate_lkr)
        self.base_handling_incentive_lkr = to_decimal(base_handling_incentive_lkr)
        self.platform_fee_percent = to_decimal(platform_fee_percent)

    def calculate_price_breakdown(
        self,
        extra_distance_km: Union[float, Decimal],
        extra_minutes: Union[float, Decimal],
        km_per_litre: Union[float, Decimal] = 10.0,
        weight_kg: Union[float, Decimal] = 100.0,
    ) -> Dict[str, Any]:
        """
        Deterministic fuel-cost formula + driver time/incentive breakdown using exact Decimal arithmetic.
        fuel_cost = (extra_distance_km / km_per_litre) * diesel_price_lkr
        driver_time_cost = (extra_minutes / 60) * driver_hourly_rate_lkr
        agreed_incentive = base_handling_incentive_lkr + (weight_kg * 0.50)
        """
        d_km = to_decimal(extra_distance_km)
        d_minutes = to_decimal(extra_minutes)
        d_km_per_litre = max(Decimal("1.0"), to_decimal(km_per_litre))
        d_weight_kg = max(Decimal("0.0"), to_decimal(weight_kg))

        # Fuel cost calculation
        fuel_cost = (d_km / d_km_per_litre) * self.diesel_price_lkr

        # Time and handling incentive
        time_cost = (d_minutes / Decimal("60.0")) * self.driver_hourly_rate_lkr
        handling_incentive = self.base_handling_incentive_lkr + (d_weight_kg * Decimal("0.50"))
        driver_time_or_incentive = time_cost + handling_incentive

        # Driver compensation & platform fee
        driver_compensation = fuel_cost + driver_time_or_incentive
        platform_fee = driver_compensation * self.platform_fee_percent
        subsidy = Decimal("0.00")

        total_estimated = driver_compensation + platform_fee - subsidy

        # Floor price (500.00 LKR minimum)
        floor_price = Decimal("500.00")
        if total_estimated < floor_price:
            total_estimated = floor_price

        q_fuel = quantize_currency(fuel_cost)
        q_driver_time_incentive = quantize_currency(driver_time_or_incentive)
        q_driver_compensation = quantize_currency(driver_compensation)
        q_platform_fee = quantize_currency(platform_fee)
        q_subsidy = quantize_currency(subsidy)
        q_total = quantize_currency(total_estimated)
        q_distance = quantize_currency(d_km)

        return {
            "extra_distance_km": float(q_distance),
            "estimated_fuel_cost_lkr": float(q_fuel),
            "driver_time_or_incentive_lkr": float(q_driver_time_incentive),
            "driver_compensation_lkr": float(q_driver_compensation),
            "platform_fee_lkr": float(q_platform_fee),
            "subsidy_lkr": float(q_subsidy),
            "total_estimated_price_lkr": float(q_total),
            "currency": settings.DEFAULT_CURRENCY,
            "diesel_price_snapshot_lkr": float(quantize_currency(self.diesel_price_lkr)),
            "is_estimate": True,
        }


pricing_service = PricingService()
