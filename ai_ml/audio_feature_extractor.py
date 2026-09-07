"""
FixConnect - Acoustic Audio Feature Extractor & Signal Synthesis Engine
=======================================================================
Extracts advanced spectral features: Mel-Frequency Cepstral Coefficients (MFCC),
Spectral Flux, Spectral Roll-Off, Spectral Contrast, and synthesizes realistic
synthetic appliance vibration/acoustic waveforms for diagnostics verification.

Zero external DSP library dependencies - pure Python mathematical signal processing.
"""

import math
from typing import Dict, List, Tuple, Optional, Any


class AudioFeatureExtractorEngine:
    """
    Mathematical audio feature extraction and synthetic signal generator.
    """

    TWO_PI = 2.0 * math.pi

    def __init__(self, sample_rate: int = 16000, num_mel_filters: int = 26, num_mfcc: int = 13):
        self.sample_rate = sample_rate
        self.num_mel_filters = num_mel_filters
        self.num_mfcc = num_mfcc

    def hz_to_mel(self, hz: float) -> float:
        """Convert frequency in Hz to Mel scale."""
        return 2595.0 * math.log10(1.0 + (hz / 700.0))

    def mel_to_hz(self, mel: float) -> float:
        """Convert Mel scale to frequency in Hz."""
        return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)

    def generate_mel_filterbank(self, fft_size: int = 512, low_freq_hz: float = 20.0,
                                high_freq_hz: float = 8000.0) -> List[List[float]]:
        """
        Construct triangular Mel filterbank matrix of shape (num_mel_filters, fft_size // 2 + 1).
        """
        low_mel = self.hz_to_mel(low_freq_hz)
        high_mel = self.hz_to_mel(high_freq_hz)

        # Linearly spaced points in Mel scale
        mel_points = []
        step = (high_mel - low_mel) / (self.num_mel_filters + 1)
        for i in range(self.num_mel_filters + 2):
            mel_points.append(low_mel + (i * step))

        # Convert back to Hz and map to FFT bin indices
        hz_points = [self.mel_to_hz(m) for m in mel_points]
        half_fft = (fft_size // 2) + 1
        bin_indices = [int(math.floor((f / self.sample_rate) * fft_size)) for f in hz_points]

        filterbank = []
        for m in range(1, self.num_mel_filters + 1):
            f_prev = bin_indices[m - 1]
            f_curr = bin_indices[m]
            f_next = bin_indices[m + 1]

            row = [0.0] * half_fft
            for k in range(f_prev, f_curr):
                denom = max(1, f_curr - f_prev)
                row[k] = (k - f_prev) / denom
            for k in range(f_curr, f_next):
                denom = max(1, f_next - f_curr)
                row[k] = (f_next - k) / denom

            filterbank.append(row)

        return filterbank

    def compute_dct_type_ii(self, log_energies: List[float]) -> List[float]:
        """
        Discrete Cosine Transform (DCT Type-II) to compute MFCCs from log-filterbank energies:
        c_k = sum_{n=0}^{N-1} x_n * cos((pi / N) * (n + 0.5) * k)
        """
        n_filters = len(log_energies)
        mfccs = []

        for k in range(self.num_mfcc):
            total = 0.0
            for n in range(n_filters):
                angle = (math.pi / n_filters) * (n + 0.5) * k
                total += log_energies[n] * math.cos(angle)
            mfccs.append(round(total, 4))

        return mfccs

    def compute_spectral_rolloff(self, freqs: List[float], magnitudes: List[float],
                                 rolloff_percent: float = 0.85) -> float:
        """
        Spectral Roll-Off: Frequency below which specified percentage (default 85%)
        of the total spectral energy is contained.
        """
        total_energy = sum(m ** 2 for m in magnitudes)
        if total_energy <= 1e-9:
            return 0.0

        threshold = total_energy * rolloff_percent
        cumulative = 0.0

        for f, m in zip(freqs, magnitudes):
            cumulative += (m ** 2)
            if cumulative >= threshold:
                return f

        return freqs[-1] if freqs else 0.0

    def compute_spectral_flux(self, prev_spectrum: List[float], curr_spectrum: List[float]) -> float:
        """
        Spectral Flux: Measure of how quickly the power spectrum changes between consecutive frames.
        Flux = sum_{k} (curr[k] - prev[k])^2
        """
        if not prev_spectrum or not curr_spectrum:
            return 0.0

        limit = min(len(prev_spectrum), len(curr_spectrum))
        flux = sum((curr_spectrum[i] - prev_spectrum[i]) ** 2 for i in range(limit))
        return round(math.sqrt(flux), 4)

    def synthesize_appliance_audio_test_signal(self, anomaly_type: str = 'NORMAL',
                                               duration_seconds: float = 0.5) -> List[float]:
        """
        Generate mathematically synthesized audio waveforms of appliance acoustic phenomena:
        - 'NORMAL': Smooth 50Hz mains + light fan turbulent noise
        - 'BEARING_SPALL': High-frequency metallic impacts (2400Hz ringing) modulated at BPFO rate
        - 'COMPRESSOR_CAVITATION': Random low-frequency bubbling transients (120Hz-280Hz)
        - 'MAINS_HUM': Pure 100Hz electromagnetic magnetostriction tone with 300Hz harmonics
        """
        num_samples = int(self.sample_rate * duration_seconds)
        samples = [0.0] * num_samples
        dt = 1.0 / self.sample_rate

        for i in range(num_samples):
            t = i * dt
            # Base running hum
            val = 0.2 * math.sin(self.TWO_PI * 50.0 * t)

            if anomaly_type == 'NORMAL':
                # Add mild white noise
                pseudo_noise = ((i * 1103515245 + 12345) & 0x7FFFFFFF) / 0x7FFFFFFF - 0.5
                val += 0.05 * pseudo_noise

            elif anomaly_type == 'BEARING_SPALL':
                # Impact envelope repeated every 1/62.4 seconds (~16ms)
                impact_period_s = 0.016
                t_in_cycle = t % impact_period_s
                envelope = math.exp(-t_in_cycle * 250.0) # Sharp exponential decay
                val += 0.8 * envelope * math.sin(self.TWO_PI * 2200.0 * t)

            elif anomaly_type == 'COMPRESSOR_CAVITATION':
                val += 0.45 * math.sin(self.TWO_PI * 140.0 * t) * math.sin(self.TWO_PI * 35.0 * t)
                val += 0.30 * math.sin(self.TWO_PI * 210.0 * t)

            elif anomaly_type == 'MAINS_HUM':
                val += 0.70 * math.sin(self.TWO_PI * 100.0 * t) # 2x 50Hz fundamental
                val += 0.25 * math.sin(self.TWO_PI * 300.0 * t) # 3rd harmonic

            # Clamp between -1.0 and 1.0
            samples[i] = max(-1.0, min(1.0, val))

        return samples


# Global singleton instance
audio_feature_extractor = AudioFeatureExtractorEngine()
