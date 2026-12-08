
"""leaf_features.py - shared preprocessing + handcrafted feature extraction (traditional CV only)."""
import io, os, hashlib
import numpy as np
import cv2
from PIL import Image as PILImage
from scipy.fft import dctn
from skimage.feature import hog, graycomatrix, graycoprops

cv2.setNumThreads(1)

IMG_SIZE = 128
MAX_DECODE_SIDE = 256            # JPEG draft-mode decode (fast, deterministic) - used in training AND inference
HOG_ORIENTATIONS = 9
HOG_PIXELS_PER_CELL = (16, 16)
HOG_CELLS_PER_BLOCK = (2, 2)
GLCM_LEVELS = 32
GLCM_DISTANCES = [1, 2, 4]
GLCM_ANGLES = [0.0, np.pi / 4, np.pi / 2, 3 * np.pi / 4]
GLCM_PROPS = ["contrast", "dissimilarity", "homogeneity", "energy", "correlation", "ASM"]
HIST_BINS = 16
FEATURE_ORDER = ["hog", "glcm", "color"]
FEATURE_SETS = {"hog": ["hog"], "glcm_color": ["glcm", "color"], "hog_glcm_color": ["hog", "glcm", "color"]}

FEATURE_CONFIG = {
    "image_size": IMG_SIZE,
    "resize": "aspect-preserving letterbox, constant black padding, INTER_AREA/INTER_LINEAR",
    "decode": {"color_mode": "RGB", "jpeg_draft_max_side": MAX_DECODE_SIDE},
    "normalization": "pixel values scaled to [0,1] for HOG; histograms L1-normalised; channel stats scaled to [0,1]",
    "hog": {"orientations": HOG_ORIENTATIONS, "pixels_per_cell": list(HOG_PIXELS_PER_CELL),
            "cells_per_block": list(HOG_CELLS_PER_BLOCK), "block_norm": "L2-Hys", "transform_sqrt": True, "input": "grayscale"},
    "glcm": {"levels": GLCM_LEVELS, "distances": GLCM_DISTANCES, "angles_rad": [float(a) for a in GLCM_ANGLES],
             "properties": GLCM_PROPS, "symmetric": True, "normed": True, "input": "grayscale quantised to 32 levels"},
    "color": {"hist_bins_per_channel": HIST_BINS, "histograms": ["R", "G", "B", "H", "S", "V"],
              "statistics": ["mean RGB", "std RGB", "mean HSV", "std HSV"], "padding_excluded_via_mask": True},
    "feature_order": FEATURE_ORDER, "feature_sets": FEATURE_SETS, "dtype": "float32",
}


def source_bytes(source):
    """Raw encoded bytes of an image source (bytes / HF dict / path) or None."""
    if isinstance(source, dict):
        b = source.get("bytes")
        if b is not None:
            return bytes(b)
        p = source.get("path")
        if p and os.path.isfile(p):
            with open(p, "rb") as fh:
                return fh.read()
        return None
    if isinstance(source, (bytes, bytearray)):
        return bytes(source)
    if isinstance(source, (str, os.PathLike)) and os.path.isfile(source):
        with open(source, "rb") as fh:
            return fh.read()
    return None


def _array_to_rgb(arr):
    a = np.asarray(arr)
    if a.dtype != np.uint8:
        a = a.astype(np.float64)
        if np.isfinite(a).all() and a.size and a.max() <= 1.0:
            a = a * 255.0
        a = np.clip(np.nan_to_num(a), 0, 255).astype(np.uint8)
    if a.ndim == 2:
        a = np.stack([a] * 3, axis=-1)
    elif a.ndim == 3 and a.shape[2] == 1:
        a = np.repeat(a, 3, axis=2)
    elif a.ndim == 3 and a.shape[2] >= 4:
        a = a[:, :, :3]
    if a.ndim != 3 or a.shape[2] != 3:
        raise ValueError(f"unsupported array shape {np.shape(arr)}")
    return a


def load_rgb(source):
    """PIL image / numpy array / bytes / HF dict / path  ->  RGB uint8 array. Raises ValueError if invalid."""
    try:
        if isinstance(source, np.ndarray):
            arr = _array_to_rgb(source)
        else:
            if isinstance(source, PILImage.Image):
                img = source
            else:
                raw = source_bytes(source)
                if raw is None:
                    raise ValueError("image source is empty or unreadable")
                img = PILImage.open(io.BytesIO(raw))
                if img.format == "JPEG":
                    img.draft("RGB", (MAX_DECODE_SIDE, MAX_DECODE_SIDE))
            img.load()
            arr = np.asarray(img.convert("RGB"), dtype=np.uint8)
        if arr.ndim != 3 or arr.shape[0] < 2 or arr.shape[1] < 2:
            raise ValueError("image too small or malformed")
        return np.ascontiguousarray(arr)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"cannot decode image: {type(exc).__name__}: {exc}")


def letterbox(rgb, size=IMG_SIZE):
    """Resize keeping aspect ratio and pad to size x size. Returns (image, content_mask)."""
    h, w = rgb.shape[:2]
    scale = size / float(max(h, w))
    nh, nw = max(1, int(round(h * scale))), max(1, int(round(w * scale)))
    resized = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    top, left = (size - nh) // 2, (size - nw) // 2
    bottom, right = size - nh - top, size - nw - left
    img = cv2.copyMakeBorder(resized, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(0, 0, 0))
    mask = np.zeros((size, size), dtype=np.uint8)
    mask[top:top + nh, left:left + nw] = 255
    return img, mask


def hog_features(gray):
    g = gray.astype(np.float32) / 255.0
    return hog(g, orientations=HOG_ORIENTATIONS, pixels_per_cell=HOG_PIXELS_PER_CELL,
               cells_per_block=HOG_CELLS_PER_BLOCK, block_norm="L2-Hys", transform_sqrt=True,
               feature_vector=True).astype(np.float32)


def glcm_features(gray):
    q = ((gray.astype(np.uint16) * GLCM_LEVELS) // 256).astype(np.uint8)
    m = graycomatrix(q, GLCM_DISTANCES, GLCM_ANGLES, levels=GLCM_LEVELS, symmetric=True, normed=True)
    feats = [graycoprops(m, p).ravel() for p in GLCM_PROPS]
    return np.nan_to_num(np.concatenate(feats)).astype(np.float32)


def color_features(img, mask):
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    feats = []
    for im, ranges in ((img, (256, 256, 256)), (hsv, (180, 256, 256))):
        for c in range(3):
            h = cv2.calcHist([im], [c], mask, [HIST_BINS], [0, ranges[c]]).ravel()
            feats.append(h / max(float(h.sum()), 1e-8))
    inside = mask > 0
    for im, scale in ((img, np.array([255., 255., 255.])), (hsv, np.array([180., 255., 255.]))):
        px = im[inside].astype(np.float64) / scale
        feats.append(px.mean(axis=0)); feats.append(px.std(axis=0))
    return np.nan_to_num(np.concatenate(feats)).astype(np.float32)


def extract_features(rgb):
    """RGB uint8 -> ({'hog','glcm','color'}, preprocessed 128x128 RGB)."""
    img, mask = letterbox(rgb)
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    return {"hog": hog_features(gray), "glcm": glcm_features(gray), "color": color_features(img, mask)}, img


def phash_variants(img):
    """64-bit DCT perceptual hash of the 8 dihedral variants (4 rotations x optional flip) as uint64[8]."""
    g = cv2.resize(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32)
    out = []
    for flip in (False, True):
        base = g[:, ::-1] if flip else g
        for k in range(4):
            d = dctn(np.rot90(base, k), type=2, norm="ortho")[:8, :8].ravel()
            bits = (d > np.median(d[1:])).astype(np.uint8)
            out.append(int(np.packbits(bits).view(">u8")[0]))
    return np.array(out, dtype=np.uint64)


def process_image(source):
    """Single entry point used for the whole training set: decode, hash, extract. Never raises."""
    try:
        raw = None if isinstance(source, (np.ndarray, PILImage.Image)) else source_bytes(source)
        rgb = load_rgb(raw if raw is not None else source)
        feats, img = extract_features(rgb)
        return {"ok": True, "error": "", "feats": feats,
                "md5_bytes": hashlib.md5(raw).hexdigest() if raw is not None else "",
                "md5_pixels": hashlib.md5(img.tobytes()).hexdigest(), "phash": phash_variants(img)}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def features_from_source(source):
    """Inference-time feature dict from path / bytes / PIL / ndarray (raises ValueError if invalid)."""
    feats, _ = extract_features(load_rgb(source))
    return feats


def build_vector(feats, feature_set):
    return np.concatenate([feats[name] for name in FEATURE_SETS[feature_set]]).astype(np.float32)


def feature_dims():
    rng = np.random.default_rng(0)
    feats, _ = extract_features(rng.integers(0, 256, (IMG_SIZE, IMG_SIZE, 3), dtype=np.uint8))
    return {k: int(v.shape[0]) for k, v in feats.items()}
