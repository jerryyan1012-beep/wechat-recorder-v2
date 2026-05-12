"""
WeChat Call Recorder - GUI Application
Simple interface for recording WeChat calls on Windows
"""
import os
import sys
import time
import threading
from datetime import datetime, timedelta
from pathlib import Path

try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QPushButton, QLabel, QLineEdit, QFileDialog, QMessageBox,
        QGroupBox, QStatusBar, QTextEdit, QComboBox, QProgressBar
    )
    from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject
    from PyQt6.QtGui import QFont, QIcon
    PYQT_AVAILABLE = True
except ImportError:
    PYQT_AVAILABLE = False
    print("PyQt6 not available, please install: pip install PyQt6")

from recorder_core import WeChatRecorder, AVAILABLE


class SignalEmitter(QObject):
    """Signal emitter for thread-safe GUI updates"""
    update_status = pyqtSignal(str)
    update_timer = pyqtSignal(str)
    recording_finished = pyqtSignal(str)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.recorder = WeChatRecorder()
        self.signals = SignalEmitter()
        self.recording_start_time = None
        self.timer = QTimer()
        
        self.init_ui()
        self.init_signals()
        
    def init_ui(self):
        """Initialize user interface"""
        self.setWindowTitle("WeChat Call Recorder")
        self.setMinimumSize(600, 400)
        
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Title
        title = QLabel("🎤 WeChat Call Recorder")
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        subtitle = QLabel("Record both sides of your WeChat voice/video calls")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)
        
        layout.addSpacing(20)
        
        # Settings group
        settings_group = QGroupBox("Settings")
        settings_layout = QVBoxLayout(settings_group)
        
        # Output directory
        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel("Save to:"))
        self.output_path = QLineEdit()
        self.output_path.setText(self.recorder.output_dir)
        self.output_path.setReadOnly(True)
        output_layout.addWidget(self.output_path)
        
        browse_btn = QPushButton("📁 Browse...")
        browse_btn.clicked.connect(self.browse_output_dir)
        output_layout.addWidget(browse_btn)
        settings_layout.addLayout(output_layout)
        
        # Device info
        self.device_info = QLabel("Click 'Test Devices' to check audio setup")
        self.device_info.setWordWrap(True)
        settings_layout.addWidget(self.device_info)
        
        test_btn = QPushButton("🔧 Test Audio Devices")
        test_btn.clicked.connect(self.test_devices)
        settings_layout.addWidget(test_btn)
        
        layout.addWidget(settings_group)
        
        # Recording controls
        controls_group = QGroupBox("Recording Controls")
        controls_layout = QVBoxLayout(controls_group)
        
        # Status display
        self.status_label = QLabel("Ready to record")
        self.status_label.setFont(QFont("Microsoft YaHei", 14))
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("color: gray;")
        controls_layout.addWidget(self.status_label)
        
        # Timer display
        self.timer_label = QLabel("00:00:00")
        self.timer_label.setFont(QFont("Consolas", 32))
        self.timer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        controls_layout.addWidget(self.timer_label)
        
        # Progress bar
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)  # Indeterminate
        self.progress.setVisible(False)
        controls_layout.addWidget(self.progress)
        
        # Main buttons
        btn_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("▶️ START RECORDING")
        self.start_btn.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        self.start_btn.setMinimumHeight(50)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.start_btn.clicked.connect(self.start_recording)
        btn_layout.addWidget(self.start_btn)
        
        self.stop_btn = QPushButton("■️ STOP")
        self.stop_btn.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        self.stop_btn.setMinimumHeight(50)
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_recording)
        btn_layout.addWidget(self.stop_btn)
        
        controls_layout.addLayout(btn_layout)
        
        layout.addWidget(controls_group)
        
        # Log output
        log_group = QGroupBox("Activity Log")
        log_layout = QVBoxLayout(log_group)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumBlockCount(100)
        log_layout.addWidget(self.log_text)
        
        layout.addWidget(log_group)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")
        
        # Timer setup
        self.timer.timeout.connect(self.update_timer)
        
    def init_signals(self):
        """Initialize signal connections"""
        self.signals.update_status.connect(self.on_status_update)
        self.signals.update_timer.connect(self.on_timer_update)
        self.signals.recording_finished.connect(self.on_recording_finished)
        
    def browse_output_dir(self):
        """Browse for output directory"""
        dir_path = QFileDialog.getExistingDirectory(
            self, "Select Output Directory", self.recorder.output_dir
        )
        if dir_path:
            self.recorder.set_output_dir(dir_path)
            self.output_path.setText(dir_path)
            self.log(f"Output directory set to: {dir_path}")
    
    def test_devices(self):
        """Test audio devices"""
        self.log("Testing audio devices...")
        system_device, mic_device = self.recorder.find_devices()
        
        info_text = ""
        if system_device is not None:
            info_text += f"✓ System audio device found (ID: {system_device})\n"
        else:
            info_text += "✗ System audio device not found\n"
        
        if mic_device is not None:
            info_text += f"✓ Microphone found (ID: {mic_device})\n"
        else:
            info_text += "✗ Microphone not found\n"
        
        self.device_info.setText(info_text)
        self.log(info_text.replace("✓", "OK").replace("✗", "FAIL"))
    
    def start_recording(self):
        """Start recording"""
        if not AVAILABLE:
            QMessageBox.critical(
                self, "Error",
                "Required libraries not found.\n\n"
                "Please install:\n"
                "pip install sounddevice soundfile numpy PyQt6"
            )
            return
        
        success = self.recorder.start_recording()
        if success:
            self.recording_start_time = datetime.now()
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.progress.setVisible(True)
            
            self.status_label.setText("🔴 RECORDING...")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            
            self.timer.start(1000)  # Update every second
            self.log("Recording started!")
            self.status_bar.showMessage("Recording in progress...")
        else:
            QMessageBox.warning(
                self, "Warning",
                "Failed to start recording.\n\n"
                "Please check:\n"
                "1. Audio devices are connected\n"
                "2. No other app is using the microphone\n"
                "3. You have permission to record audio"
            )
    
    def stop_recording(self):
        """Stop recording"""
        self.timer.stop()
        self.stop_btn.setEnabled(False)
        self.status_bar.showMessage("Saving recording...")
        self.log("Stopping recording...")
        
        # Stop in background thread to avoid freezing GUI
        threading.Thread(target=self._stop_worker, daemon=True).start()
    
    def _stop_worker(self):
        """Worker thread for stopping recording"""
        file_path = self.recorder.stop_recording()
        self.signals.recording_finished.emit(file_path or "")
    
    def on_recording_finished(self, file_path: str):
        """Handle recording finished"""
        self.start_btn.setEnabled(True)
        self.progress.setVisible(False)
        
        self.status_label.setText("Ready")
        self.status_label.setStyleSheet("color: gray;")
        self.timer_label.setText("00:00:00")
        
        if file_path:
            self.log(f"Recording saved: {file_path}")
            self.status_bar.showMessage(f"Saved: {os.path.basename(file_path)}")
            
            # Show success message
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle("Recording Saved")
            msg.setText("Recording saved successfully!")
            msg.setInformativeText(f"File: {os.path.basename(file_path)}\n"
                                   f"Location: {os.path.dirname(file_path)}")
            msg.setStandardButtons(
                QMessageBox.StandardButton.Open |
                QMessageBox.StandardButton.Ok
            )
            msg.button(QMessageBox.StandardButton.Open).setText("Open Folder")
            
            result = msg.exec()
            if result == QMessageBox.StandardButton.Open:
                os.startfile(os.path.dirname(file_path))
        else:
            self.log("Error: Failed to save recording")
            QMessageBox.warning(self, "Warning", "Failed to save recording")
            self.status_bar.showMessage("Save failed")
    
    def update_timer(self):
        """Update recording timer"""
        if self.recording_start_time:
            elapsed = datetime.now() - self.recording_start_time
            hours, remainder = divmod(elapsed.seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            self.timer_label.setText(time_str)
    
    def on_status_update(self, status: str):
        """Handle status update"""
        self.log(status)
    
    def on_timer_update(self, time_str: str):
        """Handle timer update"""
        self.timer_label.setText(time_str)
    
    def log(self, message: str):
        """Add log message"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")


def main():
    """Main entry point"""
    if not PYQT_AVAILABLE:
        print("Error: PyQt6 is required")
        print("Install with: pip install PyQt6")
        input("Press Enter to exit...")
        sys.exit(1)
    
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    # Set application font
    font = QFont("Microsoft YaHei", 10)
    app.setFont(font)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
