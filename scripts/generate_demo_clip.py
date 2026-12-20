"""Generate a deterministic 3-second synthetic football demo clip at assets/demo_case.mp4."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def generate_demo_clip(
    output_path: Path = Path("assets/demo_case.mp4"),
    fps: float = 30.0,
    duration_s: float = 3.0,
    width: int = 640,
    height: int = 360,
) -> Path:
    """Create a realistic-looking 3s broadcast-style football pitch clip for demo runs."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frame_count = int(round(fps * duration_s))
    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )
    if not writer.isOpened():
        raise RuntimeError(f"Failed to open VideoWriter for {output_path}")

    try:
        contact_frame = 36  # 1.2s
        for idx in range(frame_count):
            # Striped football turf background
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            stripe_w = width // 8
            for s in range(8):
                color = (42, 128, 48) if s % 2 == 0 else (36, 114, 42)
                frame[:, s * stripe_w : (s + 1) * stripe_w] = color

            # White penalty box markings
            cv2.rectangle(frame, (80, 70), (width - 80, height - 40), (235, 240, 235), 2)
            cv2.circle(frame, (width // 2, int(height * 0.52)), 48, (235, 240, 235), 2)
            cv2.line(frame, (width // 2, 70), (width // 2, height - 40), (235, 240, 235), 2)

            # Player A (target, blue kit) drives right then falls after contact
            if idx <= contact_frame:
                t = idx / contact_frame
                ax = int(width * 0.24 + t * width * 0.22)
                ay = int(height * 0.54)
                tilt_deg = 4.0
            else:
                pt = min(1.0, (idx - contact_frame) / 28.0)
                ax = int(width * 0.46 + pt * width * 0.08)
                ay = int(height * 0.54 + (pt ** 1.3) * height * 0.16)
                tilt_deg = 4.0 + pt * 52.0

            # Player B (defender, red kit) closes in from right, slows after contact
            if idx <= contact_frame:
                t = idx / contact_frame
                bx = int(width * 0.72 - t * width * 0.21)
            else:
                pt = min(1.0, (idx - contact_frame) / 36.0)
                bx = int(width * 0.51 + pt * width * 0.04)
            by = int(height * 0.54)

            # Draw Player B (red kit)
            cv2.ellipse(frame, (bx, by + 56), (18, 6), 0, 0, 360, (25, 80, 25), -1)
            cv2.rectangle(frame, (bx - 13, by - 22), (bx + 13, by + 20), (45, 45, 210), -1)
            cv2.rectangle(frame, (bx - 11, by + 20), (bx + 11, by + 34), (240, 240, 240), -1)
            cv2.line(frame, (bx - 6, by + 34), (bx - 9, by + 56), (205, 175, 155), 5)
            cv2.line(frame, (bx + 6, by + 34), (bx + 9, by + 56), (205, 175, 155), 5)
            cv2.circle(frame, (bx, by - 34), 10, (215, 185, 160), -1)

            # Draw Player A (blue kit, tilts post-contact)
            cv2.ellipse(frame, (ax, ay + 52), (20, 6), 0, 0, 360, (25, 80, 25), -1)
            rad = np.radians(tilt_deg)
            dx, dy = int(np.sin(rad) * 32), int(-np.cos(rad) * 32)
            cv2.line(frame, (ax, ay + 16), (ax + dx, ay + dy), (215, 110, 35), 22)
            cv2.circle(frame, (ax + int(dx * 1.4), ay + int(dy * 1.4)), 10, (220, 190, 165), -1)
            cv2.line(frame, (ax - 5, ay + 18), (ax - 12, ay + 48), (240, 240, 245), 5)
            cv2.line(frame, (ax + 5, ay + 18), (ax + 12, ay + 48), (240, 240, 245), 5)

            # Football rolling near feet
            ball_x = int(width * 0.42 + idx * 1.5)
            ball_y = int(height * 0.69)
            cv2.circle(frame, (min(width - 20, ball_x), ball_y), 7, (245, 245, 245), -1)
            cv2.circle(frame, (min(width - 20, ball_x), ball_y), 7, (30, 30, 30), 1)

            writer.write(frame)
    finally:
        writer.release()

    return output_path


if __name__ == "__main__":
    out = generate_demo_clip()
    print(f"Generated demo clip: {out}")
