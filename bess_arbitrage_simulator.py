"""
Regional BESS Hub Dispatch & Anti-Monopoly Arbitrage Simulator
Simulates 24-hour charge/discharge scheduling, round-trip efficiency losses,
revenue arbitrage, and anti-monopoly capacity allocation caps.
"""

from dataclasses import dataclass
from typing import List


@dataclass
class BESSConfig:
    power_mw: float = 20.0
    capacity_mwh: float = 40.0
    round_trip_efficiency: float = 0.88
    min_soc_pct: float = 0.10
    max_soc_pct: float = 0.95
    max_single_entity_share: float = 0.20  # Anti-monopoly 20% cap


def simulate_24h_dispatch(
    config: BESSConfig, hourly_prices_eur_mwh: List[float]
) -> dict:
    if len(hourly_prices_eur_mwh) != 24:
        raise ValueError("Exactly 24 hourly electricity prices are required.")

    min_energy = config.capacity_mwh * config.min_soc_pct
    max_energy = config.capacity_mwh * config.max_soc_pct
    soc_mwh = min_energy

    sorted_prices = sorted(hourly_prices_eur_mwh)
    charge_threshold = sorted_prices[5]      # Bottom 25% cheapest hours
    discharge_threshold = sorted_prices[18]  # Top 25% most expensive hours

    total_cost_eur = 0.0
    total_revenue_eur = 0.0
    total_charged_mwh = 0.0
    total_discharged_mwh = 0.0
    hourly_log = []

    eta_half = config.round_trip_efficiency ** 0.5

    for hour, price in enumerate(hourly_prices_eur_mwh):
        action = "IDLE"
        energy_delta = 0.0

        if price <= charge_threshold and soc_mwh < max_energy:
            available_headroom = (max_energy - soc_mwh) / eta_half
            grid_draw = min(config.power_mw, available_headroom)
            soc_mwh += grid_draw * eta_half
            cost = grid_draw * price
            total_cost_eur += cost
            total_charged_mwh += grid_draw
            action = "CHARGE"
            energy_delta = grid_draw

        elif price >= discharge_threshold and soc_mwh > min_energy:
            available_stored = (soc_mwh - min_energy) * eta_half
            grid_inject = min(config.power_mw, available_stored)
            soc_mwh -= grid_inject / eta_half
            revenue = grid_inject * price
            total_revenue_eur += revenue
            total_discharged_mwh += grid_inject
            action = "DISCHARGE"
            energy_delta = -grid_inject

        hourly_log.append(
            {
                "hour": f"{hour:02d}:00",
                "price_eur": price,
                "action": action,
                "grid_mwh": round(energy_delta, 2),
                "soc_mwh": round(soc_mwh, 2),
            }
        )

    net_profit_eur = total_revenue_eur - total_cost_eur
    max_entity_mwh = config.capacity_mwh * config.max_single_entity_share

    return {
        "total_charged_mwh": round(total_charged_mwh, 2),
        "total_discharged_mwh": round(total_discharged_mwh, 2),
        "total_cost_eur": round(total_cost_eur, 2),
        "total_revenue_eur": round(total_revenue_eur, 2),
        "daily_net_arbitrage_eur": round(net_profit_eur, 2),
        "max_single_trader_cap_mwh": round(max_entity_mwh, 2),
        "hourly_schedule": hourly_log,
    }


if __name__ == "__main__":
    sample_prices = [
        62, 55, 48, 45, 50, 68,        # 00:00 - 05:00
        85, 110, 95, 60, 35, 20,       # 06:00 - 11:00
        15, 18, 25, 45, 80, 130,       # 12:00 - 17:00
        175, 195, 180, 140, 105, 78,   # 18:00 - 23:00
    ]

    hub = BESSConfig(power_mw=20.0, capacity_mwh=40.0)
    summary = simulate_24h_dispatch(hub, sample_prices)

    print("=== Regional BESS Hub 24h Simulation Summary ===")
    for k, v in summary.items():
        if k != "hourly_schedule":
            print(f"{k}: {v}")
