# face_engine.py
# Yüz tespit ve tanıma motoru

import os
import json
import numpy as np

try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False


class FaceEngine:
    """
    Yüz tespiti ve tanıması için merkezi motor.
    face_recognition kütüphanesi kurulu değilse gracefully degrade eder.
    """

    # Tespit modu: "hog" (hızlı, CPU) veya "cnn" (yavaş ama daha doğru)
    detection_model: str = "hog"
    # Upsample sayısı: 1 = normal, 2 = küçük yüzleri de yakalar (yavaşlar)
    upsample_times: int = 2
    # Maksimum genişlik — küçültme sınırı; yükseltirsek daha iyi tespit ama daha yavaş
    max_width: int = 1800

    def __init__(self, db_dir=None):
        if db_dir is None:
            db_dir = os.path.expanduser("~")
        self.face_db_path = os.path.join(db_dir, ".fotoisim_yuzler.json")
        self.known_faces: dict[str, list] = {}
        self.load_face_db()

    # ------------------------------------------------------------------ #
    #  Veritabanı                                                         #
    # ------------------------------------------------------------------ #

    def load_face_db(self):
        if os.path.exists(self.face_db_path):
            try:
                with open(self.face_db_path, "r", encoding="utf-8") as f:
                    self.known_faces = json.load(f)
            except Exception as e:
                print(f"Yüz DB okuma hatası: {e}")
                self.known_faces = {}

    def save_face_db(self):
        try:
            with open(self.face_db_path, "w", encoding="utf-8") as f:
                json.dump(self.known_faces, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Yüz DB yazma hatası: {e}")

    def register_face(self, name: str, encoding: list):
        if name not in self.known_faces:
            self.known_faces[name] = []
        self.known_faces[name].append(encoding)
        if len(self.known_faces[name]) > 10:
            self.known_faces[name] = self.known_faces[name][-10:]
        self.save_face_db()

    def known_names(self) -> list[str]:
        return list(self.known_faces.keys())

    def reset(self):
        self.known_faces = {}
        self.save_face_db()

    # ------------------------------------------------------------------ #
    #  Tespit & Tanıma                                                    #
    # ------------------------------------------------------------------ #

    def is_available(self) -> bool:
        return FACE_RECOGNITION_AVAILABLE and CV2_AVAILABLE

    def detect_and_recognize(self, image_path: str, tolerance: float = 0.55) -> list[dict]:
        if not self.is_available():
            return []

        try:
            # OpenCV Türkçe/özel karakterli path okuyamaz — direkt byte okuma
            try:
                with open(image_path, "rb") as f:
                    raw = np.frombuffer(f.read(), np.uint8)
                img_bgr = cv2.imdecode(raw, cv2.IMREAD_COLOR)
            except Exception:
                img_bgr = None
            if img_bgr is None:
                return []

            h, w = img_bgr.shape[:2]
            scale = 1.0

            # Sadece max_width'i aşıyorsa küçült; küçük gruplar için küçültme
            if w > self.max_width:
                scale = self.max_width / w
                new_w = int(w * scale)
                new_h = int(h * scale)
                img_bgr = cv2.resize(img_bgr, (new_w, new_h), interpolation=cv2.INTER_AREA)

            img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

            # Tespit — upsample_times=2 küçük/uzak yüzleri de yakalar
            locations = face_recognition.face_locations(
                img_rgb,
                number_of_times_to_upsample=self.upsample_times,
                model=self.detection_model
            )
            encodings = face_recognition.face_encodings(img_rgb, locations, num_jitters=1)

            results = []
            for box, enc in zip(locations, encodings):
                top, right, bottom, left = box
                # Ölçeği geri al
                if scale != 1.0:
                    top    = int(top    / scale)
                    right  = int(right  / scale)
                    bottom = int(bottom / scale)
                    left   = int(left   / scale)

                name, confidence = self._match(enc, tolerance)
                results.append({
                    "box": (top, right, bottom, left),
                    "encoding": enc.tolist(),
                    "name": name,
                    "confidence": confidence,
                })

            return results

        except Exception as e:
            print(f"Yüz tespiti hatası ({image_path}): {e}")
            return []

    def _match(self, encoding: np.ndarray, tolerance: float):
        best_name = None
        best_distance = 1.0
        for name, enc_list in self.known_faces.items():
            known_arr = np.array(enc_list)
            distances = face_recognition.face_distance(known_arr, encoding)
            min_dist = float(np.min(distances))
            if min_dist < best_distance:
                best_distance = min_dist
                best_name = name
        if best_distance <= tolerance:
            return best_name, round(1.0 - best_distance, 3)
        return None, 0.0
