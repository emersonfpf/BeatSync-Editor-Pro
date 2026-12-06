# ⚡ BeatSync Editor Pro - Editor Automático Sincronizado na Batida

O **BeatSync Editor Pro** é um software completo de montagem e edição automatizada de vídeo desenvolvido especialmente para **Anime Edits (AMVs)** e **Montagens de Jogadas / Highlights**.

Basta fornecer:
1. **Música / Faixa de Áudio** (`.mp3`, `.wav`, `.flac`, etc.).
2. **Clipes de Vídeo** (`.mp4`, `.mov`, `.mkv`, etc.).
3. **Foto de Referência do Protagonista / Imagens** (Opcional).

O programa analisa a música, detecta batidas e transientes/drops, **reconhece o protagonista** nos vídeos para priorizar as cenas dele, distribui as mídias na proporção desejada (**9:16 vertical** para TikTok/Reels/Shorts, **16:9 horizontal** para YouTube/PC ou **1:1 quadrado**), corta no tempo certo do ritmo musical e aplica efeitos dinâmicos profissionais com sincronia frame-a-frame perfeita (zero drift).

---

## 🚀 Como Iniciar

### Início Rápido com 2 Cliques (Windows)
Dê **dois cliques** no arquivo:
👉 **`iniciar.bat`**

O inicializador verifica automaticamente o ambiente Python e abre a interface gráfica moderna e espaçosa.

---

## 🌟 Novidades e Principais Recursos

### 1. 👤 Reconhecimento do Protagonista / Personagem Principal
- **Auto-Detecção Inteligente:** A IA varre os vídeos, analisa os padrões visuais e agrupa as aparências para encontrar o **personagem que mais se repete** (o protagonista do anime ou jogo).
- **Foto de Referência (Opcional & Precisa):** Você pode fornecer a foto ou recorte do personagem desejado. O algoritmo escaneia os clipes e seleciona predominantemente as cenas em que esse personagem está presente e em ação.
- **Ranqueamento de Cenas:** Cada segundo do vídeo recebe uma pontuação combinada de relevância do protagonista + nível de movimento/ação.

### 2. 🛡️ Controle Anti-Repetição e Anti-Bagunça para Imagens
Acabou o problema de imagens repetindo toda hora ou virando uma bagunça de sobreposição:
- **Modo 1: Apenas Referência do Protagonista (Recomendado):** As imagens enviadas servem exclusivamente para a IA identificar quem é o protagonista e buscar as cenas dele nos vídeos. O vídeo final fica **100% limpo, com foco total nas cenas de vídeo**!
- **Modo 2: Cenas no Ritmo (Ken Burns):** As imagens entram como cenas normais de respiro (com zoom cinematográfico suave), espaçadas a cada 6-8 cortes, e **cada imagem é usada no máximo UMA vez** (sem repetição irritante a cada segundo).
- **Modo 3: Sticker / Pop-in Rápido no Clímax:** Se enviar um PNG transparente, ele aparece no máximo **1 ou 2 vezes no vídeo todo** (apenas no drop principal), com duração curta (0.9s), fade-out suave e aura neon.
- **Modo 4: Desativar Imagens:** Montagem puramente com vídeos.

### 3. 🖥️ Interface Redesenhada (Limpa, Direta e Sem Poluição)
- Dividida em duas abas organizadas com amplo respiro visual:
  - **Aba 1: 🎬 Montagem Principal:** Direto ao ponto — Música, Vídeos, Protagonista/Imagens, Formato e o Botão de Iniciar.
  - **Aba 2: ⚙️ Personalização & Efeitos:** Ajustes opcionais de Transições, Color Grading, Marca d'Água e Abertura.
- **Reprodutor de Vídeo Integrado:** Assista ao resultado imediatamente dentro do aplicativo logo após a renderização!

### 4. ⚡ Aceleração por Hardware via GPU NVIDIA (NVENC)
- Codificação de alta velocidade utilizando os núcleos dedicados da sua GPU NVIDIA (`h264_nvenc`).
- Fallback automático e transparente para a CPU (`libx264`) caso a GPU não esteja disponível.

### 5. 🎮 Speed Ramping / Velocity Flow (Slow-Motion no Impacto)
- Desaceleração suave do vídeo logo antes da batida/drop e retomada explosiva no impacto, criando o clássico ritmo e peso das melhores edições profissionais.

### 6. 🌀 Transições Dinâmicas de Corte
- **Zoom Spin:** Giro rápido sincronizado no corte.
- **Whip Pan:** Chicotada horizontal de alta velocidade.
- **Glitch:** Salto de corte com separação cromática RGB.
- **Aleatório:** Alterna inteligentemente entre os estilos ao longo da timeline.

### 7. 🎨 Color Grading e Estilização Visual
- **Cyberpunk Neon:** Contraste elevado, realce de neons e pretos profundos.
- **Vibrante & Saturado:** Saturação enriquecida para animes e jogos.
- **Film Grain 35mm:** Granulação cinematográfica analógica sutil.
- **Impact Frame Mangá Noir:** Flash preto e branco de alto contraste no ápice do drop.
- **Vinheta Cinematográfica:** Escurecimento sutil e elegante das bordas da tela.

### 8. 🏷️ Marca d'Água (@Perfil) e Título de Abertura (Intro)
- Marca d'água estilizada no rodapé (ex.: `@seuperfil`) com fundo translúcido e cantos arredondados.
- Título animado na abertura (Intro) com moldura neon e fade de entrada.

---

## 💻 Uso via Linha de Comando (CLI)

```powershell
# Exemplo 1: Edit com foco no protagonista (usando foto de referência e vídeo 100% limpo)
python cli.py -a "musica.mp3" --videos "pasta_videos/" --images "foto_naruto.png" --image-mode ref_only -o "edit_naruto.mp4" --preset anime --aspect-ratio 9:16

# Exemplo 2: Jogadas Highlights com auto-detecção do personagem e GPU
python cli.py -a "trap_beat.wav" --videos "gameplay/" -o "highlights.mp4" --preset gameplay --fps 60 --aspect-ratio 16:9
```
