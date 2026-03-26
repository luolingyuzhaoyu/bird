"""Feature extraction using ONNX Runtime with a MobileNet backbone."""

import numpy as np
import onnxruntime as ort
from PIL import Image

from core.image_loader import load_as_pil

# ImageNet normalization constants
_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


class FeatureExtractor:
    """Extracts feature vectors from images using an ONNX model."""

    def __init__(self, model_path: str) -> None:
        self.session = ort.InferenceSession(
            model_path, providers=["CPUExecutionProvider"]
        )
        self.input_name = self.session.get_inputs()[0].name

    def _load_image(self, img_path: str) -> Image.Image:
        """Load an image using the unified loader."""
        return load_as_pil(img_path)

    def preprocess_image(self, image: Image.Image) -> np.ndarray:
        """Preprocess a PIL image to an NCHW float32 tensor.

        Steps: resize to 224x224, normalize with ImageNet stats, transpose to NCHW.
        """
        img = image.convert("RGB").resize((224, 224), Image.LANCZOS)

        arr = np.array(img, dtype=np.float32) / 255.0
        arr = (arr - _MEAN) / _STD
        arr = arr.transpose(2, 0, 1)  # HWC -> CHW
        return np.expand_dims(arr, axis=0)  # NCHW

    def preprocess(self, img_path: str) -> np.ndarray:
        """Load and preprocess an image path to NCHW float32 tensor."""
        return self.preprocess_image(self._load_image(img_path))

    def extract_image(self, image: Image.Image) -> np.ndarray:
        """Extract a feature vector from a PIL image."""
        tensor = self.preprocess_image(image)
        outputs = self.session.run(None, {self.input_name: tensor})
        return outputs[0].flatten()

    def extract(self, img_path: str) -> np.ndarray:
        """Extract a feature vector from an image.

        Returns:
            1-D numpy array (the flattened model output).
        """
        return self.extract_image(self._load_image(img_path))
