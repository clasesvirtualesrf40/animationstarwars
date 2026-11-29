import io
import os
import unicodedata
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(page_title="Star Wars Crawl Studio", layout="wide")

st.title("Galactic Crawl Studio (GIF Transparente)")
st.caption("Genera una animación tipo intro de Star Wars con fondo transparente, tildes correctas y eje horizontal fijo.")

FONT_OPTIONS = {
    "Sans Bold (DejaVu)": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "DejaVuSans-Bold.ttf",
        "arialbd.ttf",
    ],
    "Sans Regular (DejaVu)": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "DejaVuSans.ttf",
        "arial.ttf",
    ],
    "Serif Bold (DejaVu)": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "DejaVuSerif-Bold.ttf",
        "timesbd.ttf",
    ],
    "Serif Regular (DejaVu)": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "DejaVuSerif.ttf",
        "times.ttf",
    ],
    "Monospace Bold (DejaVu)": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "DejaVuSansMono-Bold.ttf",
        "courbd.ttf",
    ],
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
        max_value=0.75,
        value=0.40,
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
    return unicodedata.normalize("NFC", val or "")


def pt_to_canvas_px(pt_value: float) -> int:
    return max(int(round(pt_value * 1.5)), 14)


def find_system_font_paths(family_key: str):
    paths = list(FONT_OPTIONS.get(family_key, []))
    for root_dir in ("/usr/share/fonts", "/System/Library/Fonts", "C:\\Windows\\Fonts"):
        if os.path.isdir(root_dir):
            for dirpath, _, filenames in os.walk(root_dir):
                for fname in filenames:
                    low = fname.lower()
                    if low.endswith((".ttf", ".otf")):
                        if "mono" in family_key.lower() and "mono" in low:
                            paths.append(os.path.join(dirpath, fname))
                        elif "serif" in family_key.lower() and "serif" in low:
                            paths.append(os.path.join(dirpath, fname))
                        elif "sans" in family_key.lower() and "sans" in low:
                            paths.append(os.path.join(dirpath, fname))
    # Respaldo universal con soporte de tildes
    paths.extend([
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "DejaVuSans.ttf",
    ])
    return paths


@st.cache_resource
def get_font(size_px: int, family_key: str):
    for font_name in find_system_font_paths(family_key):
        try:
            return ImageFont.truetype(font_name, size_px, encoding="unic")
        except TypeError:
            try:
                return ImageFont.truetype(font_name, size_px)
            except OSError:
                continue
        except OSError:
            continue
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


def wrap_lines(text: str, font: ImageFont.ImageFont, max_width: int, draw: ImageDraw.ImageDraw):
    text = clean_str(text)
    wrapped = []
    for paragraph in text.splitlines():
        if not paragraph.strip():
            wrapped.append(("", False))
            continue
        words = paragraph.split(" ")
        current = ""
        para_lines = []
        for word in words:
            if not word:
                continue
            candidate = f"{current} {word}".strip()
            bbox = draw.textbbox((0, 0), candidate, font=font, anchor="lt")
            if (bbox[2] - bbox[0]) <= max_width or not current:
                current = candidate
            else:
                para_lines.append(current)
                current = word
        if current:
            para_lines.append(current)
        for idx, line in enumerate(para_lines):
            is_last = idx == len(para_lines) - 1
            wrapped.append((line, not is_last))
    return wrapped


def render_line_at_size(
    text: str,
    size_px: int,
    family_key: str,
    target_box_w: int,
    can_justify: bool,
    align_mode: str,
    probe_draw: ImageDraw.ImageDraw,
) -> Image.Image:
    text = clean_str(text)
    font = get_font(max(size_px, 14), family_key)
    bbox = probe_draw.textbbox((0, 0), text, font=font, anchor="lt")
    tw = max(bbox[2] - bbox[0], 1)
    th = max(bbox[3] - bbox[1], 1)

    pad_x = 12
    pad_y = 14

    if align_mode == "justify" and can_justify and target_box_w > 0:
        words = [w for w in text.split(" ") if w]
        temp_img = Image.new("L", (target_box_w + pad_x * 2, th + pad_y * 2), 0)
        temp_draw = ImageDraw.Draw(temp_img)

        if len(words) <= 1:
            temp_draw.text((pad_x, pad_y), text, font=font, fill=255, anchor="lt")
        else:
            word_widths = []
            for w in words:
                b = probe_draw.textbbox((0, 0), w, font=font, anchor="lt")
                word_widths.append(max(b[2] - b[0], 1))
            total_words_w = sum(word_widths)
            if total_words_w >= target_box_w:
                temp_draw.text((pad_x, pad_y), text, font=font, fill=255, anchor="lt")
            else:
                gap = (target_box_w - total_words_w) / (len(words) - 1)
                cx = float(pad_x)
                for w, ww in zip(words, word_widths):
                    temp_draw.text((int(round(cx)), pad_y), w, font=font, fill=255, anchor="lt")
                    cx += ww + gap
    else:
        temp_img = Image.new("L", (tw + pad_x * 2, th + pad_y * 2), 0)
        temp_draw = ImageDraw.Draw(temp_img)
        temp_draw.text((pad_x, pad_y), text, font=font, fill=255, anchor="lt")

    return temp_img.point(lambda p: 255 if p > 90 else 0, mode="1")


def render_clean_gif_frame(
    lines_data,
    progress: float,
    rgb_color: tuple,
    tilt: float,
    speed: float,
    spacing: int,
    align_mode: str,
    family_key: str,
    probe_draw: ImageDraw.ImageDraw,
) -> Image.Image:
    frame = Image.new("P", (WIDTH, HEIGHT), 0)
    palette = [0, 0, 0] + list(rgb_color) + [0] * (256 * 3 - 6)
    frame.putpalette(palette)

    total_height = sum(
        (spacing if not item["text"] else max(item["base_h"], spacing))
        for item in lines_data
    )
    start_y = HEIGHT * 0.72
    end_y = -max(total_height, 80) - 20
    current_y = start_y - (progress * speed) * (start_y - end_y)

    # Eje y ancho del bloque fijos horizontalmente para evitar oscilación lateral
    fixed_center_x = WIDTH // 2
    fixed_block_w = int(round(WIDTH * TEXT_BLOCK_RATIO))
    fixed_block_left = fixed_center_x - (fixed_block_w // 2)
    fixed_block_right = fixed_block_left + fixed_block_w

    cursor_y = current_y
    for item in lines_data:
        text = item["text"]
        fixed_px = item["fixed_px"]
        base_h = item["base_h"]
        can_justify = item["can_justify"]
        step_h = spacing if not text else max(base_h, spacing)

        if not text:
            cursor_y += step_h
            continue

        if cursor_y < 12 or cursor_y > HEIGHT - 12:
            cursor_y += step_h
            continue

        norm_y = min(max(cursor_y / HEIGHT, 0.0), 1.0)
        perspective_scale = max((1.0 - tilt) + tilt * (norm_y ** 1.15), 0.45)
        scaled_px = max(int(round(fixed_px * perspective_scale)), 12)

        mask = render_line_at_size(
            text=text,
            size_px=scaled_px,
            family_key=family_key,
            target_box_w=fixed_block_w,
            can_justify=can_justify,
            align_mode=align_mode,
            probe_draw=probe_draw,
        )

        target_w, _ = mask.size

        # Inclinación simétrica estable respecto al centro fijo horizontal
        funnel_factor = (1.0 - norm_y) * (tilt * 0.35)
        if align_mode == "left":
            paste_x = int(round(fixed_block_left + (fixed_block_w * 0.5) * funnel_factor))
        elif align_mode == "right":
            paste_x = int(round((fixed_block_right - target_w) - (fixed_block_w * 0.5) * funnel_factor))
        else:
            paste_x = fixed_center_x - (target_w // 2)

        paste_y = int(round(cursor_y))
        frame.paste(1, (paste_x, paste_y), mask)

        cursor_y += step_h * perspective_scale

    return frame


def build_transparent_gif() -> bytes:
    ep_clean = clean_str(episode)
    ti_clean = clean_str(title)
    bd_clean = clean_str(body)

    body_px = pt_to_canvas_px(font_size_pt)
    header_px = pt_to_canvas_px(font_size_pt + 5)

    font_header = get_font(header_px, font_family)
    font_body = get_font(body_px, font_family)
    rgb = hex_to_rgb(text_color)

    probe = Image.new("L", (WIDTH, HEIGHT), 0)
    probe_draw = ImageDraw.Draw(probe)

    max_wrap_w = int(WIDTH * TEXT_BLOCK_RATIO)

    raw_lines = []
    if ep_clean.strip():
        for ep_line, _ in wrap_lines(ep_clean.strip().upper(), font_header, max_wrap_w, probe_draw):
            bbox = probe_draw.textbbox((0, 0), ep_line, font=font_header, anchor="lt")
            raw_lines.append((ep_line, header_px, max(bbox[3] - bbox[1], 1), False))
    if ti_clean.strip():
        for ti_line, _ in wrap_lines(ti_clean.strip().upper(), font_header, max_wrap_w, probe_draw):
            bbox = probe_draw.textbbox((0, 0), ti_line, font=font_header, anchor="lt")
            raw_lines.append((ti_line, header_px, max(bbox[3] - bbox[1], 1), False))
    if ep_clean.strip() or ti_clean.strip():
        raw_lines.append(("", body_px, 1, False))

    for wrapped_line, can_just in wrap_lines(bd_clean, font_body, max_wrap_w, probe_draw):
        if not wrapped_line:
            raw_lines.append(("", body_px, 1, False))
        else:
            bbox = probe_draw.textbbox((0, 0), wrapped_line, font=font_body, anchor="lt")
            raw_lines.append((wrapped_line, body_px, max(bbox[3] - bbox[1], 1), can_just))

    if not raw_lines:
        raw_lines.append(("STAR WARS CRAWL", body_px, body_px, False))

    lines_data = [
        {
            "text": t,
            "fixed_px": px_sz,
            "base_h": th + 6,
            "can_justify": cj,
        }
        for (t, px_sz, th, cj) in raw_lines
    ]

    frames = [
        render_clean_gif_frame(
            lines_data=lines_data,
            progress=i / max(frames_count - 1, 1),
            rgb_color=rgb,
            tilt=tilt_strength,
            speed=scroll_speed,
            spacing=line_spacing,
            align_mode=alignment,
            family_key=font_family,
            probe_draw=probe_draw,
        )
        for i in range(frames_count)
    ]

    duration_ms = max(int(1000 / fps), 10)
    out = io.BytesIO()
    frames[0].save(
        out,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=duration_ms,
        loop=0,
        transparency=0,
        disposal=2,
    )
    return out.getvalue()


gif_bytes = build_transparent_gif()

col1, col2 = st.columns([2, 1])
with col1:
    st.subheader("Vista previa del GIF")
    st.image(gif_bytes, caption="GIF generado con transparencia", use_container_width=True)

with col2:
    st.subheader("Descargar")
    st.download_button(
        label="Descargar GIF transparente",
        data=gif_bytes,
        file_name="starwars_crawl_transparente.gif",
        mime="image/gif",
        use_container_width=True,
    )
    duracion_total = (frames_count * (1000 / fps)) / 1000
    st.caption(
        f"Tamaño: **{font_size_pt} pt** | Inclinación: **{int(tilt_strength * 100)}%** | "
        f"FPS: **{fps}** | Duración aprox.: **{duracion_total:.1f} s**"
    )
