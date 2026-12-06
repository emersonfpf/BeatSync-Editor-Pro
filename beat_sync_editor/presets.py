"""
BeatSync Editor - Presets Específicos para Anime Edit e Jogadas (Gameplay Highlights)
"""

from .config import (
    BeatSyncConfig,
    AspectRatio,
    MediaOrder,
    ImageUsageMode,
    CutCadence,
    FlashStyle,
    OverlayFrequency,
    IntroEffect,
    OutroEffect,
    TransitionType,
    ColorGradeStyle
)


def get_anime_edit_preset() -> BeatSyncConfig:
    """
    Preset Anime Edit (AMV / TikTok Edit):
    - Aceleração por GPU NVIDIA NVENC (alta velocidade).
    - Color grading Cyberpunk Neon com vinheta cinematográfica.
    - Transições dinâmicas (Zoom Spin e Glitch) e Speed Ramping nos golpes/cortes.
    - Blur-In com foco gradual e Blur-Out com fade de áudio.
    - Overlays de personagens pontuais nos drops com aura neon.
    - Foco automático no personagem principal (Auto-Reframe).
    """
    return BeatSyncConfig(
        aspect_ratio=AspectRatio.VERTICAL_9_16,
        fps=30,
        crf=18,
        media_order=MediaOrder.ALTERNATE,
        fill_mode="blur_fill",
        mute_video_audio=True,
        use_gpu_nvenc=True,
        # Protagonista e Imagens
        image_usage_mode=ImageUsageMode.PROTAGONIST_REF_ONLY,
        protagonist_detection_enabled=True,
        max_image_scenes=2,
        max_popup_stickers_total=2,
        # Transições e Estilo
        transition_type=TransitionType.RANDOM,
        transition_duration_frames=3,
        color_grade=ColorGradeStyle.CYBERPUNK,
        vignette_enabled=True,
        film_grain_intensity=0.07,
        manga_impact_drop=True,
        # Speed Ramping
        speed_ramping_enabled=True,
        slowmo_factor=0.50,
        slowmo_window_sec=0.35,
        # Abertura e Encerramento
        intro_effect=IntroEffect.FADE_BLUR,
        intro_duration=0.85,
        outro_effect=OutroEffect.FADE_BLUR,
        outro_duration=1.20,
        audio_fade_enabled=True,
        audio_fade_in=0.40,
        audio_fade_out=1.20,
        # Overlay Pontual
        png_overlay_mode=True,
        overlay_frequency=OverlayFrequency.DROPS_ONLY,
        overlay_max_duration=1.10,
        overlay_fade_out=True,
        overlay_glow_aura=True,
        overlay_aura_color=(255, 120, 0),
        overlay_pop_in_animation=True,
        overlay_beat_bounce=True,
        # Foco Inteligente
        smart_subject_focus=True,
        tracking_smoothness=0.85,
        # Efeitos de Edit
        rgb_split_enabled=True,
        rgb_split_intensity=12,
        speed_ramp_transitions=True,
        # Áudio e Batidas
        cadence=CutCadence.ADAPTIVE,
        sync_offset_ms=-15.0,
        sensitivity=0.6,
        drop_threshold_percentile=72.0,
        beat_zoom_enabled=True,
        max_zoom=1.18,
        zoom_decay_time=0.20,
        shake_enabled=True,
        shake_intensity=13.0,
        shake_decay_time=0.18,
        flash_enabled=True,
        flash_style=FlashStyle.GLOW,
        flash_color=(255, 255, 255),
        flash_duration_frames=2,
        flash_opacity=0.45,
        flash_on_drops_only=True,
        impact_invert_frames=True,
        ken_burns_enabled=True,
        ken_burns_scale=0.09
    )


def get_gameplay_highlight_preset() -> BeatSyncConfig:
    """
    Preset Jogadas (Highlights / Montages):
    - 60 FPS com aceleração por GPU NVIDIA NVENC.
    - Speed Ramping clássico de FPS: desacelera antes do tiro/kill e explode na batida.
    - Transições Whip Pan e Zoom Spin dinâmicas.
    - Abertura com barras de cinema e encerramento em Fade preto.
    - Opção de mixagem de áudio para sons de tiros/abates.
    """
    return BeatSyncConfig(
        aspect_ratio=AspectRatio.HORIZONTAL_16_9,
        fps=60,
        crf=18,
        media_order=MediaOrder.MOTION_FIRST,
        fill_mode="cover",
        mute_video_audio=True,
        mix_video_audio=False, # Pode ser ativado para sons de tiros
        video_audio_volume=0.30,
        use_gpu_nvenc=True,
        # Protagonista e Imagens
        image_usage_mode=ImageUsageMode.PROTAGONIST_REF_ONLY,
        protagonist_detection_enabled=True,
        max_image_scenes=2,
        max_popup_stickers_total=1,
        # Transições e Estilo
        transition_type=TransitionType.WHIP_PAN,
        transition_duration_frames=4,
        color_grade=ColorGradeStyle.VIBRANT,
        vignette_enabled=True,
        film_grain_intensity=0.05,
        manga_impact_drop=False,
        # Speed Ramping
        speed_ramping_enabled=True,
        slowmo_factor=0.45,
        slowmo_window_sec=0.45,
        # Abertura e Encerramento
        intro_effect=IntroEffect.CINEMATIC_BARS,
        intro_duration=0.75,
        outro_effect=OutroEffect.FADE_BLACK,
        outro_duration=1.10,
        audio_fade_enabled=True,
        audio_fade_in=0.30,
        audio_fade_out=1.10,
        # Overlay Pontual
        png_overlay_mode=True,
        overlay_frequency=OverlayFrequency.DROPS_ONLY,
        overlay_max_duration=1.0,
        overlay_fade_out=True,
        overlay_glow_aura=True,
        overlay_aura_color=(0, 200, 255),
        overlay_pop_in_animation=True,
        overlay_beat_bounce=True,
        smart_subject_focus=True,
        tracking_smoothness=0.88,
        rgb_split_enabled=True,
        rgb_split_intensity=10,
        speed_ramp_transitions=True,
        cadence=CutCadence.STRONG_PEAKS,
        sync_offset_ms=-20.0,
        sensitivity=0.55,
        drop_threshold_percentile=75.0,
        beat_zoom_enabled=True,
        max_zoom=1.12,
        zoom_decay_time=0.22,
        shake_enabled=True,
        shake_intensity=10.0,
        shake_decay_time=0.18,
        flash_enabled=True,
        flash_style=FlashStyle.GLOW,
        flash_color=(255, 255, 255),
        flash_duration_frames=2,
        flash_opacity=0.40,
        flash_on_drops_only=True,
        impact_invert_frames=False,
        ken_burns_enabled=True,
        ken_burns_scale=0.05
    )


def get_preset_by_name(name: str) -> BeatSyncConfig:
    preset_name = name.lower().strip()
    if "anime" in preset_name or "amv" in preset_name:
        return get_anime_edit_preset()
    elif "jogada" in preset_name or "highlight" in preset_name or "game" in preset_name:
        return get_gameplay_highlight_preset()
    else:
        return BeatSyncConfig()
