import io
import os
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(page_title="Star Wars Crawl Studio", layout="wide")

st.title("Galactic Crawl Studio (GIF Transparente)")
st.caption("Genera una animación tipo intro de Star Wars con fondo transparente, perspectiva 3D real, estructura uniforme y texto nítido.")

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
        value=38,
        step=1,
    )
    tilt_strength = st.slider(
        "Inclinación en perspectiva",
        min_value=0.05,
        max_value=0.75,
        value=0.45,
        step=0.01,
        help="Controla qué tanto se inclina el texto hacia el horizonte superior.",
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
TEXT_BLOCK_RATIO = 0.84
SUPERSAMPLE = 2  # Renderizado 2x para máxima nitidez antes de proyectar


def pt_to_canvas_px(pt_value: float) -> int:
    return max(int(round(pt_value * 1.6)), 14)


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
    return paths


@st.cache_resource
def get_font(size_px: int, family_key: str):
    for font_name in find_system_font_paths(family_key):
        try:
            return ImageFont.truetype(font_name, size_px)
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


def find_perspective_coeffs(source_coords, target_coords):
    """Calcula los 8 coeficientes de transformación perspectiva para PIL."""
    matrix = []
    for s, t in zip(source_coords, target_coords):
        matrix.append([t[0], t[1], 1, 0, 0, 0, -s[0] * t[0], -s[0] * t[1]])
        matrix.append([0, 0, 0, t[0], t[1], 1, -s[1] * t[0], -s[1] * t[1]])

    # Resolución Gauss-Jordan sin dependencias externas
    n = 8
    aug = [row[:] + [val] for row, val in zip(matrix, [c for pt in source_coords for c in pt])]
    for i in range(n):
        pivot = i
        for r in range(i + 1, n):
            if abs(aug[r][i]) > abs(aug[pivot][i]):
                pivot = r
        aug[i], aug[pivot] = aug[pivot], aug[i]
        div = aug[i][i]
        if abs(div) < 1e-12:
            continue
        for c in range(i, n + 1):
            aug[i]
