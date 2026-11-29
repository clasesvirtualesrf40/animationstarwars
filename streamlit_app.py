import io
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(page_title="Star Wars Crawl Studio", layout="wide")

st.title("Galactic Crawl Studio (GIF Transparente)")
st.caption("Genera una animación tipo intro de Star Wars con fondo transparente, más suave y ajustable.")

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
        "Ajusta los cuadros y la velocidad para lograr "
        "un movimiento más suave y lento.",
        height=160,
    )
    text_color = st.color_picker("Color del texto", "#FFE81F")

    st.header("Suavidad y velocidad")
    frames_count = st.slider(
        "Cantidad de cuadros (más cuadros = más suavidad)",
        min_value=20,
        max_value=140,
        value=72,
        step=2,
    )
    frame_duration_ms = st.slider(
        "Duración por cuadro en ms (más alto = más lento)",
        min_value=30,
        max_value=250,
        value=90,
        step=5,
        help="Ejemplo: 72 cuadros a 90 ms ≈ 6.5 segundos de animación.",
    )
    scroll_distance_factor = st.slider(
        "Recorrido / lentitud del avance",
        min_value=0.35,
        max_value=1.50,
        value=0.75,
        step=0.05,
        help="Valores menores hacen que el texto avance más despacio en el mismo número de cuadros.",
    )
    tilt_strength = st.slider(
        "Inclinación en perspectiva",
        min_value=0.15,
        max_value=0.55,
        value=0.35,
        step=0.01,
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
    speed_factor: float,
) -> Image.Image:
    """
    Renderiza un cuadro con fondo transparente real para GIF (índice 0 reservado
    para transparencia y sin bordes semitransparentes que generen ruido).
    """
    # Usamos modo P (paleta) con índice 0 como transparente
    frame = Image.new("P", (WIDTH, HEIGHT), 0)
    palette = [0, 0, 0] + list(rgb_color) + [0] * (256 * 3 - 6)
    frame.putpalette(palette)

    draw = ImageDraw.Draw(frame)

    total_height = sum(item["height"] for item in lines_data)
    start_y = HEIGHT * 0.92
    end_y = -total_height - 40
    current_y = start_y - (progress * speed_factor) * (start_y - end_y)

    cursor_y = current_y
    for item in lines_data:
        line_h = item["height"]
        text = item["text"]
        font = item["font"]

        if not text:
            cursor_y += line_h
            continue

        # Posición vertical normalizada (0 arriba cerca del horizonte, 1 abajo)
        norm_y = min(max(cursor_y / HEIGHT, 0.0), 1.0)

        # Ocultar muy cerca del borde superior para simular desvanecimiento en el horizonte
        if cursor_y < HEIGHT * 0.14 or cursor_y > HEIGHT + 20:
            cursor_y += line_h
            continue

        # Escala en perspectiva: más angosto arriba, más amplio abajo
        perspective_scale = (1.0 - tilt) + tilt * (norm_y ** 1.25)

        bbox = draw.textbbox((0, 0), text, font=font)
        tw = max(bbox[2] - bbox[0], 1)
        th = max(bbox[3] - bbox[1], 1)

        # Dibujamos la línea nítida en un lienzo temporal en escala de grises
        temp_w = tw + 12
        temp_h = th + 12
        temp_img = Image.new("L", (temp_w, temp_h), 0)
        temp_draw = ImageDraw.Draw(temp_img)
        temp_draw.text((6, 6), text, font=font, fill=255)

        target_w = max(int(temp_w * perspective_scale), 1)
        target_h = max(int(temp_h * (0.75 + 0.25 * norm_y)), 1)
        resized = temp_img.resize((target_w, target_h), Image.Resampling.LANCZOS)

        # Umbral limpio para evitar píxeles grises sucios en GIF transparente
        mask = resized.point(lambda p: 255 if p > 110 else 0, mode="1")

        paste_x = (WIDTH - target_w) // 2
        paste_y = int(cursor_y)

        # Color de texto = índice 1 en la paleta
        frame.paste(1, (paste_x, paste_y), mask)

        cursor_y += line_h

    return frame


def build_transparent_gif() -> bytes:
    font_header = get_font(26)
    font_body = get_font(22)
    rgb = hex_to_rgb(text_color)

    probe = Image.new("L", (WIDTH, HEIGHT), 0)
    probe_draw = ImageDraw.Draw(probe)

    raw_lines = [
        (episode.strip().upper(), font_header, 38),
        (title.strip().upper(), font_header, 46),
        ("", font_body, 22),
    ]
    for wrapped_line in wrap_lines(body, font_body, int(WIDTH * 0.72), probe_draw):
        raw_lines.append((wrapped_line, font_body, 32))

    lines_data = [
        {"text": t, "font": f, "height": h}
        for (t, f, h) in raw_lines
    ]

    frames = [
        render_clean_gif_frame(
            lines_data=lines_data,
            progress=i / max(frames_count - 1, 1),
            rgb_color=rgb,
            tilt=tilt_strength,
            speed_factor=scroll_distance_factor,
        )
        for i in range(frames_count)
    ]

    out = io.BytesIO()
    frames[0].save(
        out,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=frame_duration_ms,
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
    duracion_total = (frames_count * frame_duration_ms) / 1000
    st.caption(f"Duración aproximada del ciclo: **{duracion_total:.1f} s**")
