import io
import math
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(page_title="Star Wars Crawl Studio", layout="wide")

st.title("Galactic Crawl Studio (Transparent GIF)")
st.caption("Genera una animación tipo intro de Star Wars con fondo transparente en formato GIF.")

with st.sidebar:
    st.header("Configuración")
    episode = st.text_input("Episodio", "EPISODE IV")
    title = st.text_input("Título", "A NEW TRANSPARENT HOPE")
    body = st.text_area(
        "Texto del crawl",
        "Es un período de guerra civil.\n\n"
        "Las naves espaciales rebeldes han logrado "
        "exportar animaciones con fondo transparente "
        "directamente desde el navegador.\n\n"
        "Elige cualquier color y descarga tu GIF listo "
        "para editar sobre cualquier escena.",
        height=160,
    )
    text_color = st.color_picker("Color del texto", "#FFE81F")
    frames_count = st.slider("Cantidad de cuadros (frames)", 16, 60, 30)
    fps = st.slider("Velocidad (FPS)", 8, 30, 15)
    tilt_strength = st.slider("Inclinación en perspectiva", 0.25, 0.75, 0.52)

WIDTH, HEIGHT = 640, 360


def get_font(size: int):
    for font_name in ("DejaVuSans-Bold.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(font_name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def hex_to_rgba(hex_color: str, alpha: int = 255):
    clean = hex_color.lstrip("#")
    r = int(clean[0:2], 16)
    g = int(clean[2:4], 16)
    b = int(clean[4:6], 16)
    return (r, g, b, alpha)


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


def build_transparent_gif() -> bytes:
    font_header = get_font(22)
    font_body = get_font(20)

    probe = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    probe_draw = ImageDraw.Draw(probe)
    lines = [
        (episode.upper(), font_header, True),
        (title.upper(), font_header, True),
        ("", font_body, False),
    ]
    for line in wrap_lines(body, font_body, int(WIDTH * 0.72), probe_draw):
        lines.append((line, font_body, False))

    line_height = 28
    total_text_h = max(len(lines) * line_height, 1)
    frames = []

    for idx in range(frames_count):
        progress = idx / max(frames_count - 1, 1)
        # Base con transparencia real (RGBA con alfa 0)
        base = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(base)

        scroll_y = (HEIGHT * 0.88) - progress * (HEIGHT * 0.88 + total_text_h)

        for i, (text, fnt, is_header) in enumerate(lines):
            if not text:
                continue
            y_pos = scroll_y + i * line_height
            if y_pos < -line_height or y_pos > HEIGHT + line_height:
                continue

            # Factor de profundidad: arriba más lejos (más angosto), abajo más cerca
            depth = min(max((y_pos + 40) / (HEIGHT + 40), 0.08), 1.0)
            scale_x = (1.0 - tilt_strength) + tilt_strength * (depth ** 1.35)

            # Desvanecimiento suave cerca del horizonte superior
            fade = min(max((y_pos - 20) / 110.0, 0.0), 1.0)
            alpha = int(255 * fade)
            if alpha <= 5:
                continue

            bbox = draw.textbbox((0, 0), text, font=fnt)
            tw = max(bbox[2] - bbox[0], 1)
            th = max(bbox[3] - bbox[1], 1)

            line_img = Image.new("RGBA", (tw + 8, th + 8), (0, 0, 0, 0))
            line_draw = ImageDraw.Draw(line_img)
            color_rgba = hex_to_rgba(text_color, alpha)
            line_draw.text((4, 4), text, font=fnt, fill=color_rgba)

            new_w = max(int(tw * scale_x) + 8, 1)
            new_h = max(int(th * (0.72 + 0.28 * depth)) + 8, 1)
            stretched = line_img.resize((new_w, new_h), Image.Resampling.BICUBIC)

            x_pos = (WIDTH - new_w) // 2
            base.alpha_composite(stretched, (x_pos, int(y_pos)))

        frames.append(base)

    out = io.BytesIO()
    duration_ms = int(1000 / fps)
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
    st.subheader("Vista previa del GIF generado")
    st.image(gif_bytes, caption="GIF con canal de transparencia", use_container_width=True)

with col2:
    st.subheader("Descargar")
    st.download_button(
        label="Descargar GIF transparente",
        data=gif_bytes,
        file_name="starwars_crawl_transparente.gif",
        mime="image/gif",
        use_container_width=True,
    )
    st.info(
        "Tip: Abre el GIF descargado en un editor de video o visor con fondo "
        "transparente para comprobar que no tiene fondo sólido."
    )
