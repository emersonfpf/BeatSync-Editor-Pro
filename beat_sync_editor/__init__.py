from .config import BeatSyncConfig, AspectRatio, MediaOrder, CutCadence, ImageUsageMode
from .presets import get_anime_edit_preset, get_gameplay_highlight_preset, get_preset_by_name
from .audio_analyzer import AudioBeatAnalyzer, AudioAnalysisResult
from .media_processor import MediaProcessor, MediaItem
from .visual_effects import VisualEffectsEngine
from .video_engine import VideoEngine
from .protagonist_detector import ProtagonistDetector, ProtagonistProfile

__version__ = "1.1.0"
__all__ = [
    "BeatSyncConfig",
    "AspectRatio",
    "MediaOrder",
    "CutCadence",
    "ImageUsageMode",
    "get_anime_edit_preset",
    "get_gameplay_highlight_preset",
    "get_preset_by_name",
    "AudioBeatAnalyzer",
    "AudioAnalysisResult",
    "MediaProcessor",
    "MediaItem",
    "VisualEffectsEngine",
    "VideoEngine",
    "ProtagonistDetector",
    "ProtagonistProfile"
]
