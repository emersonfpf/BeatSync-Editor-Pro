"""
BeatSync Editor - Processamento e Gestão de Mídias (Vídeos e Imagens)
Inclui:
- Suporte a PNGs transparentes com canal Alfa intacto (Cutouts / Renders de Personagens)
- Rastreamento Inteligente do Personagem Principal (Auto-Reframe com Saliência e Movimento)
- Enquadramento dinâmico sem cortar os personagens da tela
"""

import os
from typing import Any, List, Tuple, Optional, Dict
import cv2
import numpy as np

from .config import BeatSyncConfig


def safe_read_image(path: str) -> Optional[np.ndarray]:
    """
    Lê imagens de forma segura no Windows com preservação do canal Alfa (transparência)
    mesmo em caminhos com acentos (ç, ã, é) ou caracteres especiais.
    """
    try:
        with open(path, 'rb') as f:
            file_bytes = np.frombuffer(f.read(), dtype=np.uint8)
            # IMREAD_UNCHANGED preserva o 4º canal (Alpha) de PNGs transparentes
            img = cv2.imdecode(file_bytes, cv2.IMREAD_UNCHANGED)
            return img
    except Exception as e:
        print(f"[Aviso] Falha ao ler imagem '{path}': {e}")
        return None


class SubjectTracker:
    """
    Rastreador Inteligente do Personagem Principal (Auto-Reframe).
    Identifica onde o personagem/ação está localizado na cena (através de saliência visual,
    bordas de detalhe e movimento) e calcula um centro suavizado para enquadramento perfeito em 9:16.
    """
    def __init__(self, smoothing: float = 0.85):
        self.smoothing = smoothing
        self.current_cx: Optional[float] = None
        self.current_cy: Optional[float] = None
        self.prev_small_gray: Optional[np.ndarray] = None

    def reset(self):
        self.current_cx = None
        self.current_cy = None
        self.prev_small_gray = None

    def update(self, frame: np.ndarray) -> Tuple[int, int]:
        h, w = frame.shape[:2]
        # Redução para análise em tempo real (180p de altura)
        small_h = 180
        small_w = max(10, int(small_h * (w / float(h))))
        small = cv2.resize(frame, (small_w, small_h), interpolation=cv2.INTER_LINEAR)
        gray = cv2.cvtColor(small[:, :, :3], cv2.COLOR_BGR2GRAY) if small.shape[2] >= 3 else small

        # 1. Energia de detalhes/bordas do personagem (Gradiente Sobel)
        gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
        edge_energy = cv2.magnitude(gx, gy)

        # 2. Movimento relativo (quando o personagem se move na cena)
        motion_energy = np.zeros_like(edge_energy)
        if self.prev_small_gray is not None and self.prev_small_gray.shape == gray.shape:
            motion_energy = cv2.absdiff(gray, self.prev_small_gray).astype(np.float32) * 2.2
        self.prev_small_gray = gray

        # 3. Priorização suave da região central (personagens raramente estão no extremo canto)
        y_grid, x_grid = np.mgrid[0:small_h, 0:small_w]
        norm_x = (x_grid - small_w / 2.0) / (small_w / 2.0)
        norm_y = (y_grid - small_h / 2.0) / (small_h / 2.0)
        center_bias = np.exp(-1.2 * (norm_x**2 + norm_y**2))

        # Mapa de Saliência Integrado
        saliency = (edge_energy + motion_energy) * center_bias
        total_saliency = saliency.sum()

        if total_saliency > 1e-4:
            raw_cx = float((x_grid * saliency).sum() / total_saliency) * (w / float(small_w))
            raw_cy = float((y_grid * saliency).sum() / total_saliency) * (h / float(small_h))
        else:
            raw_cx, raw_cy = w / 2.0, h / 2.0

        # Suavização temporal (câmera cinematográfica sem tremeliques)
        if self.current_cx is None:
            self.current_cx = raw_cx
            self.current_cy = raw_cy
        else:
            self.current_cx = self.smoothing * self.current_cx + (1.0 - self.smoothing) * raw_cx
            self.current_cy = self.smoothing * self.current_cy + (1.0 - self.smoothing) * raw_cy

        return int(round(self.current_cx)), int(round(self.current_cy))


class MediaItem:
    def __init__(self, path: str, is_video: bool):
        self.path = os.path.abspath(path)
        self.is_video = is_video
        self.duration: float = 0.0
        self.fps: float = 30.0
        self.width: int = 0
        self.height: int = 0
        self.motion_segments: List[Tuple[float, float, float]] = []
        self.protagonist_scenes: List[Dict[str, Any]] = []

        # Imagens
        self.raw_data: Optional[np.ndarray] = None
        self.image_data: Optional[np.ndarray] = None # BGR (3 canais)
        self.alpha_mask: Optional[np.ndarray] = None # Alfa (1 canal) se transparente
        self.is_transparent: bool = False

        self._probe()

    def _probe(self):
        if self.is_video:
            cap = cv2.VideoCapture(self.path)
            if cap.isOpened():
                self.fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
                frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
                self.width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1920)
                self.height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1080)
                self.duration = float(frame_count / self.fps) if self.fps > 0 else 0.0
                cap.release()
        else:
            img = safe_read_image(self.path)
            if img is not None:
                self.height, self.width = img.shape[:2]
                self.raw_data = img
                self.duration = 9999.0

                # Detecta se é um PNG com fundo transparente (Cutout / Render)
                if img.ndim == 3 and img.shape[2] == 4:
                    alpha = img[:, :, 3]
                    # Se houver pixels transparentes (< 240)
                    if np.any(alpha < 240):
                        self.is_transparent = True
                        self.alpha_mask = alpha
                        self.image_data = img[:, :, :3] # BGR
                    else:
                        self.image_data = img[:, :, :3]
                else:
                    self.image_data = img


class MediaProcessor:
    VIDEO_EXTENSIONS = {'.mp4', '.mkv', '.avi', '.mov', '.webm', '.flv', '.wmv', '.m4v'}
    IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff', '.jfif'}

    def __init__(self, config: BeatSyncConfig):
        self.config = config
        self.target_w, self.target_h = config.aspect_ratio.resolution
        self.videos: List[MediaItem] = []
        self.transparent_pngs: List[MediaItem] = [] # Cutouts de personagens
        self.background_images: List[MediaItem] = [] # Imagens opacas / cenários
        self.subject_tracker = SubjectTracker(smoothing=config.tracking_smoothness)

    @property
    def images(self) -> List[MediaItem]:
        return self.transparent_pngs + self.background_images

    def load_media(self, inputs: List[str], image_inputs: Optional[List[str]] = None) -> Tuple[int, int]:
        self.videos.clear()
        self.transparent_pngs.clear()
        self.background_images.clear()

        all_video_files = []
        all_image_files = []

        def collect_files(sources: List[str]):
            v_collected, i_collected = [], []
            for s in sources:
                if not s:
                    continue
                if os.path.isdir(s):
                    for root, _, files in os.walk(s):
                        for f in files:
                            full_p = os.path.join(root, f)
                            ext = os.path.splitext(f)[1].lower()
                            if ext in self.VIDEO_EXTENSIONS:
                                v_collected.append(full_p)
                            elif ext in self.IMAGE_EXTENSIONS:
                                i_collected.append(full_p)
                elif os.path.isfile(s):
                    ext = os.path.splitext(s)[1].lower()
                    if ext in self.VIDEO_EXTENSIONS:
                        v_collected.append(s)
                    elif ext in self.IMAGE_EXTENSIONS:
                        i_collected.append(s)
            return v_collected, i_collected

        if image_inputs:
            v_files, _ = collect_files(inputs)
            _, i_files = collect_files(image_inputs)
            all_video_files.extend(v_files)
            all_image_files.extend(i_files)
        else:
            v_files, i_files = collect_files(inputs)
            all_video_files.extend(v_files)
            all_image_files.extend(i_files)

        all_video_files = list(dict.fromkeys(all_video_files))
        all_image_files = list(dict.fromkeys(all_image_files))

        for v_path in all_video_files:
            item = MediaItem(v_path, is_video=True)
            if item.duration > 0.1:
                self.videos.append(item)

        for i_path in all_image_files:
            item = MediaItem(i_path, is_video=False)
            if item.image_data is not None:
                if item.is_transparent:
                    self.transparent_pngs.append(item)
                else:
                    self.background_images.append(item)

        print(f"[MediaProcessor] Mídias: {len(self.videos)} vídeos, "
              f"{len(self.transparent_pngs)} PNGs transparentes (Personagens) e "
              f"{len(self.background_images)} fotos de fundo.")
        return len(self.videos), (len(self.transparent_pngs) + len(self.background_images))

    def analyze_motion_for_videos(self, max_samples: int = 120):
        for v in self.videos:
            cap = cv2.VideoCapture(v.path)
            if not cap.isOpened():
                continue

            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            if total_frames < 30:
                cap.release()
                continue

            step = max(5, total_frames // max_samples)
            prev_gray = None
            scores = []

            for f_idx in range(0, total_frames, step):
                cap.set(cv2.CAP_PROP_POS_FRAMES, f_idx)
                ret, frame = cap.read()
                if not ret or frame is None:
                    break
                small = cv2.resize(frame, (160, 90))
                gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
                if prev_gray is not None:
                    diff = cv2.absdiff(gray, prev_gray)
                    scores.append((f_idx / v.fps, float(np.mean(diff))))
                prev_gray = gray

            cap.release()

            if scores:
                window_size = 5
                v.motion_segments = []
                for i in range(0, len(scores) - window_size, 3):
                    sub = scores[i:i + window_size]
                    avg_score = sum(s[1] for s in sub) / len(sub)
                    v.motion_segments.append((sub[0][0], sub[-1][0], avg_score))

                v.motion_segments.sort(key=lambda x: x[2], reverse=True)

    def fit_frame(self, frame: np.ndarray, fill_mode: Optional[str] = None,
                  subject_center: Optional[Tuple[int, int]] = None) -> np.ndarray:
        """
        Ajusta a proporção da tela (ex: para 9:16 vertical) com foco inteligente no personagem.
        Em vez de cortar o centro às cegas, centraliza o corte no ponto (cx, cy) onde o personagem está.
        """
        mode = fill_mode or self.config.fill_mode
        h, w = frame.shape[:2]
        tw, th = self.target_w, self.target_h

        if mode == "cover":
            scale = max(tw / float(w), th / float(h))
            nw, nh = int(round(w * scale)), int(round(h * scale))
            resized = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_LINEAR)

            # Se temos o centro do personagem identificado
            if subject_center is not None and self.config.smart_subject_focus:
                scx, scy = subject_center
                # Converte para a escala ampliada
                scaled_scx = scx * scale
                scaled_scy = scy * scale

                # Centraliza a janela de corte no personagem
                x1 = int(round(scaled_scx - tw / 2.0))
                y1 = int(round(scaled_scy - th / 2.0))

                # Clampa para não sair dos limites da imagem ampliada
                x1 = max(0, min(nw - tw, x1))
                y1 = max(0, min(nh - th, y1))
            else:
                x1 = max(0, (nw - tw) // 2)
                y1 = max(0, (nh - th) // 2)

            return resized[y1:y1 + th, x1:x1 + tw]

        else: # "blur_fill"
            # Background borrado com desfoque gaussiano estilizado
            bg_scale = max(tw / float(w), th / float(h))
            bg_w, bg_h = int(round(w * bg_scale)), int(round(h * bg_scale))
            bg = cv2.resize(frame, (bg_w, bg_h), interpolation=cv2.INTER_LINEAR)
            bg_x = max(0, (bg_w - tw) // 2)
            bg_y = max(0, (bg_h - th) // 2)
            bg_cropped = bg[bg_y:bg_y + th, bg_x:bg_x + tw]
            bg_blurred = cv2.GaussianBlur(bg_cropped, (41, 41), 0)
            bg_final = cv2.convertScaleAbs(bg_blurred, alpha=0.55, beta=0)

            # Foreground centralizado nítido
            fg_scale = min(tw / float(w), th / float(h))
            fg_w, fg_h = int(round(w * fg_scale)), int(round(h * fg_scale))
            fg = cv2.resize(frame, (fg_w, fg_h), interpolation=cv2.INTER_LINEAR)

            fg_x = (tw - fg_w) // 2
            fg_y = (th - fg_h) // 2
            bg_final[fg_y:fg_y + fg_h, fg_x:fg_x + fg_w] = fg
            return bg_final
