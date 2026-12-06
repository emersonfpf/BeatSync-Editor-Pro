"""
BeatSync Editor - Motor de Efeitos Visuais Sincronizados
Implementa:
- Color Grading Cinematográfico (Cyberpunk Neon, Film Grain 35mm, Manga Noir no Drop, Vibrante)
- Transições Dinâmicas de Corte (Zoom Spin, Whip Pan Direcional, Glitch Slice)
- Marca d'Água (Watermark) e Tipografia Animada na Abertura (Intro Title)
- Efeitos de Abertura (Intro) e Encerramento (Outro) com Blur-In / Blur-Out
- Overlay de Personagem PNG Transparente com Tempo Limitado e Fade-Out Suave
- Foco e Rastreamento do Personagem Principal
- RGB Split / Aberração Cromática no Drop
- Micro-zoom / Punch-in com decaimento suave
- Camera Shake direcional e oscilação amortecida
- Efeitos de Iluminação: Glow de Exposição Cinematográfica e Flashes
"""

from typing import List, Optional
import cv2
import numpy as np

from .config import BeatSyncConfig, FlashStyle, IntroEffect, OutroEffect, TransitionType, ColorGradeStyle


class VisualEffectsEngine:
    def __init__(self, config: BeatSyncConfig):
        self.config = config
        self.target_w, self.target_h = config.aspect_ratio.resolution
        self.white_layer = np.full((self.target_h, self.target_w, 3), 255, dtype=np.uint8)

        # 1. Pré-computa máscara de vinheta radial suave
        h, w = self.target_h, self.target_w
        Y, X = np.ogrid[:h, :w]
        cx, cy = w / 2.0, h / 2.0
        dist_sq = ((X - cx) / (w * 0.62))**2 + ((Y - cy) / (h * 0.62))**2
        self.vignette_mask = np.clip(1.0 - dist_sq * 0.45, 0.48, 1.0).astype(np.float32)

        # 2. Pré-computa textura de grão de filme 35mm (rápido e estático com ruído suave)
        self.grain_pattern = np.random.normal(0, int(config.film_grain_intensity * 120), (h, w)).astype(np.int16)

        # 3. Pré-computa LUT de contraste Cyberpunk (S-Curve)
        self.cyberpunk_lut = np.clip(128.0 + 128.0 * np.tanh((np.arange(256) - 128) / 68.0), 0, 255).astype(np.uint8)

    def apply_color_grading(self, frame: np.ndarray, is_drop_peak: bool = False) -> np.ndarray:
        """
        Aplica filtros de cor cinematográficos, vinheta e textura de filme.
        """
        style = self.config.color_grade

        # Modo Manga Noir no ápice do drop (P&B dramático de alto contraste)
        if self.config.manga_impact_drop and is_drop_peak:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # Threshold adaptativo de mangá com pretos fortes
            manga = cv2.equalizeHist(gray)
            return cv2.cvtColor(manga, cv2.COLOR_GRAY2BGR)

        if style == ColorGradeStyle.CYBERPUNK:
            # Aplica curva S de contraste
            frame = cv2.LUT(frame, self.cyberpunk_lut)
            # Realça azul/ciano nos tons escuros e magenta/vermelho nos claros
            b, g, r = cv2.split(frame)
            b = cv2.add(b, 10)
            r = cv2.add(r, 6)
            frame = cv2.merge([b, g, r])

        elif style == ColorGradeStyle.VIBRANT:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)
            hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.25, 0, 255) # Saturação +25%
            frame = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

        elif style == ColorGradeStyle.FILM_GRAIN:
            f_int = frame.astype(np.int16)
            for c in range(3):
                f_int[:, :, c] += self.grain_pattern
            frame = np.clip(f_int, 0, 255).astype(np.uint8)

        # Vinheta cinematográfica nas bordas
        if self.config.vignette_enabled:
            frame = (frame.astype(np.float32) * self.vignette_mask[:, :, np.newaxis]).astype(np.uint8)

        return frame

    def apply_cut_transition(self, curr_frame: np.ndarray, prev_frame: Optional[np.ndarray],
                             trans_type: TransitionType, progress: float,
                             direction: int = 1) -> np.ndarray:
        """
        Aplica transições dinâmicas de corte (Zoom Spin, Whip Pan, Glitch).
        progress vai de 0.0 (início do corte) a 1.0 (fim da transição, ~3-4 frames).
        """
        if progress >= 1.0 or prev_frame is None or trans_type == TransitionType.NONE:
            return curr_frame

        h, w = curr_frame.shape[:2]
        cx, cy = w / 2.0, h / 2.0
        inv_p = 1.0 - progress

        if trans_type == TransitionType.RANDOM:
            # Seleciona estilo baseado na direção
            styles = [TransitionType.ZOOM_SPIN, TransitionType.WHIP_PAN, TransitionType.GLITCH]
            trans_type = styles[abs(direction) % len(styles)]

        if trans_type == TransitionType.ZOOM_SPIN:
            # Rotação rápida com zoom push
            angle = float(direction * 18.0 * inv_p)
            scale = 1.0 + float(0.18 * inv_p)
            M = cv2.getRotationMatrix2D((cx, cy), angle, scale)
            return cv2.warpAffine(curr_frame, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

        elif trans_type == TransitionType.WHIP_PAN:
            # Chicotada horizontal com desfoque de movimento
            dx = int(direction * w * 0.40 * inv_p)
            M = np.float32([[1, 0, dx], [0, 1, 0]])
            panned = cv2.warpAffine(curr_frame, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            # Blur horizontal
            ksize = max(1, int(15 * inv_p)) | 1
            if ksize > 1:
                panned = cv2.blur(panned, (ksize, 1))
            return panned

        elif trans_type == TransitionType.GLITCH:
            # Glitch cromático com corte de tiras horizontais
            glitched = curr_frame.copy()
            b, g, r = cv2.split(glitched)
            shift = int(14 * inv_p)
            if shift > 0:
                r = np.roll(r, shift, axis=1)
                b = np.roll(b, -shift, axis=1)
            # Desloca 2 tiras aleatórias
            y1 = int(h * 0.35)
            y2 = int(h * 0.50)
            slice_shift = int(25 * inv_p * direction)
            r[y1:y2] = np.roll(r[y1:y2], slice_shift, axis=1)
            return cv2.merge([b, g, r])

        return curr_frame

    def apply_watermark_and_title(self, frame: np.ndarray, current_time: float,
                                  intro_duration: float) -> np.ndarray:
        """
        Renderiza a marca d'água do criador (@seunome) e o título da intro.
        """
        h, w = frame.shape[:2]

        # 1. Marca d'Água (Watermark no rodapé direito)
        if self.config.watermark_text:
            text = self.config.watermark_text.strip()
            font = cv2.FONT_HERSHEY_DUPLEX
            scale = 0.65
            thickness = 1
            (tw_t, th_t), baseline = cv2.getTextSize(text, font, scale, thickness)

            margin_x = 24
            margin_y = 28
            px = w - tw_t - margin_x
            py = h - margin_y

            # Badge / Pílula semitransparente escura atrás do texto
            pad = 8
            bx1, by1 = px - pad, py - th_t - pad
            bx2, by2 = px + tw_t + pad, py + pad

            if 0 <= bx1 and bx2 <= w and 0 <= by1 and by2 <= h:
                overlay = frame.copy()
                cv2.rectangle(overlay, (bx1, by1), (bx2, by2), (10, 10, 15), -1)
                # Texto com brilho suave
                cv2.putText(overlay, text, (px, py), font, scale, (255, 255, 255), thickness, cv2.LINE_AA)
                alpha = self.config.watermark_opacity
                frame = cv2.addWeighted(overlay, alpha, frame, 1.0 - alpha, 0)

        # 2. Título de Abertura (Intro Title animado)
        if self.config.intro_title and current_time < intro_duration:
            p = max(0.0, min(1.0, current_time / float(intro_duration)))
            # Fade out nos últimos 30% da intro
            title_alpha = 1.0 if p < 0.70 else max(0.0, (1.0 - p) / 0.30)

            if title_alpha > 0.05:
                title = self.config.intro_title.strip()
                font = cv2.FONT_HERSHEY_DUPLEX
                t_scale = 1.6 + 0.15 * (1.0 - p) # Leve zoom drift
                thickness = 3
                (tw_title, th_title), _ = cv2.getTextSize(title, font, t_scale, thickness)

                cx_t = (w - tw_title) // 2
                cy_t = int(h * 0.42)

                overlay = frame.copy()
                # Sombra preta
                cv2.putText(overlay, title, (cx_t + 3, cy_t + 3), font, t_scale, (0, 0, 0), thickness + 2, cv2.LINE_AA)
                # Texto branco neon
                cv2.putText(overlay, title, (cx_t, cy_t), font, t_scale, (255, 255, 255), thickness, cv2.LINE_AA)
                frame = cv2.addWeighted(overlay, title_alpha, frame, 1.0 - title_alpha, 0)

        return frame

    def apply_beat_effects(self, frame: np.ndarray, current_time: float,
                           beat_timestamps: List[float], drop_timestamps: List[float],
                           fps: int, is_image: bool = False,
                           segment_progress: float = 0.0) -> np.ndarray:
        h, w = frame.shape[:2]
        cx, cy = w / 2.0, h / 2.0

        last_beat = self._find_last_event(beat_timestamps, current_time)
        last_drop = self._find_last_event(drop_timestamps, current_time)

        delta_beat = (current_time - last_beat) if last_beat is not None else 999.0
        delta_drop = (current_time - last_drop) if last_drop is not None else 999.0

        # 1. Movimento Ken Burns contínuo em Imagens de Fundo
        zoom_factor = 1.0
        if is_image and self.config.ken_burns_enabled:
            zoom_factor += segment_progress * self.config.ken_burns_scale

        # 2. Punch-in / Micro-zoom na Batida ("Batendo")
        if self.config.beat_zoom_enabled and delta_beat < self.config.zoom_decay_time:
            decay = np.exp(-delta_beat * (4.0 / max(0.01, self.config.zoom_decay_time)))
            zoom_factor += (self.config.max_zoom - 1.0) * decay

        # 3. Transição Whip / Speed-Ramp no início/fim de corte
        if self.config.speed_ramp_transitions:
            if segment_progress < 0.10:
                zoom_factor += 0.08 * (1.0 - segment_progress / 0.10)
            elif segment_progress > 0.90:
                zoom_factor += 0.08 * ((segment_progress - 0.90) / 0.10)

        # 4. Camera Shake na Batida (Recoil e Tremor)
        dx, dy = 0.0, 0.0
        if self.config.shake_enabled and delta_beat < self.config.shake_decay_time:
            shake_decay = np.exp(-delta_beat * (4.0 / max(0.01, self.config.shake_decay_time)))
            freq = 18.0 * 2.0 * np.pi
            dx = self.config.shake_intensity * np.sin(freq * delta_beat) * shake_decay
            dy = self.config.shake_intensity * np.cos(freq * delta_beat * 1.25) * shake_decay

        # Aplica transformação de Zoom e Tremor
        if abs(zoom_factor - 1.0) > 0.001 or abs(dx) > 0.1 or abs(dy) > 0.1:
            M = cv2.getRotationMatrix2D((cx, cy), 0, zoom_factor)
            M[0, 2] += dx
            M[1, 2] += dy
            frame = cv2.warpAffine(frame, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

        # 5. RGB Split / Aberração Cromática no Drop
        if self.config.rgb_split_enabled and delta_drop < 0.28:
            split_decay = np.exp(-delta_drop * 10.0)
            shift = int(round(self.config.rgb_split_intensity * split_decay))
            if shift > 1:
                b, g, r = cv2.split(frame)
                r_shifted = np.roll(r, shift, axis=1)
                b_shifted = np.roll(b, -shift, axis=1)
                frame = cv2.merge([b_shifted, g, r_shifted])

        # 6. Efeitos de Luz e Flashes Cinematográficos
        is_drop_peak = False
        if self.config.flash_enabled:
            ref_delta = delta_drop if self.config.flash_on_drops_only else min(delta_beat, delta_drop)
            frame_offset = int(round(ref_delta * fps))

            if 0 <= frame_offset < self.config.flash_duration_frames:
                alpha = self.config.flash_opacity * (1.0 - (frame_offset / float(self.config.flash_duration_frames)))
                is_drop_peak = (ref_delta == delta_drop) and (frame_offset == 0)

                if is_drop_peak and self.config.impact_invert_frames:
                    frame = 255 - frame
                elif alpha > 0.02:
                    style = self.config.flash_style
                    if style == FlashStyle.GLOW:
                        gain = 1.0 + (alpha * 0.75)
                        bias = int(40 * alpha)
                        frame = cv2.convertScaleAbs(frame, alpha=gain, beta=bias)
                    elif style == FlashStyle.WHITE:
                        soft_alpha = min(0.45, alpha)
                        frame = cv2.addWeighted(frame, 1.0 - soft_alpha, self.white_layer, soft_alpha, 0)
                    elif style == FlashStyle.BLACK:
                        factor = max(0.1, 1.0 - (alpha * 0.85))
                        frame = cv2.convertScaleAbs(frame, alpha=factor, beta=0)
                    elif style == FlashStyle.INVERT:
                        frame = cv2.addWeighted(frame, 1.0 - alpha, 255 - frame, alpha, 0)

        # 7. Color Grading e Filtros Visuais
        frame = self.apply_color_grading(frame, is_drop_peak=is_drop_peak)

        return frame

    def apply_character_overlay(self, frame: np.ndarray, overlay_item,
                                current_time: float, beat_timestamps: List[float],
                                seg_start_time: float, seg_duration: float) -> np.ndarray:
        if overlay_item is None or not overlay_item.is_transparent or overlay_item.alpha_mask is None:
            return frame

        entry_t = current_time - seg_start_time
        max_dur = self.config.overlay_max_duration

        if entry_t >= max_dur:
            return frame

        fade_multiplier = 1.0
        if self.config.overlay_fade_out:
            fade_window = 0.25
            if entry_t > (max_dur - fade_window):
                fade_multiplier = max(0.0, (max_dur - entry_t) / float(fade_window))

        if fade_multiplier <= 0.01:
            return frame

        th, tw = frame.shape[:2]
        char_bgr = overlay_item.image_data
        char_alpha = overlay_item.alpha_mask
        ch, cw = char_bgr.shape[:2]

        target_char_h = int(th * 0.72)
        base_scale = target_char_h / float(ch)

        pop_scale = 1.0
        if self.config.overlay_pop_in_animation and entry_t < 0.22:
            progress = max(0.0, entry_t / 0.22)
            pop_scale = 1.0 + 0.20 * (1.0 - progress) * np.cos(progress * np.pi)

        last_beat = self._find_last_event(beat_timestamps, current_time)
        delta_beat = (current_time - last_beat) if last_beat is not None else 999.0
        bounce_scale = 0.0
        if self.config.overlay_beat_bounce and delta_beat < self.config.zoom_decay_time:
            b_decay = np.exp(-delta_beat * (4.0 / max(0.01, self.config.zoom_decay_time)))
            bounce_scale = 0.10 * b_decay

        total_scale = base_scale * (pop_scale + bounce_scale)
        scaled_w = int(round(cw * total_scale))
        scaled_h = int(round(ch * total_scale))

        if scaled_w <= 0 or scaled_h <= 0:
            return frame

        resized_bgr = cv2.resize(char_bgr, (scaled_w, scaled_h), interpolation=cv2.INTER_LINEAR)
        resized_alpha = cv2.resize(char_alpha, (scaled_w, scaled_h), interpolation=cv2.INTER_LINEAR)

        px = (tw - scaled_w) // 2
        py = th - scaled_h - int(th * 0.03)

        x1_frame = max(0, px)
        y1_frame = max(0, py)
        x2_frame = min(tw, px + scaled_w)
        y2_frame = min(th, py + scaled_h)

        crop_w = x2_frame - x1_frame
        crop_h = y2_frame - y1_frame

        if crop_w <= 0 or crop_h <= 0:
            return frame

        x1_char = x1_frame - px
        y1_char = y1_frame - py
        x2_char = x1_char + crop_w
        y2_char = y1_char + crop_h

        char_crop_bgr = resized_bgr[y1_char:y2_char, x1_char:x2_char]
        char_crop_alpha = resized_alpha[y1_char:y2_char, x1_char:x2_char]

        if self.config.overlay_glow_aura:
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
            dilated_alpha = cv2.dilate(char_crop_alpha, kernel, iterations=2)
            aura_mask = cv2.GaussianBlur(dilated_alpha, (21, 21), 0)
            aura_edge = np.clip(aura_mask.astype(np.int16) - char_crop_alpha.astype(np.int16), 0, 255).astype(np.uint8)

            aura_color = np.array(self.config.overlay_aura_color, dtype=np.uint8)
            aura_norm = (aura_edge.astype(np.float32) / 255.0) * (0.60 * fade_multiplier)

            bg_slice = frame[y1_frame:y2_frame, x1_frame:x2_frame].astype(np.float32)
            for c in range(3):
                bg_slice[:, :, c] = bg_slice[:, :, c] * (1.0 - aura_norm) + aura_color[c] * aura_norm
            frame[y1_frame:y2_frame, x1_frame:x2_frame] = np.clip(bg_slice, 0, 255).astype(np.uint8)

        norm_alpha = (char_crop_alpha.astype(np.float32) / 255.0) * fade_multiplier
        norm_alpha_3d = np.repeat(norm_alpha[:, :, np.newaxis], 3, axis=2)

        roi = frame[y1_frame:y2_frame, x1_frame:x2_frame].astype(np.float32)
        composite = char_crop_bgr.astype(np.float32) * norm_alpha_3d + roi * (1.0 - norm_alpha_3d)

        frame[y1_frame:y2_frame, x1_frame:x2_frame] = np.clip(composite, 0, 255).astype(np.uint8)
        return frame

    def apply_intro_effect(self, frame: np.ndarray, current_time: float) -> np.ndarray:
        dur = self.config.intro_duration
        if current_time >= dur or self.config.intro_effect == IntroEffect.NONE:
            return frame

        p = max(0.0, min(1.0, current_time / float(dur)))
        h, w = frame.shape[:2]
        effect = self.config.intro_effect

        if effect == IntroEffect.FADE_BLUR:
            inv_p = 1.0 - p
            k = max(1, int(inv_p * 35)) | 1
            if k > 1:
                frame = cv2.GaussianBlur(frame, (k, k), 0)
            brightness = 0.15 + (0.85 * p)
            frame = np.clip(frame.astype(np.float32) * brightness, 0, 255).astype(np.uint8)

        elif effect == IntroEffect.FADE_BLACK:
            frame = np.clip(frame.astype(np.float32) * p, 0, 255).astype(np.uint8)

        elif effect == IntroEffect.CINEMATIC_BARS:
            hbar = int((1.0 - p) * (h / 2.0))
            if hbar > 0:
                frame[:hbar] = 0
                frame[h - hbar:] = 0

        return frame

    def apply_outro_effect(self, frame: np.ndarray, current_time: float, total_duration: float) -> np.ndarray:
        dur = self.config.outro_duration
        start_outro = max(0.0, total_duration - dur)
        if current_time < start_outro or self.config.outro_effect == OutroEffect.NONE:
            return frame

        p = max(0.0, min(1.0, (current_time - start_outro) / float(dur)))
        h, w = frame.shape[:2]
        effect = self.config.outro_effect

        if effect == OutroEffect.FADE_BLUR:
            k = max(1, int(p * 35)) | 1
            if k > 1:
                frame = cv2.GaussianBlur(frame, (k, k), 0)
            brightness = max(0.0, 1.0 - p)
            frame = np.clip(frame.astype(np.float32) * brightness, 0, 255).astype(np.uint8)

        elif effect == OutroEffect.FADE_BLACK:
            brightness = max(0.0, 1.0 - p)
            frame = np.clip(frame.astype(np.float32) * brightness, 0, 255).astype(np.uint8)

        elif effect == OutroEffect.CINEMATIC_BARS:
            hbar = int(p * (h / 2.0))
            if hbar > 0:
                frame[:hbar] = 0
                frame[h - hbar:] = 0

        return frame

    @staticmethod
    def _find_last_event(events: List[float], current_time: float) -> Optional[float]:
        if not events:
            return None
        idx = np.searchsorted(events, current_time, side='right') - 1
        if idx >= 0:
            return events[idx]
        return None
