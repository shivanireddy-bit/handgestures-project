[README.md](https://github.com/user-attachments/files/36697760/README.md)
# Hand Control

Windows webcam gesture control using Python 3.11 (64-bit), OpenCV, MediaPipe Tasks and PyAutoGUI. The preview is mirrored. Control starts paused.

## Setup

Open PowerShell in this folder and create an environment.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Download Google's Hand Landmarker model into this folder.

```powershell
Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task" -OutFile "hand_landmarker.task"
```

## Run

```powershell
.\.venv\Scripts\python.exe main.py
```

Hold an open palm for one second to resume or pause. Lower the hand between toggles. Focus the preview and press Esc to quit.

For pointer movement, extend only your index finger and fold the other fingers. The yellow ring marks the tracked index tip. The outlined rectangle maps to the primary screen, with its top-left and bottom-right corresponding to the screen corners. Move your finger inside this rectangle for finer control.

| Gesture | Action |
| --- | --- |
| Index only | Move cursor |
| Thumb and index pinch | Press left button; hold to drag, separate to release |
| Thumb and middle pinch | Right click |
| Index and middle extended | Move vertically to scroll |
| Thumb pointing up or down, other fingers folded | Adjust volume once per gesture |
| Open palm | Toggle after one second |

Keep the hand visible. Clicks and volume changes require a new gesture after release. Move the pointer to a screen corner to trigger PyAutoGUI's failsafe. The app pauses on an OS action error. If the wrong camera opens, change `CAMERA_INDEX` in `config.py`. Thresholds and smoothing are also in that file.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

The tests use synthetic landmarks and do not require a webcam or desktop input.

## Notes

MediaPipe requires the contrib OpenCV package. Both OpenCV packages are pinned to the same version to keep the requested OpenCV dependency and MediaPipe's dependency aligned. Pinch and finger thresholds may need adjustment for camera angle and lighting. Windows camera access must be enabled for desktop apps.
