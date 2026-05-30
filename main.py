# main.py  –  FotoIsim + Yüz Tanıma
import os
import sys
import json
import shutil
from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QLineEdit,
    QListWidget, QScrollArea, QFileDialog, QMessageBox, QProgressBar,
    QHBoxLayout, QVBoxLayout, QGridLayout, QFrame, QSplitter, QCheckBox,
    QListWidgetItem, QSizePolicy, QDialog, QComboBox, QDialogButtonBox
)
from PyQt6.QtGui import QPixmap, QShortcut, QKeySequence, QPainter, QPen, QColor, QFont
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QRect
from styles import QSS_STYLE
from face_engine import FaceEngine


# ──────────────────────────────────────────────────────────────────────────────
#  Yüz Tanıma Arka Plan İş Parçacığı
# ──────────────────────────────────────────────────────────────────────────────

class FaceWorker(QThread):
    """Yüz tespitini arka planda çalıştırır; UI'yı dondurmaz."""
    finished = pyqtSignal(list)   # detect_and_recognize() sonucu

    def __init__(self, engine: FaceEngine, image_path: str):
        super().__init__()
        self.engine = engine
        self.image_path = image_path

    def run(self):
        results = self.engine.detect_and_recognize(self.image_path)
        self.finished.emit(results)


# ──────────────────────────────────────────────────────────────────────────────
#  İsim Sorma Diyaloğu
# ──────────────────────────────────────────────────────────────────────────────

class NameFaceDialog(QDialog):
    """Tanınmayan yüz için isim soran modal diyalog."""

    def __init__(self, face_pixmap: QPixmap, known_names: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Bu kişi kim?")
        self.setModal(True)
        self.setFixedWidth(380)
        self.setStyleSheet("""
            QDialog { background-color: #1a1a1e; color: #e0e0e8; }
            QLabel  { color: #e0e0e8; }
            QLineEdit, QComboBox {
                background: #17171a; border: 1px solid #3a86f0;
                border-radius: 6px; padding: 6px; color: #ffffff;
            }
            QPushButton {
                background: #3a86f0; color: #fff; border-radius: 6px;
                padding: 8px 16px; font-weight: bold;
            }
            QPushButton:hover { background: #2d6fd0; }
            QPushButton#skip_btn { background: #2d2d34; }
            QPushButton#skip_btn:hover { background: #3d3d44; }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # Yüz önizlemesi
        lbl_face = QLabel()
        lbl_face.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if face_pixmap and not face_pixmap.isNull():
            scaled = face_pixmap.scaled(160, 160, Qt.AspectRatioMode.KeepAspectRatio,
                                        Qt.TransformationMode.SmoothTransformation)
            lbl_face.setPixmap(scaled)
        else:
            lbl_face.setText("🙂")
            lbl_face.setStyleSheet("font-size: 48px;")
        lbl_face.setFixedHeight(170)
        layout.addWidget(lbl_face)

        layout.addWidget(QLabel("Tanımadığım bir yüz buldum.\nBu kişinin adını girin veya mevcut birini seçin:"))

        # Yeni isim giriş kutusu
        self.txt_new_name = QLineEdit()
        self.txt_new_name.setPlaceholderText("Yeni isim yazın…")
        layout.addWidget(self.txt_new_name)

        # Ya da mevcut isimlerden seç
        if known_names:
            lbl_or = QLabel("— veya kayıtlı isimlerden seçin —")
            lbl_or.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_or.setStyleSheet("color: #8b8b98; font-size: 11px;")
            layout.addWidget(lbl_or)

            self.combo = QComboBox()
            self.combo.addItem("(seçiniz)")
            self.combo.addItems(known_names)
            self.combo.currentTextChanged.connect(self._on_combo_changed)
            layout.addWidget(self.combo)
        else:
            self.combo = None

        # Butonlar
        btn_layout = QHBoxLayout()
        self.btn_ok = QPushButton("Kaydet ve Öğren")
        self.btn_ok.clicked.connect(self.accept)
        self.btn_skip = QPushButton("Atla")
        self.btn_skip.setObjectName("skip_btn")
        self.btn_skip.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_skip)
        btn_layout.addWidget(self.btn_ok)
        layout.addLayout(btn_layout)

        self.txt_new_name.returnPressed.connect(self.accept)

    def _on_combo_changed(self, text):
        if text and text != "(seçiniz)":
            self.txt_new_name.setText(text)

    def get_name(self) -> str:
        return self.txt_new_name.text().strip()


# ──────────────────────────────────────────────────────────────────────────────
#  Yüz Kutuları Çizen Üst Katman Widget
# ──────────────────────────────────────────────────────────────────────────────

class FaceOverlayLabel(QLabel):
    """
    Fotoğrafı gösterir + yüz kutularını üzerine çizer.
    face_clicked sinyali: (box_index, box_tuple, encoding)
    """
    face_clicked = pyqtSignal(int, tuple, list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pixmap_original: QPixmap | None = None
        self.face_data: list[dict] = []   # detect_and_recognize() çıktısı
        self._img_rect = QRect()           # pikselden widget koordinatına dönüşüm

        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(350, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._reset_style()
        self.setText("Lütfen üstteki butona tıklayarak\nfotoğraflarınızın bulunduğu bir klasör seçin.")
        self.setMouseTracking(True)

    def _reset_style(self):
        self.setStyleSheet(
            "background-color: #0b0b0d; border: 1px solid #2d2d34; "
            "border-radius: 10px; color: #8b8b98; font-size: 14px;"
        )

    def set_pixmap(self, pixmap: QPixmap):
        self.pixmap_original = pixmap
        self.face_data = []
        if pixmap and not pixmap.isNull():
            self.setText("")
            self._reset_style()
            self._update_display()
        else:
            self.pixmap_original = None
            self.clear()
            self.setText("Resim yüklenemedi veya desteklenmeyen format.")
            self.setStyleSheet(
                "background-color: #0b0b0d; border: 1px solid #2d2d34; "
                "border-radius: 10px; color: #ff006e; font-size: 14px;"
            )

    def set_faces(self, face_data: list[dict]):
        self.face_data = face_data
        self._update_display()

    def clear_preview(self):
        self.pixmap_original = None
        self.face_data = []
        self.clear()
        self.setText("Lütfen üstteki butona tıklayarak\nfotoğraflarınızın bulunduğu bir klasör seçin.")
        self._reset_style()

    # ------------------------------------------------------------------
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_display()

    def _update_display(self):
        if not self.pixmap_original or self.pixmap_original.isNull():
            return

        w, h = self.width(), self.height()
        pw, ph = self.pixmap_original.width(), self.pixmap_original.height()

        # Ölçekleme
        scale_w = w / pw
        scale_h = h / ph
        scale   = min(scale_w, scale_h)

        new_w = int(pw * scale)
        new_h = int(ph * scale)
        off_x = (w - new_w) // 2
        off_y = (h - new_h) // 2

        self._img_rect = QRect(off_x, off_y, new_w, new_h)
        self._scale    = scale

        # Boş kanvas
        canvas = QPixmap(w, h)
        canvas.fill(QColor("#0b0b0d"))

        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        # Arka fon resim
        scaled_pix = self.pixmap_original.scaled(
            new_w, new_h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        painter.drawPixmap(off_x, off_y, scaled_pix)

        # Yüz kutuları
        for i, face in enumerate(self.face_data):
            top, right, bottom, left = face["box"]
            name = face.get("name")
            conf = face.get("confidence", 0)

            # Piksel → widget koordinatı
            x1 = off_x + int(left   * scale)
            y1 = off_y + int(top    * scale)
            x2 = off_x + int(right  * scale)
            y2 = off_y + int(bottom * scale)

            is_stranger = face.get("stranger", False)
            if is_stranger:
                color = QColor("#ff9800")    # turuncu = yabanci
            elif name:
                color = QColor("#00e676")    # yesil = tanindi
            else:
                color = QColor("#ff1744")    # kirmizi = bilinmiyor
            pen = QPen(color, 2)
            painter.setPen(pen)
            painter.drawRect(x1, y1, x2 - x1, y2 - y1)

            # Isim etiketi
            if is_stranger:
                label_text = "Yabanci"
            elif name:
                label_text = f"{name} ({int(conf*100)}%)"
            else:
                label_text = "?"
            font = QFont("Segoe UI", 9, QFont.Weight.Bold)
            painter.setFont(font)

            fm = painter.fontMetrics()
            text_w = fm.horizontalAdvance(label_text) + 10
            text_h = fm.height() + 4
            lbl_x = x1
            lbl_y = max(y1 - text_h, off_y)

            painter.fillRect(lbl_x, lbl_y, text_w, text_h, color)
            painter.setPen(QPen(QColor("#000000")))
            painter.drawText(lbl_x + 5, lbl_y + text_h - 4, label_text)

        painter.end()
        super().setPixmap(canvas)

    # ------------------------------------------------------------------
    def mousePressEvent(self, event):
        """Yüz kutusuna tıklandığında sinyal gönder."""
        if not self._img_rect.isValid() or not self.face_data:
            return
        pos = event.pos()
        for i, face in enumerate(self.face_data):
            top, right, bottom, left = face["box"]
            x1 = self._img_rect.x() + int(left   * self._scale)
            y1 = self._img_rect.y() + int(top     * self._scale)
            x2 = self._img_rect.x() + int(right   * self._scale)
            y2 = self._img_rect.y() + int(bottom  * self._scale)
            if x1 <= pos.x() <= x2 and y1 <= pos.y() <= y2:
                self.face_clicked.emit(i, face["box"], face["encoding"])
                return


# ──────────────────────────────────────────────────────────────────────────────
#  Ana Uygulama
# ──────────────────────────────────────────────────────────────────────────────

class PhotoRenamerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FotoIsim - Hızlı Fotoğraf Adlandırıcı (Yüz Tanıma)")
        self.resize(1250, 780)

        # Durum değişkenleri
        self.image_folder  = ""
        self.image_files   = []
        self.current_index = -1
        self.selected_place   = ""
        self.selected_people  = []
        self.rename_history   = []

        # Etiket veritabanı
        self.db_filepath = os.path.join(os.path.expanduser("~"), ".fotoisim_etiketler.json")
        self.tags_db = {"places": [], "people": []}
        self.load_tags_db()

        # Yüz motoru
        self.face_engine = FaceEngine()
        self._face_worker: FaceWorker | None = None
        self._current_faces: list[dict] = []

        self.init_ui()
        self.setup_shortcuts()
        self.update_ui_state()

        # Kütüphane uyarısı
        if not self.face_engine.is_available():
            self._show_install_warning()

    # ------------------------------------------------------------------
    #  KURULUM UYARISI
    # ------------------------------------------------------------------

    def _show_install_warning(self):
        msg = QMessageBox(self)
        msg.setWindowTitle("Yüz Tanıma Kurulumu Gerekli")
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setText(
            "Yüz tanıma özelliği için şu kütüphanelerin kurulması gerekiyor:\n\n"
            "  pip install face-recognition opencv-python\n\n"
            "Kurulum yapılana kadar uygulama normal adlandırma moduyla çalışır.\n"
            "Not: face-recognition kurulumu için dlib derlenmesi gerekebilir."
        )
        msg.exec()

    # ------------------------------------------------------------------
    #  UI KURULUMU
    # ------------------------------------------------------------------

    def init_ui(self):
        self.setStyleSheet(QSS_STYLE)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(15)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)

        # ── SOL PANEL ──────────────────────────────────────────────────
        left_widget = QFrame()
        left_widget.setObjectName("sidebar_left")
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(15, 15, 15, 15)
        left_layout.setSpacing(12)

        # Klasör seçme
        folder_layout = QHBoxLayout()
        self.btn_select_folder = QPushButton("Klasör Seç 📂")
        self.btn_select_folder.setObjectName("btn_primary")
        self.btn_select_folder.clicked.connect(self.select_folder)

        self.lbl_folder_path = QLabel("Klasör seçilmedi")
        self.lbl_folder_path.setStyleSheet("color: #8b8b98; font-style: italic; font-size: 12px;")
        self.lbl_folder_path.setWordWrap(True)

        folder_layout.addWidget(self.btn_select_folder)
        folder_layout.addWidget(self.lbl_folder_path, 1)
        left_layout.addLayout(folder_layout)

        # Yüz tanıma durum satırı
        face_status_layout = QHBoxLayout()
        self.lbl_face_status = QLabel("🔍 Yüz Tanıma: Hazır")
        self.lbl_face_status.setStyleSheet("color: #8b8b98; font-size: 11px;")

        self.btn_ask_unknown = QPushButton("❓ Bilinmeyen Yüzleri İsimlendir")
        self.btn_ask_unknown.setStyleSheet(
            "font-size: 11px; padding: 4px 10px; border-radius: 5px; "
            "background: #273b5c; color: #3a86f0; border: 1px solid #3a86f0;"
        )
        self.btn_ask_unknown.clicked.connect(self.ask_unknown_faces)
        self.btn_ask_unknown.setEnabled(False)

        face_status_layout.addWidget(self.lbl_face_status, 1)
        face_status_layout.addWidget(self.btn_ask_unknown)
        left_layout.addLayout(face_status_layout)

        # Resim görüntüleyici (yüz overlay'li)
        self.image_viewer = FaceOverlayLabel()
        self.image_viewer.face_clicked.connect(self._on_face_clicked)
        left_layout.addWidget(self.image_viewer, 1)

        # Navigasyon
        nav_progress_layout = QVBoxLayout()
        nav_progress_layout.setSpacing(8)

        progress_info_layout = QHBoxLayout()
        self.lbl_progress = QLabel("0 / 0 Resim")
        self.lbl_progress.setObjectName("image_counter")
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        progress_info_layout.addWidget(self.lbl_progress)
        progress_info_layout.addWidget(self.progress_bar, 1)
        nav_progress_layout.addLayout(progress_info_layout)

        nav_buttons_layout = QHBoxLayout()
        nav_buttons_layout.setSpacing(10)

        self.btn_prev = QPushButton("◀ Önceki")
        self.btn_prev.clicked.connect(self.prev_image)
        self.btn_prev.setToolTip("Önceki fotoğrafa geç (Sol Yön Tuşu)")

        self.btn_skip = QPushButton("Atla ▶")
        self.btn_skip.clicked.connect(self.skip_image)
        self.btn_skip.setToolTip("Adlandırmadan sıradakine geç (Sağ Yön Tuşu)")

        self.btn_undo = QPushButton("↺ Geri Al")
        self.btn_undo.setObjectName("btn_accent")
        self.btn_undo.clicked.connect(self.undo_rename)
        self.btn_undo.setToolTip("Son adlandırmayı iptal et (Ctrl+Z)")

        nav_buttons_layout.addWidget(self.btn_prev)
        nav_buttons_layout.addWidget(self.btn_skip)
        nav_buttons_layout.addWidget(self.btn_undo)
        nav_progress_layout.addLayout(nav_buttons_layout)
        left_layout.addLayout(nav_progress_layout)

        splitter.addWidget(left_widget)

        # ── ORTA PANEL ─────────────────────────────────────────────────
        center_widget = QFrame()
        center_widget.setObjectName("center_panel")
        center_layout = QVBoxLayout(center_widget)
        center_layout.setContentsMargins(18, 18, 18, 18)
        center_layout.setSpacing(15)

        center_title_layout = QVBoxLayout()
        center_title_layout.setSpacing(2)
        lbl_center_title = QLabel("Aktif Dosya Detayları")
        lbl_center_title.setObjectName("title_label")
        self.lbl_orig_name = QLabel("Orijinal Dosya Adı: -")
        self.lbl_orig_name.setObjectName("subtitle_label")
        self.lbl_orig_name.setWordWrap(True)
        center_title_layout.addWidget(lbl_center_title)
        center_title_layout.addWidget(self.lbl_orig_name)
        center_layout.addLayout(center_title_layout)

        form_layout = QGridLayout()
        form_layout.setSpacing(10)

        lbl_mekan = QLabel("Mekan (Tek):")
        lbl_mekan.setStyleSheet("font-weight: bold; color: #a0a0ab;")
        self.txt_place = QLineEdit()
        self.txt_place.setPlaceholderText("Örn: Kadikoy, Fethiye...")
        self.txt_place.textChanged.connect(self.on_place_changed)
        self.txt_place.returnPressed.connect(self.focus_person_input)

        self.btn_clear_place = QPushButton("Temizle")
        self.btn_clear_place.setStyleSheet("font-size: 11px; padding: 4px 8px; border-radius: 4px;")
        self.btn_clear_place.clicked.connect(self.clear_place)

        form_layout.addWidget(lbl_mekan, 0, 0)
        form_layout.addWidget(self.txt_place, 0, 1)
        form_layout.addWidget(self.btn_clear_place, 0, 2)

        lbl_sahis = QLabel("Şahıs Ekle:")
        lbl_sahis.setStyleSheet("font-weight: bold; color: #a0a0ab;")
        self.txt_person = QLineEdit()
        self.txt_person.setPlaceholderText("İsim yazın ve Enter'a basın...")
        self.txt_person.returnPressed.connect(self.add_person_from_input)

        self.btn_add_person = QPushButton("Ekle +")
        self.btn_add_person.setObjectName("btn_accent")
        self.btn_add_person.setStyleSheet("padding: 6px 12px; font-size: 12px; border-radius: 4px;")
        self.btn_add_person.clicked.connect(self.add_person_from_input)

        form_layout.addWidget(lbl_sahis, 1, 0)
        form_layout.addWidget(self.txt_person, 1, 1)
        form_layout.addWidget(self.btn_add_person, 1, 2)
        center_layout.addLayout(form_layout)

        lbl_secili_sahislar = QLabel("Fotoğraftaki Şahıslar:")
        lbl_secili_sahislar.setStyleSheet("font-weight: bold; color: #3a86f0;")
        center_layout.addWidget(lbl_secili_sahislar)

        self.chips_scroll = QScrollArea()
        self.chips_scroll.setWidgetResizable(True)
        self.chips_scroll.setMaximumHeight(80)
        self.chips_scroll.setStyleSheet(
            "background-color: #17171a; border: 1px solid #2d2d34; border-radius: 6px;"
        )
        self.chips_widget = QWidget()
        self.chips_layout = QHBoxLayout(self.chips_widget)
        self.chips_layout.setContentsMargins(8, 8, 8, 8)
        self.chips_layout.setSpacing(6)
        self.chips_layout.addStretch()
        self.chips_scroll.setWidget(self.chips_widget)
        center_layout.addWidget(self.chips_scroll)

        settings_frame = QFrame()
        settings_frame.setStyleSheet(
            "background-color: #1e1e24; border: 1px solid #2d2d34; border-radius: 8px; padding: 10px;"
        )
        settings_layout = QVBoxLayout(settings_frame)
        settings_layout.setSpacing(8)

        lbl_settings_title = QLabel("Adlandırma Tercihleri")
        lbl_settings_title.setStyleSheet("font-weight: bold; color: #a0a0ab; font-size: 11px;")
        settings_layout.addWidget(lbl_settings_title)

        self.chk_keep_original = QCheckBox(
            "Orijinal ismi sona ek olarak ekle (Örn: Kadikoy-Ahmet_IMG123.jpg)"
        )
        self.chk_keep_original.setStyleSheet("color: #d1d1db; font-size: 11px;")
        self.chk_keep_original.stateChanged.connect(self.update_preview)
        settings_layout.addWidget(self.chk_keep_original)

        self.chk_subfolders = QCheckBox("Alt klasörlerdeki resimleri de dahil et (Özyinelemeli tarama)")
        self.chk_subfolders.setStyleSheet("color: #d1d1db; font-size: 11px;")
        settings_layout.addWidget(self.chk_subfolders)

        self.chk_auto_add_faces = QCheckBox(
            "Tanınan yüzleri şahıs listesine otomatik ekle 🤖"
        )
        self.chk_auto_add_faces.setStyleSheet("color: #d1d1db; font-size: 11px;")
        self.chk_auto_add_faces.setChecked(True)
        settings_layout.addWidget(self.chk_auto_add_faces)

        center_layout.addWidget(settings_frame)

        # ── YÜZ TESPİT AYARLARI ──────────────────────────────────────
        face_settings_frame = QFrame()
        face_settings_frame.setStyleSheet(
            "background-color: #1a1e2a; border: 1px solid #3a3a50; border-radius: 8px; padding: 10px;"
        )
        face_settings_layout = QVBoxLayout(face_settings_frame)
        face_settings_layout.setSpacing(8)

        lbl_face_settings_title = QLabel("🔍 Yüz Tespit Ayarları")
        lbl_face_settings_title.setStyleSheet("font-weight: bold; color: #8ab4f8; font-size: 11px;")
        face_settings_layout.addWidget(lbl_face_settings_title)

        # Model seçimi satırı
        model_row = QHBoxLayout()
        lbl_model = QLabel("Tespit Modeli:")
        lbl_model.setStyleSheet("color: #d1d1db; font-size: 11px;")
        self.combo_model = QComboBox()
        self.combo_model.addItems(["HOG (Hızlı)", "CNN (Hassas, yavaş)"])
        self.combo_model.setStyleSheet(
            "font-size: 11px; padding: 2px 6px; background: #17171a; "
            "color: #fff; border: 1px solid #3a3a50; border-radius: 4px;"
        )
        self.combo_model.setToolTip(
            "HOG: CPU ile hızlı çalışır, net yüzlerde iyi.\n"
            "CNN: Daha doğru, küçük/eğik yüzleri de bulur, ama yavaş."
        )
        self.combo_model.currentIndexChanged.connect(self._on_detection_settings_changed)
        model_row.addWidget(lbl_model)
        model_row.addWidget(self.combo_model)
        face_settings_layout.addLayout(model_row)

        # Upsample satırı
        upsample_row = QHBoxLayout()
        lbl_upsample = QLabel("Hassasiyet (Upsample):")
        lbl_upsample.setStyleSheet("color: #d1d1db; font-size: 11px;")
        self.combo_upsample = QComboBox()
        self.combo_upsample.addItems(["1 — Normal", "2 — Yüksek (küçük yüzler)", "3 — En Yüksek (yavaş)"])
        self.combo_upsample.setCurrentIndex(1)  # varsayılan: 2
        self.combo_upsample.setStyleSheet(
            "font-size: 11px; padding: 2px 6px; background: #17171a; "
            "color: #fff; border: 1px solid #3a3a50; border-radius: 4px;"
        )
        self.combo_upsample.setToolTip(
            "Upsample değeri yükseldikçe daha küçük yüzler de yakalanır,\n"
            "ama işlem süresi artar."
        )
        self.combo_upsample.currentIndexChanged.connect(self._on_detection_settings_changed)
        upsample_row.addWidget(lbl_upsample)
        upsample_row.addWidget(self.combo_upsample)
        face_settings_layout.addLayout(upsample_row)

        # Yeniden tara butonu
        self.btn_rescan = QPushButton("↻ Mevcut Fotoğrafı Yeniden Tara")
        self.btn_rescan.setStyleSheet(
            "font-size: 11px; padding: 5px 10px; border-radius: 5px; "
            "background: #1e3a5f; color: #8ab4f8; border: 1px solid #3a86f0;"
        )
        self.btn_rescan.clicked.connect(self._rescan_current)
        face_settings_layout.addWidget(self.btn_rescan)

        center_layout.addWidget(face_settings_frame)

        lbl_preview_title = QLabel("Yeni Dosya Adı Önizleme:")
        lbl_preview_title.setStyleSheet("font-weight: bold; color: #a0a0ab;")
        center_layout.addWidget(lbl_preview_title)

        self.lbl_name_preview = QLabel("-")
        self.lbl_name_preview.setObjectName("preview_label")
        self.lbl_name_preview.setWordWrap(True)
        center_layout.addWidget(self.lbl_name_preview)

        self.btn_rename_next = QPushButton("Adlandır ve Sıradakine Geç ➔")
        self.btn_rename_next.setObjectName("btn_success")
        self.btn_rename_next.setStyleSheet("font-size: 16px; padding: 15px; border-radius: 10px;")
        self.btn_rename_next.clicked.connect(self.rename_and_next)
        self.btn_rename_next.setToolTip("Dosyayı adlandırıp kaydeder ve sonraki fotoğrafa geçer (Enter)")
        center_layout.addWidget(self.btn_rename_next)
        center_layout.addStretch()

        splitter.addWidget(center_widget)

        # ── SAĞ PANEL ──────────────────────────────────────────────────
        right_widget = QFrame()
        right_widget.setObjectName("sidebar_right")
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(15, 15, 15, 15)
        right_layout.setSpacing(12)

        lbl_db_places = QLabel("Kayıtlı Mekanlar")
        lbl_db_places.setObjectName("section_header")
        right_layout.addWidget(lbl_db_places)

        self.txt_search_places = QLineEdit()
        self.txt_search_places.setObjectName("search_input")
        self.txt_search_places.setPlaceholderText("🔍 Mekan ara...")
        self.txt_search_places.textChanged.connect(self.filter_places)
        right_layout.addWidget(self.txt_search_places)

        self.list_places = QListWidget()
        self.list_places.itemClicked.connect(self.on_place_item_clicked)
        right_layout.addWidget(self.list_places, 2)

        lbl_db_people = QLabel("Kayıtlı Şahıslar")
        lbl_db_people.setObjectName("section_header")
        right_layout.addWidget(lbl_db_people)

        self.txt_search_people = QLineEdit()
        self.txt_search_people.setObjectName("search_input")
        self.txt_search_people.setPlaceholderText("🔍 Şahıs ara...")
        self.txt_search_people.textChanged.connect(self.filter_people)
        right_layout.addWidget(self.txt_search_people)

        self.list_people = QListWidget()
        self.list_people.itemClicked.connect(self.on_person_item_clicked)
        right_layout.addWidget(self.list_people, 3)

        # Yüz DB yönetimi
        face_db_layout = QHBoxLayout()
        self.lbl_face_count = QLabel("Tanınan yüz: 0")
        self.lbl_face_count.setStyleSheet("font-size: 11px; color: #8b8b98;")

        self.btn_reset_faces = QPushButton("Yüz Verilerini Sil")
        self.btn_reset_faces.setObjectName("btn_danger")
        self.btn_reset_faces.setStyleSheet("font-size: 10px; padding: 3px 6px; border-radius: 4px;")
        self.btn_reset_faces.clicked.connect(self.reset_face_db)

        face_db_layout.addWidget(self.lbl_face_count)
        face_db_layout.addWidget(self.btn_reset_faces)
        right_layout.addLayout(face_db_layout)

        stats_layout = QHBoxLayout()
        self.lbl_stats = QLabel("Oturumda adlandırılan: 0")
        self.lbl_stats.setStyleSheet("font-size: 11px; color: #8b8b98;")
        self.btn_reset_db = QPushButton("Etiket Verilerini Sil")
        self.btn_reset_db.setObjectName("btn_danger")
        self.btn_reset_db.setStyleSheet("font-size: 10px; padding: 3px 6px; border-radius: 4px;")
        self.btn_reset_db.clicked.connect(self.reset_tags_db)
        stats_layout.addWidget(self.lbl_stats)
        stats_layout.addWidget(self.btn_reset_db)
        right_layout.addLayout(stats_layout)

        splitter.addWidget(right_widget)
        splitter.setSizes([460, 410, 300])

        self.refresh_places_list()
        self.refresh_people_list()
        self._update_face_count_label()

    # ------------------------------------------------------------------
    #  KLAVYE KISAYOLLARI
    # ------------------------------------------------------------------

    def setup_shortcuts(self):
        self.shortcut_enter = QShortcut(QKeySequence(Qt.Key.Key_Return), self)
        self.shortcut_enter.activated.connect(self.on_enter_pressed)

        self.shortcut_ctrl_enter = QShortcut(QKeySequence("Ctrl+Return"), self)
        self.shortcut_ctrl_enter.activated.connect(self.rename_and_next)

        self.shortcut_left = QShortcut(QKeySequence(Qt.Key.Key_Left), self)
        self.shortcut_left.activated.connect(self.on_left_pressed)

        self.shortcut_right = QShortcut(QKeySequence(Qt.Key.Key_Right), self)
        self.shortcut_right.activated.connect(self.on_right_pressed)

        self.shortcut_undo = QShortcut(QKeySequence("Ctrl+Z"), self)
        self.shortcut_undo.activated.connect(self.undo_rename)

        self.shortcut_escape = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        self.shortcut_escape.activated.connect(self.clear_all_inputs)

    # ------------------------------------------------------------------
    #  ETİKET VERİTABANI
    # ------------------------------------------------------------------

    def load_tags_db(self):
        if os.path.exists(self.db_filepath):
            try:
                with open(self.db_filepath, "r", encoding="utf-8") as f:
                    self.tags_db = json.load(f)
                    self.tags_db.setdefault("places", [])
                    self.tags_db.setdefault("people", [])
            except Exception as e:
                print(f"Veritabanı okuma hatası: {e}")
                self.tags_db = {"places": [], "people": []}

    def save_tags_db(self):
        try:
            with open(self.db_filepath, "w", encoding="utf-8") as f:
                json.dump(self.tags_db, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"Veritabanı yazma hatası: {e}")

    def add_to_tags_db(self, place=None, person=None):
        updated = False
        if place and place.strip():
            cp = place.strip()
            if cp not in self.tags_db["places"]:
                self.tags_db["places"].append(cp)
                self.tags_db["places"].sort()
                updated = True
        if person and person.strip():
            cp = person.strip()
            if cp not in self.tags_db["people"]:
                self.tags_db["people"].append(cp)
                self.tags_db["people"].sort()
                updated = True
        if updated:
            self.save_tags_db()
            self.refresh_places_list()
            self.refresh_people_list()

    def reset_tags_db(self):
        reply = QMessageBox.question(
            self, "Etiket Veritabanını Sıfırla",
            "Tüm kayıtlı şahıs ve mekan etiketleri silinecektir. Emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.tags_db = {"places": [], "people": []}
            self.save_tags_db()
            self.refresh_places_list()
            self.refresh_people_list()

    # ------------------------------------------------------------------
    #  YÜZ VERİTABANI
    # ------------------------------------------------------------------

    def reset_face_db(self):
        reply = QMessageBox.question(
            self, "Yüz Verilerini Sil",
            "Tüm kaydedilmiş yüz verileri silinecek. Uygulama artık kimseyi tanıyamayacak. Emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.face_engine.reset()
            self._update_face_count_label()
            QMessageBox.information(self, "Tamam", "Yüz verileri silindi.")

    def _update_face_count_label(self):
        n = len(self.face_engine.known_faces)
        self.lbl_face_count.setText(f"Tanınan kişi: {n}")

    # ------------------------------------------------------------------
    #  LİSTE GÜNCELLEME
    # ------------------------------------------------------------------

    def refresh_places_list(self):
        self.list_places.clear()
        st = self.txt_search_places.text().lower()
        for p in self.tags_db["places"]:
            if st in p.lower():
                self.list_places.addItem(QListWidgetItem(p))

    def refresh_people_list(self):
        self.list_people.clear()
        st = self.txt_search_people.text().lower()
        for p in self.tags_db["people"]:
            if st in p.lower():
                item = QListWidgetItem(p)
                if p in self.selected_people:
                    item.setSelected(True)
                self.list_people.addItem(item)

    def filter_places(self):
        self.refresh_places_list()

    def filter_people(self):
        self.refresh_people_list()

    # ------------------------------------------------------------------
    #  KLASÖR / DOSYA TARAMA
    # ------------------------------------------------------------------

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Fotoğraf Klasörünü Seçin", self.image_folder or "")
        if folder:
            self.image_folder = os.path.abspath(folder)
            self.lbl_folder_path.setText(self.image_folder)
            self.scan_images()

    def scan_images(self):
        supported = (".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff")
        self.image_files = []
        try:
            if self.chk_subfolders.isChecked():
                for root, _, files in os.walk(self.image_folder):
                    for f in files:
                        if f.lower().endswith(supported):
                            self.image_files.append(os.path.join(root, f))
            else:
                for f in os.listdir(self.image_folder):
                    if f.lower().endswith(supported):
                        self.image_files.append(os.path.join(self.image_folder, f))
            self.image_files.sort()

            if self.image_files:
                self.current_index = 0
                self.load_image()
            else:
                self.current_index = -1
                self.image_viewer.clear_preview()
                self.lbl_orig_name.setText("Klasörde desteklenen formatta fotoğraf bulunamadı!")
                self.update_ui_state()
        except Exception as e:
            QMessageBox.critical(self, "Klasör Okuma Hatası", str(e))
            self.image_files = []
            self.current_index = -1
            self.update_ui_state()

    # ------------------------------------------------------------------
    #  FOTOĞRAF YÜKLEME
    # ------------------------------------------------------------------

    def load_image(self):
        if not (0 <= self.current_index < len(self.image_files)):
            return

        file_path = self.image_files[self.current_index]
        pixmap = QPixmap(file_path)
        self.image_viewer.set_pixmap(pixmap)
        self._current_faces = []
        self.btn_ask_unknown.setEnabled(False)

        orig_name = os.path.basename(file_path)
        self.lbl_orig_name.setText(f"Orijinal Dosya Adı: {orig_name}")

        self.selected_place   = ""
        self.selected_people  = []
        self.txt_place.clear()
        self.txt_person.clear()
        self.update_chips_layout()
        self.txt_search_places.clear()
        self.txt_search_people.clear()
        self.refresh_places_list()
        self.refresh_people_list()
        self.update_preview()
        self.txt_place.setFocus()
        self.update_ui_state()

        # Yüz tespitini başlat
        if self.face_engine.is_available():
            self._on_detection_settings_changed()
            self._start_face_detection(file_path)
        else:
            self.lbl_face_status.setText("⚠️ Yüz Tanıma: Kütüphane eksik")

    def _on_detection_settings_changed(self):
        """Tespit ayarları değiştiğinde face_engine'i güncelle."""
        model = "cnn" if self.combo_model.currentIndex() == 1 else "hog"
        upsample = self.combo_upsample.currentIndex() + 1  # 0→1, 1→2, 2→3
        self.face_engine.detection_model = model
        self.face_engine.upsample_times = upsample

    def _rescan_current(self):
        """Ayarlar değiştikten sonra mevcut fotoğrafı tekrar tara."""
        if not (0 <= self.current_index < len(self.image_files)):
            return
        self._on_detection_settings_changed()
        self._current_faces = []
        self.image_viewer.set_faces([])
        self._start_face_detection(self.image_files[self.current_index])

    def _start_face_detection(self, file_path: str):
        # Önceki worker varsa iptal et
        if self._face_worker and self._face_worker.isRunning():
            self._face_worker.finished.disconnect()
            self._face_worker.quit()

        self.lbl_face_status.setText("🔄 Yüzler taranıyor…")
        self._face_worker = FaceWorker(self.face_engine, file_path)
        self._face_worker.finished.connect(self._on_faces_detected)
        self._face_worker.start()

    def _on_faces_detected(self, faces: list[dict]):
        self._current_faces = faces
        self.image_viewer.set_faces(faces)

        n_total   = len(faces)
        n_known   = sum(1 for f in faces if f["name"])
        n_unknown = n_total - n_known

        if n_total == 0:
            self.lbl_face_status.setText("😶 Yüz bulunamadı")
        else:
            self.lbl_face_status.setText(
                f"✅ {n_total} yüz tespit edildi · {n_known} tanındı · {n_unknown} bilinmiyor"
            )

        # Otomatik ekleme
        if self.chk_auto_add_faces.isChecked():
            for face in faces:
                name = face.get("name")
                if name and name not in self.selected_people:
                    self.selected_people.append(name)
            self.update_chips_layout()
            self.update_preview()
            self.refresh_people_list()

        # Bilinmeyen yüz butonu
        self.btn_ask_unknown.setEnabled(n_unknown > 0 and self.face_engine.is_available())

    # ------------------------------------------------------------------
    #  YÜZ TIKLAMA — tek kutuya tıklama
    # ------------------------------------------------------------------

    def _on_face_clicked(self, index: int, box: tuple, encoding: list):
        face = self._current_faces[index] if index < len(self._current_faces) else {}
        if face.get("stranger"):
            # Yabancı işaretli → işareti kaldır, tekrar isim sor
            self._current_faces[index]["stranger"] = False
            self._current_faces[index]["name"] = None
            self._current_faces[index]["confidence"] = 0.0
            self.image_viewer.set_faces(self._current_faces)
            self._ask_name_for_face(index, box, encoding)
        elif face.get("name"):
            # Tanındı → bir daha tıklandı: "yabancı" işaretle
            name = face["name"]
            reply = QMessageBox.question(
                self,
                "Yabancı olarak işaretle",
                f"Bu yüz <b>{name}</b> olarak tanındı ama yanlışsa,\n"
                f"'Yabancı' seçeneği ile tanınmaz hale getirebilirsin.<br><br>"
                f"Ne yapmak istersin?",
                QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel
            )
            # QMessageBox.question 2 buton destekliyor, özel buton kullanalım
            msg = QMessageBox(self)
            msg.setWindowTitle("Yüz İşlemi")
            msg.setText(f"<b>{name}</b> olarak tanındı.")
            msg.setInformativeText("Bu kişiyi listeden çıkarmak mı, yoksa tamamen yabancı (?) olarak işaretlemek mi istiyorsun?")
            btn_cikar   = msg.addButton("Listeden Çıkar",     QMessageBox.ButtonRole.ActionRole)
            btn_yabanci = msg.addButton("Yabancı İşaretle (?)", QMessageBox.ButtonRole.DestructiveRole)
            btn_iptal   = msg.addButton("İptal",              QMessageBox.ButtonRole.RejectRole)
            msg.exec()

            clicked = msg.clickedButton()
            if clicked == btn_cikar:
                # Sadece şahıs listesinden çıkar, tanıma kaydını dokunma
                if name in self.selected_people:
                    self.selected_people.remove(name)
                self.update_chips_layout()
                self.update_preview()
                self.refresh_people_list()
            elif clicked == btn_yabanci:
                # Yabancı işaretle → kırmızıya dön, şahıs listesinden çıkar
                self._current_faces[index]["stranger"]   = True
                self._current_faces[index]["name"]       = None
                self._current_faces[index]["confidence"] = 0.0
                self.image_viewer.set_faces(self._current_faces)
                if name in self.selected_people:
                    self.selected_people.remove(name)
                self.update_chips_layout()
                self.update_preview()
                self.refresh_people_list()
                # Durum güncelle
                n_unknown = sum(1 for f in self._current_faces if not f.get("name"))
                n_known   = sum(1 for f in self._current_faces if f.get("name"))
                self.lbl_face_status.setText(
                    f"✅ {len(self._current_faces)} yüz · {n_known} tanındı · {n_unknown} bilinmiyor"
                )
                self.btn_ask_unknown.setEnabled(n_unknown > 0)
        else:
            # Bilinmiyor → isim sor
            self._ask_name_for_face(index, box, encoding)

    # ------------------------------------------------------------------
    #  BİLİNMEYEN YÜZLERİ İSİMLENDİR
    # ------------------------------------------------------------------

    def ask_unknown_faces(self):
        """Sol paneldeki butona basıldığında bilinmeyen yüzleri sırayla sorgular."""
        unknown = [
            (i, f["box"], f["encoding"])
            for i, f in enumerate(self._current_faces)
            if not f.get("name")
        ]
        for i, box, encoding in unknown:
            result = self._ask_name_for_face(i, box, encoding)
            if result is None:
                break  # Kullanıcı iptal etti

    def _ask_name_for_face(self, face_index: int, box: tuple, encoding: list) -> str | None:
        """Tek bir yüz için isim soran dialog açar ve kaydeder."""
        file_path = self.image_files[self.current_index] if 0 <= self.current_index < len(self.image_files) else None
        face_pix = self._crop_face_pixmap(file_path, box) if file_path else QPixmap()

        dlg = NameFaceDialog(face_pix, self.face_engine.known_names(), self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return None

        name = dlg.get_name()
        if not name:
            return None

        # Yüz motoruna kaydet
        self.face_engine.register_face(name, encoding)
        self._update_face_count_label()

        # Mevcut face_data'da da güncelle
        if face_index < len(self._current_faces):
            self._current_faces[face_index]["name"] = name
            self._current_faces[face_index]["confidence"] = 1.0

        # Overlay'i yenile
        self.image_viewer.set_faces(self._current_faces)

        # Şahıs listesine ekle
        if name not in self.selected_people:
            self.selected_people.append(name)
        self.add_to_tags_db(person=name)
        self.update_chips_layout()
        self.update_preview()
        self.refresh_people_list()

        # Bilinmeyen kaldı mı?
        n_unknown = sum(1 for f in self._current_faces if not f.get("name"))
        self.btn_ask_unknown.setEnabled(n_unknown > 0)

        # Durum güncellemesi
        n_known = sum(1 for f in self._current_faces if f.get("name"))
        self.lbl_face_status.setText(
            f"✅ {len(self._current_faces)} yüz · {n_known} tanındı · {n_unknown} bilinmiyor"
        )
        return name

    def _crop_face_pixmap(self, image_path: str, box: tuple) -> QPixmap:
        """Yüz kutusunu orijinal resimden kırparak QPixmap döndürür."""
        try:
            top, right, bottom, left = box
            pad = 20
            pix = QPixmap(image_path)
            if pix.isNull():
                return QPixmap()
            rect = QRect(
                max(0, left - pad), max(0, top - pad),
                (right - left) + pad * 2, (bottom - top) + pad * 2
            )
            return pix.copy(rect)
        except Exception:
            return QPixmap()

    # ------------------------------------------------------------------
    #  ARAYÜZ ETİKET YÖNETİMİ
    # ------------------------------------------------------------------

    def on_place_changed(self, text):
        self.selected_place = text.strip()
        self.update_preview()

    def clear_place(self):
        self.txt_place.clear()
        self.selected_place = ""
        self.update_preview()

    def focus_person_input(self):
        self.txt_person.setFocus()

    def add_person_from_input(self):
        name = self.txt_person.text().strip()
        if name and name not in self.selected_people:
            self.selected_people.append(name)
            self.update_chips_layout()
            self.update_preview()
            self.refresh_people_list()
        self.txt_person.clear()
        self.txt_person.setFocus()

    def remove_person(self, name):
        if name in self.selected_people:
            self.selected_people.remove(name)
            self.update_chips_layout()
            self.update_preview()
            self.refresh_people_list()

    def clear_all_inputs(self):
        self.txt_place.clear()
        self.selected_place = ""
        self.selected_people = []
        self.update_chips_layout()
        self.update_preview()
        self.refresh_people_list()

    def update_chips_layout(self):
        while self.chips_layout.count() > 0:
            item = self.chips_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        for name in self.selected_people:
            chip_frame = QFrame()
            chip_frame.setObjectName("chip")
            chip_frame.setStyleSheet(
                "QFrame#chip { background-color: #273b5c; border: 1px solid #3a86f0; border-radius: 12px; }"
            )
            chip_layout = QHBoxLayout(chip_frame)
            chip_layout.setContentsMargins(8, 4, 8, 4)
            chip_layout.setSpacing(6)

            lbl_name = QLabel(name)
            lbl_name.setStyleSheet(
                "color: #ffffff; font-size: 11px; font-weight: bold; border: none; background: transparent;"
            )

            btn_close = QPushButton("×")
            btn_close.setObjectName("chip_close")
            btn_close.setFixedWidth(16)
            btn_close.setFixedHeight(16)
            btn_close.setCursor(QtGui.QCursor(Qt.CursorShape.PointingHandCursor))
            btn_close.clicked.connect(lambda _, n=name: self.remove_person(n))

            chip_layout.addWidget(lbl_name)
            chip_layout.addWidget(btn_close)
            self.chips_layout.addWidget(chip_frame)

        self.chips_layout.addStretch()

    # ------------------------------------------------------------------
    #  LİSTEDEN ETİKETLEME
    # ------------------------------------------------------------------

    def on_place_item_clicked(self, item):
        self.txt_place.setText(item.text())
        self.selected_place = item.text()
        self.update_preview()
        self.txt_person.setFocus()

    def on_person_item_clicked(self, item):
        name = item.text()
        if name in self.selected_people:
            self.selected_people.remove(name)
            item.setSelected(False)
        else:
            self.selected_people.append(name)
            item.setSelected(True)
        self.update_chips_layout()
        self.update_preview()
        self.txt_person.setFocus()

    # ------------------------------------------------------------------
    #  ÖNİZLEME & DOSYA ADI OLUŞTURMA
    # ------------------------------------------------------------------

    def get_generated_filename(self) -> str:
        if not (0 <= self.current_index < len(self.image_files)):
            return ""
        original_filepath = self.image_files[self.current_index]
        _, ext = os.path.splitext(original_filepath)
        parts = []
        if self.selected_place:
            parts.append(self.selected_place)
        for person in self.selected_people:
            if person not in parts:
                parts.append(person)
        if not parts:
            return os.path.basename(original_filepath)
        new_name_body = "-".join(parts)
        if self.chk_keep_original.isChecked():
            orig_base = os.path.splitext(os.path.basename(original_filepath))[0]
            new_name_body = f"{new_name_body}_{orig_base}"
        return f"{self.clean_filename(new_name_body)}{ext}"

    def clean_filename(self, filename: str) -> str:
        for c in '<>:"/\\|?*':
            filename = filename.replace(c, "")
        return filename

    def update_preview(self):
        new_filename = self.get_generated_filename()
        if not new_filename:
            self.lbl_name_preview.setText("-")
            self.lbl_name_preview.setStyleSheet(
                "font-size: 13px; font-weight: bold; color: #a0a0ab; padding: 8px; "
                "background-color: #1a1a1e; border: 1px solid #2d2d34; border-radius: 6px;"
            )
            return

        current_filepath = self.image_files[self.current_index]
        parent_dir = os.path.dirname(current_filepath)
        target_filepath = os.path.join(parent_dir, new_filename)

        if os.path.exists(target_filepath) and os.path.abspath(target_filepath) != os.path.abspath(current_filepath):
            nc = self.get_non_conflicting_filename(parent_dir, new_filename)
            self.lbl_name_preview.setText(f"⚠️ ÇAKIŞMA: {new_filename} → {nc}")
            self.lbl_name_preview.setStyleSheet(
                "font-size: 13px; font-weight: bold; color: #ff006e; padding: 8px; "
                "background-color: #380b1b; border: 1px dashed #ff006e; border-radius: 6px;"
            )
        else:
            self.lbl_name_preview.setText(new_filename)
            self.lbl_name_preview.setStyleSheet(
                "font-size: 13px; font-weight: bold; color: #2ec4b6; padding: 8px; "
                "background-color: #142825; border: 1px dashed #2ec4b6; border-radius: 6px;"
            )

    def get_non_conflicting_filename(self, directory: str, filename: str) -> str:
        base, ext = os.path.splitext(filename)
        counter = 2
        new_filename = filename
        while os.path.exists(os.path.join(directory, new_filename)):
            new_filename = f"{base}_{counter}{ext}"
            counter += 1
        return new_filename

    # ------------------------------------------------------------------
    #  ADLANDIRMA EYLEMLER
    # ------------------------------------------------------------------

    def rename_and_next(self):
        if not (0 <= self.current_index < len(self.image_files)):
            return

        new_filename = self.get_generated_filename()
        original_filepath = self.image_files[self.current_index]

        if not self.selected_place and not self.selected_people:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen en az bir mekan ismi veya şahıs ismi girin.")
            self.txt_place.setFocus()
            return

        parent_dir = os.path.dirname(original_filepath)
        target_filepath = os.path.join(parent_dir, new_filename)

        if os.path.exists(target_filepath) and os.path.abspath(target_filepath) != os.path.abspath(original_filepath):
            new_filename = self.get_non_conflicting_filename(parent_dir, new_filename)
            target_filepath = os.path.join(parent_dir, new_filename)

        try:
            self.image_viewer.clear()
            os.rename(original_filepath, target_filepath)

            self.add_to_tags_db(self.selected_place, None)
            for person in self.selected_people:
                self.add_to_tags_db(None, person)

            self.rename_history.append((
                original_filepath, target_filepath,
                self.current_index, self.selected_place,
                list(self.selected_people)
            ))
            self.image_files[self.current_index] = target_filepath
            self.lbl_stats.setText(f"Oturumda adlandırılan: {len(self.rename_history)}")

            if self.current_index < len(self.image_files) - 1:
                self.current_index += 1
                self.load_image()
            else:
                self.progress_bar.setValue(len(self.image_files))
                self.lbl_progress.setText(f"{len(self.image_files)} / {len(self.image_files)} Resim")
                QMessageBox.information(self, "Tebrikler!", "Tüm fotoğrafları başarıyla tamamladınız! 🎉")
                self.image_viewer.clear_preview()
                self.current_index = -1
                self.update_ui_state()

        except Exception as e:
            QMessageBox.critical(self, "Yeniden Adlandırma Hatası", str(e))
            self.load_image()

    def undo_rename(self):
        if not self.rename_history:
            return
        original_filepath, target_filepath, index, place, people = self.rename_history.pop()
        try:
            self.image_viewer.clear()
            if os.path.exists(target_filepath):
                os.rename(target_filepath, original_filepath)
            self.image_files[index] = original_filepath
            self.current_index = index
            self.load_image()
            self.txt_place.setText(place)
            self.selected_place = place
            self.selected_people = list(people)
            self.update_chips_layout()
            self.update_preview()
            self.refresh_people_list()
            self.lbl_stats.setText(f"Oturumda adlandırılan: {len(self.rename_history)}")
        except Exception as e:
            QMessageBox.critical(self, "Geri Alma Hatası", str(e))
            self.load_image()

    def skip_image(self):
        if 0 <= self.current_index < len(self.image_files) - 1:
            self.current_index += 1
            self.load_image()
        elif self.current_index == len(self.image_files) - 1:
            QMessageBox.information(self, "Son Resim", "Zaten son resimdesiniz.")

    def prev_image(self):
        if self.current_index > 0:
            self.current_index -= 1
            self.load_image()

    # ------------------------------------------------------------------
    #  KLAVYE REAKSİYONLARI
    # ------------------------------------------------------------------

    def on_enter_pressed(self):
        focused = QApplication.focusWidget()
        if focused == self.txt_person:
            if self.txt_person.text().strip():
                self.add_person_from_input()
            else:
                self.rename_and_next()
        elif focused == self.txt_place:
            if self.txt_place.text().strip() and not self.selected_place:
                self.selected_place = self.txt_place.text().strip()
                self.focus_person_input()
            else:
                self.rename_and_next()
        else:
            self.rename_and_next()

    def on_left_pressed(self):
        if not isinstance(QApplication.focusWidget(), QLineEdit):
            self.prev_image()

    def on_right_pressed(self):
        if not isinstance(QApplication.focusWidget(), QLineEdit):
            self.skip_image()

    # ------------------------------------------------------------------
    #  UI ETKİNLEŞTİRME
    # ------------------------------------------------------------------

    def update_ui_state(self):
        has = len(self.image_files) > 0 and self.current_index >= 0
        self.btn_prev.setEnabled(has and self.current_index > 0)
        self.btn_skip.setEnabled(has and self.current_index < len(self.image_files) - 1)
        self.btn_undo.setEnabled(len(self.rename_history) > 0)
        self.btn_rename_next.setEnabled(has)
        self.txt_place.setEnabled(has)
        self.txt_person.setEnabled(has)
        self.btn_clear_place.setEnabled(has)
        self.btn_add_person.setEnabled(has)
        self.chk_keep_original.setEnabled(has)

        if has:
            total   = len(self.image_files)
            current = self.current_index + 1
            self.lbl_progress.setText(f"{current} / {total} Resim")
            self.progress_bar.setValue(int(current / total * 100))
        else:
            self.lbl_progress.setText("0 / 0 Resim")
            self.progress_bar.setValue(0)


# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PhotoRenamerApp()
    window.show()
    sys.exit(app.exec())
