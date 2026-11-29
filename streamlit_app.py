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
            aug[i][c] /= div
        for r in range(n):
            if r != i:
                factor = aug[r][i]
                for c in range(i, n + 1):
                    aug[r][c] -= factor * aug[i][c]

    return [aug[i][n] for i in range(n)]


def build_text_sheet(
    ep_text: str,
    ti_text: str,
    bd_text: str,
    pt_size: int,
    spacing_px: int,
    align_mode: str,
    family_key: str,
) -> Image.Image:
    """
    Construye una sola lámina de texto uniforme con el tamaño en pt exacto,
    los saltos de línea fijos y la alineación elegida.
    """
    ss = SUPERSAMPLE
    sheet_w = WIDTH * ss
    block_w = int(round(sheet_w * TEXT_BLOCK_RATIO))
    block_left = (sheet_w - block_w) // 2

    body_px = pt_to_canvas_px(pt_size) * ss
    header_px = pt_to_canvas_px(pt_size + 5) * ss
    step_px = spacing_px * ss

    font_header = get_font(header_px, family_key)
    font_body = get_font(body_px, family_key)

    probe = Image.new("L", (sheet_w, 200), 0)
    probe_draw = ImageDraw.Draw(probe)

    entries = []
    if ep_text.strip():
        for line, _ in wrap_lines(ep_text.strip().upper(), font_header, block_w, probe_draw):
            entries.append((line, font_header, False, "center"))
    if ti_text.strip():
        for line, _ in wrap_lines(ti_text.strip().upper(), font_header, block_w, probe_draw):
            entries.append((line, font_header, False, "center"))
    if ep_text.strip() or ti_text.strip():
        entries.append(("", font_body, False, align_mode))

    for line, can_just in wrap_lines(bd_text, font_body, block_w, probe_draw):
        entries.append((line, font_body, can_just, align_mode))

    # Calcular altura total exacta de la lámina uniforme
    line_heights = []
    for text, fnt, _, _ in entries:
        if not text:
            line_heights.append(step_px)
        else:
            b = probe_draw.textbbox((0, 0), text, font=fnt)
            th = max(b[3] - b[1], 1)
            line_heights.append(max(th + 8 * ss, step_px))

    total_h = max(sum(line_heights) + 40 * ss, 200)
    sheet = Image.new("L", (sheet_w, total_h), 0)
    draw = ImageDraw.Draw(sheet)

    cursor_y = 20 * ss
    for (text, fnt, can_just, line_align), lh in zip(entries, line_heights):
        if not text:
            cursor_y += lh
            continue

        if line_align == "justify" and can_just:
            words = text.split()
            if len(words) <= 1:
                draw.text((block_left, cursor_y), text, font=fnt, fill=255)
            else:
                word_widths = [max(draw.textbbox((0, 0), w, font=fnt)[2] - draw.textbbox((0, 0), w, font=fnt)[0], 1) for w in words]
                total_words_w = sum(word_widths)
                if total_words_w >= block_w:
                    draw.text((block_left, cursor_y), text, font=fnt, fill=255)
                else:
                    gap = (block_w - total_words_w) / (len(words) - 1)
                    cx = float(block_left)
                    for w, ww in zip(words, word_widths):
                        draw.text((int(round(cx)), cursor_y), w, font=fnt, fill=255)
                        cx += ww + gap
        else:
            b = draw.textbbox((0, 0), text, font=fnt)
            tw = max(b[2] - b[0], 1)
            if line_align == "left":
                tx = block_left
            elif line_align == "right":
                tx = block_left + block_w - tw
            else:
                tx = (sheet_w - tw) // 2
            draw.text((tx, cursor_y), text, font=fnt, fill=255)

        cursor_y += lh

    return sheet


def build_transparent_gif() -> bytes:
    rgb = hex_to_rgb(text_color)
    sheet = build_text_sheet(
        ep_text=episode,
        ti_text=title,
        bd_text=body,
        pt_size=font_size_pt,
        spacing_px=line_spacing,
        align_mode=alignment,
        family_key=font_family,
    )

    ss = SUPERSAMPLE
    stage_w = WIDTH * ss
    stage_h = HEIGHT * ss
    sheet_w, sheet_h = sheet.size

    # Precalcular coeficientes de perspectiva 3D (inclinación tipo Star Wars)
    top_inset = stage_w * (tilt_strength * 0.46)
    horizon_y = stage_h * 0.06
    src_quad = [(0, 0), (stage_w, 0), (stage_w, stage_h), (0, stage_h)]
    dst_quad = [
        (top_inset, horizon_y),
        (stage_w - top_inset, horizon_y),
        (stage_w, stage_h),
        (0, stage_h),
    ]
    coeffs = find_perspective_coeffs(src_quad, dst_quad)

    start_y = stage_h * 0.96
    end_y = -float(sheet_h) - 20 * ss
    total_travel = start_y - end_y

    frames = []
    for i in range(frames_count):
        progress = i / max(frames_count - 1, 1)
        scroll_y = start_y - (progress * scroll_speed) * total_travel

        # Ventana plana donde se desliza la lámina uniforme sin deformar sus renglones
        flat_stage = Image.new("L", (stage_w, stage_h), 0)
        paste_y = int(round(scroll_y))

        # Recorte eficiente de la porción visible de la lámina
        vis_top = max(0, -paste_y)
        vis_bottom = min(sheet_h, stage_h - paste_y)
        if vis_bottom > vis_top:
            crop_band = sheet.crop((0, vis_top, sheet_w, vis_bottom))
            flat_stage.paste(crop_band, (0, paste_y + vis_top))

        # Proyectar en perspectiva 3D
        warped_hi = flat_stage.transform(
            (stage_w, stage_h),
            Image.Transform.PERSPECTIVE,
            coeffs,
            resample=Image.Resampling.BILINEAR,
        )

        # Reducir de 2x a 1x con umbral nítido para evitar borrosidad en el GIF
        warped_1x = warped_hi.resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR)
        mask = warped_1x.point(lambda p: 255 if p > 115 else 0, mode="1")

        frame = Image.new("P", (WIDTH, HEIGHT), 0)
        palette = [0, 0, 0] + list(rgb) + [0] * (256 * 3 - 6)
        frame.putpalette(palette)
        frame.paste(1, (0, 0), mask)
        frames.append(frame)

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
