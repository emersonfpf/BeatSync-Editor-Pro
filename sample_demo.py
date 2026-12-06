"""
BeatSync Editor - Gerador de Demonstração e Teste Rápido
Cria arquivos sintéticos de áudio, imagens com transparência (PNG Cutout)
e clipes de vídeo animados, executando a montagem completa com foco no personagem,
overlay de PNG transparente, aura neon e RGB split.
"""

import os
import math
import numpy as np
from scipy.io import wavfile
import cv2

from beat_sync_editor import VideoEngine, get_anime_edit_preset, AspectRatio


def generate_synthetic_audio(path: str, duration: float = 8.0, bpm: float = 128.0):
    sr = 22050
    total_samples = int(duration * sr)
    audio = np.zeros(total_samples, dtype=np.float32)

    beat_interval = 60.0 / bpm
    t = np.linspace(0, duration, total_samples, endpoint=False)

    kick_len = int(0.18 * sr)
    kick_t = np.linspace(0, 0.18, kick_len, endpoint=False)
    pitch_env = 45.0 + 105.0 * np.exp(-kick_t * 30.0)
    kick_wave = np.sin(2 * np.pi * pitch_env * kick_t) * np.exp(-kick_t * 15.0)

    current_t = 0.0
    while current_t < duration:
        idx = int(current_t * sr)
        end_idx = min(total_samples, idx + kick_len)
        chunk_len = end_idx - idx
        audio[idx:end_idx] += kick_wave[:chunk_len] * 0.8
        current_t += beat_interval

    mid_point = duration / 2.0
    synth = 0.2 * np.sin(2 * np.pi * 440.0 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * (bpm/30.0) * t))
    bass_mask = (t >= mid_point).astype(np.float32)
    heavy_bass = 0.45 * np.sin(2 * np.pi * 65.0 * t) * bass_mask
    audio += synth + heavy_bass

    audio = np.clip(audio, -0.99, 0.99)
    audio_int16 = (audio * 32767).astype(np.int16)
    wavfile.write(path, sr, audio_int16)
    print(f"[Demo] Áudio sintetizado: {path} ({duration}s @ {bpm} BPM)")


def generate_sample_images(output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    images = []

    # 1. Cria um PNG com fundo transparente (Render / Cutout do Personagem com canal Alfa)
    png_h, png_w = 700, 500
    char_png = np.zeros((png_h, png_w, 4), dtype=np.uint8)

    # Silhueta de personagem estilizado (cabeça, tronco, katana e aura)
    # Tronco
    cv2.ellipse(char_png, (250, 480), (130, 200), 0, 0, 360, (230, 80, 50, 255), -1)
    # Cabeça
    cv2.circle(char_png, (250, 230), 110, (210, 180, 140, 255), -1)
    # Cabelo anime pontudo
    pts = np.array([[130, 200], [250, 80], [370, 200], [330, 140], [250, 50], [170, 140]], np.int32)
    cv2.fillPoly(char_png, [pts], (40, 20, 220, 255))
    # Espada / Katana diagonal
    cv2.line(char_png, (60, 600), (440, 100), (240, 240, 255, 255), 18)
    cv2.circle(char_png, (250, 350), 30, (255, 255, 255, 255), -1)
    # Texto identificador
    cv2.putText(char_png, "ANIME HERO", (110, 660), cv2.FONT_HERSHEY_DUPLEX, 1.1, (255, 255, 255, 255), 3)

    cutout_path = os.path.join(output_dir, "sample_character_cutout.png")
    cv2.imwrite(cutout_path, char_png)
    images.append(cutout_path)
    print(f"[Demo] Cutout PNG com fundo transparente criado: {cutout_path}")

    # 2. Imagens de fundo
    bg_img = np.zeros((1080, 1920, 3), dtype=np.uint8)
    bg_img[:] = (25, 20, 35)
    cv2.circle(bg_img, (960, 540), 280, (255, 45, 140), thickness=-1)
    cv2.putText(bg_img, "CYBER ARENA", (550, 560), cv2.FONT_HERSHEY_DUPLEX, 2.0, (255, 255, 255), 4)
    bg_path = os.path.join(output_dir, "sample_background.jpg")
    cv2.imwrite(bg_path, bg_img)
    images.append(bg_path)

    return images


def generate_sample_videos(output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    video_paths = []
    configs = [
        ("sample_action_1.mp4", (0, 120, 255), "FIGHT BATTLE"),
        ("sample_action_2.mp4", (200, 50, 200), "CLUTCH MOMENT")
    ]

    for fname, color, label in configs:
        v_path = os.path.join(output_dir, fname)
        fps = 30
        frames = 90
        w, h = 1280, 720
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(v_path, fourcc, fps, (w, h))

        for f in range(frames):
            frame = np.zeros((h, w, 3), dtype=np.uint8)
            shift = int((f / frames) * 200)
            frame[:] = (shift // 3, 20, 40)

            angle = (f / frames) * 2.0 * math.pi
            # Personagem em movimento na cena (para testar o rastreador de personagem)
            cx = int(w/2 + 220 * math.cos(angle * 1.5))
            cy = int(h/2 + 80 * math.sin(angle * 2.0))
            cv2.rectangle(frame, (cx - 70, cy - 70), (cx + 70, cy + 70), color, -1)
            cv2.circle(frame, (cx, cy), 90, (255, 255, 255), 4)
            cv2.putText(frame, f"{label} (TARGET AT {cx})", (80, 100),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)

            out.write(frame)

        out.release()
        video_paths.append(v_path)

    return video_paths


def run_demo():
    print("=== Iniciando Criação de Amostras para Demonstração ===")
    demo_dir = os.path.abspath("demo_assets")
    os.makedirs(demo_dir, exist_ok=True)

    audio_path = os.path.join(demo_dir, "demo_beat.wav")
    generate_synthetic_audio(audio_path, duration=8.0, bpm=130.0)
    images = generate_sample_images(demo_dir)
    videos = generate_sample_videos(demo_dir)

    print("\n=== Executando BeatSync Editor Pro com Todos os Recursos Ativos ===")
    config = get_anime_edit_preset()
    config.aspect_ratio = AspectRatio.VERTICAL_9_16
    config.watermark_text = "@beatsync_pro"
    config.intro_title = "ANIME CLUTCH"
    config.use_gpu_nvenc = True
    output_video = os.path.abspath("demo_output_overlay_anime.mp4")
    config.output_path = output_video

    engine = VideoEngine(config)
    result = engine.generate_montage(
        audio_path=audio_path,
        media_inputs=videos,
        image_inputs=images,
        output_path=output_video
    )

    print("\n========================================================")
    print(f" DEMONSTRAÇÃO CONCLUÍDA COM SUCESSO!")
    print(f" Vídeo final gerado: {result}")
    print("========================================================")


if __name__ == "__main__":
    run_demo()
