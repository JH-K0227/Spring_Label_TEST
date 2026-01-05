# Spring Label_test.py
# 협력사 배포용: 설정 UI 완전 숨김
# 변경사항:
# - QR 스캔 시 표시되는 TEXT(qr_text)를 "가운데 칸(중간 박스)"에 한 줄로 출력
# - 한 줄 유지: 박스 폭에 맞게 폰트 크기 자동 축소
# - QR_BORDER는 qrcode에서 int만 허용 → 정수로 고정
# - ✅ LEFT TABLE(좌측 표) 픽셀 오차 보정: 남는 픽셀을 마지막 행에 몰아주고, 마지막 가로선은 생략

import io
from datetime import datetime, date

import streamlit as st
from PIL import Image, ImageDraw, ImageFont
import qrcode


# =========================
# ✅ 고정 설정값 (협력사 배포용)
# =========================
FONT_PATH = "NanumGothic.ttf"   # 같은 폴더에 넣기
STAMP_TEXT = ""                # 도장란 문구(빈값이면 미표시)
STAMP_H = 250                  # 도장란 높이(px)
QR_BOX_SIZE = 3                # QR 모듈 크기(픽셀)
QR_BORDER = 0                  # ✅ 반드시 정수(0 또는 1 권장)


# =========================
# Label Spec (Formtec 3114)
# =========================
DPI = 300
LABEL_W_MM = 99.1
LABEL_H_MM = 67.7
LABEL_W_PX = int(LABEL_W_MM / 25.4 * DPI)  # 1170
LABEL_H_PX = int(LABEL_H_MM / 25.4 * DPI)  # 800


# =========================
# Helpers
# =========================
def load_font(font_path: str, size: int) -> ImageFont.FreeTypeFont:
    """Load TTF font; fallback to default if not found."""
    try:
        return ImageFont.truetype(font_path, size)
    except Exception:
        return ImageFont.load_default()


def sanitize_qty(qty: str) -> str:
    if qty is None:
        return ""
    return qty.strip().replace(",", "")


def format_qty_display(qty: str) -> str:
    q = sanitize_qty(qty)
    if not q:
        return ""
    try:
        return f"{int(q):,}ea"
    except Exception:
        return f"{q}ea"


def fit_text_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_path: str,
    max_width: int,
    start_size: int,
    min_size: int = 10,
):
    """줄바꿈 없이 한 줄로 들어가도록 폰트 크기를 줄여서 반환"""
    size = start_size
    while size >= min_size:
        font = load_font(font_path, size)
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        if text_w <= max_width:
            return font
        size -= 1
    return load_font(font_path, min_size)


# =========================
# QR
# =========================
def build_qr_text(serial: str, supplier_code: str, part_name: str, qty: str) -> str:
    """
    QR 포맷(최종):
    [Serial][업체코드]#[품명]#[수량]
    예) T001234260102114235A06#A16645SS01#30000
    """
    serial = (serial or "").strip()
    supplier_code = (supplier_code or "").strip()
    part_name = (part_name or "").strip()
    qty = sanitize_qty(qty)
    return f"{serial}{supplier_code}#{part_name}#{qty}"


def make_qr_image(data: str, box_size: int = QR_BOX_SIZE, border: int = QR_BORDER) -> Image.Image:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


# =========================
# Label Rendering
# =========================
def draw_label(
    supplier_name: str,
    supplier_code: str,
    part_name: str,
    desc: str,
    qty: str,
    lot_text: str,
    deliver_date: str,
    qr_img: Image.Image,
    qr_text: str,   # ✅ 가운데 칸에 표시할 QR TEXT
    *,
    font_path: str = FONT_PATH,
    stamp_text: str = STAMP_TEXT,
    stamp_h: int = STAMP_H,
    w: int = LABEL_W_PX,
    h: int = LABEL_H_PX,
) -> Image.Image:
    # A안: 캔버스 유지 + 내용만 축소
    margin = 0
    outer_w = 3

    # Fonts (1단계 다운)
    f_title = load_font(font_path, 50)
    f_big = load_font(font_path, 38)
    f_mid = load_font(font_path, 32)
    f_small = load_font(font_path, 24)

    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)

    # Outer border
    d.rectangle([margin, margin, w - margin, h - margin], outline="black", width=outer_w)

    # -------------------------
    # Layout (메인 + 가운데 QR텍스트 + 하단 검사표)
    # -------------------------
    raw_h = 58                 # ✅ 가운데 칸 높이 (한 줄 텍스트용)
    main_h = int(h * 0.67)     # ✅ 메인영역 높이
    header_h = int(main_h * 0.18)

    left_w = int(w * 0.68)     # 좌측 표 폭
    right_x0 = margin + left_w

    x0, y0 = margin, margin
    x1 = w - margin

    main_y1 = main_h - margin  # 메인 영역 끝

    raw_y0 = main_h
    raw_y1 = raw_y0 + raw_h

    body_y0 = y0 + header_h
    body_y1 = main_y1

    insp_y0 = raw_y1
    insp_y1 = h - margin

    # -------------------------
    # Header (업체명 | 업체코드)
    # -------------------------
    d.rectangle([x0, y0, x1, y0 + header_h], outline="black", width=2)
    d.line([right_x0, y0, right_x0, y0 + header_h], fill="black", width=2)

    d.text((x0 + left_w // 2, y0 + header_h // 2), supplier_name, font=f_title, fill="black", anchor="mm")
    d.text((right_x0 + (x1 - right_x0) // 2, y0 + header_h // 2), supplier_code, font=f_title, fill="black", anchor="mm")

    # -------------------------
    # Body (좌측 표 + 우측 QR/도장)
    # -------------------------
    rows = [
        ("품명", part_name),
        ("Description", desc),
        ("수량", format_qty_display(qty)),
        ("LOT", lot_text),
        ("납품일자", deliver_date),
    ]
    label_col_w = int(left_w * 0.32)

    # ✅ 좌측 표 외곽
    d.rectangle([x0, body_y0, x0 + left_w, body_y1], outline="black", width=1)

    # ✅ 픽셀 오차 보정: 남는 픽셀을 마지막 행에 몰아주기
    n = len(rows)
    total_h = body_y1 - body_y0
    base = total_h // n
    rem = total_h % n

    heights = [base] * n
    heights[-1] += rem

    ys = [body_y0]
    for hh in heights:
        ys.append(ys[-1] + hh)

    for i, (k, v) in enumerate(rows):
        ry0 = ys[i]
        ry1 = ys[i + 1]

        # ✅ 마지막 행은 바깥 테두리와 겹치므로 가로선 생략(두께 뭉개짐 방지)
        if i < n - 1:
            d.line([x0, ry1, x0 + left_w, ry1], fill="black", width=2)

        # 세로 구분선
        d.line([x0 + label_col_w, ry0, x0 + label_col_w, ry1], fill="black", width=2)

        # 텍스트
        d.text((x0 + label_col_w // 2, (ry0 + ry1) // 2), k, font=f_mid, fill="black", anchor="mm")
        d.text((x0 + label_col_w + (left_w - label_col_w) // 2, (ry0 + ry1) // 2), v, font=f_big, fill="black", anchor="mm")

    # Right area (QR + Stamp)
    d.rectangle([right_x0, body_y0, x1, body_y1], outline="black", width=2)

    qr_area_y0 = body_y0
    qr_area_y1 = body_y1 - stamp_h
    if qr_area_y1 <= qr_area_y0 + 40:
        qr_area_y1 = qr_area_y0 + 40

    d.line([right_x0, qr_area_y1, x1, qr_area_y1], fill="black", width=2)

    # Place QR
    pad = 12
    qr_box_w = (x1 - right_x0) - pad * 2
    qr_box_h = (qr_area_y1 - qr_area_y0) - pad * 2
    qr_size = max(min(qr_box_w, qr_box_h), 10)

    qr_resized = qr_img.resize((qr_size, qr_size))
    qr_x = right_x0 + pad + (qr_box_w - qr_size) // 2
    qr_y = qr_area_y0 + pad + (qr_box_h - qr_size) // 2
    img.paste(qr_resized, (qr_x, qr_y))

    if (stamp_text or "").strip():
        d.text(((right_x0 + x1) // 2, (qr_area_y1 + body_y1) // 2),
               stamp_text, font=f_small, fill="black", anchor="mm")

    # -------------------------
    # Middle Raw Text Box
    # -------------------------
    d.rectangle([x0, raw_y0, x1, raw_y1], outline="black", width=2)

    pad_x = 40
    max_w = (x1 - x0) - pad_x * 2
    font_raw = fit_text_font(d, qr_text, font_path, max_w, start_size=30, min_size=30)

    d.text((x0 + pad_x, (raw_y0 + raw_y1) // 2), qr_text, font=font_raw, fill="black", anchor="lm")

    # -------------------------
    # Bottom Inspection Form
    # -------------------------
    d.rectangle([x0, insp_y0, x1, insp_y1], outline="black", width=2)

    insp_rows = 2
    insp_row_h = (insp_y1 - insp_y0) // insp_rows
    date_col_w = int(w * 0.24)

    d.line([x0 + date_col_w, insp_y0, x0 + date_col_w, insp_y1], fill="black", width=2)
    d.line([x0, insp_y0 + insp_row_h, x1, insp_y0 + insp_row_h], fill="black", width=2)

    d.text((x0 + date_col_w // 2, insp_y0 + insp_row_h // 2),
           "Date", font=f_mid, fill="black", anchor="mm")

    # ✅ 방법 A 패치
    base_x = x0 + date_col_w + 18
    tilde_gap = 270
    box_gap = 250

    def draw_insp_line(y_center: int, label: str):
        d.text((base_x, y_center), label, font=f_mid, fill="black", anchor="lm")
        label_w = d.textlength(label, font=f_mid)

        tilde_x = base_x + label_w + tilde_gap
        d.text((tilde_x, y_center), "~", font=f_mid, fill="black", anchor="lm")

        box_x = tilde_x + box_gap
        d.text((box_x, y_center), "[                    ]", font=f_mid, fill="black", anchor="lm")

    y_cut = insp_y0 + insp_row_h // 2
    y_mid = insp_y0 + insp_row_h + insp_row_h // 2

    draw_insp_line(y_cut, "절단내경")
    draw_insp_line(y_mid, "중간내경")

    return img


# =========================
# Streamlit UI
# =========================
st.set_page_config(page_title="Spring Label_test", layout="centered")
st.title("Spring Label_test")

st.markdown("### 🧾 라벨 입력")

c1, c2 = st.columns(2)
with c1:
    supplier_name = st.text_input("업체명", value="")
with c2:
    supplier_code = st.text_input("업체코드", value="")

part_name = st.text_input("품명", value="")
desc = st.text_input("Description", value="")

c3, c4 = st.columns(2)
with c3:
    qty = st.text_input("수량", value="")
with c4:
    lot_text = st.text_input("LOT", value="")

deliver_dt = st.date_input("납품일자", value=date.today())
deliver_date_str = deliver_dt.strftime("%Y-%m-%d")

st.divider()
st.markdown("### 🔩 QR 데이터")

now = datetime.now()
serial_auto = f"{lot_text}{now.strftime('%y%m%d%H%M%S')}"
serial = st.text_input("Serial(자동 생성)", value=serial_auto)

qr_text = build_qr_text(
    serial=serial,
    supplier_code=supplier_code,
    part_name=part_name,
    qty=qty,
)

st.code(qr_text, language="text")

col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
with col_btn2:
    clicked = st.button("✅ 라벨 생성", use_container_width=True)

if clicked:
    qr_img = make_qr_image(qr_text, box_size=QR_BOX_SIZE, border=QR_BORDER)

    label_img = draw_label(
        supplier_name=supplier_name,
        supplier_code=supplier_code,
        part_name=part_name,
        desc=desc,
        qty=qty,
        lot_text=lot_text,
        deliver_date=deliver_date_str,
        qr_img=qr_img,
        qr_text=qr_text,
        font_path=FONT_PATH,
        stamp_text=STAMP_TEXT,
        stamp_h=STAMP_H,
    )

    st.success("라벨 생성 완료")
    st.image(label_img, caption="미리보기", use_container_width=True)

    buf = io.BytesIO()
    label_img.save(buf, format="PNG")

    st.download_button(
        label="⬇️ PNG 다운로드",
        data=buf.getvalue(),
        file_name="spring_label_test.png",
        mime="image/png",
        use_container_width=True,
    )
