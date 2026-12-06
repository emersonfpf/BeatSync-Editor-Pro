"""
BeatSync Editor - Motor de Montagem e Renderização de Vídeo
Implementa:
- Aceleração por Hardware via GPU NVIDIA (NVENC) com fallback automático para CPU
- Speed Ramping / Velocity Flow (Slow-Motion no impacto das batidas)
- Transições Dinâmicas de Corte (Zoom Spin, Whip Pan, Glitch)
- Color Grading, Vinheta e Filtros Estilizados
- Marca d'Água (Watermark) e Tipografia Animada na Abertura (Intro Title)
- Efeitos de Abertura (Intro) e Encerramento (Outro) com fade de áudio e vídeo
- Overlays pontuais de personagens PNG e Foco Inteligente (Auto-Reframe)
"""

import os
import sys
import time
import subprocess
import random
from typing import List, Optional, Callable, Dict, Any
import cv2
import numpy as np
import imageio_ffmpeg

from .config import (
    BeatSyncConfig,
    MediaOrder,
    ImageUsageMode
)
from .audio_analyzer import AudioBeatAnalyzer, AudioAnalysisResult
from .media_processor import MediaProcessor, MediaItem, safe_read_image
from .visual_effects import VisualEffectsEngine
from .protagonist_detector import ProtagonistDetector


def is_nvenc_supported() -> bool:
    """Verifica se a GPU NVIDIA e o encoder h264_nvenc estão operacionais."""
    try:
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        # Resolução mínima compatível com NVENC (>= 256x256)
        cmd = [exe, '-y', '-f', 'lavfi', '-i', 'nullsrc=s=640x360:d=0.05', '-c:v', 'h264_nvenc', '-f', 'null', '-']
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=4)
        return res.returncode == 0
    except Exception:
        return False


class VideoEngine:
    def __init__(self, config: BeatSyncConfig):
        self.config = config
        self.audio_analyzer = AudioBeatAnalyzer(config)
        self.media_processor = MediaProcessor(config)
        self.effects_engine = VisualEffectsEngine(config)
        self.has_nvenc = is_nvenc_supported()

    def generate_montage(self, audio_path: str, media_inputs: List[str],
                         image_inputs: Optional[List[str]] = None,
                         output_path: Optional[str] = None,
                         progress_callback: Optional[Callable[[float, int, int, float, float], None]] = None,
                         status_callback: Optional[Callable[[str], None]] = None) -> str:
        if output_path:
            self.config.output_path = output_path

        # 1. Carregamento de Mídias
        if status_callback:
            status_callback("Carregando arquivos de vídeo e imagem...")
        num_vids, num_imgs = self.media_processor.load_media(media_inputs, image_inputs=image_inputs)
        if num_vids == 0 and num_imgs == 0:
            raise ValueError("Nenhum arquivo de vídeo ou imagem válido encontrado.")

        # 2. Análise de Movimento nos Vídeos
        if num_vids > 0 and self.config.media_order == MediaOrder.MOTION_FIRST:
            if status_callback:
                status_callback("Analisando movimento nos vídeos...")
            print("[BeatSync] Analisando trechos de ação nos vídeos...")
            self.media_processor.analyze_motion_for_videos()

        # 3. Análise e Reconhecimento do Protagonista nos Vídeos
        if self.config.protagonist_detection_enabled and len(self.media_processor.videos) > 0:
            if status_callback:
                status_callback("Identificando perfil do protagonista...")
            print("[BeatSync] Escaneando vídeos para reconhecer o Protagonista...")
            detector = ProtagonistDetector()
            profile = None

            # Prioridade 1: Imagem de referência fornecida explicitamente
            if self.config.protagonist_ref_image_path and os.path.exists(self.config.protagonist_ref_image_path):
                ref_img = safe_read_image(self.config.protagonist_ref_image_path)
                if ref_img is not None:
                    is_trans = ref_img.ndim == 3 and ref_img.shape[2] == 4 and np.any(ref_img[:, :, 3] < 240)
                    alpha = ref_img[:, :, 3] if is_trans else None
                    profile = detector.extract_profile_from_image(ref_img, is_transparent=is_trans, alpha_mask=alpha, name="Protagonista Referência")
                    print(f"[BeatSync] Perfil do protagonista criado a partir de: {os.path.basename(self.config.protagonist_ref_image_path)}")

            # Prioridade 2: Modo PROTAGONIST_REF_ONLY com imagem carregada
            elif self.config.image_usage_mode == ImageUsageMode.PROTAGONIST_REF_ONLY and self.media_processor.images:
                first_img_item = self.media_processor.images[0]
                profile = detector.extract_profile_from_image(
                    first_img_item.raw_data,
                    is_transparent=first_img_item.is_transparent,
                    alpha_mask=first_img_item.alpha_mask,
                    name=os.path.basename(first_img_item.path)
                )
                print(f"[BeatSync] Perfil do protagonista carregado da imagem: {os.path.basename(first_img_item.path)}")

            # Prioridade 3: Detecção Automática Não-Supervisionada (quem mais se repete nos vídeos)
            if profile is None:
                video_paths = [v.path for v in self.media_processor.videos]
                profile = detector.auto_detect_protagonist_profile(video_paths)

            # Se temos o perfil do protagonista, mapeia as melhores cenas de cada vídeo de forma ultra-rápida
            if profile is not None:
                total_vids = len(self.media_processor.videos)
                for v_idx, v_item in enumerate(self.media_processor.videos):
                    if status_callback:
                        status_callback(f"Buscando cenas do protagonista ({v_idx+1}/{total_vids}): {os.path.basename(v_item.path)}...")
                    scenes = detector.scan_video_protagonist_scenes(v_item.path, profile, max_samples=25)
                    valid_scenes = [s for s in scenes if s['combined_score'] >= self.config.protagonist_min_match]
                    valid_scenes.sort(key=lambda s: s['combined_score'], reverse=True)
                    v_item.protagonist_scenes = valid_scenes
                
                total_protag_scenes = sum(len(v.protagonist_scenes) for v in self.media_processor.videos)
                print(f"[BeatSync] Cenas do protagonista identificadas: {total_protag_scenes} trechos com alta relevância.")

        # 4. Análise de Áudio e Batidas
        if status_callback:
            status_callback(f"Analisando batidas e ritmo musical: {os.path.basename(audio_path)}...")
        print(f"[BeatSync] Analisando áudio: {os.path.basename(audio_path)}...")
        audio_res = self.audio_analyzer.analyze(audio_path)
        print(f"[BeatSync] Duração: {audio_res.duration:.2f}s | BPM: {audio_res.bpm:.1f} | "
              f"Batidas: {len(audio_res.beat_timestamps)} | Cortes: {len(audio_res.cut_segments)}")

        # 5. Planejamento da Timeline com Overlays Pontuais
        if status_callback:
            status_callback("Sincronizando cortes da timeline com as batidas...")
        timeline_plan = self._schedule_media_timeline(audio_res)

        # 6. Renderização Direta via FFmpeg Pipe com GPU/CPU
        final_video = self._render_timeline(audio_path, audio_res, timeline_plan, progress_callback)
        return final_video

    def _schedule_media_timeline(self, audio_res: AudioAnalysisResult) -> List[Dict[str, Any]]:
        plan = []
        videos = self.media_processor.videos
        trans_pngs = self.media_processor.transparent_pngs
        all_images = self.media_processor.images
        cut_segments = audio_res.cut_segments
        drop_times = set(np.round(audio_res.drop_timestamps, 2))

        mode = self.config.image_usage_mode
        # Se não há vídeos, força o uso de imagens como cenas
        if not videos:
            mode = ImageUsageMode.STORY_SCENES

        # Preparação de cortes de imagem (STORY_SCENES) com inteligência anti-repetição
        # Determina em quais índices de corte as imagens entrarão (espaçadas e limitadas)
        image_cut_indices = set()
        if mode == ImageUsageMode.STORY_SCENES and all_images and videos:
            total_cuts = len(cut_segments)
            max_img_count = min(len(all_images), self.config.max_image_scenes)
            if max_img_count > 0:
                step = max(5, total_cuts // (max_img_count + 1))
                for i in range(1, max_img_count + 1):
                    target_idx = min(total_cuts - 2, i * step)
                    image_cut_indices.add(target_idx)

        # Rastreia tempos de corte já utilizados para cada vídeo para evitar repetições
        video_used_times: Dict[str, List[float]] = {v.path: [] for v in videos}

        v_idx = 0
        img_idx = 0
        total_overlays_spawned = 0
        last_overlay_time = -999.0

        for seg_idx, (t_start, t_end) in enumerate(cut_segments):
            duration = t_end - t_start
            is_near_drop = any(abs(t_start - d) < 0.28 for d in drop_times)

            # 1. Background Media Selection
            bg_item: MediaItem
            is_image_cut = False

            if seg_idx in image_cut_indices and all_images:
                # Corte de imagem cinematográfica espaçada (Ken Burns)
                bg_item = all_images[img_idx % len(all_images)]
                img_idx += 1
                is_image_cut = True
            elif videos:
                bg_item = videos[v_idx % len(videos)]
                v_idx += 1
            elif all_images:
                bg_item = all_images[img_idx % len(all_images)]
                img_idx += 1
                is_image_cut = True
            else:
                raise ValueError("Nenhuma mídia válida disponível para corte.")

            # 2. Overlay de Personagem (Sticker) - Rígido e Anti-Bagunça
            overlay_item = None
            can_spawn_overlay = (
                mode == ImageUsageMode.POPUP_STICKER and
                self.config.png_overlay_mode and
                len(trans_pngs) > 0 and
                len(videos) > 0 and
                not is_image_cut and
                total_overlays_spawned < self.config.max_popup_stickers_total and
                (t_start - last_overlay_time >= self.config.overlay_min_cooldown)
            )

            if can_spawn_overlay:
                if is_near_drop or (seg_idx == len(cut_segments) // 2):
                    overlay_item = trans_pngs[total_overlays_spawned % len(trans_pngs)]
                    total_overlays_spawned += 1
                    last_overlay_time = t_start

            # 3. Escolha Inteligente do Offset de Vídeo (Foco no Protagonista)
            start_offset = 0.0
            if bg_item.is_video:
                assigned = False
                if bg_item.protagonist_scenes:
                    used_list = video_used_times[bg_item.path]
                    for scene in bg_item.protagonist_scenes:
                        candidate_t = scene['time_sec']
                        max_valid = max(0.0, bg_item.duration - duration - 0.2)
                        cand_clamped = min(candidate_t, max_valid)
                        if not any(abs(cand_clamped - ut) < 2.0 for ut in used_list):
                            start_offset = cand_clamped
                            used_list.append(cand_clamped)
                            assigned = True
                            break

                if not assigned:
                    max_start = max(0.0, bg_item.duration - duration - 0.2)
                    start_offset = random.uniform(0.0, max_start) if max_start > 0 else 0.0
                    video_used_times[bg_item.path].append(start_offset)

            plan.append({
                'seg_idx': seg_idx,
                't_start': t_start,
                't_end': t_end,
                'duration': duration,
                'bg_item': bg_item,
                'overlay_item': overlay_item,
                'start_offset': start_offset
            })

        overlays_count = sum(1 for p in plan if p['overlay_item'] is not None)
        images_count = sum(1 for p in plan if not p['bg_item'].is_video)
        print(f"[BeatSync] Planejamento: {len(plan)} cortes ({len(plan) - images_count} vídeos, {images_count} fotos). "
              f"Stickers na tela: {overlays_count}.")
        return plan

    def _render_timeline(self, audio_path: str, audio_res: AudioAnalysisResult,
                         timeline_plan: List[Dict[str, Any]],
                         progress_callback: Optional[Callable[[float, int, int, float, float], None]]) -> str:
        fps = self.config.fps
        total_frames = int(round(audio_res.duration * fps))
        tw, th = self.config.aspect_ratio.resolution
        out_path = self.config.output_path

        out_dir = os.path.dirname(os.path.abspath(out_path))
        if out_dir and not os.path.exists(out_dir):
            os.makedirs(out_dir, exist_ok=True)

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

        # Decisão de encoder: GPU NVIDIA NVENC ou CPU libx264
        use_nvenc = self.config.use_gpu_nvenc and self.has_nvenc
        print(f"[BeatSync] Codificador de Vídeo: {'NVIDIA NVENC (Aceleração por Hardware GPU)' if use_nvenc else 'CPU libx264'}")

        cmd = [
            ffmpeg_exe,
            '-y',
            '-f', 'rawvideo',
            '-vcodec', 'rawvideo',
            '-s', f'{tw}x{th}',
            '-pix_fmt', 'bgr24',
            '-r', str(fps),
            '-i', '-',
            '-i', audio_path,
        ]

        if self.config.audio_fade_enabled:
            d_in = max(0.1, self.config.audio_fade_in)
            d_out = max(0.1, self.config.audio_fade_out)
            start_out = max(0.0, audio_res.duration - d_out)
            afade_filter = f"afade=t=in:st=0:d={d_in:.2f},afade=t=out:st={start_out:.2f}:d={d_out:.2f}"
            cmd.extend(['-af', afade_filter])

        if use_nvenc:
            cmd.extend([
                '-c:v', 'h264_nvenc',
                '-preset', 'p4',
                '-cq', str(self.config.crf),
                '-spatial-aq', '1',
                '-temporal-aq', '1',
                '-pix_fmt', 'yuv420p',
                '-c:a', 'aac',
                '-b:a', '320k',
                '-shortest',
                out_path
            ])
        else:
            cmd.extend([
                '-c:v', 'libx264',
                '-preset', 'fast',
                '-crf', str(self.config.crf),
                '-pix_fmt', 'yuv420p',
                '-c:a', 'aac',
                '-b:a', '320k',
                '-shortest',
                out_path
            ])

        print(f"[BeatSync] Renderizando {total_frames} frames ({tw}x{th} @ {fps}fps)...")
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

        start_time = time.time()
        last_progress_update = 0.0

        current_seg_idx = 0
        current_cap = None
        current_cap_path = None
        virtual_video_pos = 0.0 # Posicionamento com speed ramping

        prev_finished_frame = None
        frames_in_current_seg = 0
        trans_direction = 1

        self.media_processor.subject_tracker.reset()

        try:
            for global_frame in range(total_frames):
                current_time = global_frame / float(fps)

                # Troca de segmento na timeline
                if current_seg_idx < len(timeline_plan) - 1 and current_time >= timeline_plan[current_seg_idx]['t_end']:
                    current_seg_idx += 1
                    self.media_processor.subject_tracker.reset()
                    frames_in_current_seg = 0
                    trans_direction = -trans_direction # Alterna direção da transição
                    virtual_video_pos = timeline_plan[current_seg_idx]['start_offset']

                seg = timeline_plan[current_seg_idx]
                bg_item: MediaItem = seg['bg_item']
                overlay_item: Optional[MediaItem] = seg['overlay_item']
                seg_duration = max(0.01, seg['t_end'] - seg['t_start'])
                seg_progress = min(1.0, max(0.0, (current_time - seg['t_start']) / seg_duration))

                # 1. Carrega frame de fundo com Speed-Ramping (Slow-Motion antes do impacto)
                raw_frame = None
                subject_center = None

                if not bg_item.is_video:
                    raw_frame = bg_item.image_data.copy()
                else:
                    if current_cap is None or current_cap_path != bg_item.path:
                        if current_cap is not None:
                            current_cap.release()
                        current_cap = cv2.VideoCapture(bg_item.path)
                        current_cap_path = bg_item.path
                        virtual_video_pos = seg['start_offset']

                    # Cálculo de velocidade com Speed Ramping
                    playback_speed = 1.0
                    if self.config.speed_ramping_enabled:
                        # Próximo drop ou batida
                        upcoming_drop = None
                        for d in audio_res.drop_timestamps:
                            if d >= current_time:
                                upcoming_drop = d
                                break
                        if upcoming_drop is not None:
                            lead_time = upcoming_drop - current_time
                            if 0.0 <= lead_time <= self.config.slowmo_window_sec:
                                p_lead = 1.0 - (lead_time / self.config.slowmo_window_sec)
                                # Curva de desaceleração suave
                                playback_speed = self.config.slowmo_factor + (1.0 - self.config.slowmo_factor) * ((1.0 - p_lead) ** 2)

                    # Avança o leitor no tempo virtual
                    virtual_video_pos += playback_speed * (1.0 / float(fps))
                    target_frame_pos = int(round(virtual_video_pos * bg_item.fps))
                    current_cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame_pos)

                    ret, f = current_cap.read()
                    if not ret or f is None:
                        current_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        virtual_video_pos = 0.0
                        ret, f = current_cap.read()
                    raw_frame = f if ret and f is not None else np.zeros((th, tw, 3), dtype=np.uint8)

                    if self.config.smart_subject_focus and raw_frame is not None:
                        subject_center = self.media_processor.subject_tracker.update(raw_frame)

                # 2. Ajuste de Proporção com Foco no Personagem
                fitted_frame = self.media_processor.fit_frame(
                    frame=raw_frame,
                    subject_center=subject_center
                )

                # 3. Transição Dinâmica de Corte (Zoom Spin, Whip Pan ou Glitch)
                trans_dur = self.config.transition_duration_frames
                if frames_in_current_seg < trans_dur and prev_finished_frame is not None and current_seg_idx > 0:
                    trans_prog = frames_in_current_seg / float(trans_dur)
                    fitted_frame = self.effects_engine.apply_cut_transition(
                        curr_frame=fitted_frame,
                        prev_frame=prev_finished_frame,
                        trans_type=self.config.transition_type,
                        progress=trans_prog,
                        direction=trans_direction
                    )
                frames_in_current_seg += 1

                # 4. Efeitos de Batida no Fundo (Zoom, Shake, RGB Split, Flashes, Color Grading)
                processed_frame = self.effects_engine.apply_beat_effects(
                    frame=fitted_frame,
                    current_time=current_time,
                    beat_timestamps=audio_res.beat_timestamps,
                    drop_timestamps=audio_res.drop_timestamps,
                    fps=fps,
                    is_image=(not bg_item.is_video),
                    segment_progress=seg_progress
                )

                # 5. Renderiza Personagem PNG Transparente PONTUALMENTE
                if overlay_item is not None and overlay_item.is_transparent:
                    processed_frame = self.effects_engine.apply_character_overlay(
                        frame=processed_frame,
                        overlay_item=overlay_item,
                        current_time=current_time,
                        beat_timestamps=audio_res.beat_timestamps,
                        seg_start_time=seg['t_start'],
                        seg_duration=seg_duration
                    )

                # 6. Marca d'Água (Watermark) e Título de Intro
                processed_frame = self.effects_engine.apply_watermark_and_title(
                    frame=processed_frame,
                    current_time=current_time,
                    intro_duration=self.config.intro_duration
                )

                # 7. Efeitos de Abertura (Intro) e Encerramento (Outro)
                final_frame = self.effects_engine.apply_intro_effect(processed_frame, current_time)
                final_frame = self.effects_engine.apply_outro_effect(final_frame, current_time, audio_res.duration)

                prev_finished_frame = final_frame.copy()
                proc.stdin.write(final_frame.tobytes())

                # Atualização de progresso
                now = time.time()
                if now - last_progress_update >= 0.25 or global_frame == total_frames - 1:
                    last_progress_update = now
                    elapsed = now - start_time
                    fps_render = (global_frame + 1) / max(0.001, elapsed)
                    eta = (total_frames - (global_frame + 1)) / max(0.001, fps_render)
                    pct = ((global_frame + 1) / total_frames) * 100.0

                    if progress_callback:
                        progress_callback(pct, global_frame + 1, total_frames, fps_render, eta)
                    else:
                        sys.stdout.write(f"\r[Render] {pct:5.1f}% | Frame: {global_frame+1}/{total_frames} | "
                                         f"{fps_render:5.1f} fps | Restante: {eta:4.1f}s")
                        sys.stdout.flush()

        finally:
            if current_cap is not None:
                current_cap.release()
            proc.stdin.close()
            stderr_output = proc.stderr.read()
            proc.stderr.close()
            proc.wait()

        if proc.returncode != 0:
            raise RuntimeError(f"Erro no FFmpeg:\n{stderr_output.decode('utf-8', errors='ignore')}")

        print(f"\n[BeatSync] Vídeo gerado com sucesso: {out_path}")
        return out_path
