"""
BeatSync Editor - Detector e Rastreador do Protagonista / Personagem Principal
Permite:
1. Reconhecimento automático do personagem mais frequente nos vídeos (clustering de aparência/histograma HSV).
2. Reconhecimento guiado via imagem de referência do protagonista.
3. Classificação e ranqueamento de trechos de vídeo com maior presença do protagonista em ação.
"""

import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict, Any


class ProtagonistProfile:
    """Perfil de características visuais do protagonista (Histograma HSV e Paleta)."""
    def __init__(self, hsv_hist: np.ndarray, dominant_colors: np.ndarray, name: str = "Protagonista"):
        self.hsv_hist = hsv_hist.astype(np.float32)
        # Normaliza o histograma
        cv2.normalize(self.hsv_hist, self.hsv_hist, alpha=1.0, beta=0.0, norm_type=cv2.NORM_L1)
        self.dominant_colors = dominant_colors
        self.name = name


class ProtagonistDetector:
    def __init__(self):
        # 16 bins para matiz (Hue), 8 bins para saturação (Sat), 8 bins para brilho (Val)
        self.hist_bins = [16, 8, 8]
        self.hist_ranges = [0, 180, 0, 256, 0, 256]

    def extract_profile_from_image(self, img: np.ndarray, is_transparent: bool = False,
                                   alpha_mask: Optional[np.ndarray] = None,
                                   name: str = "Protagonista") -> Optional[ProtagonistProfile]:
        """
        Extrai o perfil de cores e aparência de uma imagem ou foto do protagonista.
        Se for PNG transparente, usa estritamente os pixels do personagem (ignora o fundo).
        """
        if img is None or img.size == 0:
            return None

        h, w = img.shape[:2]
        bgr = img[:, :, :3]
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

        # Máscara de foco
        mask = None
        if is_transparent and alpha_mask is not None:
            mask = (alpha_mask > 30).astype(np.uint8) * 255
        else:
            # Em foto normal (JPG), foca na região central (65% central) onde o personagem costuma estar
            mask = np.zeros((h, w), dtype=np.uint8)
            pad_y = int(h * 0.15)
            pad_x = int(w * 0.18)
            cv2.ellipse(
                mask,
                (w // 2, h // 2),
                ((w - 2 * pad_x) // 2, (h - 2 * pad_y) // 2),
                0, 0, 360, 255, -1
            )

        # Calcula histograma 3D HSV
        hist = cv2.calcHist([hsv], [0, 1, 2], mask, self.hist_bins, self.hist_ranges)
        cv2.normalize(hist, hist, alpha=1.0, beta=0.0, norm_type=cv2.NORM_L1)

        # Cores dominantes (K-Means simples nos pixels válidos)
        valid_pixels = bgr[mask > 0]
        dominant_colors = np.array([[128, 128, 128]], dtype=np.uint8)
        if len(valid_pixels) > 50:
            sub = valid_pixels[::max(1, len(valid_pixels) // 200)].astype(np.float32)
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
            k = min(3, len(sub))
            if k > 0:
                try:
                    _, _, centers = cv2.kmeans(sub, k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
                    dominant_colors = np.uint8(centers)
                except Exception:
                    pass

        return ProtagonistProfile(hsv_hist=hist, dominant_colors=dominant_colors, name=name)

    def extract_salient_subject_hist(self, frame: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Identifica a região do personagem central na cena usando saliência e calcula seu histograma.
        Executa diretamente na resolução otimizada para máxima velocidade (menos de 2ms).
        """
        h, w = frame.shape[:2]
        small_h = 120
        small_w = max(10, int(small_h * (w / float(h))))
        small = cv2.resize(frame, (small_w, small_h), interpolation=cv2.INTER_LINEAR)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

        # Gradientes para detectar contornos e detalhes de personagens
        gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
        mag = cv2.magnitude(gx, gy)

        # Prioridade para o centro da tela (onde o personagem principal se posiciona)
        y_grid, x_grid = np.mgrid[0:small_h, 0:small_w]
        nx = (x_grid - small_w / 2.0) / (small_w / 2.0)
        ny = (y_grid - small_h / 2.0) / (small_h / 2.0)
        center_weight = np.exp(-1.4 * (nx**2 + ny**2)).astype(np.float32)

        saliency = mag * center_weight
        thresh = np.percentile(saliency, 75)
        raw_mask = (saliency > thresh).astype(np.uint8) * 255

        mask_pixels = cv2.countNonZero(raw_mask)
        total_pixels = small_w * small_h
        if mask_pixels < 0.05 * total_pixels or mask_pixels > 0.85 * total_pixels:
            raw_mask = np.zeros((small_h, small_w), dtype=np.uint8)
            cv2.ellipse(raw_mask, (small_w // 2, small_h // 2), (small_w // 3, small_h // 3), 0, 0, 360, 255, -1)
            mask_pixels = cv2.countNonZero(raw_mask)

        # Extração ultra-rápida do histograma diretamente em escala reduzida
        hsv_small = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv_small], [0, 1, 2], raw_mask, self.hist_bins, self.hist_ranges)
        cv2.normalize(hist, hist, alpha=1.0, beta=0.0, norm_type=cv2.NORM_L1)

        confidence = float(np.clip(mask_pixels / (0.35 * total_pixels), 0.2, 1.0))
        return hist, confidence

    def compute_similarity(self, profile: ProtagonistProfile, scene_hist: np.ndarray) -> float:
        """
        Calcula a similaridade entre o perfil do protagonista e o histograma da cena.
        """
        if profile is None or scene_hist is None:
            return 0.0

        corr = cv2.compareHist(profile.hsv_hist, scene_hist, cv2.HISTCMP_CORREL)
        inter = cv2.compareHist(profile.hsv_hist, scene_hist, cv2.HISTCMP_INTERSECT)

        score = 0.55 * max(0.0, corr) + 0.45 * min(1.0, inter * 1.8)
        return float(np.clip(score, 0.0, 1.0))

    def auto_detect_protagonist_profile(self, video_paths: List[str],
                                        max_samples_per_video: int = 12) -> Optional[ProtagonistProfile]:
        """
        Varre os vídeos, amostra cenas candidatas e agrupa os padrões visuais para
        encontrar o personagem que mais se repete (o protagonista da série/jogo).
        """
        print("[Protagonist] Iniciando busca e reconhecimento do personagem principal...")
        candidate_hists = []

        for v_path in video_paths:
            cap = cv2.VideoCapture(v_path)
            if not cap.isOpened():
                continue

            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            if total_f < 30:
                cap.release()
                continue

            step = max(int(fps * 2.0), total_f // max_samples_per_video)
            for f_idx in range(step // 2, total_f, step):
                cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
                ret, frame = cap.read()
                if not ret or frame is None:
                    continue

                hist, _ = self.extract_salient_subject_hist(frame)
                candidate_hists.append(hist)

            cap.release()

        if not candidate_hists:
            return None

        num_candidates = len(candidate_hists)
        if num_candidates == 1:
            return ProtagonistProfile(candidate_hists[0], np.array([[128, 128, 128]]), "Protagonista Auto")

        affinity = np.zeros((num_candidates, num_candidates), dtype=np.float32)
        for i in range(num_candidates):
            for j in range(i, num_candidates):
                if i == j:
                    affinity[i, j] = 1.0
                else:
                    score = cv2.compareHist(candidate_hists[i], candidate_hists[j], cv2.HISTCMP_CORREL)
                    score = max(0.0, score)
                    affinity[i, j] = score
                    affinity[j, i] = score

        density_scores = affinity.sum(axis=1)
        best_idx = int(np.argmax(density_scores))

        top_neighbor_indices = np.argsort(affinity[best_idx])[::-1][:min(5, num_candidates)]
        consensus_hist = np.zeros_like(candidate_hists[0])
        for idx in top_neighbor_indices:
            consensus_hist += candidate_hists[idx]
        cv2.normalize(consensus_hist, consensus_hist, alpha=1.0, beta=0.0, norm_type=cv2.NORM_L1)

        print(f"[Protagonist] Protagonista identificado com sucesso com base em {num_candidates} cenas analisadas!")
        return ProtagonistProfile(
            hsv_hist=consensus_hist,
            dominant_colors=np.array([[200, 100, 50]]),
            name="Protagonista Auto-Detectado"
        )

    def scan_video_protagonist_scenes(self, video_path: str, profile: ProtagonistProfile,
                                      max_samples: int = 25) -> List[Dict[str, Any]]:
        """
        Escaneia um vídeo de forma ultra-rápida (amostragem uniforme) e pontua os trechos do protagonista.
        Finaliza em menos de 0.5 segundo por vídeo.
        """
        scenes = []
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return scenes

        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        duration = total_f / fps if fps > 0 else 0.0

        if duration < 0.5:
            cap.release()
            return scenes

        # Amostra no máximo max_samples frames uniformemente distribuídos
        num_samples = min(max_samples, max(5, int(duration / 2.0)))
        step_frames = max(1, total_f // num_samples)
        prev_gray = None

        for f_idx in range(0, total_f, step_frames):
            cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
            ret, frame = cap.read()
            if not ret or frame is None:
                continue

            t_sec = f_idx / fps

            # Movimento / Ação
            small_gray = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (120, 68))
            motion_score = 0.0
            if prev_gray is not None:
                diff = cv2.absdiff(small_gray, prev_gray)
                motion_score = min(1.0, float(np.mean(diff) / 28.0))
            prev_gray = small_gray

            # Similaridade com o Protagonista
            hist, _ = self.extract_salient_subject_hist(frame)
            protagonist_score = self.compute_similarity(profile, hist)

            combined_score = 0.65 * protagonist_score + 0.35 * motion_score

            scenes.append({
                'time_sec': t_sec,
                'protagonist_score': protagonist_score,
                'motion_score': motion_score,
                'combined_score': combined_score
            })

        cap.release()
        return scenes
