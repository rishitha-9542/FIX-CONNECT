import pytest
from backend.services.acoustic_noise_profiler_service import (
    AcousticNoiseProfilerService,
    NoiseSeverityLevel,
    AcousticAnomalyType
)


@pytest.fixture
def acoustic_service():
    return AcousticNoiseProfilerService()


def test_a_weighting_calculation(acoustic_service):
    # At 1000 Hz, A-weighting offset should be ~0 dB
    dba_1k = acoustic_service.compute_a_weighted_dba(1000.0, 50.0)
    assert abs(dba_1k - 50.0) < 1.0

    # At low frequencies (e.g. 50 Hz), human ear is less sensitive -> negative offset
    dba_50 = acoustic_service.compute_a_weighted_dba(50.0, 50.0)
    assert dba_50 < 30.0


def test_logarithmic_decibel_sum(acoustic_service):
    # Two identical 50 dBA sources should sum to 50 + 10*log10(2) = ~53.0 dBA
    tot = acoustic_service.calculate_logarithmic_sum_dba([50.0, 50.0])
    assert abs(tot - 53.0) < 0.2


def test_noise_severity_classification(acoustic_service):
    assert acoustic_service.classify_noise_severity(30.0) == NoiseSeverityLevel.WHISPER_QUIET
    assert acoustic_service.classify_noise_severity(45.0) == NoiseSeverityLevel.NORMAL_OPERATING
    assert acoustic_service.classify_noise_severity(58.0) == NoiseSeverityLevel.ELEVATED_ANNOYING
    assert acoustic_service.classify_noise_severity(72.0) == NoiseSeverityLevel.EXCESSIVE_HAZARD


def test_bearing_whistle_anomaly_diagnosis(acoustic_service):
    # High frequency 3500 Hz peak at high sound level
    peaks = [(100.0, 35.0), (1000.0, 40.0), (3500.0, 65.0)]
    res = acoustic_service.analyze_acoustic_spectrum(peaks, appliance_type="washing_machine")
    assert res.dominant_anomaly == AcousticAnomalyType.BEARING_HIGH_PITCH_WHISTLE
    assert res.is_repair_recommended is True
    assert "bearing" in res.action_guidance_english.lower()


def test_quiet_normal_operation_diagnosis(acoustic_service):
    # Low ambient levels
    peaks = [(100.0, 25.0), (1000.0, 30.0)]
    res = acoustic_service.analyze_acoustic_spectrum(peaks, appliance_type="refrigerator")
    assert res.severity_level in [NoiseSeverityLevel.WHISPER_QUIET, NoiseSeverityLevel.NORMAL_OPERATING]
    assert res.is_repair_recommended is False
