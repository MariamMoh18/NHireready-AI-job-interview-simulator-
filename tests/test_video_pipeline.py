import pytest
from unittest.mock import patch, MagicMock

from app.services.video_pipeline import VideoProcessor


# =========================================================
# FIXTURE: SAFE VIDEO PROCESSOR (NO ML LOAD)
# =========================================================
@pytest.fixture
def video_processor():
    with patch("app.services.video_pipeline.MediaPipeFaceDetector"), \
         patch("app.services.video_pipeline.EmotionRecognizer"), \
         patch("app.services.video_pipeline.GazeTracker"):

        vp = VideoProcessor()

        # Mock labels so baseline logic works
        vp.emotion_recognizer = MagicMock()
        vp.emotion_recognizer.labels = {
            0: "neutral",
            1: "happy",
            2: "sad",
            3: "fear",
            4: "anger",
            5: "surprise"
        }

        return vp


# =========================================================
# TEST: CALCULATE BASELINE
# =========================================================
def test_calculate_baseline(video_processor):

    frames = [
        {"happy": 0.6, "neutral": 0.4},
        {"happy": 0.2, "neutral": 0.8},
        {"happy": 0.4, "neutral": 0.6},
    ]

    result = video_processor.calculate_baseline(frames)

    assert "happy" in result
    assert "neutral" in result
    assert round(result["happy"], 2) == 0.4
    assert round(result["neutral"], 2) == 0.6


# =========================================================
# TEST: EMPTY BASELINE
# =========================================================
def test_calculate_baseline_empty(video_processor):

    result = video_processor.calculate_baseline([])

    assert isinstance(result, dict)
    assert result == {label: 0.0 for label in video_processor.labels.values()}


# =========================================================
# TEST: TRANSLATE METRICS
# =========================================================
def test_translate_to_metrics(video_processor):

    raw = {
        "neutral": 0.5,
        "happy": 0.4,
        "fear": 0.1,
        "anger": 0.2,
        "sad": 0.1,
        "surprise": 0.3
    }

    result = video_processor.translate_to_metrics(
        raw_averages=raw,
        gaze_ratio=75,
        baseline={k: 0 for k in raw}
    )

    assert "confidence" in result
    assert "stress" in result
    assert "eye_contact_score" in result
    assert "engagement" in result

    assert 0 <= result["confidence"] <= 100
    assert 0 <= result["stress"] <= 100
    assert 0 <= result["eye_contact_score"] <= 100
    assert 0 <= result["engagement"] <= 100


# =========================================================
# TEST: TRANSLATE METRICS WITHOUT BASELINE
# =========================================================
def test_translate_to_metrics_no_baseline(video_processor):

    raw = {
        "neutral": 0.7,
        "happy": 0.2,
        "fear": 0.1,
        "anger": 0.1,
        "sad": 0.1,
        "surprise": 0.2
    }

    result = video_processor.translate_to_metrics(
        raw_averages=raw,
        gaze_ratio=50
    )

    assert isinstance(result, dict)
    assert "confidence" in result
    assert "stress" in result


# =========================================================
# TEST: PROCESS VIDEO - EMPTY FILE EDGE CASE
# =========================================================
@patch("cv2.VideoCapture")
def test_process_video_no_data(mock_video, video_processor):

    cap_mock = MagicMock()
    cap_mock.isOpened.return_value = False
    mock_video.return_value = cap_mock

    result = video_processor.process_video("fake.mp4")

    assert "error" in result
    assert result["error"] == "Could not open video file"


# =========================================================
# TEST: PROCESS VIDEO - NO EMOTION DATA
# =========================================================
@patch("cv2.VideoCapture")
def test_process_video_no_emotions(mock_video, video_processor):

    cap_mock = MagicMock()
    cap_mock.isOpened.return_value = True

    # simulate no frames
    cap_mock.read.return_value = (False, None)
    cap_mock.get.return_value = 30

    mock_video.return_value = cap_mock

    result = video_processor.process_video("fake.mp4")

    assert "error" in result
    assert result["error"] == "No data collected after calibration"


# =========================================================
# TEST: PROCESS VIDEO SUCCESS FLOW (FULL MOCKED PIPELINE)
# =========================================================
@patch("cv2.VideoCapture")
def test_process_video_success(mock_video, video_processor):

    cap_mock = MagicMock()
    cap_mock.isOpened.return_value = True

    # ✅ simulate MANY frames so calibration passes
    frames = [(True, "frame")] * 10 + [(False, None)]
    cap_mock.read.side_effect = frames

    # ✅ force low FPS so calibration is tiny
    cap_mock.get.return_value = 2  # fps = 2 → calibration_limit = 6

    # mock gaze
    video_processor.gaze_tracker.is_looking_at_camera.return_value = (True, None)

    # mock face detection
    fake_face = {"crop": "face_img"}
    video_processor.face_detector.detect.return_value = [fake_face]

    # mock emotion model
    video_processor.emotion_recognizer.predict.return_value = {
        "happy": 0.6,
        "neutral": 0.4,
        "fear": 0.0,
        "anger": 0.0,
        "sad": 0.0,
        "surprise": 0.0
    }

    mock_video.return_value = cap_mock

    result = video_processor.process_video("fake.mp4")

    assert isinstance(result, dict)
    assert "error" not in result
    assert "confidence" in result
    assert "stress" in result
    assert "eye_contact_score" in result
    assert "engagement" in result