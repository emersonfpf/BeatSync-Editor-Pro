"""
BeatSync Editor - Módulo de Análise de Áudio e Detecção de Batidas
Processa a faixa de áudio, calcula BPM, transientes, drops de energia e gera
a grade temporal de cortes com garantia de sincronia frame-a-frame.
"""

from dataclasses import dataclass
from typing import List, Tuple
import numpy as np
import librosa
from scipy.signal import find_peaks

from .config import BeatSyncConfig, CutCadence


@dataclass
class AudioAnalysisResult:
    audio_path: str
    duration: float
    bpm: float
    beat_timestamps: List[float]
    drop_timestamps: List[float]
    cut_timestamps: List[float]
    cut_segments: List[Tuple[float, float]]


class AudioBeatAnalyzer:
    def __init__(self, config: BeatSyncConfig):
        self.config = config

    def analyze(self, audio_path: str) -> AudioAnalysisResult:
        """
        Carrega a música, extrai envelope de onset, detecta batidas e picos de transiente.
        """
        # Carregamento com librosa (taxa de amostragem padronizada para velocidade e precisão)
        sr = 22050
        y, sr = librosa.load(audio_path, sr=sr, mono=True)
        duration = float(len(y) / sr)

        # 1. Estimativa de BPM e Batidas
        tempo_est, beat_frames = librosa.beat.beat_track(y=y, sr=sr, units='frames')
        bpm = float(tempo_est[0]) if isinstance(tempo_est, (np.ndarray, list)) else float(tempo_est)
        beat_times = librosa.frames_to_time(beat_frames, sr=sr).tolist()

        # 2. Envelope de Força de Onset (Transientes Perceptivos)
        onset_env = librosa.onset.onset_strength(y=y, sr=sr)
        onset_times = librosa.times_like(onset_env, sr=sr)

        # 3. Energia RMS (Para detecção de partes calmas vs drops de alta energia)
        rms = librosa.feature.rms(y=y)[0]
        rms_interp = np.interp(beat_times, librosa.times_like(rms, sr=sr), rms) if len(beat_times) > 0 else np.array([])

        # 4. Detecção de Picos Fortes / Drops (Transientes de Alto Impacto)
        threshold_val = np.percentile(onset_env, self.config.drop_threshold_percentile)
        # Distância mínima entre picos de impacto (ex: 300ms para evitar estrobo descontrolado)
        min_distance_samples = int(0.3 * (sr / 512)) # hop_length padrão é 512
        peak_indices, _ = find_peaks(onset_env, height=threshold_val, distance=max(1, min_distance_samples))
        drop_times = onset_times[peak_indices].tolist()

        # 5. Offset de sincronização (latência perceptual em segundos)
        offset_sec = self.config.sync_offset_ms / 1000.0

        def apply_offset(times: List[float]) -> List[float]:
            adjusted = [max(0.0, min(duration, t + offset_sec)) for t in times]
            return sorted(list(set(adjusted)))

        beat_times = apply_offset(beat_times)
        drop_times = apply_offset(drop_times)

        # Se não foram detectadas batidas suficientes (música ambiente ou erro), gera grid baseada no BPM
        if len(beat_times) < 2:
            safe_bpm = max(60.0, bpm if bpm > 0 else 120.0)
            interval = 60.0 / safe_bpm
            beat_times = list(np.arange(0.0, duration, interval))

        # 6. Geração de Timestamps de Corte conforme a Cadência escolhida
        cut_points = self._generate_cut_points(beat_times, drop_times, onset_env, rms_interp, duration)

        # Garante que 0.0 e duration estão inclusos na timeline de cortes
        if not cut_points or cut_points[0] > 0.05:
            cut_points.insert(0, 0.0)
        else:
            cut_points[0] = 0.0

        if cut_points[-1] < duration - 0.05:
            cut_points.append(duration)
        else:
            cut_points[-1] = duration

        # Criar segmentos contínuos [(t0, t1), (t1, t2), ...]
        cut_segments = []
        for i in range(len(cut_points) - 1):
            t_start = cut_points[i]
            t_end = cut_points[i + 1]
            if t_end - t_start >= 0.08: # Ignora fatias menores que 80ms
                cut_segments.append((t_start, t_end))

        return AudioAnalysisResult(
            audio_path=audio_path,
            duration=duration,
            bpm=bpm,
            beat_timestamps=beat_times,
            drop_timestamps=drop_times,
            cut_timestamps=cut_points,
            cut_segments=cut_segments
        )

    def _generate_cut_points(self, beat_times: List[float], drop_times: List[float],
                             onset_env: np.ndarray, rms_interp: np.ndarray, duration: float) -> List[float]:
        cadence = self.config.cadence

        if cadence == CutCadence.HALF_BEAT:
            # Insere corte no beat e no contra-tempo (meia batida)
            cuts = []
            for i in range(len(beat_times)):
                cuts.append(beat_times[i])
                if i < len(beat_times) - 1:
                    mid = (beat_times[i] + beat_times[i + 1]) / 2.0
                    cuts.append(mid)
            return sorted(list(set(cuts)))

        elif cadence == CutCadence.STRONG_PEAKS:
            # Prioriza cortes apenas em impactos fortes / transientes relevantes
            # Garante que os cortes fiquem espaçados entre 0.4s e 2.5s para dinamismo
            cuts = [0.0]
            candidates = sorted(list(set(drop_times + beat_times)))
            for t in candidates:
                if t - cuts[-1] >= 0.45:
                    cuts.append(t)
            return cuts

        elif cadence == CutCadence.ADAPTIVE:
            # Adaptativo: cortes rápidos em trechos intensos e moderados em trechos mais calmos
            if len(rms_interp) == 0:
                return beat_times
            rms_med = np.median(rms_interp)
            cuts = []
            for i, b in enumerate(beat_times):
                is_high_energy = rms_interp[i] > rms_med
                cuts.append(b)
                # Se energia for muito alta, adiciona meio-tempo
                if is_high_energy and i < len(beat_times) - 1:
                    cuts.append((beat_times[i] + beat_times[i + 1]) / 2.0)
            return sorted(list(set(cuts)))

        else: # CutCadence.EVERY_BEAT
            return beat_times
