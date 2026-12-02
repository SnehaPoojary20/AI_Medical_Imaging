import io

import numpy as np
import pydicom
from PIL import Image
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid


def make_dicom(
    pixels: np.ndarray,
    photometric: str = "MONOCHROME2",
    **extra,
) -> bytes:
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID = generate_uid()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian

    dataset = FileDataset(None, {}, file_meta=meta, preamble=b"\0" * 128)
    dataset.PatientName = "Test^Patient"  # must never appear in the output
    dataset.Modality = "DX"
    dataset.SamplesPerPixel = 1
    dataset.PhotometricInterpretation = photometric
    dataset.Rows, dataset.Columns = pixels.shape[-2:]
    dataset.BitsAllocated = 16
    dataset.BitsStored = 16
    dataset.HighBit = 15
    dataset.PixelRepresentation = 0
    dataset.PixelData = pixels.astype(np.uint16).tobytes()

    for key, value in extra.items():
        setattr(dataset, key, value)

    buffer = io.BytesIO()
    pydicom.dcmwrite(buffer, dataset, enforce_file_format=True)
    return buffer.getvalue()


def _convert(client, content, name="scan.dcm"):
    return client.post(
        "/api/dicom/convert",
        files={"file": (name, content, "application/dicom")},
    )


def test_valid_dicom_converts_to_png(client):
    pixels = np.linspace(0, 4000, 64 * 48).reshape(48, 64)

    response = _convert(client, make_dicom(pixels))

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    image = Image.open(io.BytesIO(response.content))
    assert image.size == (64, 48)
    assert image.mode == "L"
    assert b"Patient" not in response.content


def test_pixel_values_are_scaled_to_8_bit(client):
    pixels = np.linspace(0, 4000, 64 * 64).reshape(64, 64)

    response = _convert(client, make_dicom(pixels))
    array = np.asarray(Image.open(io.BytesIO(response.content)))

    assert array.min() == 0 and array.max() == 255


def test_monochrome1_is_inverted(client):
    pixels = np.tile(np.linspace(0, 4000, 64), (64, 1))

    normal = np.asarray(Image.open(io.BytesIO(
        _convert(client, make_dicom(pixels, "MONOCHROME2")).content)))
    inverted = np.asarray(Image.open(io.BytesIO(
        _convert(client, make_dicom(pixels, "MONOCHROME1")).content)))

    assert normal[0, 0] < normal[0, -1]
    assert inverted[0, 0] > inverted[0, -1]


def test_window_center_and_width_are_applied(client):
    pixels = np.tile(np.linspace(0, 4000, 64), (64, 1))

    response = _convert(
        client, make_dicom(pixels, WindowCenter=1000, WindowWidth=500)
    )
    array = np.asarray(Image.open(io.BytesIO(response.content)))

    # Everything below 750 is black and everything above 1250 is white.
    assert array[0, 0] == 0 and array[0, -1] == 255
    assert (array == 0).mean() > 0.1 and (array == 255).mean() > 0.5


def test_multi_frame_uses_first_frame(client):
    frames = np.stack([np.full((32, 32), 100), np.full((32, 32), 3000)])
    frames[0, 0, 0] = 0
    frames[0, -1, -1] = 4000

    response = _convert(client, make_dicom(frames, NumberOfFrames=2))

    assert response.status_code == 200
    assert Image.open(io.BytesIO(response.content)).size == (32, 32)


def test_invalid_dicom_rejected(client):
    response = _convert(client, b"this is not a dicom file")

    assert response.status_code == 400


def test_wrong_extension_rejected(client):
    response = _convert(client, make_dicom(np.zeros((8, 8))), name="scan.png")

    assert response.status_code == 400
    assert "extension" in response.json()["detail"].lower()


def test_dicom_without_pixel_data_rejected(client):
    dataset = pydicom.Dataset()
    dataset.file_meta = FileMetaDataset()
    dataset.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    dataset.file_meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    dataset.file_meta.MediaStorageSOPInstanceUID = generate_uid()
    dataset.PatientName = "No^Pixels"
    buffer = io.BytesIO()
    pydicom.dcmwrite(buffer, dataset, enforce_file_format=True)

    response = _convert(client, buffer.getvalue())

    assert response.status_code == 400
    assert "pixel data" in response.json()["detail"].lower()


def test_empty_dicom_rejected(client):
    assert _convert(client, b"").status_code == 400


def test_missing_dicom_upload_rejected(client):
    assert client.post("/api/dicom/convert").status_code == 422
