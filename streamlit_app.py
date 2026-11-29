import io
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(page_title="Star Wars Crawl Studio", layout="wide")

st.title("Galactic Crawl Studio (GIF Transparente)")
st.caption("Genera una animación tipo intro de Star Wars con fondo transparente, texto centrado y ajustable.")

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
    font_size = st.slider(
        "Tamaño del texto",
        min_value=14,
        max_value=44,
        value=24,
        step=1,
    )
    line_spacing = st.slider(
        "Separación entre líneas (px)",
        min_value=14,
        max_value=56,
        value=26,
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

WIDTH, HEIGHT = 800, 450


def get_font(size: int):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "DejaVuSans-Bold.ttf",
        "arialbd.ttf",
        "arial.ttf",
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
            wrapped.append("")
            continue
        words = paragraph.split()
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                current = candidate
            else:
                if current:
                    wrapped.append(current)
                current = word
        if current:
            wrapped.append(current)
    return wrapped


def render_clean_gif_frame(
    lines_data,
    progress: float,
    rgb_color: tuple,
    tilt: float,
    speed: float,
    spacing: int,
) -> Image.Image:
    frame = Image.new("P", (WIDTH, HEIGHT), 0)
    palette = [0, 0, 0] + list(rgb_color) + [0] * (256 * 3 - 6)
    frame.putpalette(palette)

    draw = ImageDraw.Draw(frame)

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
        step_h = spacing if not text else max(base_h, spacing)

        if not text:
            cursor_y += step_h
            continue

        norm_y = min(max(cursor_y / HEIGHT, 0.0), 1.0)

        if cursor_y < HEIGHT * 0.14 or cursor_y > HEIGHT + 20:
            cursor_y += step_h
            continue

        # Escala uniforme según inclinación y profundidad vertical
        uniform_scale = max((1.0 - tilt) + tilt * (norm_y ** 1.2), 0.25)

        temp_w = item["tw"] + 12
        temp_h = item["th"] + 12
        temp_img = Image.new("L", (temp_w, temp_h), 0)
        temp_draw = ImageDraw.Draw(temp_img)
        temp_draw.text((6, 6), text, font=font, fill=255)

        target_w = max(int(temp_w * uniform_scale), 1)
        target_h = max(int(temp_h * uniform_scale), 1)
        resized = temp_img.resize((target_w, target_h), Image.Resampling.LANCZOS)

        mask = resized.point(lambda p: 255 if p > 110 else 0, mode="1")

        # Centrado horizontal exacto respecto al ancho del lienzo
        paste_x = (WIDTH - target_w) // 2
        paste_y = int(cursor_y)

        frame.paste(1, (paste_x, paste_y), mask)

        cursor_y += step_h * uniform_scale

    return frame


def build_transparent_gif() -> bytes:
    header_size = max(font_size + 4, 16)
    font_header = get_font(header_size)
    font_body = get_font(font_size)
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
        ))
    if title.strip():
        bbox = probe_draw.textbbox((0, 0), title.strip().upper(), font=font_header)
        raw_lines.append((
            title.strip().upper(),
            font_header,
            max(bbox[2] - bbox[0], 1),
            max(bbox[3] - bbox[1], 1),
        ))
    if episode.strip() or title.strip():
        raw_lines.append(("", font_body, 1, 1))

    for wrapped_line in wrap_lines(body, font_body, int(WIDTH * 0.72), probe_draw):
        if not wrapped_line:
            raw_lines.append(("", font_body, 1, 1))
        else:
            bbox = probe_draw.textbbox((0, 0), wrapped_line, font=font_body)
            raw_lines.append((
                wrapped_line,
                font_body,
                max(bbox[2] - bbox[0], 1),
                max(bbox[3] - bbox[1], 1),
            ))

    lines_data = [
        {
            "text": t,
            "font": f,
            "tw": tw,
            "th": th,
            "base_h": th + 4,
        }
        for (t, f, tw, th) in raw_lines
    ]

    frames = [
        render_clean_gif_frame(
            lines_data=lines_data,
            progress=i / max(frames_count - 1, 1),
            rgb_color=rgb,
            tilt=tilt_strength,
            speed=scroll_speed,
            spacing=line_spacing,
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
