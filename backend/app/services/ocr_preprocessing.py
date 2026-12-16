"""Opt-in preprocessing for photographs of printed contracts."""

from collections.abc import Callable

import numpy as np
from PIL import Image, ImageFilter, ImageOps

DebugImage = Callable[[str, Image.Image], None]

PREPROCESS_FLAGS = {
    "no-exif", "no-auto-orient", "perspective", "deskew", "quality", "glare", "background",
    "clahe", "unsharp", "scale", "adaptive", "paper-focus",
}


def _gray(image: Image.Image, orient: bool) -> Image.Image:
    if orient:
        image = ImageOps.exif_transpose(image)
    image.thumbnail((4096, 4096))
    if "A" in image.getbands() or "transparency" in image.info:
        alpha = image.convert("RGBA")
        image = Image.alpha_composite(Image.new("RGBA", image.size, "white"), alpha)
    return ImageOps.grayscale(image)


def orientation_candidates(image: Image.Image, flags: set[str]) -> tuple[Image.Image, ...]:
    """Identify sideways text by its line structure, independently of EXIF."""
    gray = _gray(image, "no-exif" not in flags)
    if "paper-focus" in flags and min(gray.size) >= 160:
        gray = Image.fromarray(_focus_sheet(np.asarray(gray)))
    if "no-auto-orient" in flags or min(gray.size) < 100:
        return (gray,)

    import cv2

    sample = gray.copy()
    sample.thumbnail((900, 900))
    ink = cv2.adaptiveThreshold(np.asarray(sample), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                cv2.THRESH_BINARY_INV, 31, 13)

    def line_strength(mask):
        joined = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((1, 17), np.uint8))
        _, _, stats, _ = cv2.connectedComponentsWithStats(joined)
        _, _, w, h, area = stats[1:].T
        likely = ((w >= max(35, mask.shape[1] * .10)) & (h >= 4) & (h < mask.shape[0] * .08)
                  & (w > h * 5) & (area > 2.6 * w))
        return int(likely.sum()), int(w[likely].sum())

    _, horizontal = line_strength(ink)
    count, vertical = line_strength(ink.T)
    if count < 5 or vertical < horizontal * 2.5:
        return (gray,)

    # In a sideways photo the margins beside the page appear at the top and
    # bottom. Trim those before rotation, preserving the clipped text edges.
    paper = Image.fromarray(_trim_paper_band(np.asarray(gray)))
    return (paper.transpose(Image.Transpose.ROTATE_90),
            paper.transpose(Image.Transpose.ROTATE_270))


def _focus_sheet(gray):
    """Isolate one bright sheet before background labels can affect orientation."""
    import cv2

    height, width = gray.shape
    ratio = min(1., 1100 / max(height, width))
    sample = cv2.resize(gray, None, fx=ratio, fy=ratio, interpolation=cv2.INTER_AREA)
    h, w = sample.shape
    smooth = cv2.medianBlur(sample, 5)
    center = smooth[h // 4:3 * h // 4, w // 4:3 * w // 4]
    paper = float(np.percentile(center, 75))
    if paper < 125:
        return gray
    bright = (smooth >= paper - 48).astype(np.uint8)
    size = max(5, (min(h, w) // 55) | 1)
    joined = cv2.morphologyEx(bright, cv2.MORPH_CLOSE, np.ones((size, size), np.uint8))
    contours, _ = cv2.findContours(joined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return gray
    main = max(contours, key=cv2.contourArea)
    hull = cv2.convexHull(main)
    area = cv2.contourArea(hull)
    if not .32 * sample.size < area < .97 * sample.size or cv2.contourArea(main) < .91 * area:
        return gray
    polygon = cv2.approxPolyDP(hull, .009 * cv2.arcLength(hull, True), True)
    if not 4 <= len(polygon) <= 8 or cv2.pointPolygonTest(polygon, (w / 2, h / 2), False) < 0:
        return gray
    mask = np.zeros_like(bright)
    cv2.fillConvexPoly(mask, polygon, 1)
    # Reject internal panels and multiple sheets, including dark frames around tables.
    outside = smooth[mask == 0]
    if bright[mask == 1].mean() < .72 or np.percentile(outside, 80) > paper - 55:
        return gray
    points = polygon.reshape(-1, 2)
    x, y, cw, ch = cv2.boundingRect(hull)
    if area >= .99 * (cw - 1) * (ch - 1):
        # Preserve original pixels for an axis-aligned page, even if two sides are clipped.
        return gray[int(y / ratio):round((y + ch) / ratio), int(x / ratio):round((x + cw) / ratio)]
    clipped = np.any((points <= 2) | (points >= [w - 3, h - 3]))
    coords = points.astype(np.float32) * np.float32([width / w, height / h])
    if not clipped and len(coords) == 4:
        result = _rectify(gray, coords)
        if result is not None:
            return cv2.copyMakeBorder(result, 12, 12, 12, 12, cv2.BORDER_CONSTANT, value=255)

    # Clipped corners are not real page corners. Retain edge text without stretching it.
    region = np.zeros_like(gray)
    cv2.fillConvexPoly(region, np.rint(coords).astype(np.int32), 255)
    pad = max(2, round(3 / ratio))
    region = cv2.dilate(region, np.ones((2 * pad + 1,) * 2, np.uint8))
    x, y, cw, ch = cv2.boundingRect(region)
    return np.where(region[y:y+ch, x:x+cw], gray[y:y+ch, x:x+cw], 255)


def _rectify(gray, points):
    import cv2

    height, width = gray.shape
    top, bottom = np.argsort(points[:, 1]).reshape(2, 2)
    tl, tr = points[top[np.argsort(points[top, 0])]]
    bl, br = points[bottom[np.argsort(points[bottom, 0])]]
    corners = np.float32([tl, tr, br, bl])
    w = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)))
    h = int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))
    if not cv2.isContourConvex(corners) or min(w, h) < min(width, height) * .45 or not .4 < w / h < 2.5:
        return None
    matrix = cv2.getPerspectiveTransform(
        corners, np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    )
    return cv2.warpPerspective(gray, matrix, (w, h), borderMode=cv2.BORDER_REPLICATE)


def _paper(gray):
    import cv2

    height, width = gray.shape
    ratio = min(1, 1000 / max(height, width))
    small = cv2.resize(gray, None, fx=ratio, fy=ratio, interpolation=cv2.INTER_AREA)
    edges = cv2.Canny(cv2.GaussianBlur(small, (5, 5), 0), 35, 105)
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True)[:12]:
        if cv2.contourArea(contour) < small.size * .42:
            break
        polygon = cv2.approxPolyDP(contour, .022 * cv2.arcLength(contour, True), True)
        if len(polygon) != 4 or not cv2.isContourConvex(polygon):
            continue
        points = polygon.reshape(4, 2).astype(np.float32) / ratio
        if min(points[:, 0].min(), points[:, 1].min()) < 2:
            continue
        if points[:, 0].max() > width - 3 or points[:, 1].max() > height - 3:
            continue
        result = _rectify(gray, points)
        if result is not None:
            return result

    return _trim_paper_band(gray, small=small, ratio=ratio)


def _trim_paper_band(gray, *, small=None, ratio=None):
    import cv2

    # A cropped sheet can still have strong, nearly horizontal top/bottom edges.
    # Require agreement across the central width, leave padding, and never trim sides.
    height = gray.shape[0]
    if small is None:
        ratio = min(1, 1000 / max(gray.shape))
        small = cv2.resize(gray, None, fx=ratio, fy=ratio, interpolation=cv2.INTER_AREA)
    h, w = small.shape
    band = cv2.GaussianBlur(small[:, w // 10: w - w // 10], (5, 5), 0).astype(np.float32)
    if min(band.shape) < 45:
        return gray
    delta = max(3, round(h * .012))
    change = band[2 * delta:] - band[:-2 * delta]
    rise = (change > 22).mean(axis=1)
    fall = (change < -22).mean(axis=1)
    top_limit = int(h * .32)
    bottom_start = int(h * .67)
    top = int(rise[:top_limit].argmax()) if len(rise[:top_limit]) else 0
    bottom = bottom_start + int(fall[bottom_start:].argmax()) if len(fall[bottom_start:]) else len(fall) - 1
    y0 = max(0, int((top - delta) / ratio)) if rise[top] >= .70 else 0
    y1 = min(height, int((bottom + 3 * delta) / ratio)) if fall[bottom] >= .70 else height
    return gray[y0:y1] if y1 - y0 >= height * .52 else gray


def _deskew(gray):
    import cv2

    h, w = gray.shape
    factor = min(1., 1100 / max(h, w))
    small = cv2.resize(gray, None, fx=factor, fy=factor, interpolation=cv2.INTER_AREA)
    ink = cv2.adaptiveThreshold(small, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 11)
    ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((1, max(7, small.shape[1] // 75)), np.uint8))
    lines = cv2.HoughLinesP(ink, 1, np.pi / 720, 32, minLineLength=max(28, small.shape[1] // 9), maxLineGap=12)
    if lines is None:
        return gray
    segments = lines.reshape(-1, 4)
    dx = segments[:, 2] - segments[:, 0]
    dy = segments[:, 3] - segments[:, 1]
    angles = np.degrees(np.arctan2(dy, dx))
    angles = (angles + 90) % 180 - 90
    plausible = angles[np.abs(angles) < 15]
    if len(plausible) < 4:
        return gray
    angle = float(np.median(plausible))
    if np.median(np.abs(plausible - angle)) > 2.5 or abs(angle) < .25:
        return gray
    matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
    cosine, sine = np.abs(matrix[0, :2])
    new_w, new_h = int(w * cosine + h * sine + 1), int(h * cosine + w * sine + 1)
    matrix[:, 2] += ((new_w - w) / 2, (new_h - h) / 2)
    return cv2.warpAffine(gray, matrix, (new_w, new_h), flags=cv2.INTER_CUBIC, borderValue=255)


def _glare_mask(gray, *, small_only=True):
    import cv2

    h, w = gray.shape
    # Small saturated islands surrounded by darker paper. Normal white backgrounds
    # and large saturated regions are excluded from inpainting.
    local = cv2.GaussianBlur(gray, (0, 0), max(5, min(h, w) / 45))
    hotspots = ((gray >= 250) & (local < 231)).astype(np.uint8)
    hotspots = cv2.morphologyEx(hotspots, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    _, labels, stats, _ = cv2.connectedComponentsWithStats(hotspots)
    sizes = stats[:, cv2.CC_STAT_AREA]
    maximum = .002 if small_only else .18
    valid = (sizes >= max(12, gray.size * .000025)) & (sizes <= gray.size * maximum)
    valid[0] = False
    return valid[labels].astype(np.uint8) * 255


def _quality(gray):
    import cv2

    h, w = gray.shape
    core = gray[h // 12:h - h // 12, w // 12:w - w // 12]
    factor = min(1., 1050 / max(core.shape))
    sample = cv2.resize(core, None, fx=factor, fy=factor, interpolation=cv2.INTER_AREA)
    low, median, high = np.percentile(sample, [5, 50, 95])
    messages = []
    if median < 75:
        messages.append("Ảnh quá tối.")
    if (sample >= 250).mean() > .91 and high - low < 22:
        messages.append("Ảnh bị cháy sáng hoặc thiếu chi tiết chữ.")
    if max(sample.shape) < 500 or (cv2.Laplacian(sample, cv2.CV_64F).var() < 18 and high - low < 100):
        messages.append("Ảnh có thể bị mờ hoặc độ phân giải thấp.")
    # Dark glyphs on uniformly white scans also depress the local mean.
    if median < 250 and (_glare_mask(sample, small_only=False) > 0).mean() > .003:
        messages.append("Ảnh có vùng nghi lóa.")
    return messages


def _scale(gray):
    import cv2

    h, w = gray.shape
    mask = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 12)
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    _, _, widths, heights, area = stats[1:].T
    glyphs = heights[(heights >= 6) & (heights < h * .04) & (widths >= 3) &
                     (widths < heights * 2) & (area > widths * heights * .12)]
    if len(glyphs) >= 30:
        target = 35 / float(np.median(glyphs))
    else:
        target = 2300 / w
    factor = min(2500 / w, 4200 / h, 3., target)
    if .93 <= factor <= 1.07:
        return gray
    return cv2.resize(gray, None, fx=factor, fy=factor,
                      interpolation=cv2.INTER_CUBIC if factor > 1 else cv2.INTER_AREA)


def prepare_image(
    image: Image.Image, flags: set[str], debug: DebugImage | None = None,
) -> tuple[Image.Image, list[str]]:
    gray_image = _gray(image, "no-exif" not in flags)
    if debug:
        debug("00-gray", gray_image)
    enabled = flags & (PREPROCESS_FLAGS - {"no-exif", "no-auto-orient"})
    if not enabled or min(gray_image.size) < 40:
        quality = ["Ảnh quá nhỏ để đọc tin cậy."] if "quality" in flags and min(gray_image.size) < 40 else []
        return gray_image, quality

    import cv2

    gray = np.asarray(gray_image)
    if "perspective" in flags:
        gray = _paper(gray)
        if debug:
            debug("01-paper", Image.fromarray(gray))
    if "deskew" in flags:
        gray = _deskew(gray)
        if debug:
            debug("02-deskew", Image.fromarray(gray))
    quality = _quality(gray) if "quality" in flags else []
    steps = (
        ("glare", lambda a: cv2.inpaint(a, _glare_mask(a), 3, cv2.INPAINT_TELEA)),
        ("background", lambda a: cv2.divide(
            a, np.maximum(32, cv2.GaussianBlur(a, (0, 0), max(8, min(a.shape) / 32))), scale=225)),
        ("clahe", lambda a: cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(a)),
        ("scale", _scale),
        ("unsharp", lambda a: np.asarray(Image.fromarray(a).filter(ImageFilter.UnsharpMask(1.1, 65, 4)))),
        ("adaptive", lambda a: cv2.adaptiveThreshold(
            a, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY,
            min(51, max(25, round(a.shape[1] / 55) * 2 + 1)), 13)),
    )
    for i, (name, operation) in enumerate(steps, 3):
        if name in flags:
            gray = operation(gray)
            if debug:
                debug(f"{i:02d}-{name}", Image.fromarray(gray))
    return Image.fromarray(gray), quality

