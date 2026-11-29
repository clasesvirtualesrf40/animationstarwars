import io
import os
import unicodedata
import urllib.request
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(page_title="Star Wars Crawl Studio", layout="wide")

st.title("Galactic Crawl Studio (GIF Transparente)")
st.caption("Genera una animación tipo intro de Star Wars con fondo transparente, tildes reales y letras sin encogerse ni unirse.")

FONT_OPTIONS = {
    "Español Pro (Noto Sans Bold)": {
        "paths": [
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:\\Windows\\Fonts\\arialbd.ttf",
            "/tmp/NotoSans-Bold.ttf",
        ],
        "url": "https://github.com/google/fonts/raw/main/ofl/notosans/NotoSans%5Bwdth%2Cwght%5D.ttf",
        "fallback_url": "https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSans-Bold.ttf",
        "tmp_path": "/tmp/NotoSans-Bold.ttf",
    },
    "Sans Bold": {
        "paths": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:\\Windows\\Fonts\\arialbd.ttf",
            "/tmp/DejaVuSans-Bold.ttf",
        ],
        "url": "https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSans-Bold.ttf",
        "tmp_path": "/tmp/DejaVuSans-Bold.ttf",
    },
    "Sans Regular": {
        "paths": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:\\Windows\\Fonts\\arial.ttf",
            "/tmp/DejaVuSans.ttf",
        ],
        "url": "https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSans.ttf",
        "tmp_path": "/tmp/DejaVuSans.ttf",
    },
    "Serif Bold": {
        "paths": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
            "C:\\Windows\\Fonts\\timesbd.ttf",
            "/tmp/DejaVuSerif-Bold.ttf",
        ],
        "url": "https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSerif-Bold.ttf",
        "tmp_path": "/tmp/DejaVuSerif-Bold.ttf",
    },
    "Serif Regular": {
        "paths": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
            "C:\\Windows\\Fonts\\times.ttf",
            "/tmp/DejaVuSerif.ttf",
        ],
        "url": "https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSerif.ttf",
        "tmp_path": "/tmp/DejaVuSerif.ttf",
    },
    "Monospace Bold": {
        "paths": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
            "C:\\Windows\\Fonts\\courbd.ttf",
            "/tmp/DejaVuSansMono-Bold.ttf",
        ],
        "url": "https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSansMono-Bold.ttf",
        "tmp_path": "/tmp/DejaVuSansMono-Bold.ttf",
    },
}

ALIGN_OPTIONS = {
    "Centrado": "center",
    "Izquierda": "left",
    "Derecha": "right",
    "Justificado": "justify",
}

with st.sidebar:
    st.header("Texto y color")
    episode = st.text_input("Episodio", "EPISODE IV")
    title = st.text_input("Título", "UNA NUEVA ESPERANZA")
    body = st.text_area(
        "Texto del crawl",
        "Es un período de guerra civil.\n\n"
        "Las naves espaciales rebeldes han logrado "
        "exportar animaciones con fondo transparente "
        "para colocarlas sobre cualquier video.\n\n"
        "Ajusta el tamaño, el interlineado, la inclinación "
        "y los cuadros por segundo a tu gusto.",
        height=160,
    )
    text_color = st.color_picker("Color del texto", "#FFE81F")

    st.header("Tipografía y perspectiva")
    font_family = st.selectbox("Tipo de letra", list(FONT_OPTIONS.keys()))
    alignment_label = st.selectbox("Alineación", list(ALIGN_OPTIONS.keys()))
    alignment = ALIGN_OPTIONS[alignment_label]

    font_size_pt = st.slider(
        "Tamaño del texto (pt)",
        min_value=14,
        max_value=54,
        value=26,
        step=1,
    )
    line_spacing = st.slider(
        "Separación entre líneas (px)",
        min_value=16,
        max_value=80,
        value=36,
        step=1,
    )
    tilt_strength = st.slider(
        "Inclinación en perspectiva",
        min_value=0.05,
        max_value=0.90,
        value=0.62,
        step=0.01,
        help="Controla qué tanto se estrecha el texto hacia el horizonte superior.",
    )

    st.header("Cuadros, FPS y velocidad")
    frames_count = st.slider(
        "Cantidad de cuadros",
        min_value=20,
        max_value=160,
        value=80,
        step=2,
    )
    fps = st.slider(
        "Cuadros por segundo (FPS)",
        min_value=4,
        max_value=30,
        value=12,
        step=1,
        help="Menos FPS da un aspecto más lento o pausado; más FPS aumenta la fluidez.",
    )
    scroll_speed = st.slider(
        "Velocidad de desplazamiento",
        min_value=0.25,
        max_value=1.80,
        value=0.75,
        step=0.05,
        help="Controla qué tan rápido avanza el texto en el recorrido.",
    )

WIDTH, HEIGHT = 960, 540
TEXT_BLOCK_RATIO = 0.80


def clean_str(val: str) -> str:
    normalized = unicodedata.normalize("NFC", val or "")
    return unicodedata.normalize("NFC", normalized)


def pt_to_canvas_px(pt_value: float) -> int:
    return max(int(round(pt_value * 1.5)), 14)


def _font_supports_spanish_glyphs(font_path: str) -> bool:
    try:
        test_font = ImageFont.truetype(font_path, 24, encoding="unic")
        img = Image.new("L", (160, 60), 0)
        draw = ImageDraw.Draw(img)
        bbox = draw.textbbox((10, 10), "ñÑáéíóúÁÉÍÓÚ", font=test_font)
        return (bbox[2] - bbox[0]) > 10 and (bbox[3] - bbox[1]) > 8
    except Exception:
        return False


def resolve_font_file(family_key: str) -> str | None:
    cfg = FONT_OPTIONS.get(family_key, FONT_OPTIONS["Español Pro (Noto Sans Bold)"])
    for p in cfg["paths"]:
        if p and os.path.isfile(p) and os.path.getsize(p) > 10000:
            if _font_supports_spanish_glyphs(p):
                return p

    tmp_path = cfg.get("tmp_path")
    urls = [u for u in [cfg.get("url"), cfg.get("fallback_url")] if u]
    for url in urls:
        if tmp_path:
            try:
                if not os.path.isfile(tmp_path) or os.path.getsize(tmp_path) < 10000:
                    urllib.request.urlretrieve(url, tmp_path)
                if os.path.isfile(tmp_path) and os.path.getsize(tmp_path) > 10000:
                    if _font_supports_spanish_glyphs(tmp_path):
                        return tmp_path
            except Exception:
                pass

    for p in cfg["paths"]:
        if p and os.path.isfile(p) and os.path.getsize(p) > 10000:
            return p

    return None


@st.cache_resource
def get_font(size_px: int, family_key: str):
    font_path = resolve_font_file(family_key)
    if font_path:
        try:
            return ImageFont.truetype(font_path, size_px, encoding="unic")
        except TypeError:
            return ImageFont.truetype(font_path, size_px)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size_px)
    except TypeError:
        return ImageFont.load_default()


def hex_to_rgb(hex_color: str):
    clean = hex_color.lstrip("#")
    return (
        int(clean[0:2], 16),
        int(clean[2:4], 16),
        int(clean[4:6], 16),
    )


def text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> int:
    text = clean_str(text)
    if not text:
        return 0
    bbox = draw.textbbox((0, 0), text, font=font, anchor="lt")
    return max(int(round(bbox[2] - bbox[0])), 1)


def text_height(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> int:
    text = clean_str(text)
    if not text:
        return 1
    bbox = draw.textbbox((0, 0), text, font=font, anchor="lt")
    return max(int(round(bbox[3] - bbox[1])), 1)


def wrap_lines(text: str, font: ImageFont.ImageFont, max_width: int, draw: ImageDraw.ImageDraw):
    text = clean_str(text)
    wrapped = []
    for paragraph in text.splitlines():
        if not paragraph.strip():
            wrapped.append(("", False))
            continue
        words = [clean_str(w) for w in paragraph.split(" ") if w]
        current = ""
        para_lines = []
        for word in words:
            candidate = clean_str(f"{current} {word}".strip())
            if text_width(draw, candidate, font) <= max_width or not current:
                current = candidate
            else:
                para_lines.append(clean_str(current))
                current = word
        if current:
            para_lines.append(clean_str(current))
        for idx, line in enumerate(para_lines):
            is_last = idx == len(para_lines) - 1
            wrapped.append((line, not is_last))
    return wrapped


def build_base_line_images(
    lines_data,
    family_key: str,
    align_mode: str,
    probe_draw: ImageDraw.ImageDraw,
):
    fixed_block_w = int(round(WIDTH * TEXT_BLOCK_RATIO))
    pad_x = 22
    pad_y = 32

    prepared = []
    for item in lines_data:
        text = clean_str(item["text"])
        fixed_px = item["fixed_px"]
        can_justify = item["can_justify"]
        font = get_font(fixed_px, family_key)

        if not text:
            prepared.append({
                "is_blank": True,
                "base_h": max(item["base_h"], 12),
                "img_l": None,
                "tw": 0,
                "th": 0,
                "pad_x": pad_x,
                "pad_y": pad_y,
                "block_w": fixed_block_w,
            })
            continue

        tw = text_width(probe_draw, text, font)
        th = text_height(probe_draw, text, font)

        if align_mode == "justify" and can_justify:
            words = [clean_str(w) for w in text.split(" ") if w]
            img_l = Image.new("L", (fixed_block_w + pad_x * 2, th + pad_y * 2), 0)
            draw_l = ImageDraw.Draw(img_l)
            if len(words) <= 1:
                draw_l.text((pad_x, pad_y), text, font=font, fill=255, anchor="lt")
                rendered_w = tw
            else:
                word_widths = [text_width(probe_draw, w, font) for w in words]
                total_words_w = sum(word_widths)
                if total_words_w >= fixed_block_w:
                    draw_l.text((pad_x, pad_y), text, font=font, fill=255, anchor="lt")
                    rendered_w = total_words_w
                else:
                    gap = (fixed_block_w - total_words_w) / (len(words) - 1)
                    cx = float(pad_x)
                    for w, ww in zip(words, word_widths):
                        draw_l.text((int(round(cx)), pad_y), w, font=font, fill=255, anchor="lt")
                        cx += ww + gap
                    rendered_w = fixed_block_w
        else:
            img_l = Image.new("L", (tw + pad_x * 2, th + pad_y * 2), 0)
            draw_l = ImageDraw.Draw(img_l)
            draw_l.text((pad_x, pad_y), text, font=font, fill=255, anchor="lt")
            rendered_w = tw

        prepared.append({
            "is_blank": False,
            "base_h": max(th + 8, 16),
            "img_l": img_l,
            "tw": rendered_w,
            "th": th,
            "pad_x": pad_x,
            "pad_y": pad_y,
            "block_w": fixed_block_w,
        })

    return prepared


def _compute_scale_at_y(y_pos: float, tilt: float) -> float:
    norm_y = min(max(y_pos / HEIGHT, 0.0), 1.0)
    perspective_factor = (1.0 - norm_y) ** 1.15
    raw_scale = 1.08 - tilt * perspective_factor * 0.85
    return max(raw_scale, 0.32)


def _estimate_effective_height(step_heights: list[float], start_y: float, tilt: float) -> float:
    sim_y = start_y
    accum_h = 0.0
    for h in step_heights:
        sc = _compute_scale_at_y(sim_y, tilt)
        step_px = h * sc
        accum_h += step_px
        sim_y += step_px
    return accum_h


def render_clean_gif_frame(
    prepared_lines,
    progress: float,
    rgb_color: tuple,
    tilt: float,
    speed: float,
    spacing: int,
    align_mode: str,
) -> Image.Image:
    frame = Image.new("P", (WIDTH, HEIGHT), 0)
    palette = [0, 0, 0] + list(rgb_color) + [0] * (256 * 3 - 6)
    frame.putpalette(palette)

    step_heights = [
        float(spacing if p["is_blank"] else max(p["base_h"], spacing))
        for p in prepared_lines
    ]
    last_line_h = max(step_heights[-1], 48.0) if step_heights else 48.0

    start_y = HEIGHT * 0.78
    effective_block_h = _estimate_effective_height(step_heights, start_y, tilt)
    # Garantiza que en progress = 1.0 la última línea salga por completo por encima del cuadro
    full_exit
