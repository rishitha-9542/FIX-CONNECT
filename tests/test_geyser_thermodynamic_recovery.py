import pytest
from backend.services.geyser_thermodynamic_recovery_service import (
    GeyserThermodynamicRecoveryService,
    GeyserSpecification,
    TankInsulationType,
    BeeStarRating
)


@pytest.fixture
def geyser_service():
    return GeyserThermodynamicRecoveryService()


def test_sensible_heat_energy(geyser_service):
    # 15L heated from 20C to 65C (delta T = 45C)
    # Energy = (15 * 4.184 * 45) / 3600 = ~0.784 kWh
    e = geyser_service.calculate_sensible_heat_energy_kwh(15.0, 20.0, 65.0)
    assert 0.75 <= e <= 0.82


def test_heat_up_time(geyser_service):
    # 2000W geyser heating 15L
    t_mins = geyser_service.calculate_heat_up_time_minutes(15.0, 2000.0, 20.0, 65.0)
    # Should take around 23-26 minutes
    assert 20.0 <= t_mins <= 30.0


def test_bee_rating_determination(geyser_service):
    rating_5 = geyser_service.determine_bee_rating(15.0, 0.420)
    assert rating_5 == BeeStarRating.FIVE_STAR

    rating_3 = geyser_service.determine_bee_rating(15.0, 0.550)
    assert rating_3 in [BeeStarRating.THREE_STAR, BeeStarRating.FOUR_STAR]


def test_geyser_performance_report(geyser_service):
    spec = GeyserSpecification(
        rated_capacity_liters=25.0,
        rated_power_watts=2000.0,
        insulation_type=TankInsulationType.HIGH_DENSITY_PUF
    )
    rep = geyser_service.evaluate_geyser_performance(spec)
    assert rep.capacity_liters == 25.0
    assert rep.heat_up_time_minutes > 30.0
    assert rep.first_hour_delivery_liters > 25.0
    assert rep.monthly_electricity_cost_rs > 0.0
