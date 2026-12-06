"""
BeatSync Editor - Configurações, Data Classes e Presets
"""

from dataclasses import dataclass
from enum import Enum
from typing import Tuple, Optional


class AspectRatio(Enum):
    VERTICAL_9_16 = "9:16"    # 1080x1920 (TikTok, Reels, Shorts)
    HORIZONTAL_16_9 = "16:9"  # 1920x1080 (YouTube, PC)
    SQUARE_1_1 = "1:1"        # 1080x1080 (Instagram Post)

    @property
    def resolution(self) -> Tuple[int, int]:
        mapping = {
            AspectRatio.VERTICAL_9_16: (1080, 1920),
            AspectRatio.HORIZONTAL_16_9: (1920, 1080),
            AspectRatio.SQUARE_1_1: (1080, 1080),
        }
        return mapping[self]


class MediaOrder(Enum):
    ALTERNATE = "alternate"       # Alterna entre cena e cena
    RANDOM = "random"             # Seleção aleatória balanceada
    SEQUENTIAL = "sequential"     # Na ordem exata fornecida
    MOTION_FIRST = "motion_first" # Prioriza vídeos com ação nos drops e imagens nas batidas


class CutCadence(Enum):
    EVERY_BEAT = "every_beat"       # Corta a cada batida
    HALF_BEAT = "half_beat"         # Corta a cada meia batida
    STRONG_PEAKS = "strong_peaks"   # Corta apenas em picos fortes/drops
    ADAPTIVE = "adaptive"           # Rápido no drop, moderado nas partes calmas


class FlashStyle(Enum):
    GLOW = "glow"         # Aumento de exposição/brilho cinematográfico
    WHITE = "white"       # Flash branco suavizado
    BLACK = "black"       # Blackout rápido (estilo trap/drill)
    INVERT = "invert"     # Impact frame com inversão de cores estilo anime


class ImageUsageMode(Enum):
    PROTAGONIST_REF_ONLY = "ref_only"    # Usar imagem apenas como referência do protagonista (NÃO polui o vídeo com imagens)
    STORY_SCENES = "story_scenes"        # Imagens entram espaçadamente como cenas com Ken Burns (sem repetição irritante)
    POPUP_STICKER = "popup_sticker"      # PNG transparente surge no drop como sticker (no máx 1 ou 2 vezes no vídeo todo)
    DISABLED = "disabled"                # Desativar imagens (apenas vídeos)


class OverlayFrequency(Enum):
    DROPS_ONLY = "drops_only"  # Apenas nos drops e clímax (vídeo fica limpo a maior parte do tempo)
    SPARSE = "sparse"          # Espaçado / Raro (a cada 4 a 6 cortes, com intervalo mínimo de 3.5s)
    BALANCED = "balanced"      # Moderado (a cada 3 cortes, com intervalo mínimo de 2.2s)
    FREQUENT = "frequent"      # Frequente (a cada 2 cortes)


class IntroEffect(Enum):
    FADE_BLUR = "fade_blur"           # Desfoque com transição para nitidez (Bokeh / Blur-In)
    FADE_BLACK = "fade_black"         # Fade-In vindo do preto suave
    CINEMATIC_BARS = "cinematic_bars" # Barras pretas de cinema abrindo como persiana/obturador
    NONE = "none"                     # Início direto sem efeito


class OutroEffect(Enum):
    FADE_BLUR = "fade_blur"           # Desfoque com fade suave (Bokeh Outro)
    FADE_BLACK = "fade_black"         # Fade-Out suave para o preto
    CINEMATIC_BARS = "cinematic_bars" # Barras de cinema fechando no centro
    NONE = "none"                     # Fim direto sem efeito


class TransitionType(Enum):
    RANDOM = "random"           # Alterna entre Zoom Spin, Whip Pan e Glitch
    ZOOM_SPIN = "zoom_spin"     # Rotação rápida combinada com zoom push
    WHIP_PAN = "whip_pan"       # Chicotada direcional horizontal
    GLITCH = "glitch"           # Salto com corte de canal cromático
    SPEED_RAMP = "speed_ramp"   # Zoom acelerado no corte
    NONE = "none"               # Corte seco sem transição


class ColorGradeStyle(Enum):
    CYBERPUNK = "cyberpunk"     # Contraste elevado, realce de neons e pretos profundos
    FILM_GRAIN = "film_grain"   # Textura cinematográfica 35mm
    MANGA_NOIR = "manga_noir"   # P&B alto contraste estilo mangá nos drops
    VIBRANT = "vibrant"         # Cores ricas e saturação viva
    NONE = "none"               # Cores originais sem filtro


@dataclass
class BeatSyncConfig:
    # Saída
    aspect_ratio: AspectRatio = AspectRatio.VERTICAL_9_16
    fps: int = 30
    crf: int = 18
    output_path: str = "output_beatsync.mp4"

    # 1. Aceleração por Hardware via GPU (NVIDIA NVENC)
    use_gpu_nvenc: bool = True          # Se True, codifica via GPU NVIDIA (ultra rápido)

    # 2. Speed Ramping / Velocity Flow (Desaceleração antes do impacto e explosão na batida)
    speed_ramping_enabled: bool = True  # Slow-motion suave antes do impacto da batida
    slowmo_factor: float = 0.50         # Desacelera para 50% da velocidade antes do drop
    slowmo_window_sec: float = 0.40     # Janela de tempo de desaceleração (em segundos)

    # 3. Transições Dinâmicas de Corte
    transition_type: TransitionType = TransitionType.RANDOM
    transition_duration_frames: int = 3 # Duração rápida da transição em frames (3 a 5)

    # 4. Color Grading e Estilização Visual
    color_grade: ColorGradeStyle = ColorGradeStyle.CYBERPUNK
    vignette_enabled: bool = True       # Vinheta cinematográfica suave nas bordas
    film_grain_intensity: float = 0.08  # Granulação sutil de filme 35mm
    manga_impact_drop: bool = True      # Flash estilo mangá preto e branco no impacto do drop

    # 5. Marca d'Água (Watermark) e Tipografia de Abertura
    watermark_text: str = ""            # Texto do criador (ex: @seunome)
    watermark_opacity: float = 0.75
    intro_title: str = ""               # Título em destaque na abertura

    # 6. Mixagem de Áudio Inteligente (Áudio original do vídeo + Música)
    mix_video_audio: bool = False       # Se True, mistura o áudio dos vídeos (tiros/falas) com a música
    video_audio_volume: float = 0.25    # Volume do áudio do vídeo (0.0 a 1.0)
    audio_ducking_enabled: bool = True  # Reduz a música levemente quando há som marcante no vídeo

    # 7. Abertura (Intro) e Encerramento (Outro)
    intro_effect: IntroEffect = IntroEffect.FADE_BLUR
    intro_duration: float = 0.85
    outro_effect: OutroEffect = OutroEffect.FADE_BLUR
    outro_duration: float = 1.20
    audio_fade_enabled: bool = True
    audio_fade_in: float = 0.40
    audio_fade_out: float = 1.20

    # 8. Modo de Uso de Imagens & Overlays (Controle Anti-Bagunça e Anti-Repetição)
    image_usage_mode: ImageUsageMode = ImageUsageMode.PROTAGONIST_REF_ONLY
    max_image_scenes: int = 2          # Máximo de fotos exibidas no vídeo todo quando em STORY_SCENES
    max_popup_stickers_total: int = 2  # No máximo 2 stickers no clímax quando em POPUP_STICKER
    overlay_min_cooldown: float = 6.0  # Mínimo de 6 segundos entre qualquer sobreposição

    # 9. Reconhecimento e Foco no Protagonista (Personagem Principal)
    protagonist_detection_enabled: bool = True     # Reconhece o personagem que mais se repete nos vídeos
    protagonist_ref_image_path: Optional[str] = None # Imagem opcional de referência do protagonista
    protagonist_min_match: float = 0.35            # Limiar mínimo de match de aparência
    smart_subject_focus: bool = True
    tracking_smoothness: float = 0.85

    # 10. Configurações Visuais do Overlay de Personagem
    png_overlay_mode: bool = True
    overlay_frequency: OverlayFrequency = OverlayFrequency.DROPS_ONLY
    overlay_max_duration: float = 0.95
    overlay_fade_out: bool = True
    overlay_glow_aura: bool = True
    overlay_aura_color: Tuple[int, int, int] = (255, 120, 0)
    overlay_pop_in_animation: bool = True
    overlay_beat_bounce: bool = True

    # 10. Efeitos na Batida
    rgb_split_enabled: bool = True
    rgb_split_intensity: int = 12
    speed_ramp_transitions: bool = True
    beat_zoom_enabled: bool = True
    max_zoom: float = 1.15
    zoom_decay_time: float = 0.20
    shake_enabled: bool = True
    shake_intensity: float = 12.0
    shake_decay_time: float = 0.18

    # 11. Flashes
    flash_enabled: bool = True
    flash_style: FlashStyle = FlashStyle.GLOW
    flash_color: Tuple[int, int, int] = (255, 255, 255)
    flash_duration_frames: int = 2
    flash_opacity: float = 0.40
    flash_on_drops_only: bool = True
    impact_invert_frames: bool = True

    # Mídias e Detecção
    media_order: MediaOrder = MediaOrder.ALTERNATE
    fill_mode: str = "blur_fill"
    mute_video_audio: bool = True
    cadence: CutCadence = CutCadence.ADAPTIVE
    sync_offset_ms: float = -15.0
    sensitivity: float = 0.55
    drop_threshold_percentile: float = 72.0
    ken_burns_enabled: bool = True
    ken_burns_scale: float = 0.08
