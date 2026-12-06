#!/usr/bin/env python3
"""
BeatSync Editor Pro - Interface de Linha de Comando (CLI)
Exemplo de uso:
    python cli.py --audio musica.mp3 --videos pasta_videos/ --images pasta_pngs/ --preset anime --aspect-ratio 9:16 --watermark "@meu_canal" --title "ANIME CLUTCH"
"""

import os
import sys
import argparse

from beat_sync_editor import (
    BeatSyncConfig,
    AspectRatio,
    VideoEngine,
    get_preset_by_name
)
from beat_sync_editor.config import (
    FlashStyle,
    OverlayFrequency,
    IntroEffect,
    OutroEffect,
    TransitionType,
    ColorGradeStyle,
    ImageUsageMode
)


def parse_args():
    parser = argparse.ArgumentParser(
        description="BeatSync Editor Pro: Editor Automático Sincronizado na Batida para Anime Edits e Gameplays."
    )

    # Entradas e Saídas
    parser.add_argument("-a", "--audio", required=True, help="Caminho do áudio (.mp3, .wav, etc.)")
    parser.add_argument("-m", "--media", nargs="*", default=[], help="Caminhos gerais de mídias")
    parser.add_argument("--videos", nargs="*", default=[], help="Caminhos de vídeos ou pastas de vídeo")
    parser.add_argument("--images", nargs="*", default=[], help="Caminhos de imagens/PNGs ou pastas de imagens")
    parser.add_argument("-o", "--output", default="output_beatsync.mp4", help="Arquivo final (.mp4)")

    # Presets e Estilo
    parser.add_argument("--preset", choices=["anime", "gameplay", "custom"], default="anime",
                        help="Preset: 'anime' ou 'gameplay'")
    parser.add_argument("--aspect-ratio", choices=["9:16", "16:9", "1:1"], default=None,
                        help="Proporção (9:16 = TikTok/Shorts, 16:9 = YouTube/PC, 1:1 = Quadrado)")
    parser.add_argument("--fill-mode", choices=["cover", "blur_fill"], default=None,
                        help="Enquadramento: 'cover' ou 'blur_fill'")

    # GPU e Hardware
    parser.add_argument("--no-gpu", action="store_true",
                        help="Desativa aceleração por GPU NVIDIA NVENC (força CPU libx264)")

    # Transições, Speed-Ramping e Color Grading
    parser.add_argument("--transition", choices=["random", "zoom_spin", "whip_pan", "glitch", "none"], default=None,
                        help="Transição de corte: 'random', 'zoom_spin', 'whip_pan', 'glitch' ou 'none'")
    parser.add_argument("--color-grade", choices=["cyberpunk", "vibrant", "film_grain", "manga_noir", "none"], default=None,
                        help="Filtro de cor: 'cyberpunk', 'vibrant', 'film_grain' ou 'none'")
    parser.add_argument("--no-slowmo", action="store_true",
                        help="Desativa o speed ramping / slow-motion antes do impacto da batida")
    parser.add_argument("--no-vignette", action="store_true",
                        help="Desativa a vinheta escura nas bordas")

    # Watermark e Título
    parser.add_argument("--watermark", type=str, default="", help="Texto de marca d'água (ex: @seunome)")
    parser.add_argument("--title", type=str, default="", help="Título animado na abertura (Intro)")

    # Abertura e Encerramento
    parser.add_argument("--intro-effect", choices=["fade_blur", "fade_black", "cinematic_bars", "none"], default=None,
                        help="Efeito de abertura: 'fade_blur', 'fade_black', 'cinematic_bars' ou 'none'")
    parser.add_argument("--outro-effect", choices=["fade_blur", "fade_black", "cinematic_bars", "none"], default=None,
                        help="Efeito de encerramento: 'fade_blur', 'fade_black', 'cinematic_bars' ou 'none'")
    parser.add_argument("--no-audio-fade", action="store_true",
                        help="Desativa o fade in e fade out suave na música")

    # Modo de Uso de Imagens & Protagonista
    parser.add_argument("--image-mode", choices=["ref_only", "story_scenes", "popup_sticker", "disabled"], default="ref_only",
                        help="Como usar as imagens: 'ref_only' (apenas referência do protagonista), 'story_scenes' (cenas sem repetição), 'popup_sticker' (sticker pontual no drop) ou 'disabled'")
    parser.add_argument("--protagonist-image", type=str, default=None,
                        help="Caminho da foto/render de referência do protagonista")
    parser.add_argument("--no-protagonist-detect", action="store_true",
                        help="Desativa o reconhecimento e priorização das cenas do protagonista")

    # Frequência e Duração dos Overlays PNG
    parser.add_argument("--overlay-frequency", choices=["drops_only", "sparse", "balanced", "frequent"], default="drops_only",
                        help="Quando os personagens PNG aparecem: 'drops_only', 'sparse', 'balanced' ou 'frequent'")
    parser.add_argument("--overlay-duration", type=float, default=1.10,
                        help="Duração máxima em segundos que o personagem fica na tela antes de sumir com fade-out")
    parser.add_argument("--no-smart-focus", action="store_true",
                        help="Desativa o foco inteligente e rastreamento do personagem principal")
    parser.add_argument("--no-png-overlay", action="store_true",
                        help="Desativa a sobreposição de PNGs transparentes por cima do vídeo")
    parser.add_argument("--no-aura", action="store_true",
                        help="Desativa a aura neon atrás dos recortes de personagens PNG")
    parser.add_argument("--no-rgb-split", action="store_true",
                        help="Desativa a aberração cromática / RGB Split nos drops")

    # Iluminação / Flashes
    parser.add_argument("--flash-style", choices=["glow", "white", "black", "invert"], default=None,
                        help="Estilo de iluminação: 'glow', 'white', 'black' ou 'invert'")
    parser.add_argument("--flash-opacity", type=float, default=None,
                        help="Intensidade do flash (0.1 a 0.9)")

    # Ajustes Finos
    parser.add_argument("--offset", type=float, default=None, help="Offset de sincronia em ms")
    parser.add_argument("--sensitivity", type=float, default=None, help="Sensibilidade (0.1 a 1.0)")
    parser.add_argument("--zoom", type=float, default=None, help="Fator de zoom máximo (ex: 1.18)")
    parser.add_argument("--fps", type=int, default=None, choices=[24, 30, 60], help="Taxa de quadros (FPS)")

    return parser.parse_args()


def main():
    args = parse_args()

    if not os.path.exists(args.audio):
        print(f"[Erro] Arquivo de áudio não encontrado: {args.audio}", file=sys.stderr)
        sys.exit(1)

    video_inputs = list(args.videos)
    image_inputs = list(args.images)

    if args.media:
        if not video_inputs and not image_inputs:
            video_inputs = list(args.media)
        else:
            video_inputs.extend(args.media)

    if not video_inputs and not image_inputs:
        print("[Erro] Forneça pelo menos um arquivo ou pasta com --videos ou --images", file=sys.stderr)
        sys.exit(1)

    config: BeatSyncConfig = get_preset_by_name(args.preset)

    if args.aspect_ratio:
        ar_map = {
            "9:16": AspectRatio.VERTICAL_9_16,
            "16:9": AspectRatio.HORIZONTAL_16_9,
            "1:1": AspectRatio.SQUARE_1_1,
        }
        config.aspect_ratio = ar_map[args.aspect_ratio]

    if args.fill_mode:
        config.fill_mode = args.fill_mode

    if args.no_gpu:
        config.use_gpu_nvenc = False

    # Transição
    trans_map = {
        "random": TransitionType.RANDOM,
        "zoom_spin": TransitionType.ZOOM_SPIN,
        "whip_pan": TransitionType.WHIP_PAN,
        "glitch": TransitionType.GLITCH,
        "none": TransitionType.NONE,
    }
    if args.transition:
        config.transition_type = trans_map[args.transition]

    # Color Grade
    cg_map = {
        "cyberpunk": ColorGradeStyle.CYBERPUNK,
        "vibrant": ColorGradeStyle.VIBRANT,
        "film_grain": ColorGradeStyle.FILM_GRAIN,
        "manga_noir": ColorGradeStyle.MANGA_NOIR,
        "none": ColorGradeStyle.NONE,
    }
    if args.color_grade:
        config.color_grade = cg_map[args.color_grade]

    if args.no_slowmo:
        config.speed_ramping_enabled = False

    if args.no_vignette:
        config.vignette_enabled = False

    if args.watermark:
        config.watermark_text = args.watermark

    if args.title:
        config.intro_title = args.title

    # Abertura e Encerramento
    intro_map = {
        "fade_blur": IntroEffect.FADE_BLUR,
        "fade_black": IntroEffect.FADE_BLACK,
        "cinematic_bars": IntroEffect.CINEMATIC_BARS,
        "none": IntroEffect.NONE
    }
    if args.intro_effect:
        config.intro_effect = intro_map[args.intro_effect]

    outro_map = {
        "fade_blur": OutroEffect.FADE_BLUR,
        "fade_black": OutroEffect.FADE_BLACK,
        "cinematic_bars": OutroEffect.CINEMATIC_BARS,
        "none": OutroEffect.NONE
    }
    if args.outro_effect:
        config.outro_effect = outro_map[args.outro_effect]

    # Imagens e Protagonista
    img_mode_map = {
        "ref_only": ImageUsageMode.PROTAGONIST_REF_ONLY,
        "story_scenes": ImageUsageMode.STORY_SCENES,
        "popup_sticker": ImageUsageMode.POPUP_STICKER,
        "disabled": ImageUsageMode.DISABLED
    }
    if args.image_mode:
        config.image_usage_mode = img_mode_map[args.image_mode]

    if args.protagonist_image:
        config.protagonist_ref_image_path = os.path.abspath(args.protagonist_image)

    if args.no_protagonist_detect:
        config.protagonist_detection_enabled = False

    if args.no_audio_fade:
        config.audio_fade_enabled = False

    freq_map = {
        "drops_only": OverlayFrequency.DROPS_ONLY,
        "sparse": OverlayFrequency.SPARSE,
        "balanced": OverlayFrequency.BALANCED,
        "frequent": OverlayFrequency.FREQUENT
    }
    config.overlay_frequency = freq_map[args.overlay_frequency]
    config.overlay_max_duration = args.overlay_duration

    if args.no_smart_focus:
        config.smart_subject_focus = False

    if args.no_png_overlay:
        config.png_overlay_mode = False

    if args.no_aura:
        config.overlay_glow_aura = False

    if args.no_rgb_split:
        config.rgb_split_enabled = False

    if args.flash_style:
        style_map = {
            "glow": FlashStyle.GLOW,
            "white": FlashStyle.WHITE,
            "black": FlashStyle.BLACK,
            "invert": FlashStyle.INVERT,
        }
        config.flash_style = style_map[args.flash_style]

    if args.flash_opacity is not None:
        config.flash_opacity = args.flash_opacity

    if args.offset is not None:
        config.sync_offset_ms = args.offset

    if args.sensitivity is not None:
        config.sensitivity = args.sensitivity

    if args.zoom is not None:
        config.max_zoom = args.zoom

    if args.fps is not None:
        config.fps = args.fps

    config.output_path = args.output

    print("=" * 65)
    print("   BeatSync Editor Pro - Montagem Automática Sincronizada")
    print("=" * 65)
    print(f"Preset: {args.preset.upper()} | Resolução: {config.aspect_ratio.value} @ {config.fps}fps")
    print(f"Aceleração por Hardware: {'NVIDIA NVENC (GPU)' if config.use_gpu_nvenc else 'CPU (libx264)'}")
    print(f"Transição: {config.transition_type.value.upper()} | Color Grade: {config.color_grade.value.upper()}")
    print(f"Speed Ramping (Slow-Motion no Impacto): {'Ativo' if config.speed_ramping_enabled else 'Desativado'}")
    if config.watermark_text:
        print(f"Marca d'Água: {config.watermark_text}")
    if config.intro_title:
        print(f"Título da Intro: {config.intro_title}")
    print("=" * 65)

    engine = VideoEngine(config)
    try:
        final_video = engine.generate_montage(
            audio_path=args.audio,
            media_inputs=video_inputs,
            image_inputs=image_inputs if image_inputs else None,
            output_path=args.output
        )
        print("\nProcesso finalizado com êxito!")
        print(f"Vídeo disponível em: {os.path.abspath(final_video)}")
    except Exception as e:
        print(f"\n[Falha na renderização]: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
