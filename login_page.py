#!/usr/bin/env python3
"""
AgriLogin - High-Fidelity Animated Agricultural Portal Login & Registration
Inspired by the 3D claymorphic agricultural motion design video.
Cards matching the exact design of the uploaded Welcome Back & Create Account mockups.

Features:
- Dual Animation Background: 🎬 Video Mode & 🎨 Procedural QPainter Canvas
- Full Authentication Flow matching the user's uploaded image:
  1. 🔑 Sign In ("Welcome Back"): Email Address, Password (with eye toggle), Remember me, Forgot Password, Sign In button
  2. 📝 Sign Up ("Create Account"): Full Name, Email Address, Create Password, Confirm Password, Terms checkbox, Register button
  3. 🔒 Forgot Password ("Reset Password"): Email -> Send OTP -> Verify OTP -> Set New Password
- Database: Stores and validates credentials in Supabase Built-in Auth (`auth.users`)
- Transitions: Radial flash burst effect and smooth transition into the AgriSense Dashboard
"""

import sys
import os
import math
import random
import subprocess
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False

from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, Signal
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath,
    QLinearGradient, QRadialGradient, QImage, QPixmap, QIcon, QAction
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QStackedLayout,
    QLabel, QLineEdit, QPushButton, QFrame, QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect, QMessageBox, QCheckBox
)

from src.user_db import (
    register_user,
    verify_user,
    send_password_reset,
    verify_recovery_otp,
    complete_password_reset,
    sign_out_user,
    init_user_db,
)


# ---------------------------------------------------------------------------
# Path Helper
# ---------------------------------------------------------------------------
def find_video_path():
    """Locates the attached concept video file across workspace and downloads."""
    base_dir = Path(__file__).resolve().parent
    candidates = [
        base_dir / "app" / "static" / "agri_login.mp4",
        base_dir / "assets" / "agri_login.mp4",
        base_dir.parent / "agrisense" / "assets" / "agri_login.mp4",
        Path("/home/bgmit/.gemini/antigravity/brain/09fe9d41-896f-4919-9acf-face47f19672/.user_uploaded/media_1793704531322_26f67e3e.mp4"),
    ]
    for p in candidates:
        if p.is_file():
            return str(p)
    return None


# ---------------------------------------------------------------------------
# Vector Icons & Badges
# ---------------------------------------------------------------------------
def create_leaves_pixmap(size: int = 76) -> QPixmap:
    """Draws vibrant organic agricultural green leaves illustration (no black circle)."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    center = size / 2.0

    # Center Stem
    stem_pen = QPen(QColor("#15803D"), 3.2, Qt.SolidLine, Qt.RoundCap)
    p.setPen(stem_pen)
    p.drawLine(int(center), int(size * 0.88), int(center), int(size * 0.26))
    p.setPen(Qt.NoPen)

    # Right Leaf
    right_leaf = QPainterPath()
    right_leaf.moveTo(center, size * 0.52)
    right_leaf.cubicTo(center + 24, size * 0.50, center + 32, size * 0.30, center + 26, size * 0.18)
    right_leaf.cubicTo(center + 12, size * 0.20, center, size * 0.35, center, size * 0.52)
    right_grad = QLinearGradient(center, size * 0.52, center + 26, size * 0.18)
    right_grad.setColorAt(0.0, QColor("#15803D"))
    right_grad.setColorAt(0.5, QColor("#22C55E"))
    right_grad.setColorAt(1.0, QColor("#4ADE80"))
    p.fillPath(right_leaf, QBrush(right_grad))

    # Left Leaf
    left_leaf = QPainterPath()
    left_leaf.moveTo(center, size * 0.62)
    left_leaf.cubicTo(center - 24, size * 0.60, center - 32, size * 0.44, center - 26, size * 0.28)
    left_leaf.cubicTo(center - 12, size * 0.30, center, size * 0.46, center, size * 0.62)
    left_grad = QLinearGradient(center, size * 0.62, center - 26, size * 0.28)
    left_grad.setColorAt(0.0, QColor("#166534"))
    left_grad.setColorAt(0.5, QColor("#16A34A"))
    left_grad.setColorAt(1.0, QColor("#86EFAC"))
    p.fillPath(left_leaf, QBrush(left_grad))

    # Top Budding Shoot
    top_shoot = QPainterPath()
    top_shoot.moveTo(center, size * 0.30)
    top_shoot.cubicTo(center + 5, size * 0.18, center, size * 0.12, center, size * 0.12)
    top_shoot.cubicTo(center, size * 0.12, center - 5, size * 0.18, center, size * 0.30)
    p.fillPath(top_shoot, QBrush(QColor("#22C55E")))

    # Dew drop shimmers
    p.setBrush(QBrush(QColor(255, 255, 255, 220)))
    p.drawEllipse(QPointF(center + 16, size * 0.28), 2.0, 2.0)
    p.drawEllipse(QPointF(center - 16, size * 0.38), 1.8, 1.8)

    p.end()
    return pm


def create_eye_icon(open_eye: bool = True, size: int = 24, color: str = "#64748B") -> QIcon:
    """Generates an anti-aliased vector Eye / Eye-Off icon."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    c = QColor(color)
    pen = QPen(c, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)

    path = QPainterPath()
    path.moveTo(3, size / 2)
    path.quadTo(size / 2, 3.5, size - 3, size / 2)
    path.quadTo(size / 2, size - 3.5, 3, size / 2)
    p.drawPath(path)

    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(c))
    p.drawEllipse(QPointF(size / 2, size / 2), 3.2, 3.2)

    if not open_eye:
        slash_pen = QPen(QColor("#EF4444"), 2, Qt.SolidLine, Qt.RoundCap)
        p.setPen(slash_pen)
        p.drawLine(4, size - 4, size - 4, 4)

    p.end()
    return QIcon(pm)


# ---------------------------------------------------------------------------
# Background Engine 1: Video Background Canvas
# ---------------------------------------------------------------------------
class VideoBackgroundCanvas(QWidget):
    """Loops the pure 3D farm animation video."""
    flash_triggered = Signal()
    transition_done = Signal()

    def __init__(self, video_path: str, parent=None):
        super().__init__(parent)
        self.video_path = video_path
        self.cap = None
        self.current_qimage = None
        self.state = "IDLE"
        self.frame_idx = 0
        self.fps = 24.0

        if HAS_CV2 and self.video_path and os.path.isfile(self.video_path):
            self.cap = cv2.VideoCapture(self.video_path)
            self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 24.0
            self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 240
        else:
            self.total_frames = 240

        self._read_current_frame()

        interval = int(1000.0 / self.fps) if self.fps > 0 else 40
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance_frame)
        self.timer.start(interval)

    def trigger_login_transition(self):
        self.flash_triggered.emit()
        QTimer.singleShot(600, lambda: self.transition_done.emit())

    def _read_current_frame(self):
        if not self.cap or not self.cap.isOpened():
            return
        ret, frame = self.cap.read()
        if ret:
            h, w, ch = frame.shape
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            self.current_qimage = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888).copy()
        else:
            self.frame_idx = 0
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    def advance_frame(self):
        if not self.cap or not self.cap.isOpened():
            self.update()
            return

        self.frame_idx += 1
        if self.frame_idx >= self.total_frames - 2:
            self.frame_idx = 0
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

        self._read_current_frame()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        w = self.width()
        h = self.height()

        if self.current_qimage:
            scaled = self.current_qimage.scaled(
                self.size(),
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation
            )
            offset_x = (w - scaled.width()) // 2
            offset_y = (h - scaled.height()) // 2
            painter.drawImage(offset_x, offset_y, scaled)
        else:
            painter.fillRect(self.rect(), QColor("#F4F6F9"))

    def closeEvent(self, event):
        if self.cap:
            self.cap.release()
        super().closeEvent(event)


# ---------------------------------------------------------------------------
# Background Engine 2: Procedural Vector Canvas (Fallback)
# ---------------------------------------------------------------------------
class ProceduralAgriculturalCanvas(QWidget):
    """Pure QPainter procedural background."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.time = 0.0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    def _tick(self):
        self.time += 0.03
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor("#F8FAFC"))
        grad.setColorAt(0.6, QColor("#F1F5F9"))
        grad.setColorAt(1.0, QColor("#E2E8F0"))
        painter.fillRect(self.rect(), grad)

        # Soft hills
        p = QPainterPath()
        p.moveTo(0, h)
        p.lineTo(0, h - 140)
        p.cubicTo(w * 0.3, h - 190, w * 0.7, h - 110, w, h - 150)
        p.lineTo(w, h)
        painter.fillPath(p, QBrush(QColor(230, 235, 243, 200)))


# ---------------------------------------------------------------------------
# Radial Flash Overlay
# ---------------------------------------------------------------------------
class RadialFlashOverlay(QWidget):
    finished = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.radius = 0.0
        self.max_radius = 1200.0
        self.alpha = 0.0
        self.active = False
        self.center_pt = QPointF(0, 0)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step)
        self.hide()

    def burst(self, center_pt: QPointF = None):
        self.center_pt = center_pt or QPointF(self.width() / 2, self.height() / 2)
        self.radius = 15.0
        self.max_radius = math.hypot(self.width(), self.height()) * 1.3
        self.alpha = 245.0
        self.active = True
        self.show()
        self.raise_()
        self.timer.start(16)

    def _step(self):
        self.radius += (self.max_radius - self.radius) * 0.16 + 18
        self.alpha -= 8.5
        if self.alpha <= 0 or self.radius >= self.max_radius:
            self.timer.stop()
            self.active = False
            self.hide()
            self.finished.emit()
        self.update()

    def paintEvent(self, event):
        if not self.active or self.alpha <= 0:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        grad = QRadialGradient(self.center_pt, max(1.0, self.radius))
        grad.setColorAt(0.0, QColor(255, 255, 255, int(min(255, self.alpha * 1.1))))
        grad.setColorAt(0.75, QColor(186, 230, 253, int(min(255, self.alpha * 0.4))))
        grad.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.fillRect(self.rect(), QBrush(grad))


# ---------------------------------------------------------------------------
# Interactive Password Input with Embedded Eye Action
# ---------------------------------------------------------------------------
class PasswordLineEdit(QLineEdit):
    def __init__(self, placeholder="Password", parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setEchoMode(QLineEdit.Password)
        self.is_password_visible = False

        self.eye_action = QAction(self)
        self.addAction(self.eye_action, QLineEdit.TrailingPosition)
        self.eye_action.triggered.connect(self.toggle_visibility)
        self._update_icon()

    def toggle_visibility(self):
        self.is_password_visible = not self.is_password_visible
        self.setEchoMode(QLineEdit.Normal if self.is_password_visible else QLineEdit.Password)
        self._update_icon()

    def _update_icon(self):
        icon = create_eye_icon(open_eye=self.is_password_visible, size=22, color="#64748B")
        self.eye_action.setIcon(icon)


# ---------------------------------------------------------------------------
# AgriLogin Card Matching User's Uploaded Image
# ---------------------------------------------------------------------------
class AgriLoginCard(QFrame):
    """
    Exact visual replica of the user's uploaded mockups:
    - Left Card: 'Welcome Back' (Sign In)
    - Right Card: 'Create Account' (Register)
    - Forgot Password view with Email OTP verification
    """
    login_success = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(420, 580)
        self.setObjectName("loginCard")
        init_user_db()

        self.setStyleSheet("""
            QFrame#loginCard {
                background-color: #FFFFFF;
                border: 2px solid #000000;
                border-radius: 28px;
            }
        """)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(46)
        shadow.setColor(QColor(13, 27, 42, 36))
        shadow.setOffset(0, 16)
        self.setGraphicsEffect(shadow)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(36, 28, 36, 26)
        self.main_layout.setSpacing(6)

        # Medallion Icon Badge
        self.badge_lbl = QLabel()
        self.badge_lbl.setAlignment(Qt.AlignCenter)
        self.main_layout.addWidget(self.badge_lbl)

        # Title & Subtitle
        self.title_lbl = QLabel("Welcome Back")
        self.title_lbl.setAlignment(Qt.AlignCenter)
        self.title_lbl.setStyleSheet("font-size: 26px; font-weight: 700; color: #0D1B2A; margin-top: 2px;")
        self.main_layout.addWidget(self.title_lbl)

        self.sub_lbl = QLabel("Access your agricultural dashboard")
        self.sub_lbl.setAlignment(Qt.AlignCenter)
        self.sub_lbl.setStyleSheet("font-size: 13px; color: #64748B; margin-bottom: 12px;")
        self.main_layout.addWidget(self.sub_lbl)

        # Stacked Views Layout
        self.stack = QStackedLayout()
        self.main_layout.addLayout(self.stack)

        self._init_signin_view()
        self._init_signup_view()
        self._init_forgot_view()

        # Status Error / Success Label
        self.status_lbl = QLabel("")
        self.status_lbl.setAlignment(Qt.AlignCenter)
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setStyleSheet("font-size: 12px; font-weight: 500; min-height: 20px;")
        self.main_layout.addWidget(self.status_lbl)

        # Switch Prompt Label (Dark and larger)
        self.switch_prompt = QLabel("New to the platform?")
        self.switch_prompt.setAlignment(Qt.AlignCenter)
        self.switch_prompt.setStyleSheet("font-size: 15px; font-weight: 700; color: #000000; margin-top: 14px; margin-bottom: 4px;")
        self.main_layout.addWidget(self.switch_prompt)

        # Real Switch Button with 2px Black Border
        self.switch_btn = QPushButton("Sign Up")
        self.switch_btn.setCursor(Qt.PointingHandCursor)
        self.switch_btn.setStyleSheet("""
            QPushButton {
                background-color: #FFFFFF;
                color: #000000;
                border: 2px solid #000000;
                border-radius: 20px;
                padding: 10px;
                font-size: 14.5px;
                font-weight: 700;
            }
            QPushButton:hover {
                background-color: #000000;
                color: #FFFFFF;
            }
        """)
        self.switch_btn.clicked.connect(self._on_switch_btn_clicked)
        self.main_layout.addWidget(self.switch_btn)

        self.switch_view(0)

    def _input_style(self):
        return """
            QLineEdit {
                background-color: #FFFFFF;
                color: #0D1B2A;
                border: 1.5px solid #E2E8F0;
                border-radius: 20px;
                padding: 12px 18px;
                font-size: 13.5px;
            }
            QLineEdit:focus {
                border: 1.8px solid #0D1B2A;
            }
        """

    def _btn_pill_style(self):
        return """
            QPushButton {
                background-color: #0D1B2A;
                color: #FFFFFF;
                border: none;
                border-radius: 22px;
                padding: 12px;
                font-size: 15px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #1B263B; }
            QPushButton:pressed { background-color: #08111A; }
        """

    def _init_signin_view(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        self.si_email = QLineEdit()
        self.si_email.setPlaceholderText("Email Address")
        self.si_email.setStyleSheet(self._input_style())
        lay.addWidget(self.si_email)

        self.si_pwd = PasswordLineEdit("Password")
        self.si_pwd.setStyleSheet(self._input_style())
        lay.addWidget(self.si_pwd)

        row = QHBoxLayout()
        row.setContentsMargins(4, 0, 4, 0)
        self.cb_rem = QCheckBox("Remember me")
        self.cb_rem.setChecked(True)
        self.cb_rem.setStyleSheet("color: #475569; font-size: 12.5px;")
        row.addWidget(self.cb_rem)
        row.addStretch()

        self.btn_forgot = QPushButton("Forgot Password?")
        self.btn_forgot.setCursor(Qt.PointingHandCursor)
        self.btn_forgot.setStyleSheet("color: #475569; font-size: 12.5px; border: none; background: transparent;")
        self.btn_forgot.clicked.connect(lambda: self.switch_view(2))
        row.addWidget(self.btn_forgot)
        lay.addLayout(row)

        self.si_btn = QPushButton("Sign In")
        self.si_btn.setCursor(Qt.PointingHandCursor)
        self.si_btn.setStyleSheet(self._btn_pill_style())
        self.si_btn.clicked.connect(self._handle_signin)
        lay.addWidget(self.si_btn)

        self.si_email.returnPressed.connect(self._handle_signin)
        self.si_pwd.returnPressed.connect(self._handle_signin)

        self.stack.addWidget(w)

    def _init_signup_view(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        self.su_name = QLineEdit()
        self.su_name.setPlaceholderText("Full Name")
        self.su_name.setStyleSheet(self._input_style())
        lay.addWidget(self.su_name)

        self.su_email = QLineEdit()
        self.su_email.setPlaceholderText("Email Address")
        self.su_email.setStyleSheet(self._input_style())
        lay.addWidget(self.su_email)

        self.su_pwd = PasswordLineEdit("Create Password")
        self.su_pwd.setStyleSheet(self._input_style())
        lay.addWidget(self.su_pwd)

        self.su_conf = PasswordLineEdit("Confirm Password")
        self.su_conf.setStyleSheet(self._input_style())
        lay.addWidget(self.su_conf)

        self.cb_terms = QCheckBox("I agree to the Terms & Conditions")
        self.cb_terms.setChecked(True)
        self.cb_terms.setStyleSheet("color: #475569; font-size: 12.5px; margin-left: 4px;")
        lay.addWidget(self.cb_terms)

        self.su_btn = QPushButton("Register")
        self.su_btn.setCursor(Qt.PointingHandCursor)
        self.su_btn.setStyleSheet(self._btn_pill_style())
        self.su_btn.clicked.connect(self._handle_signup)
        lay.addWidget(self.su_btn)

        self.stack.addWidget(w)

    def _init_forgot_view(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        self._recovery_ctx = None
        self.fp_stack = QStackedLayout()
        lay.addLayout(self.fp_stack)

        # Step 0: Enter Email -> Send OTP (No CAPTCHA)
        step0 = QWidget()
        s0_lay = QVBoxLayout(step0)
        s0_lay.setContentsMargins(0, 0, 0, 0)
        s0_lay.setSpacing(10)

        self.fp_email = QLineEdit()
        self.fp_email.setPlaceholderText("Email Address")
        self.fp_email.setStyleSheet(self._input_style())
        s0_lay.addWidget(self.fp_email)

        self.fp_send_btn = QPushButton("Send OTP")
        self.fp_send_btn.setCursor(Qt.PointingHandCursor)
        self.fp_send_btn.setStyleSheet(self._btn_pill_style())
        self.fp_send_btn.clicked.connect(self._handle_send_reset)
        s0_lay.addWidget(self.fp_send_btn)

        # Step 1: Enter OTP -> Verify OTP
        step1 = QWidget()
        s1_lay = QVBoxLayout(step1)
        s1_lay.setContentsMargins(0, 0, 0, 0)
        s1_lay.setSpacing(9)

        self.fp_otp_code = QLineEdit()
        self.fp_otp_code.setPlaceholderText("Enter 6-Digit OTP")
        self.fp_otp_code.setStyleSheet(self._input_style())
        s1_lay.addWidget(self.fp_otp_code)

        self.fp_verify_btn = QPushButton("Verify OTP")
        self.fp_verify_btn.setCursor(Qt.PointingHandCursor)
        self.fp_verify_btn.setStyleSheet(self._btn_pill_style())
        self.fp_verify_btn.clicked.connect(self._handle_verify_otp)
        s1_lay.addWidget(self.fp_verify_btn)

        self.fp_back_email_btn = QPushButton("← Resend OTP / Change Email")
        self.fp_back_email_btn.setCursor(Qt.PointingHandCursor)
        self.fp_back_email_btn.setStyleSheet("color: #475569; font-size: 12px; font-weight: 600; border: none; background: transparent;")
        self.fp_back_email_btn.clicked.connect(lambda: self._switch_forgot_step(0))
        s1_lay.addWidget(self.fp_back_email_btn, alignment=Qt.AlignCenter)

        # Step 2: OTP verified -> Enable password reset
        step2 = QWidget()
        s2_lay = QVBoxLayout(step2)
        s2_lay.setContentsMargins(0, 0, 0, 0)
        s2_lay.setSpacing(8)

        self.fp_pwd = PasswordLineEdit("New Password")
        self.fp_pwd.setStyleSheet(self._input_style())
        s2_lay.addWidget(self.fp_pwd)

        self.fp_conf = PasswordLineEdit("Confirm New Password")
        self.fp_conf.setStyleSheet(self._input_style())
        s2_lay.addWidget(self.fp_conf)

        self.fp_btn = QPushButton("Reset Password")
        self.fp_btn.setCursor(Qt.PointingHandCursor)
        self.fp_btn.setStyleSheet(self._btn_pill_style())
        self.fp_btn.clicked.connect(self._handle_reset)
        s2_lay.addWidget(self.fp_btn)

        self.fp_stack.addWidget(step0)
        self.fp_stack.addWidget(step1)
        self.fp_stack.addWidget(step2)
        self.stack.addWidget(w)

    def _switch_forgot_step(self, step: int):
        self.fp_stack.setCurrentIndex(step)
        self.status_lbl.setText("")

    def switch_view(self, index: int):
        self.stack.setCurrentIndex(index)
        self.status_lbl.setText("")

        if index == 0:
            self.badge_lbl.setPixmap(create_leaves_pixmap(76))
            self.title_lbl.setText("Welcome Back")
            self.sub_lbl.setText("Access your agricultural dashboard")
            self.switch_prompt.setText("New to the platform?")
            self.switch_btn.setText("Sign Up")
        elif index == 1:
            self.badge_lbl.setPixmap(create_leaves_pixmap(76))
            self.title_lbl.setText("Create Account")
            self.sub_lbl.setText("Join our farming & agriculture network")
            self.switch_prompt.setText("Already have an account?")
            self.switch_btn.setText("Sign In")
        elif index == 2:
            self.badge_lbl.setPixmap(create_leaves_pixmap(76))
            self.title_lbl.setText("Reset Password")
            self.sub_lbl.setText("Enter your email to receive a verification OTP")
            self.switch_prompt.setText("Remember your password?")
            self.switch_btn.setText("← Back to Sign In")
            self._recovery_ctx = None
            self.fp_otp_code.clear()
            self.fp_pwd.clear()
            self.fp_conf.clear()
            self.fp_stack.setCurrentIndex(0)

    def _on_switch_btn_clicked(self):
        curr = self.stack.currentIndex()
        if curr == 0:
            self.switch_view(1)
        else:
            self.switch_view(0)

    def _handle_signin(self):
        email = self.si_email.text().strip()
        pwd = self.si_pwd.text().strip()
        ok, res = verify_user(email, pwd)
        if ok:
            self.status_lbl.setStyleSheet("color: #059669; font-size: 12px; font-weight: 600;")
            self.status_lbl.setText("Signing in...")
            self.si_btn.setEnabled(False)
            self.login_success.emit(res)
        else:
            self.status_lbl.setStyleSheet("color: #DC2626; font-size: 12px; font-weight: 600;")
            self.status_lbl.setText(f"❌ {res}")

    def _handle_signup(self):
        name = self.su_name.text().strip()
        email = self.su_email.text().strip()
        pwd = self.su_pwd.text().strip()
        conf = self.su_conf.text().strip()

        if not self.cb_terms.isChecked():
            self.status_lbl.setStyleSheet("color: #DC2626; font-size: 12px; font-weight: 600;")
            self.status_lbl.setText("⚠️ Please accept the Terms & Conditions.")
            return

        ok, msg = register_user(name, email, pwd, conf)
        if ok:
            QMessageBox.information(self, "Registration Successful", msg)
            self.switch_view(0)
            self.si_email.setText(email)
            self.si_pwd.setText(pwd)
        else:
            self.status_lbl.setStyleSheet("color: #DC2626; font-size: 12px; font-weight: 600;")
            self.status_lbl.setText(f"❌ {msg}")

    def _handle_send_reset(self):
        email = self.fp_email.text().strip()
        ok, msg = send_password_reset(email)
        if ok:
            self.fp_stack.setCurrentIndex(1)
            self.sub_lbl.setText(f"Enter the 6-digit OTP sent to {email}")
            self.status_lbl.setStyleSheet("color: #059669; font-size: 12px; font-weight: 600;")
            self.status_lbl.setText(f"✅ {msg}")
        else:
            self.status_lbl.setStyleSheet("color: #DC2626; font-size: 12px; font-weight: 600;")
            self.status_lbl.setText(f"❌ {msg}")

    def _handle_verify_otp(self):
        email = self.fp_email.text().strip()
        otp = self.fp_otp_code.text().strip()
        ok, res = verify_recovery_otp(email, otp)
        if ok and isinstance(res, dict):
            self._recovery_ctx = res
            self.fp_stack.setCurrentIndex(2)
            self.sub_lbl.setText("OTP verified! Choose your new password")
            self.status_lbl.setStyleSheet("color: #059669; font-size: 12px; font-weight: 600;")
            self.status_lbl.setText("✅ OTP verified! Enter your new password.")
        else:
            self.status_lbl.setStyleSheet("color: #DC2626; font-size: 12px; font-weight: 600;")
            self.status_lbl.setText(f"❌ {res}")

    def _handle_reset(self):
        email = self.fp_email.text().strip()
        pwd = self.fp_pwd.text().strip()
        conf = self.fp_conf.text().strip()

        ok, msg = complete_password_reset(self._recovery_ctx or {}, pwd, conf)
        if ok:
            QMessageBox.information(self, "Password Reset", msg)
            self._recovery_ctx = None
            self.switch_view(0)
            self.si_email.setText(email)
        else:
            self.status_lbl.setStyleSheet("color: #DC2626; font-size: 12px; font-weight: 600;")
            self.status_lbl.setText(f"❌ {msg}")


# ---------------------------------------------------------------------------
# Post-Login Dashboard View
# ---------------------------------------------------------------------------
class DashboardOverlay(QWidget):
    logout_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 40, 48, 40)

        center_box = QFrame()
        center_box.setStyleSheet("""
            QFrame {
                background-color: rgba(255, 255, 255, 0.96);
                border: 1.5px solid #E2E8F0;
                border-radius: 24px;
            }
        """)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(35)
        shadow.setColor(QColor(13, 27, 42, 35))
        shadow.setOffset(0, 10)
        center_box.setGraphicsEffect(shadow)

        box_layout = QVBoxLayout(center_box)
        box_layout.setContentsMargins(40, 36, 40, 36)
        box_layout.setSpacing(22)

        head_layout = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("🌾 AgriSense Karnataka")
        title.setStyleSheet("font-size: 24px; font-weight: 700; color: #0D1B2A;")
        sub = QLabel("Smart agriculture analytics & AI decision support portal")
        sub.setStyleSheet("font-size: 13px; color: #64748B;")
        title_box.addWidget(title)
        title_box.addWidget(sub)
        head_layout.addLayout(title_box)
        head_layout.addStretch()

        self.user_lbl = QLabel("👤 Active User")
        self.user_lbl.setStyleSheet("""
            background: #F1F5F9;
            color: #0D1B2A;
            font-weight: 600;
            font-size: 13px;
            padding: 8px 16px;
            border-radius: 12px;
            border: 1px solid #E2E8F0;
        """)
        head_layout.addWidget(self.user_lbl)
        box_layout.addLayout(head_layout)

        kpi_layout = QHBoxLayout()
        kpi_layout.setSpacing(16)
        kpis = [
            ("🌾 Production", "24.18M tonnes", "#1E3A8A"),
            ("📐 Cultivated Area", "11.45M ha", "#2563EB"),
            ("📍 Districts", "31 Districts", "#0284C7"),
            ("🌱 Monitored Crops", "18 Crops", "#059669")
        ]
        for label, val, color in kpis:
            card = QFrame()
            card.setStyleSheet(f"""
                QFrame {{
                    background: #F8FAFC;
                    border: 1px solid #E2E8F0;
                    border-top: 4px solid {color};
                    border-radius: 14px;
                    padding: 16px;
                }}
            """)
            c_lay = QVBoxLayout(card)
            c_lay.setContentsMargins(12, 12, 12, 12)
            v_lbl = QLabel(val)
            v_lbl.setStyleSheet("font-size: 20px; font-weight: 700; color: #0F172A;")
            l_lbl = QLabel(label)
            l_lbl.setStyleSheet("font-size: 12.5px; color: #64748B; font-weight: 500;")
            c_lay.addWidget(v_lbl)
            c_lay.addWidget(l_lbl)
            kpi_layout.addWidget(card)
        box_layout.addLayout(kpi_layout)

        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(14)

        self.launch_btn = QPushButton("🚀 Launch AgriSense Web Dashboard (Streamlit)")
        self.launch_btn.setFixedHeight(48)
        self.launch_btn.setCursor(Qt.PointingHandCursor)
        self.launch_btn.setStyleSheet("""
            QPushButton {
                background-color: #1E3A8A;
                color: #FFFFFF;
                border: none;
                border-radius: 20px;
                padding: 10px 24px;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #2563EB; }
        """)
        self.launch_btn.clicked.connect(self._launch_streamlit)
        actions_layout.addWidget(self.launch_btn)

        self.logout_btn = QPushButton("Sign Out")
        self.logout_btn.setFixedHeight(48)
        self.logout_btn.setCursor(Qt.PointingHandCursor)
        self.logout_btn.setStyleSheet("""
            QPushButton {
                background-color: #F1F5F9;
                color: #334155;
                border: 1px solid #CBD5E1;
                border-radius: 20px;
                padding: 10px 24px;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #E2E8F0; }
        """)
        self.logout_btn.clicked.connect(lambda: self.logout_requested.emit())
        actions_layout.addWidget(self.logout_btn)

        box_layout.addLayout(actions_layout)
        layout.addWidget(center_box)

    def set_user(self, user_info: dict):
        u = user_info.get("username", "User")
        e = user_info.get("email", "")
        self.user_lbl.setText(f"👤 {u} ({e})")

    def _launch_streamlit(self):
        app_path = Path(__file__).resolve().parent / "app" / "app.py"
        venv_streamlit = Path(__file__).resolve().parent / "venv" / "bin" / "streamlit"
        cmd = str(venv_streamlit) if venv_streamlit.exists() else "streamlit"
        subprocess.Popen([cmd, "run", str(app_path)])


# ---------------------------------------------------------------------------
# Main Window
# ---------------------------------------------------------------------------
class AgriLoginPage(QWidget):
    def __init__(self, force_canvas_mode: bool = False):
        super().__init__()
        self.setWindowTitle("AgriLogin · AgriSense Karnataka")
        self.resize(1080, 720)
        self.setMinimumSize(850, 600)

        self.video_path = find_video_path()
        self.use_video = (not force_canvas_mode) and (self.video_path is not None) and HAS_CV2

        if self.use_video:
            self.canvas = VideoBackgroundCanvas(self.video_path, self)
            self.canvas.flash_triggered.connect(self._on_flash_triggered)
            self.canvas.transition_done.connect(self._on_transition_done)
        else:
            self.canvas = ProceduralAgriculturalCanvas(self)

        self.card = AgriLoginCard(self)
        self.card.login_success.connect(self._on_login_success)

        self.card_opacity = QGraphicsOpacityEffect(self.card)
        self.card_opacity.setOpacity(1.0)
        self.card.setGraphicsEffect(self.card_opacity)

        self.dashboard = DashboardOverlay(self)
        self.dashboard.logout_requested.connect(self._on_logout)
        self.dashboard.hide()

        self.flash_overlay = RadialFlashOverlay(self)

    def _on_login_success(self, user_info: dict):
        self._current_access_token = user_info.get("access_token")
        self.dashboard.set_user(user_info)
        center = self.card.mapTo(self, QPointF(self.card.width() / 2, self.card.height() * 0.85))
        self.flash_overlay.burst(center)
        self.card_opacity.setOpacity(0.0)
        self.card.hide()
        self.dashboard.show()
        self.dashboard.raise_()
        self.resizeEvent(None)

    def _on_flash_triggered(self):
        center = self.card.mapTo(self, QPointF(self.card.width() / 2, self.card.height() * 0.85))
        self.flash_overlay.burst(center)

    def _on_transition_done(self):
        self.card.hide()
        self.dashboard.show()
        self.dashboard.raise_()
        self.resizeEvent(None)

    def _on_logout(self):
        sign_out_user(getattr(self, "_current_access_token", None))
        self._current_access_token = None
        self.dashboard.hide()
        self.card_opacity.setOpacity(1.0)
        self.card.show()
        self.card.si_btn.setEnabled(True)
        self.card.si_btn.setText("Sign In")
        self.resizeEvent(None)

    def resizeEvent(self, event):
        w = self.width()
        h = self.height()
        self.canvas.resize(w, h)
        self.flash_overlay.resize(w, h)

        card_w = self.card.width()
        card_h = self.card.height()
        self.card.move((w - card_w) // 2, (h - card_h) // 2)

        self.dashboard.resize(w, h)
        super().resizeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    window = AgriLoginPage()
    window.show()
    sys.exit(app.exec())
