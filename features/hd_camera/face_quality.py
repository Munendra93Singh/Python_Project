"""Face framing, image quality, and advisory blink checks for camera captures."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FrameQuality:
    boxes: tuple
    acceptable: bool
    message: str
    brightness: float
    sharpness: float


def inspect_frame(cv2, face_detector, frame):
    """Assess one frame without making an identity or access decision."""
    height, width = frame.shape[:2]
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    boxes = face_detector.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5,
        minSize=(max(40, int(min(width, height) * 0.08)),) * 2)
    boxes = tuple(tuple(int(value) for value in box) for box in boxes)
    brightness = float(cv2.mean(gray)[0])
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    if len(boxes) > 1:
        message = "Multiple faces detected; capture one person at a time."
    elif not boxes:
        message = "No face detected; center one face in the frame."
    else:
        _x, _y, face_width, face_height = boxes[0]
        minimum_face_size = int(min(width, height) * 0.16)
        if min(face_width, face_height) < minimum_face_size:
            message = "Move closer so the face is larger in the frame."
        elif brightness < 45:
            message = "Lighting is too low; move to a brighter area."
        elif brightness > 210:
            message = "Lighting is too bright; reduce glare on the face."
        elif sharpness < 35:
            message = "Image is blurred; hold still and refocus."
        else:
            message = "Face framing and image quality look suitable."

    return FrameQuality(
        boxes=boxes,
        acceptable=message == "Face framing and image quality look suitable.",
        message=message,
        brightness=brightness,
        sharpness=sharpness,
    )


class BlinkChallenge:
    """A basic, advisory blink signal; not a presentation-attack guarantee."""

    def __init__(self, required_open_frames=2, required_closed_frames=2):
        self.required_open_frames = required_open_frames
        self.required_closed_frames = required_closed_frames
        self.open_frames = 0
        self.closed_frames = 0
        self.has_opened_eyes = False
        self.verified = False

    def update(self, eye_detected, face_present=True):
        if self.verified:
            return True
        if not face_present:
            self.open_frames = 0
            self.closed_frames = 0
            self.has_opened_eyes = False
            return False
        if eye_detected:
            self.open_frames += 1
            if self.open_frames >= self.required_open_frames:
                self.has_opened_eyes = True
                if self.closed_frames >= self.required_closed_frames:
                    self.verified = True
            if not self.verified:
                self.closed_frames = 0
        elif self.has_opened_eyes:
            self.closed_frames += 1
        return self.verified
