from fastapi.testclient import TestClient
from app.main import app
import pytest
import os
import io

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "matlab" in response.json()

def test_invalid_upload():
    # Empty file
    response = client.post("/api/v1/screenings", files={"image": ("test.jpg", b"")})
    assert response.status_code == 400
    assert "Empty file" in response.json()["detail"]

def test_unsupported_file_type():
    # Text file masquerading as image
    response = client.post("/api/v1/screenings", files={"image": ("test.txt", b"hello world")})
    assert response.status_code == 400
    assert "Unsupported image format" in response.json()["detail"]

def test_truncated_jpeg():
    response = client.post("/api/v1/screenings", files={"image": ("x.jpg", bytes.fromhex("ffd8ff") + bytes(100))})
    assert response.status_code == 400


def test_missing_model(monkeypatch, camera_field):
    from app.routes.screening import matlab_service
    from PIL import Image
    monkeypatch.setattr(matlab_service, "mode", "disabled")
    response = client.post("/api/v1/screenings", files={"image": ("x.png", camera_field())})
    assert response.status_code == 503
    assert "aiResult" not in response.json()


@pytest.mark.skipif(os.getenv("MATLAB_MODE") != "compiled", reason="Only run in compiled mode")
def test_compiled_aptos_image():
    img_path = os.getenv("APTOS_TEST_IMAGE", "../datasets/aptos/train_images/000c1434d8d7.png")
    if not os.path.exists(img_path):
        pytest.skip(f"Test image not found at {img_path}")
        
    with open(img_path, "rb") as f:
        image_bytes = f.read()
        
    response = client.post("/api/v1/screenings", files={"image": ("000c1434d8d7.png", image_bytes, "image/png")})
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["status"] == "COMPLETED"
    assert data["quality"]["status"] == "BORDERLINE"
    
    assert "aiResult" in data
    assert data["aiResult"]["predictedLevel"] == 3
    assert data["aiResult"]["referable"] is True
    assert 0.0 <= data["aiResult"]["confidence"] <= 1.0
    
    # Check Model Attention
    assert "explainability" in data
    assert data["explainability"]["type"] == "GRAD_CAM"
    assert data["explainability"]["image"].startswith("data:image/png;base64,")
    
    # Processed Image
    assert data.get("processedImage") is not None
    assert data["processedImage"].startswith("data:image/png;base64,")


def test_incomplete_compiled_output():
    from types import SimpleNamespace
    from app.services.matlab_service import MatlabScreeningService
    from fastapi import HTTPException
    from PIL import Image
    service = MatlabScreeningService("disabled")
    service.mode = "compiled"
    service.pkg = SimpleNamespace(retinaSathiScreen=lambda _: {
        "status": "COMPLETED", "quality": {"status": "GOOD", "action": "PROCEED"},
        "aiResult": {"confidence": 0.9}
    })
    buf = io.BytesIO()
    Image.new("RGB", (8, 8)).save(buf, "PNG")
    with pytest.raises(HTTPException) as failure:
        service.screen_image(buf.getvalue())
    assert failure.value.status_code == 500
    assert "confidence" not in failure.value.detail


@pytest.mark.parametrize("gray,hint", [(0, "dark"), (255, "bright"), (95, "Refocus")])
def test_retake_before_inference(gray, hint, monkeypatch):
    from app.routes.screening import matlab_service
    from PIL import Image
    monkeypatch.setattr(matlab_service, "screen_image", lambda *_: pytest.fail("inference called"))
    buf = io.BytesIO()
    Image.new("L", (512, 512), gray).save(buf, "PNG")
    response = client.post("/api/v1/screenings", files={"image": ("x.png", buf.getvalue())})
    payload = response.json()
    assert payload["status"] == "UNGRADABLE"
    assert hint in payload["quality"]["message"]
    assert payload["aiResult"] is None


def test_bilateral():
    from fastapi import HTTPException
    from PIL import Image
    from app.services.bilateral import bilateral
    images = []
    for value in (0, 255):
        buf = io.BytesIO()
        Image.new("L", (512, 512), value).save(buf, "PNG")
        images.append(buf.getvalue())
    report = bilateral(*images, "test")
    assert report["retake"] == ["LEFT", "RIGHT"]
    assert report["review_status"] == "PENDING"
    assert all(eye["aiResult"] is None for eye in report["eyes"])
    with pytest.raises(HTTPException):
        bilateral(images[0], images[0], "test")


def test_non_fundus_does_not_reach_model(monkeypatch):
    from app.routes.screening import matlab_service
    from PIL import Image
    monkeypatch.setattr(matlab_service, "screen_image", lambda *_: pytest.fail("inference called"))
    buf = io.BytesIO()
    Image.effect_noise((512, 512), 50).convert("RGB").save(buf, "PNG")
    result = client.post("/api/v1/screenings", files={"image": ("x.png", buf.getvalue())}).json()
    assert result["status"] == "UNGRADABLE"
    assert "fundus camera" in result["quality"]["message"]


def test_camera_and_portrait_samples():
    data = pytest.importorskip("skimage.data")
    from app.services.quality import retake_reason
    from PIL import Image

    def check(array):
        buf = io.BytesIO()
        Image.fromarray(array).save(buf, "PNG")
        return retake_reason(buf.getvalue())

    assert check(data.retina()) is None
    portrait = data.astronaut()
    assert check(portrait)
    eye = Image.fromarray(portrait[83:113, 183:225]).resize((420, 300))
    import numpy as np
    assert check(np.asarray(eye))
