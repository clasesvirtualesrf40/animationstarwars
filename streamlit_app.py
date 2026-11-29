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
        max_value=240,
        value=120,
        step=2,
    )
    fps = st.slider(
        "Cuadros por segundo (FPS)",
        min_value=4,
        max_value=30,
        value=15,
        step=1,
        help="Menos FPS da un aspecto más lento o pausado; más FPS aumenta la fluidez.",
    )
    scroll_speed = st.slider(
        "Velocidad de desplazamiento",
        min_value=0.01,
        max_value=1.50,
        value=0.15,
        step=0.01,
        help="Controla qué tan lento o rápido avanza el texto en el recorrido.",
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


def _compute_starwars_scale(y_pos: float, tilt: float) -> float:
    horizon_y = HEIGHT * 0.08
    span_y = max(HEIGHT - horizon_y, 1.0)
    depth_t = min(max((y_pos - horizon_y) / span_y, 0.0), 1.0)
    perspective_curve = depth_t ** 1.95
    min_scale = max(1.0 - tilt * 0.92, 0.14)
    max_scale = 1.0 + tilt * 0.55
    return min_scale + (max_scale - min_scale) * perspective_curve


def _compute_vertical_foreshortening(y_pos: float, tilt: float) -> float:
    horizon_y = HEIGHT * 0.08
    span_y = max(HEIGHT - horizon_y, 1.0)
    depth_t = min(max((y_pos - horizon_y) / span_y, 0.0), 1.0)
    foreshorten = 1.0 - (tilt * 0.42) * (1.0 - (depth_t ** 1.4))
    return max(foreshorten, 0.45)


def _compute_duration_ms(prepared_lines, spacing: int, tilt: float, speed: float, frames_cnt: int, fps_val: int) -> int:
    text_chars = sum(len(p["img_l"].mode) if p["img_l"] else 0 for p in prepared_lines)
    non_blank_lines = sum(1 for p in prepared_lines if not p["is_blank"])
    base_heights = [
        float(spacing if p["is_blank"] else max(p["base_h"], spacing))
        for p in prepared_lines
    ]
    total_h = sum(base_heights)
    volume_factor = (total_h / 180.0) + (non_blank_lines * 0.12) + (text_chars * 0.003)
    safe_speed = max(speed, 0.01)
    # Desplazamiento mucho más pausado y gradual en velocidades bajas (hasta 30s máx.)
    slowdown_multiplier = (0.35 / safe_speed) ** 0.85 if safe_speed < 0.35 else (0.35 / safe_speed)
    proportional_sec = min(max((3.5 + volume_factor * 2.2) * slowdown_multiplier, 2.5), 30.0)
    total_ms = int(round(proportional_sec * 1000))
    # Respeta la suavidad usando el mayor tiempo entre el cálculo proporcional y el FPS elegido
    fps_ms = max(int(round(1000 / max(fps_val, 1))), 20)
    prop_frame_ms = max(int(round(total_ms / max(frames_cnt, 1))), 20)
    per_frame_ms = max(prop_frame_ms, fps_ms)
    if per_frame_ms * max(frames_cnt, 1) > 30000:
        per_frame_ms = max(30000 // max(frames_cnt, 1), 20)
    return per_frame_ms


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

    base_heights = [
        float(spacing if p["is_blank"] else max(p["base_h"], spacing))
        for p in prepared_lines
    ]
    last_non_blank_h = next(
        (h for p, h in reversed(list(zip(prepared_lines, base_heights))) if not p["is_blank"]),
        base_heights[-1] if base_heights else 48.0,
    )

    start_y = HEIGHT * 0.80
    sim_y = start_y
    total_perspective_h = 0.0
    for h in base_heights:
        sc = _compute_starwars_scale(sim_y, tilt)
        v_sc = _compute_vertical_foreshortening(sim_y, tilt)
        step_px = h * sc * v_sc
        total_perspective_h += step_px
        sim_y += step_px

    end_y = -(total_perspective_h + last_non_blank_h * 1.5 + 50.0)
    total_travel = start_y - end_y

    # Interpolación suavizada (quintic ease-in-out ligero) mezclada con avance lineal para movimiento fluido y constante
    clamped_p = min(max(progress, 0.0), 1.0)
    quintic_p = clamped_p * clamped_p * clamped_p * (clamped_p * (clamped_p * 6.0 - 15.0) + 10.0)
    blended_p = 0.85 * clamped_p + 0.15 * quintic_p
    current_y = start_y - blended_p * total_travel

    fixed_center_x = WIDTH * 0.5
    fixed_block_w = float(WIDTH * TEXT_BLOCK_RATIO)

    cursor_y_float = float(current_y)
    for p, base_h in zip(prepared_lines, base_heights):
        horiz_scale = _compute_starwars_scale(cursor_y_float, tilt)
        vert_scale = horiz_scale * _compute_vertical_foreshortening(cursor_y_float, tilt)
        step_h = base_h * vert_scale

        if p["is_blank"]:
            cursor_y_float += step_h
            continue

        src_img = p["img_l"]
        exact_w = src_img.width * horiz_scale
        exact_h = src_img.height * vert_scale
        new_w = max(int(round(exact_w)), 1)
        new_h = max(int(round(exact_h)), 1)

        if cursor_y_float + new_h < -60 or cursor_y_float > HEIGHT + 60:
            cursor_y_float += step_h
            continue

        scaled_l = src_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        mask = scaled_l.point(lambda val: 255 if val > 68 else 0, mode="1")

        scaled_pad_x = p["pad_x"] * horiz_scale
        scaled_pad_y = p["pad_y"] * vert_scale
        scaled_text_w = p["tw"] * horiz_scale
        scaled_block_w = fixed_block_w * horiz_scale
        scaled_block_left = fixed_center_x - (scaled_block_w * 0.5)
        scaled_block_right = scaled_block_left + scaled_block_w

        if align_mode == "left":
            exact_paste_x = scaled_block_left - scaled_pad_x
        elif align_mode == "right":
            exact_paste_x = scaled_block_right - scaled_text_w - scaled_pad_x
        else:
            exact_paste_x = fixed_center_x - (exact_w * 0.5)

        paste_x = int(round(exact_paste_x))
        paste_y = int(round(cursor_y_float - scaled_pad_y))
        frame.paste(1, (paste_x, paste_y), mask)

        cursor_y_float += step_h

    return frame


def build_transparent_gif() -> tuple[bytes, int]:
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
            raw_lines.append((ep_line, header_px, text_height(probe_draw, ep_line, font_header), False))
    if ti_clean.strip():
        for ti_line, _ in wrap_lines(ti_clean.strip().upper(), font_header, max_wrap_w, probe_draw):
            raw_lines.append((ti_line, header_px, text_height(probe_draw, ti_line, font_header), False))
    if ep_clean.strip() or ti_clean.strip():
        raw_lines.append(("", body_px, 1, False))

    for wrapped_line, can_just in wrap_lines(bd_clean, font_body, max_wrap_w, probe_draw):
        if not wrapped_line:
            raw_lines.append(("", body_px, 1, False))
        else:
            raw_lines.append((wrapped_line, body_px, text_height(probe_draw, wrapped_line, font_body), can_just))

    if not raw_lines:
        raw_lines.append(("STAR WARS CRAWL", body_px, body_px, False))

    lines_data = [
        {
            "text": t,
            "fixed_px": px_sz,
            "base_h": th + 8,
            "can_justify": cj,
        }
        for (t, px_sz, th, cj) in raw_lines
    ]

    prepared_lines = build_base_line_images(
        lines_data=lines_data,
        family_key=font_family,
        align_mode=alignment,
        probe_draw=probe_draw,
    )

    frames = [
        render_clean_gif_frame(
            prepared_lines=prepared_lines,
            progress=i / max(frames_count - 1, 1),
            rgb_color=rgb,
            tilt=tilt_strength,
            speed=scroll_speed,
            spacing=line_spacing,
            align_mode=alignment,
        )
        for i in range(frames_count)
    ]

    duration_ms = _compute_duration_ms(
        prepared_lines=prepared_lines,
        spacing=line_spacing,
        tilt=tilt_strength,
        speed=scroll_speed,
        frames_cnt=frames_count,
        fps_val=fps,
    )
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
    return out.getvalue(), duration_ms


gif_bytes, frame_duration_ms = build_transparent_gif()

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
    duracion_total = min((frames_count * frame_duration_ms) / 1000, 30.0)
    st.caption(
        f"Tamaño: **{font_size_pt} pt** | Inclinación: **{int(tilt_strength * 100)}%** | "
        f"FPS: **{fps}** | Duración aprox.: **{duracion_total:.1f} s**"
    )
