"""
BeatSync Editor Pro - Interface Gráfica Moderna e Intuitiva (Desktop GUI)
Implementa:
- Interface limpa dividida em Abas (Montagem Direta vs Efeitos Avançados)
- Reconhecimento automático ou guiado do Protagonista / Personagem Principal
- Controle anti-repetição e anti-bagunça para imagens e overlays
- Mini Player de Vídeo Integrado para assistir ao resultado imediatamente
- Aceleração por Hardware via GPU NVIDIA (NVENC)
- Speed Ramping / Slow-Motion no impacto das batidas
- Transições Dinâmicas de Corte (Zoom Spin, Whip Pan, Glitch)
- Color Grading Cinematográfico (Cyberpunk, Vibrante, Film Grain)
- Marca d'Água e Título de Abertura
"""

import os
import threading
import time
from typing import List, Optional
import cv2
from PIL import Image
import customtkinter as ctk
from tkinter import filedialog, messagebox

from beat_sync_editor import (
    BeatSyncConfig,
    AspectRatio,
    ImageUsageMode,
    VideoEngine,
    get_anime_edit_preset,
    get_gameplay_highlight_preset
)
from beat_sync_editor.config import (
    FlashStyle,
    IntroEffect,
    OutroEffect,
    TransitionType,
    ColorGradeStyle
)
from beat_sync_editor.video_engine import is_nvenc_supported

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class BeatSyncApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("BeatSync Editor Pro - Auto Montage (Anime Edits & Highlights)")
        self.geometry("1060x900")
        self.minsize(960, 780)

        # Estados de Mídia
        self.audio_path: str = ""
        self.video_paths: List[str] = []
        self.image_paths: List[str] = []
        self.protagonist_ref_path: Optional[str] = None
        self.output_path: str = os.path.abspath("output_beatsync.mp4")
        self.is_rendering: bool = False
        self.has_nvenc: bool = is_nvenc_supported()

        # Controle do Player de Vídeo Integrado
        self.preview_cap: Optional[cv2.VideoCapture] = None
        self.preview_playing: bool = False
        self.preview_thread: Optional[threading.Thread] = None

        self._build_ui()
        self._apply_preset_ui("Anime Edit (AMV)")

    def _build_ui(self):
        # 1. Cabeçalho Moderno e Limpo
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=20, pady=(12, 4))

        ctk.CTkLabel(
            header_frame,
            text="⚡ BeatSync Editor Pro",
            font=ctk.CTkFont(size=22, weight="bold")
        ).pack(side="left")

        ctk.CTkLabel(
            header_frame,
            text="Montagem Inteligente com Reconhecimento de Protagonista & Sincronia na Batida",
            font=ctk.CTkFont(size=13),
            text_color="gray70"
        ).pack(side="left", padx=(15, 0), pady=(3, 0))

        # 2. Sistema de Abas (Direto ao Ponto)
        self.tabview = ctk.CTkTabview(self, corner_radius=10)
        self.tabview.pack(fill="both", expand=True, padx=15, pady=(4, 10))

        self.tab_main = self.tabview.add("🎬 Montagem Principal")
        self.tab_fx = self.tabview.add("⚙️ Personalização & Efeitos (Opcional)")

        self.scroll_main = ctk.CTkScrollableFrame(self.tab_main, fg_color="transparent")
        self.scroll_main.pack(fill="both", expand=True, padx=5, pady=5)

        self.scroll_fx = ctk.CTkScrollableFrame(self.tab_fx, fg_color="transparent")
        self.scroll_fx.pack(fill="both", expand=True, padx=5, pady=5)

        self._build_tab_main()
        self._build_tab_fx()

    def _build_tab_main(self):
        # =====================================================================
        # CARD 1: MÚSICA
        # =====================================================================
        c1 = ctk.CTkFrame(self.scroll_main, corner_radius=8)
        c1.pack(fill="x", pady=6)

        ctk.CTkLabel(c1, text="1. Música / Áudio da Edição", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 4))
        r1 = ctk.CTkFrame(c1, fg_color="transparent")
        r1.pack(fill="x", padx=15, pady=(0, 10))

        self.audio_lbl = ctk.CTkLabel(r1, text="Nenhum arquivo de áudio selecionado", anchor="w", text_color="gray65")
        self.audio_lbl.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(r1, text="🎵 Selecionar Música", width=160, command=self._select_audio).pack(side="right")

        # =====================================================================
        # CARD 2: VÍDEOS DE AÇÃO
        # =====================================================================
        c2 = ctk.CTkFrame(self.scroll_main, corner_radius=8)
        c2.pack(fill="x", pady=6)

        ctk.CTkLabel(c2, text="2. Clipes de Vídeo (Cenas de Ação / Anime / Gameplays)", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 4))
        r2 = ctk.CTkFrame(c2, fg_color="transparent")
        r2.pack(fill="x", padx=15, pady=(0, 10))

        self.v_lbl = ctk.CTkLabel(r2, text="🎬 0 vídeo(s) adicionado(s)", anchor="w", font=ctk.CTkFont(weight="bold"))
        self.v_lbl.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(r2, text="+ Adicionar Vídeos", width=140, command=self._add_video_files).pack(side="right", padx=(6, 0))
        ctk.CTkButton(r2, text="📁 Pasta de Vídeos", width=130, command=self._add_video_folder).pack(side="right")

        # =====================================================================
        # CARD 3: PROTAGONISTA & MODO DE USO DE IMAGENS
        # =====================================================================
        c3 = ctk.CTkFrame(self.scroll_main, corner_radius=8)
        c3.pack(fill="x", pady=6)

        ctk.CTkLabel(c3, text="3. Protagonista & Modo de Imagens (Sem Bagunça nem Repetições)", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 4))

        # Linha A: Reconhecimento do Protagonista
        r3_a = ctk.CTkFrame(c3, fg_color="transparent")
        r3_a.pack(fill="x", padx=15, pady=4)

        self.chk_protag_auto = ctk.CTkCheckBox(
            r3_a,
            text="🎯 Reconhecer o Protagonista dos vídeos (priorizar cenas do personagem principal)",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.chk_protag_auto.pack(side="left")
        self.chk_protag_auto.select()

        # Linha B: Foto de Referência Opcional
        r3_b = ctk.CTkFrame(c3, fg_color="transparent")
        r3_b.pack(fill="x", padx=15, pady=4)

        ctk.CTkButton(r3_b, text="👤 Foto de Referência (Opcional)", width=220, command=self._select_protagonist_photo).pack(side="left")
        self.protag_ref_lbl = ctk.CTkLabel(
            r3_b,
            text="Nenhuma foto definida (A IA detectará automaticamente quem mais aparece nos vídeos)",
            anchor="w",
            text_color="#38bdf8",
            font=ctk.CTkFont(size=12)
        )
        self.protag_ref_lbl.pack(side="left", padx=12, fill="x", expand=True)

        # Linha C: Como usar imagens na montagem
        r3_c = ctk.CTkFrame(c3, fg_color="transparent")
        r3_c.pack(fill="x", padx=15, pady=6)

        ctk.CTkLabel(r3_c, text="Como usar as imagens:", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left", padx=(0, 10))
        self.img_mode_combo = ctk.CTkOptionMenu(
            r3_c,
            values=[
                "1. Apenas Referência do Protagonista (Recomendado - Foco 100% no Vídeo)",
                "2. Cenas no Ritmo (Ken Burns - Espaçadas e Sem Repetições)",
                "3. Sticker / Pop-in Rápido no Clímax (Máx 2 vezes no vídeo todo)",
                "4. Desativar Imagens (Apenas Vídeos)"
            ],
            width=460
        )
        self.img_mode_combo.pack(side="left")

        # Linha D: Gerenciador de Imagens
        r3_d = ctk.CTkFrame(c3, fg_color="transparent")
        r3_d.pack(fill="x", padx=15, pady=(4, 10))

        self.img_lbl = ctk.CTkLabel(r3_d, text="🖼️ 0 imagem(ns) adicionada(s)", anchor="w")
        self.img_lbl.pack(side="left", fill="x", expand=True)

        ctk.CTkButton(r3_d, text="+ Adicionar Imagens / PNGs", width=180, command=self._add_image_files).pack(side="right", padx=(6, 0))
        ctk.CTkButton(r3_d, text="📁 Pasta de Imagens", width=130, command=self._add_image_folder).pack(side="right", padx=(6, 0))
        ctk.CTkButton(r3_d, text="Limpar Mídias", width=100, fg_color="#8B0000", hover_color="#550000", command=self._clear_media).pack(side="right")

        # =====================================================================
        # CARD 4: PRESET, FORMATO E HARDWARE
        # =====================================================================
        c4 = ctk.CTkFrame(self.scroll_main, corner_radius=8)
        c4.pack(fill="x", pady=6)

        ctk.CTkLabel(c4, text="4. Estilo Rápido & Aceleração", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 4))
        r4 = ctk.CTkFrame(c4, fg_color="transparent")
        r4.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkLabel(r4, text="Preset:").pack(side="left", padx=(0, 6))
        self.preset_combo = ctk.CTkOptionMenu(
            r4,
            values=["Anime Edit (AMV)", "Jogadas (Highlights)", "Personalizado"],
            command=self._on_preset_change,
            width=180
        )
        self.preset_combo.pack(side="left", padx=(0, 20))

        ctk.CTkLabel(r4, text="Proporção:").pack(side="left", padx=(0, 6))
        self.ar_combo = ctk.CTkOptionMenu(
            r4,
            values=["9:16 (TikTok/Shorts)", "16:9 (YouTube/PC)", "1:1 (Quadrado)"],
            width=170
        )
        self.ar_combo.pack(side="left", padx=(0, 20))

        nv_txt = "⚡ GPU NVIDIA NVENC (Ultra Rápido)" if self.has_nvenc else "⚡ GPU NVENC (Indisponível - CPU)"
        self.chk_gpu = ctk.CTkCheckBox(r4, text=nv_txt)
        self.chk_gpu.pack(side="left")
        if self.has_nvenc:
            self.chk_gpu.select()
        else:
            self.chk_gpu.deselect()
            self.chk_gpu.configure(state="disabled")

        # =====================================================================
        # BARRA DE PROGRESSO E AÇÃO PRINCIPAL
        # =====================================================================
        c_exec = ctk.CTkFrame(self.scroll_main, corner_radius=8)
        c_exec.pack(fill="x", pady=8)

        out_row = ctk.CTkFrame(c_exec, fg_color="transparent")
        out_row.pack(fill="x", padx=15, pady=(8, 2))
        self.out_lbl = ctk.CTkLabel(out_row, text=f"Destino: {self.output_path}", anchor="w", text_color="gray65")
        self.out_lbl.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(out_row, text="Alterar Destino", width=120, command=self._select_output).pack(side="right")

        self.progress_bar = ctk.CTkProgressBar(c_exec, height=14)
        self.progress_bar.pack(fill="x", padx=15, pady=(6, 2))
        self.progress_bar.set(0.0)

        self.status_lbl = ctk.CTkLabel(c_exec, text="Pronto para montar o vídeo.", font=ctk.CTkFont(size=12), text_color="gray70")
        self.status_lbl.pack(pady=(0, 6))

        self.btn_render = ctk.CTkButton(
            c_exec,
            text="✨ INICIAR MONTAGEM AUTOMÁTICA",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=46,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            command=self._start_render_thread
        )
        self.btn_render.pack(fill="x", padx=15, pady=(0, 12))

        # =====================================================================
        # MINI PLAYER DE VÍDEO INTEGRADO
        # =====================================================================
        self.player_box = ctk.CTkFrame(self.scroll_main, corner_radius=8)
        self.player_box.pack(fill="x", pady=8)

        ctk.CTkLabel(self.player_box, text="📺 Reprodutor Integrado (Assista ao resultado final aqui)", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 4))

        self.video_canvas = ctk.CTkLabel(
            self.player_box,
            text="[ O vídeo renderizado aparecerá aqui para reprodução imediata ]",
            fg_color="#111827",
            height=250,
            corner_radius=8
        )
        self.video_canvas.pack(fill="x", padx=15, pady=6)

        ctrl_row = ctk.CTkFrame(self.player_box, fg_color="transparent")
        ctrl_row.pack(fill="x", padx=15, pady=(4, 12))

        self.btn_play = ctk.CTkButton(ctrl_row, text="▶️ Play", width=90, state="disabled", command=self._toggle_preview_play)
        self.btn_play.pack(side="left", padx=(0, 8))

        self.btn_restart = ctk.CTkButton(ctrl_row, text="🔁 Reiniciar", width=100, state="disabled", command=self._restart_preview)
        self.btn_restart.pack(side="left", padx=(0, 15))

        self.player_status = ctk.CTkLabel(ctrl_row, text="Nenhum vídeo em reprodução.", text_color="gray60")
        self.player_status.pack(side="left")

        ctk.CTkButton(ctrl_row, text="📂 Abrir no Windows Explorer", width=180, command=self._open_in_explorer).pack(side="right")

    def _build_tab_fx(self):
        # 1. Transições & Speed Ramping
        t_box = ctk.CTkFrame(self.scroll_fx, corner_radius=8)
        t_box.pack(fill="x", pady=6)

        ctk.CTkLabel(t_box, text="Transições Dinâmicas & Flow de Velocidade", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 4))
        tr_row = ctk.CTkFrame(t_box, fg_color="transparent")
        tr_row.pack(fill="x", padx=15, pady=4)

        ctk.CTkLabel(tr_row, text="Transição de Corte:").pack(side="left", padx=(0, 10))
        self.trans_combo = ctk.CTkOptionMenu(
            tr_row,
            values=[
                "Aleatório (Zoom Spin, Whip Pan, Glitch)",
                "Zoom Spin (Giro Rápido)",
                "Whip Pan (Chicotada Horizontal)",
                "Glitch (Salto com Aberração)",
                "Nenhum (Corte Seco)"
            ],
            width=300
        )
        self.trans_combo.pack(side="left", padx=(0, 20))

        self.chk_slowmo = ctk.CTkCheckBox(tr_row, text="🎮 Speed Ramping / Slow-Motion no Impacto")
        self.chk_slowmo.pack(side="left")

        # 2. Color Grading e Estilização
        cg_box = ctk.CTkFrame(self.scroll_fx, corner_radius=8)
        cg_box.pack(fill="x", pady=6)

        ctk.CTkLabel(cg_box, text="Color Grading & Estilo Visual", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 4))
        cg_row = ctk.CTkFrame(cg_box, fg_color="transparent")
        cg_row.pack(fill="x", padx=15, pady=(4, 10))

        ctk.CTkLabel(cg_row, text="Filtro de Cor:").pack(side="left", padx=(0, 10))
        self.color_combo = ctk.CTkOptionMenu(
            cg_row,
            values=[
                "Cyberpunk Neon (Contraste e Cores Vivas)",
                "Vibrante & Saturado",
                "Grão de Filme 35mm (Film Grain)",
                "Nenhum (Cores Originais)"
            ],
            width=280
        )
        self.color_combo.pack(side="left", padx=(0, 20))

        self.chk_vignette = ctk.CTkCheckBox(cg_row, text="🎬 Vinheta Cinematográfica")
        self.chk_vignette.pack(side="left", padx=(0, 15))

        self.chk_manga = ctk.CTkCheckBox(cg_row, text="🖤 Impact Frame Mangá Noir no Drop")
        self.chk_manga.pack(side="left")

        # 3. Marca d'Água e Título de Abertura
        wm_box = ctk.CTkFrame(self.scroll_fx, corner_radius=8)
        wm_box.pack(fill="x", pady=6)

        ctk.CTkLabel(wm_box, text="Marca d'Água (@Perfil) e Título de Abertura", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 4))
        wm_row = ctk.CTkFrame(wm_box, fg_color="transparent")
        wm_row.pack(fill="x", padx=15, pady=(4, 10))

        ctk.CTkLabel(wm_row, text="Marca d'Água:").pack(side="left", padx=(0, 6))
        self.wm_entry = ctk.CTkEntry(wm_row, placeholder_text="Ex: @seunome", width=180)
        self.wm_entry.pack(side="left", padx=(0, 25))

        ctk.CTkLabel(wm_row, text="Título na Intro:").pack(side="left", padx=(0, 6))
        self.title_entry = ctk.CTkEntry(wm_row, placeholder_text="Ex: ANIME CLUTCH", width=220)
        self.title_entry.pack(side="left")

        # 4. Abertura e Encerramento
        io_box = ctk.CTkFrame(self.scroll_fx, corner_radius=8)
        io_box.pack(fill="x", pady=6)

        ctk.CTkLabel(io_box, text="Efeitos de Abertura (Intro) & Encerramento (Outro)", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 4))
        io_row1 = ctk.CTkFrame(io_box, fg_color="transparent")
        io_row1.pack(fill="x", padx=15, pady=4)

        ctk.CTkLabel(io_row1, text="Abertura:").pack(side="left", padx=(0, 6))
        self.intro_combo = ctk.CTkOptionMenu(
            io_row1,
            values=[
                "Desfoque Cinematográfico (Blur-In com foco gradual)",
                "Fade Preto Suave (Fade-In)",
                "Barras de Cinema Abrindo (Cinematic Shutters)",
                "Nenhum (Início Imediato)"
            ],
            width=280
        )
        self.intro_combo.pack(side="left", padx=(0, 20))

        ctk.CTkLabel(io_row1, text="Encerramento:").pack(side="left", padx=(0, 6))
        self.outro_combo = ctk.CTkOptionMenu(
            io_row1,
            values=[
                "Desfoque Suave (Blur-Out com Fade)",
                "Fade para o Preto (Fade-Out)",
                "Barras de Cinema Fechando",
                "Nenhum (Fim Imediato)"
            ],
            width=280
        )
        self.outro_combo.pack(side="left")

        io_row2 = ctk.CTkFrame(io_box, fg_color="transparent")
        io_row2.pack(fill="x", padx=15, pady=(4, 10))
        self.chk_audio_fade = ctk.CTkCheckBox(io_row2, text="🎵 Fade Suave no Áudio (Música inicia e encerra sem corte seco)")
        self.chk_audio_fade.pack(side="left")

        # 5. Efeitos Visuais na Batida
        fx_box = ctk.CTkFrame(self.scroll_fx, corner_radius=8)
        fx_box.pack(fill="x", pady=6)

        ctk.CTkLabel(fx_box, text="Efeitos na Batida (Zoom, Shake, Iluminação e RGB Split)", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=15, pady=(10, 4))

        fx_row1 = ctk.CTkFrame(fx_box, fg_color="transparent")
        fx_row1.pack(fill="x", padx=15, pady=4)
        self.chk_zoom = ctk.CTkCheckBox(fx_row1, text="Punch-in Zoom")
        self.chk_zoom.pack(side="left", padx=(0, 15))
        self.chk_shake = ctk.CTkCheckBox(fx_row1, text="Camera Shake (Tremor)")
        self.chk_shake.pack(side="left", padx=(0, 15))
        self.chk_rgb_split = ctk.CTkCheckBox(fx_row1, text="🌈 RGB Split no Drop")
        self.chk_rgb_split.pack(side="left", padx=(0, 15))
        self.chk_flash = ctk.CTkCheckBox(fx_row1, text="Iluminação na Batida")
        self.chk_flash.pack(side="left", padx=(0, 15))
        self.chk_drops_only = ctk.CTkCheckBox(fx_row1, text="Piscar Apenas nos Drops")
        self.chk_drops_only.pack(side="left")

        fx_row2 = ctk.CTkFrame(fx_box, fg_color="transparent")
        fx_row2.pack(fill="x", padx=15, pady=4)
        ctk.CTkLabel(fx_row2, text="Estilo de Luz:").pack(side="left", padx=(0, 8))
        self.flash_style_combo = ctk.CTkOptionMenu(
            fx_row2,
            values=["Glow Cinematográfico (Recomendado)", "Flash Branco Suave", "Blackout (Preto)", "Impact Frame Invertido"],
            width=260
        )
        self.flash_style_combo.pack(side="left", padx=(0, 20))

        # Sliders
        s_row = ctk.CTkFrame(fx_box, fg_color="transparent")
        s_row.pack(fill="x", padx=15, pady=(4, 10))

        ctk.CTkLabel(s_row, text="Força do Zoom:").pack(side="left", padx=(0, 6))
        self.zoom_slider = ctk.CTkSlider(s_row, from_=1.05, to=1.35, number_of_steps=30, width=160)
        self.zoom_slider.pack(side="left", padx=(0, 6))
        self.zoom_lbl = ctk.CTkLabel(s_row, text="1.18x", width=45)
        self.zoom_lbl.pack(side="left", padx=(0, 20))
        self.zoom_slider.configure(command=lambda v: self.zoom_lbl.configure(text=f"{v:.2f}x"))

        ctk.CTkLabel(s_row, text="Brilho Flash:").pack(side="left", padx=(0, 6))
        self.flash_op_slider = ctk.CTkSlider(s_row, from_=0.10, to=0.90, number_of_steps=32, width=160)
        self.flash_op_slider.pack(side="left", padx=(0, 6))
        self.flash_op_lbl = ctk.CTkLabel(s_row, text="45%", width=45)
        self.flash_op_lbl.pack(side="left")
        self.flash_op_slider.configure(command=lambda v: self.flash_op_lbl.configure(text=f"{int(v*100)}%"))

    # =========================================================================
    # HANDLERS DE EVENTOS E MÍDIAS
    # =========================================================================
    def _select_audio(self):
        f = filedialog.askopenfilename(
            title="Selecione a Música",
            filetypes=[("Áudio", "*.mp3 *.wav *.flac *.ogg *.m4a *.aac"), ("Todos", "*.*")]
        )
        if f:
            self.audio_path = f
            self.audio_lbl.configure(text=f"Música: {os.path.basename(f)}", text_color="#38bdf8")

    def _select_protagonist_photo(self):
        f = filedialog.askopenfilename(
            title="Selecione a Foto / Cutout do Protagonista",
            filetypes=[("Imagens / PNGs", "*.png *.jpg *.jpeg *.webp"), ("Todos", "*.*")]
        )
        if f:
            self.protagonist_ref_path = f
            self.protag_ref_lbl.configure(
                text=f"Protagonista: {os.path.basename(f)} (A IA buscará este personagem nos vídeos)",
                text_color="#4ade80"
            )
            # Adiciona também à lista de imagens para conveniência
            if f not in self.image_paths:
                self.image_paths.insert(0, f)
                self._update_media_labels()

    def _add_video_files(self):
        files = filedialog.askopenfilenames(
            title="Selecione os Vídeos",
            filetypes=[("Vídeos", "*.mp4 *.avi *.mov *.mkv *.webm *.m4v"), ("Todos", "*.*")]
        )
        if files:
            self.video_paths.extend(files)
            self.video_paths = list(dict.fromkeys(self.video_paths))
            self._update_media_labels()

    def _add_video_folder(self):
        d = filedialog.askdirectory(title="Selecione a Pasta de Vídeos")
        if d:
            self.video_paths.append(d)
            self._update_media_labels()

    def _add_image_files(self):
        files = filedialog.askopenfilenames(
            title="Selecione as Imagens / PNGs",
            filetypes=[("Imagens / PNGs", "*.jpg *.jpeg *.png *.webp *.bmp *.tiff"), ("Todos", "*.*")]
        )
        if files:
            self.image_paths.extend(files)
            self.image_paths = list(dict.fromkeys(self.image_paths))
            self._update_media_labels()

    def _add_image_folder(self):
        d = filedialog.askdirectory(title="Selecione a Pasta de Imagens")
        if d:
            self.image_paths.append(d)
            self._update_media_labels()

    def _clear_media(self):
        self.video_paths.clear()
        self.image_paths.clear()
        self.protagonist_ref_path = None
        self.protag_ref_lbl.configure(
            text="Nenhuma foto definida (A IA detectará automaticamente quem mais aparece nos vídeos)",
            text_color="#38bdf8"
        )
        self._update_media_labels()

    def _update_media_labels(self):
        nv = len(self.video_paths)
        ni = len(self.image_paths)
        self.v_lbl.configure(text=f"🎬 {nv} vídeo(s) adicionado(s)")
        self.img_lbl.configure(text=f"🖼️ {ni} imagem(ns) adicionada(s)")

    def _select_output(self):
        f = filedialog.asksaveasfilename(
            title="Salvar Vídeo Como",
            defaultextension=".mp4",
            filetypes=[("Vídeo MP4", "*.mp4")]
        )
        if f:
            self.output_path = f
            self.out_lbl.configure(text=f"Destino: {f}")

    def _open_in_explorer(self):
        if os.path.exists(self.output_path):
            os.system(f'explorer /select,"{os.path.abspath(self.output_path)}"')
        else:
            messagebox.showinfo("Aviso", "O vídeo ainda não foi renderizado.")

    def _on_preset_change(self, choice: str):
        self._apply_preset_ui(choice)

    def _apply_preset_ui(self, choice: str):
        if "Anime" in choice:
            p = get_anime_edit_preset()
            self.ar_combo.set("9:16 (TikTok/Shorts)")
            self.trans_combo.set("Aleatório (Zoom Spin, Whip Pan, Glitch)")
            self.color_combo.set("Cyberpunk Neon (Contraste e Cores Vivas)")
            self.chk_slowmo.select()
            self.chk_vignette.select()
            self.chk_manga.select()
            self.intro_combo.set("Desfoque Cinematográfico (Blur-In com foco gradual)")
            self.outro_combo.set("Desfoque Suave (Blur-Out com Fade)")
            self.chk_audio_fade.select()
            self.chk_zoom.select()
            self.chk_shake.select()
            self.chk_rgb_split.select()
            self.chk_flash.select()
            self.chk_drops_only.select()
            self.flash_style_combo.set("Glow Cinematográfico (Recomendado)")
            self.zoom_slider.set(p.max_zoom)
            self.zoom_lbl.configure(text=f"{p.max_zoom:.2f}x")
            self.flash_op_slider.set(p.flash_opacity)
            self.flash_op_lbl.configure(text=f"{int(p.flash_opacity*100)}%")

        elif "Jogadas" in choice:
            p = get_gameplay_highlight_preset()
            self.ar_combo.set("16:9 (YouTube/PC)")
            self.trans_combo.set("Whip Pan (Chicotada Horizontal)")
            self.color_combo.set("Vibrante & Saturado")
            self.chk_slowmo.select()
            self.chk_vignette.select()
            self.chk_manga.deselect()
            self.intro_combo.set("Barras de Cinema Abrindo (Cinematic Shutters)")
            self.outro_combo.set("Fade para o Preto (Fade-Out)")
            self.chk_audio_fade.select()
            self.chk_zoom.select()
            self.chk_shake.select()
            self.chk_rgb_split.select()
            self.chk_flash.select()
            self.chk_drops_only.select()
            self.flash_style_combo.set("Glow Cinematográfico (Recomendado)")
            self.zoom_slider.set(p.max_zoom)
            self.zoom_lbl.configure(text=f"{p.max_zoom:.2f}x")
            self.flash_op_slider.set(p.flash_opacity)
            self.flash_op_lbl.configure(text=f"{int(p.flash_opacity*100)}%")

    # =========================================================================
    # RENDERIZAÇÃO
    # =========================================================================
    def _start_render_thread(self):
        if not self.audio_path or not os.path.exists(self.audio_path):
            messagebox.showerror("Erro", "Por favor, selecione uma faixa de áudio antes de iniciar.")
            return

        if not self.video_paths and not self.image_paths:
            messagebox.showerror("Erro", "Por favor, adicione pelo menos um vídeo antes de iniciar a montagem.")
            return

        if self.is_rendering:
            return

        self._stop_preview()

        self.is_rendering = True
        self.btn_render.configure(state="disabled", text="⏳ Renderizando... Aguarde")
        self.progress_bar.set(0.0)

        preset_name = self.preset_combo.get()
        if "Anime" in preset_name:
            cfg = get_anime_edit_preset()
        elif "Jogadas" in preset_name:
            cfg = get_gameplay_highlight_preset()
        else:
            cfg = BeatSyncConfig()

        ar_str = self.ar_combo.get()
        if "9:16" in ar_str:
            cfg.aspect_ratio = AspectRatio.VERTICAL_9_16
        elif "16:9" in ar_str:
            cfg.aspect_ratio = AspectRatio.HORIZONTAL_16_9
        else:
            cfg.aspect_ratio = AspectRatio.SQUARE_1_1

        cfg.use_gpu_nvenc = bool(self.chk_gpu.get())

        # Modo de Imagem & Protagonista
        img_choice = self.img_mode_combo.get()
        if "Apenas Referência" in img_choice:
            cfg.image_usage_mode = ImageUsageMode.PROTAGONIST_REF_ONLY
        elif "Cenas no Ritmo" in img_choice:
            cfg.image_usage_mode = ImageUsageMode.STORY_SCENES
        elif "Sticker" in img_choice:
            cfg.image_usage_mode = ImageUsageMode.POPUP_STICKER
        else:
            cfg.image_usage_mode = ImageUsageMode.DISABLED

        cfg.protagonist_detection_enabled = bool(self.chk_protag_auto.get())
        cfg.protagonist_ref_image_path = self.protagonist_ref_path

        # Transições & Color Grade
        tr_str = self.trans_combo.get()
        if "Aleatório" in tr_str:
            cfg.transition_type = TransitionType.RANDOM
        elif "Spin" in tr_str:
            cfg.transition_type = TransitionType.ZOOM_SPIN
        elif "Whip" in tr_str:
            cfg.transition_type = TransitionType.WHIP_PAN
        elif "Glitch" in tr_str:
            cfg.transition_type = TransitionType.GLITCH
        else:
            cfg.transition_type = TransitionType.NONE

        cg_str = self.color_combo.get()
        if "Cyberpunk" in cg_str:
            cfg.color_grade = ColorGradeStyle.CYBERPUNK
        elif "Vibrante" in cg_str:
            cfg.color_grade = ColorGradeStyle.VIBRANT
        elif "Grão" in cg_str:
            cfg.color_grade = ColorGradeStyle.FILM_GRAIN
        else:
            cfg.color_grade = ColorGradeStyle.NONE

        cfg.speed_ramping_enabled = bool(self.chk_slowmo.get())
        cfg.vignette_enabled = bool(self.chk_vignette.get())
        cfg.manga_impact_drop = bool(self.chk_manga.get())

        # Watermark e Título
        cfg.watermark_text = self.wm_entry.get().strip()
        cfg.intro_title = self.title_entry.get().strip()

        # Intro e Outro
        in_str = self.intro_combo.get()
        if "Desfoque" in in_str:
            cfg.intro_effect = IntroEffect.FADE_BLUR
        elif "Preto" in in_str:
            cfg.intro_effect = IntroEffect.FADE_BLACK
        elif "Barras" in in_str:
            cfg.intro_effect = IntroEffect.CINEMATIC_BARS
        else:
            cfg.intro_effect = IntroEffect.NONE

        out_str = self.outro_combo.get()
        if "Desfoque" in out_str:
            cfg.outro_effect = OutroEffect.FADE_BLUR
        elif "Preto" in out_str:
            cfg.outro_effect = OutroEffect.FADE_BLACK
        elif "Barras" in out_str:
            cfg.outro_effect = OutroEffect.CINEMATIC_BARS
        else:
            cfg.outro_effect = OutroEffect.NONE

        cfg.audio_fade_enabled = bool(self.chk_audio_fade.get())

        # Efeitos na Batida
        cfg.beat_zoom_enabled = bool(self.chk_zoom.get())
        cfg.shake_enabled = bool(self.chk_shake.get())
        cfg.rgb_split_enabled = bool(self.chk_rgb_split.get())
        cfg.flash_enabled = bool(self.chk_flash.get())
        cfg.flash_on_drops_only = bool(self.chk_drops_only.get())

        f_style_str = self.flash_style_combo.get()
        if "Glow" in f_style_str:
            cfg.flash_style = FlashStyle.GLOW
        elif "Branco" in f_style_str:
            cfg.flash_style = FlashStyle.WHITE
        elif "Blackout" in f_style_str:
            cfg.flash_style = FlashStyle.BLACK
        else:
            cfg.flash_style = FlashStyle.INVERT

        cfg.max_zoom = float(self.zoom_slider.get())
        cfg.flash_opacity = float(self.flash_op_slider.get())
        cfg.output_path = self.output_path

        t = threading.Thread(target=self._run_engine_worker, args=(cfg,), daemon=True)
        t.start()

    def _run_engine_worker(self, cfg: BeatSyncConfig):
        engine = VideoEngine(cfg)

        def on_status(msg: str):
            self.after(0, lambda: self.status_lbl.configure(text=msg))

        def on_progress(pct: float, cur_f: int, tot_f: int, fps_r: float, eta_s: float):
            self.after(0, lambda: self._update_progress_ui(pct, cur_f, tot_f, fps_r, eta_s))

        try:
            out = engine.generate_montage(
                audio_path=self.audio_path,
                media_inputs=self.video_paths,
                image_inputs=self.image_paths,
                output_path=self.output_path,
                progress_callback=on_progress,
                status_callback=on_status
            )
            self.after(0, lambda: self._on_render_success(out))
        except Exception as e:
            self.after(0, lambda: self._on_render_failure(str(e)))

    def _update_progress_ui(self, pct: float, cur_f: int, tot_f: int, fps_r: float, eta_s: float):
        self.progress_bar.set(pct / 100.0)
        self.status_lbl.configure(
            text=f"Renderizando: {pct:.1f}% ({cur_f}/{tot_f} frames) | {fps_r:.1f} fps | Restante: {eta_s:.1f}s"
        )

    def _on_render_success(self, output_path: str):
        self.is_rendering = False
        self.btn_render.configure(state="normal", text="✨ INICIAR MONTAGEM AUTOMÁTICA")
        self.progress_bar.set(1.0)
        self.status_lbl.configure(text=f"Montagem concluída! Salvo em: {os.path.basename(output_path)}")

        self.btn_play.configure(state="normal")
        self.btn_restart.configure(state="normal")
        self._load_video_in_preview(output_path)

        messagebox.showinfo("Sucesso!", f"Vídeo editado com sucesso!\n\nSalvo em:\n{output_path}\n\nVocê já pode assistir diretamente no reprodutor abaixo!")

    def _on_render_failure(self, err_msg: str):
        self.is_rendering = False
        self.btn_render.configure(state="normal", text="✨ INICIAR MONTAGEM AUTOMÁTICA")
        self.status_lbl.configure(text="Ocorreu um erro durante a renderização.")
        messagebox.showerror("Erro na Montagem", f"Falha ao gerar o vídeo:\n\n{err_msg}")

    # =========================================================================
    # REPRODUTOR DE VÍDEO INTEGRADO
    # =========================================================================
    def _load_video_in_preview(self, video_path: str):
        self._stop_preview()
        if not os.path.exists(video_path):
            return

        self.preview_cap = cv2.VideoCapture(video_path)
        if not self.preview_cap.isOpened():
            return

        self.preview_playing = True
        self.btn_play.configure(text="⏸️ Pausar")
        self.player_status.configure(text=f"Reproduzindo: {os.path.basename(video_path)}")

        self.preview_thread = threading.Thread(target=self._preview_loop, daemon=True)
        self.preview_thread.start()

    def _toggle_preview_play(self):
        if self.preview_cap is None:
            if os.path.exists(self.output_path):
                self._load_video_in_preview(self.output_path)
            return

        self.preview_playing = not self.preview_playing
        self.btn_play.configure(text="⏸️ Pausar" if self.preview_playing else "▶️ Play")

    def _restart_preview(self):
        if self.preview_cap is not None:
            self.preview_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self.preview_playing = True
            self.btn_play.configure(text="⏸️ Pausar")

    def _stop_preview(self):
        self.preview_playing = False
        if self.preview_cap is not None:
            self.preview_cap.release()
            self.preview_cap = None

    def _preview_loop(self):
        fps = 30.0
        if self.preview_cap is not None:
            fps = self.preview_cap.get(cv2.CAP_PROP_FPS) or 30.0

        delay = 1.0 / fps

        while self.preview_cap is not None:
            if self.preview_playing:
                ret, frame = self.preview_cap.read()
                if not ret or frame is None:
                    self.preview_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    time.sleep(0.1)
                    continue

                h, w = frame.shape[:2]
                target_h = 240
                target_w = int(target_h * (w / float(h)))
                resized = cv2.resize(frame, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
                rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)

                pil_img = Image.fromarray(rgb)
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(target_w, target_h))

                self.after(0, lambda img=ctk_img: self.video_canvas.configure(image=img, text=""))

            time.sleep(delay)


if __name__ == "__main__":
    app = BeatSyncApp()
    app.mainloop()
