"""Optional local Depth Anything V2 Small inference for stereo depth refinement."""
from pathlib import Path
import hashlib
import sys

import cv2
import numpy as np

CACHE = Path(__file__).resolve().parent.parent / "tmp"
MODEL = CACHE / "depth-small.onnx"
SHA256 = "2df6223f206b5164e21f664ace61dabeb9bb6a49b8b5a3e00510b4807d0f5b04"


class DepthPrior:
    def __init__(self):
        if hashlib.sha256(MODEL.read_bytes()).hexdigest() != SHA256:
            raise ValueError("Depth model checksum mismatch. Reinstall the model.")
        local_runtime = CACHE / "ghost-dml"
        if local_runtime.exists() and str(local_runtime) not in sys.path:
            sys.path.insert(0, str(local_runtime))
        import onnxruntime as ort

        devices = [d.device.metadata for d in ort.get_ep_devices()
                   if d.ep_name == "DmlExecutionProvider"]
        if not devices:
            raise ValueError("Select stereo mode or install the DirectML runtime.")
        gpu = max(devices, key=lambda d: d.get("Discrete") == "1")
        self.device = gpu["Description"]
        options = ort.SessionOptions()
        options.enable_mem_pattern = False
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        options.add_free_dimension_override_by_name("batch_size", 1)
        options.add_free_dimension_override_by_name("height", 364)
        options.add_free_dimension_override_by_name("width", 518)
        providers = [("DmlExecutionProvider", {"device_id": int(gpu["DxgiAdapterNumber"])})]
        self.session = ort.InferenceSession(str(MODEL), options, providers=providers)
        if self.session.get_providers()[0] != "DmlExecutionProvider":
            raise ValueError("GPU initialization failed. Select stereo mode.")
        self.mean = np.float32([.485, .456, .406])
        self.std = np.float32([.229, .224, .225])

    def predict(self, image, size):
        small = cv2.resize(image, (518, 364), interpolation=cv2.INTER_AREA)
        rgb = small[:, :, ::-1].astype(np.float32) / 255
        tensor = ((rgb - self.mean) / self.std).transpose(2, 0, 1)[None]
        depth = self.session.run(None, {"pixel_values": np.ascontiguousarray(tensor)})[0][0]
        if not np.isfinite(depth).all():
            raise ValueError("Invalid depth prediction. Select stereo mode.")
        return cv2.resize(depth, size, interpolation=cv2.INTER_CUBIC)


def refine_disparity(codes, matched, prediction, minimum, pivot):
    """Fit monocular inverse depth to stereo. Keep estimation separate from support."""
    observed = (codes.astype(np.float32) - 1) * .25 + minimum
    # Use tile-strided samples and a robust loss. Repeated patterns can produce
    # an incorrect disparity even after the stereo round-trip test.
    valid = matched[::3, ::3]
    x = prediction[::3, ::3][valid]
    y = observed[::3, ::3][valid]
    if x.size < 256 or np.std(x) < 1e-4:
        return codes
    weights = np.ones_like(x)
    tolerance = max(2., .04 * pivot)
    for _ in range(5):
        mean_x = np.average(x, weights=weights)
        mean_y = np.average(y, weights=weights)
        dx = x - mean_x
        slope = np.sum(weights * dx * (y - mean_y)) / max(np.sum(weights * dx * dx), 1e-6)
        intercept = mean_y - slope * mean_x
        error = y - (slope * x + intercept)
        weights = 1 / (1 + (error / tolerance) ** 2)
    if slope <= 0 or np.median(abs(error)) > max(2*tolerance, np.std(y)*.8):
        return codes

    aligned = slope * prediction + intercept
    # Correct slow spatial bias using only nearby, consistent matches.
    # Keep the model's sharp boundaries at the silhouette of a finger.
    residual = observed - aligned
    confidence = matched.astype(np.float32) / (1 + (residual / tolerance) ** 2)
    def blur(field):
        return cv2.GaussianBlur(field, (0, 0), 8)
    delta = blur(confidence * residual) / (blur(confidence) + .04)
    aligned += delta
    # Suppress ringing near edges. Invalid physical depths fall back to stereo.
    aligned = cv2.medianBlur(aligned.astype(np.float32), 3)
    refined = np.rint((aligned - minimum) * 4) + 1
    valid_depth = (aligned + pivot > .2 * pivot) & (refined > 0) & (refined < 65536)
    return np.where(valid_depth, refined, codes).astype(np.uint16)

