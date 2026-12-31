import io
from pathlib import Path
import threading

import httpx
import numpy as np
import onnxruntime as ort
from PIL import Image, UnidentifiedImageError

from app.core.config import get_settings

SIGLIP_ONNX_URL = (
    "https://huggingface.co/Marqo/marqo-fashionSigLIP/resolve/main/onnx/vision_model_int8.onnx"
)
SIGLIP_ONNX_FILENAME = "marqo_fashionSigLIP_vision_int8.onnx"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


class InvalidImageError(ValueError):
    """Raised when uploaded bytes cannot be decoded as a valid image."""


def _image_to_siglip_tensor(rgb_image: Image.Image) -> np.ndarray:
    """Convert an RGB PIL image to a (1, 3, 224, 224) float32 SigLIP tensor."""
    resized = rgb_image.resize((224, 224), Image.Resampling.BICUBIC)
    arr = np.asarray(resized, dtype=np.float32) / 255.0
    arr = (arr - 0.5) / 0.5
    return np.transpose(arr, (2, 0, 1))[None, ...]


def _decode_rgb_image(image_bytes: bytes) -> Image.Image:
    """Validate byte size and decode uploaded image bytes into RGB."""
    if not image_bytes:
        raise InvalidImageError("Uploaded image file is empty.")
    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise InvalidImageError("Image exceeds the 5 MB upload limit.")

    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            return img.convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidImageError("Could not decode uploaded file as a valid image.") from exc


def preprocess_siglip_image(image_bytes: bytes) -> np.ndarray:
    """Decode image bytes and apply exact Marqo-FashionSigLIP preprocessing."""
    rgb = _decode_rgb_image(image_bytes)
    return _image_to_siglip_tensor(rgb)


# Vertical crop regions (top_frac, bottom_frac) for full-body outfit photos
OUTFIT_REGIONS: tuple[tuple[str, str, float, float], ...] = (
    ("Topwear", "Upper Body (Topwear)", 0.05, 0.58),
    ("Bottomwear", "Lower Body (Bottomwear)", 0.38, 0.88),
    ("Shoes", "Footwear (Shoes)", 0.70, 1.00),
)


class SigLIPOnnxEncoder:
    """Lazy-loaded CPU ONNX Runtime encoder for Marqo/marqo-fashionSigLIP (INT8)."""

    def __init__(self, model_path: Path, download_url: str = SIGLIP_ONNX_URL) -> None:
        self.model_path = model_path
        self.download_url = download_url
        self._session: ort.InferenceSession | None = None
        self._input_name: str | None = None
        self._lock = threading.Lock()

    def _ensure_model_file(self) -> Path:
        if self.model_path.exists() and self.model_path.stat().st_size > 0:
            return self.model_path

        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.model_path.with_suffix(".tmp")

        with httpx.stream("GET", self.download_url, follow_redirects=True, timeout=120.0) as resp:
            resp.raise_for_status()
            with tmp_path.open("wb") as f:
                for chunk in resp.iter_bytes(chunk_size=1024 * 256):
                    f.write(chunk)

        tmp_path.replace(self.model_path)
        return self.model_path

    def _get_session(self) -> tuple[ort.InferenceSession, str]:
        if self._session is not None and self._input_name is not None:
            return self._session, self._input_name

        with self._lock:
            if self._session is None:
                model_file = self._ensure_model_file()
                opts = ort.SessionOptions()
                opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
                session = ort.InferenceSession(
                    str(model_file),
                    sess_options=opts,
                    providers=["CPUExecutionProvider"],
                )
                self._input_name = session.get_inputs()[0].name
                self._session = session
        return self._session, self._input_name  # type: ignore[return-value]

    def _encode_tensor(self, tensor: np.ndarray) -> list[float]:
        session, input_name = self._get_session()
        outputs = session.run(None, {input_name: tensor})

        # Pick the 2D pooled embedding [1, 768]
        emb = next(out for out in outputs if out.ndim == 2).astype(np.float32)
        norm = np.linalg.norm(emb, axis=-1, keepdims=True)
        emb = emb / np.clip(norm, 1e-12, None)
        return emb[0].tolist()

    def encode_image_bytes(self, image_bytes: bytes) -> list[float]:
        """Return an L2-normalized 768-d embedding vector for an uploaded image."""
        return self._encode_tensor(preprocess_siglip_image(image_bytes))

    def encode_outfit_regions(self, image_bytes: bytes) -> list[tuple[str, str, list[float]]]:
        """Crop a full-outfit photo into Upper/Lower/Footwear regions and encode each."""
        rgb = _decode_rgb_image(image_bytes)
        width, height = rgb.size
        results: list[tuple[str, str, list[float]]] = []
        for sub_category, label, top_frac, bottom_frac in OUTFIT_REGIONS:
            top = int(height * top_frac)
            bottom = max(top + 16, int(height * bottom_frac))
            crop = rgb.crop((0, top, width, min(height, bottom)))
            vec = self._encode_tensor(_image_to_siglip_tensor(crop))
            results.append((sub_category, label, vec))
        return results


_encoder_instance: SigLIPOnnxEncoder | None = None
_encoder_lock = threading.Lock()


def get_vision_encoder() -> SigLIPOnnxEncoder:
    """Return a singleton SigLIP ONNX encoder configured from Settings."""
    global _encoder_instance
    if _encoder_instance is None:
        with _encoder_lock:
            if _encoder_instance is None:
                settings = get_settings()
                model_path = Path(settings.model_cache_dir) / SIGLIP_ONNX_FILENAME
                _encoder_instance = SigLIPOnnxEncoder(model_path=model_path)
    return _encoder_instance
