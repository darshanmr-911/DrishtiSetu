"""Research-only maps in preprocessed input coordinates for EfficientNet-B0."""

import torch
from torch.nn.functional import interpolate


def attention(model, image, method="gradcam"):
    if method not in {"gradcam", "gradcam++"} or image.shape != (1, 3, 224, 224):
        raise ValueError(
            "Expected one preprocessed B0 image and a supported CAM method"
        )
    if model.training:
        raise ValueError("Use evaluation mode")
    features = model.features(image).detach().requires_grad_()
    logits = model.classifier(model.avgpool(features).flatten(1))
    target = logits.argmax(1).item()
    (gradient,) = torch.autograd.grad(logits[0, target], features)
    if method == "gradcam":
        weights = gradient.mean((2, 3), keepdim=True)
    else:
        # Exponential-score Grad-CAM++ for a linear head after global pooling.
        square = gradient.square()
        denom = 2 * square + features.sum((2, 3), keepdim=True) * gradient.pow(3)
        alpha = torch.where(denom.abs() > 1e-12, square / denom, 0)
        weights = (alpha * gradient.relu()).sum((2, 3), keepdim=True)
    cam = (weights * features).sum(1, keepdim=True).relu().detach()
    if not cam.isfinite().all() or cam.max() == cam.min():
        return None
    normalized = (cam - cam.min()) / (cam.max() - cam.min())
    return interpolate(
        normalized, image.shape[-2:], mode="bilinear", align_corners=False
    )[0, 0]
