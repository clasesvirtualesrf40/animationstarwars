import io
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(page_title="Star Wars Crawl Studio", layout="wide")

st.title("Galactic Crawl Studio (GIF Transparente)")
st.caption("Genera una animación tipo intro de Star Wars con fondo transparente, texto más grande y nítido.")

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
    title = st.text_input("Título", "A NEW TRANSPARENT HOPE")
    body = st.text_area(
        "Texto del crawl",
        "Es un período de guerra civil.\n\n"
        "Las naves espaciales rebeldes han logrado "
        "exportar animaciones con fondo transparente "
        "para colocarlas sobre cualquier video.\n\n"
        "Ajusta el tamaño, el interlineado, la velocidad "
        "y los cuadros por segundo a tu gusto.",
        height=160,
    )
    text_color = st.color_picker("Color del texto", "#FFE81F")

    st.header("Tipografía y perspectiva")
    font_family = st.selectbox("Tipo de letra", list(FONT_OPTIONS.keys()))
    alignment_label = st.selectbox("Alineación", list(ALIGN_OPTIONS.keys()))
    alignment = ALIGN_OPTIONS[alignment_label]

    font_size = st.slider(
        "Tamaño del texto",
        min_value=20,
        max_value=64,
        value=34,
        step=1,
    )
    line_spacing = st.slider(
        "Separación entre líneas (px)",
        min_value=16,
        max_value=72,
        value=34,
        step=1,
    )
    tilt_strength = st.slider(
        "Inclinación en perspectiva",
        min_value=0.10,
        max_value=0.60,
        value=0.35,
        step=0.01,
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
        value=0.70,
        step=0.05,
        help="Controla qué tan rápido avanza el texto en el recorrido.",
    )

WIDTH, HEIGHT = 960, 540
TEXT_BLOCK_RATIO = 0.82


def get_font(size: int, family_key: str):
    candidates = FONT_OPTIONS.get(family_key, []) + [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "DejaVuSans-Bold.ttf",
    ]
    for font_name in candidates:
        try:
            return ImageFont.truetype(font_name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def hex_to_rgb(hex_color: str):
    clean = hex_color.lstrip("#")
    return (
        int(clean[0:2], 16),
        int(clean[2:4], 16),
        int(clean[4:6], 16),
    )


def wrap_lines(text: str, font: ImageFont.ImageFont, max_width: int, draw: ImageDraw.ImageDraw):
    wrapped = []
    for paragraph in text.splitlines():
        if not paragraph.strip():
            wrapped.append(("", False))
            continue
        words = paragraph.split()
        current = ""
        para_lines = []
        for word in words:
            candidate = f"{current} {word}".strip()
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                current = candidate
            else:
                if current:
                    para_lines.append(current)
                current = word
        if current:
            para_lines.append(current)
        for idx, line in enumerate(para_lines):
            is_last = idx == len(para_lines) - 1
            wrapped.append((line, not is_last))
    return wrapped


def render_justified_line(
    text: str,
    font: ImageFont.ImageFont,
    target_box_w: int,
    th: int,
    draw_probe: ImageDraw.ImageDraw,
) -> Image.Image:
    words = text.split()
    temp_h = th + 16
    temp_img = Image.new("L", (target_box_w + 16, temp_h), 0)
    temp_draw = ImageDraw.Draw(temp_img)

    if len(words) <= 1:
        temp_draw.text((8, 8), text, font=font, fill=255)
        return temp_img

    word_widths = []
    for w in words:
        b = draw_probe.textbbox((0, 0), w, font=font)
        word_widths.append(max(b[2] - b[0], 1))

    total_words_w = sum(word_widths)
    if total_words_w >= target_box_w:
        temp_draw.text((8, 8), text, font=font, fill=255)
        return temp_img

    gap = (target_box_w - total_words_w) / (len(words) - 1)
    cursor_x = 8.0
    for w, ww in zip(words, word_widths):
        temp_draw.text((int(round(cursor_x)), 8), w, font=font, fill=255)
        cursor_x += ww + gap

    return temp_img


def render_clean_gif_frame(
    lines_data,
    progress: float,
    rgb_color: tuple,
    tilt: float,
    speed: float,
    spacing: int,
    align_mode: str,
    probe_draw: ImageDraw.ImageDraw,
) -> Image.Image:
    frame = Image.new("P", (WIDTH, HEIGHT), 0)
    palette = [0, 0, 0] + list(rgb_color) + [0] * (256 * 3 - 6)
    frame.putpalette(palette)

    total_height = sum(
        (spacing if not item["text"] else max(item["base_h"], spacing))
        for item in lines_data
    )
    start_y = HEIGHT * 0.92
    end_y = -total_height - 30
    current_y = start_y - (progress * speed) * (start_y - end_y)

    cursor_y = current_y
    for item in lines_data:
        text = item["text"]
        font = item["font"]
        base_h = item["base_h"]
        can_justify = item["can_justify"]
        step_h = spacing if not text else max(base_h, spacing)

        if not text:
            cursor_y += step_h
            continue

        norm_y = min(max(cursor_y / HEIGHT, 0.0), 1.0)

        if cursor_y < HEIGHT * 0.10 or cursor_y > HEIGHT + 20:
            cursor_y += step_h
            continue

        # Escala uniforme con piso más alto para mantener el texto grande y legible
        uniform_scale = max((1.0 - tilt) + tilt * (norm_y ** 1.15), 0.42)

        if align_mode == "justify" and can_justify:
            box_w = int(WIDTH * TEXT_BLOCK_RATIO)
            temp_img = render_justified_line(text, font, box_w, item["th"], probe_draw)
        else:
            temp_w = item["tw"] + 16
            temp_h = item["th"] + 16
            temp_img = Image.new("L", (temp_w, temp_h), 0)
            temp_draw = ImageDraw.Draw(temp_img)
            temp_draw.text((8, 8), text, font=font, fill=255)

        target_w = max(int(round(temp_img.width * uniform_scale)), 1)
        target_h = max(int(round(temp_img.height * uniform_scale)), 1)

        # Reducción limpia y umbral firme para evitar borrosidad y parpadeo en GIF
        resized = temp_img.resize((target_w, target_h), Image.Resampling.BILINEAR)
        crisp_gray = resized.point(lambda p: 255 if p > 155 else 0, mode="L")
        mask = crisp_gray.resize((target_w, target_h), Image.Resampling.NEAREST).convert("1")

        block_w = int(round((WIDTH * TEXT_BLOCK_RATIO) * uniform_scale))
        block_left = (WIDTH - block_w) // 2
        block_right = block_left + block_w

        if align_mode == "left":
            paste_x = block_left
        elif align_mode == "right":
            paste_x = block_right - target_w
        else:
            paste_x = (WIDTH - target_w) // 2

        paste_y = int(round(cursor_y))

        frame.paste(1, (paste_x, paste_y), mask)

        cursor_y += step_h * uniform_scale

    return frame


def build_transparent_gif() -> bytes:
    header_size = max(font_size + 6, 22)
    font_header = get_font(header_size, font_family)
    font_body = get_font(font_size, font_family)
    rgb = hex_to_rgb(text_color)

    probe = Image.new("L", (WIDTH, HEIGHT), 0)
    probe_draw = ImageDraw.Draw(probe)

    raw_lines = []
    if episode.strip():
        bbox = probe_draw.textbbox((0, 0), episode.strip().upper(), font=font_header)
        raw_lines.append((
            episode.strip().upper(),
            font_header,
            max(bbox[2] - bbox[0], 1),
            max(bbox[3] - bbox[1], 1),
            False,
        ))
    if title.strip():
        bbox = probe_draw.textbbox((0, 0), title.strip().upper(), font=font_header)
        raw_lines.append((
            title.strip().upper(),
            font_header,
            max(bbox[2] - bbox[0], 1),
            max(bbox[3] - bbox[1], 1),
            False,
        ))
    if episode.strip() or title.strip():
        raw_lines.append(("", font_body, 1, 1, False))

    for wrapped_line, can_just in wrap_lines(body, font_body, int(WIDTH * TEXT_BLOCK_RATIO), probe_draw):
        if not wrapped_line:
            raw_lines.append(("", font_body, 1, 1, False))
        else:
            bbox = probe_draw.textbbox((0, 0), wrapped_line, font=font_body)
            raw_lines.append((
                wrapped_line,
                font_body,
                max(bbox[2] - bbox[0], 1),
                max(bbox[3] - bbox[1], 1),
                can_just,
            ))

    lines_data = [
        {
            "text": t,
            "font": f,
            "tw": tw,
            "th": th,
            "base_h": th + 4,
            "can_justify": cj,
        }
        for (t, f, tw, th, cj) in raw_lines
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
    st.caption(f"FPS configurados: **{fps}** | Duración aprox.: **{duracion_total:.1f} s**")
