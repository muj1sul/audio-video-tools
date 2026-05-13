#!/usr/bin/env python3
"""
Highlight detector tab optimized for macOS
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QLineEdit, QSpinBox, QDoubleSpinBox,
                             QProgressBar, QGroupBox, QFormLayout, QTextEdit,
                             QFileDialog, QMessageBox, QCheckBox, QComboBox)
from PyQt5.QtCore import Qt, pyqtSignal
import os
from pathlib import Path

from highlight_detector import HighlightDetector

class HighlightTab(QWidget):
    """Highlight detector tab for macOS"""
    
    status_message = pyqtSignal(str)
    
    def __init__(self, platform):
        super().__init__()
        self.platform = platform
        self.detector = None
        self.detector_thread = None
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()
        
        # File selection group (macOS-style)
        file_group = QGroupBox("Video File")
        file_layout = QVBoxLayout()
        
        # Video path with macOS file dialog
        path_layout = QHBoxLayout()
        self.video_path_edit = QLineEdit()
        self.video_path_edit.setPlaceholderText("Select a video file...")
        self.video_path_edit.textChanged.connect(self.update_video_info)
        
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_video_file)
        
        path_layout.addWidget(QLabel("Video:"))
        path_layout.addWidget(self.video_path_edit, 1)
        path_layout.addWidget(browse_btn)
        file_layout.addLayout(path_layout)
        
        # Video info display
        self.video_info_label = QLabel("No video selected")
        self.video_info_label.setStyleSheet("color: #666; font-style: italic;")
        file_layout.addWidget(self.video_info_label)
        
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)
        
        # Settings group
        settings_group = QGroupBox("Detection Settings")
        settings_layout = QFormLayout()
        
        self.num_clips_spin = QSpinBox()
        self.num_clips_spin.setRange(1, 50)
        self.num_clips_spin.setValue(15)
        self.num_clips_spin.setSuffix(" clips")
        
        self.clip_duration_spin = QSpinBox()
        self.clip_duration_spin.setRange(3, 60)
        self.clip_duration_spin.setValue(10)
        self.clip_duration_spin.setSuffix(" seconds")
        
        self.audio_threshold_spin = QDoubleSpinBox()
        self.audio_threshold_spin.setRange(0.1, 1.0)
        self.audio_threshold_spin.setSingleStep(0.05)
        self.audio_threshold_spin.setValue(0.4)
        self.audio_threshold_spin.setSuffix(" (higher = more sensitive)")
        
        self.motion_threshold_spin = QDoubleSpinBox()
        self.motion_threshold_spin.setRange(0.1, 0.9)
        self.motion_threshold_spin.setSingleStep(0.05)
        self.motion_threshold_spin.setValue(0.3)
        self.motion_threshold_spin.setSuffix(" (higher = more sensitive)")
        
        # Advanced options
        self.advanced_checkbox = QCheckBox("Show advanced options")
        self.advanced_checkbox.toggled.connect(self.toggle_advanced_options)
        
        settings_layout.addRow("Number of clips:", self.num_clips_spin)
        settings_layout.addRow("Clip duration:", self.clip_duration_spin)
        settings_layout.addRow("Audio sensitivity:", self.audio_threshold_spin)
        settings_layout.addRow("Motion sensitivity:", self.motion_threshold_spin)
        settings_layout.addRow("", self.advanced_checkbox)
        
        # Advanced options (hidden by default)
        self.advanced_widget = QWidget()
        advanced_layout = QFormLayout(self.advanced_widget)
        
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["Fast", "Balanced", "High Quality"])
        self.quality_combo.setCurrentIndex(1)
        
        self.output_format_combo = QComboBox()
        self.output_format_combo.addItems(["MP4", "MOV", "QuickTime"])
        self.output_format_combo.setCurrentIndex(0)
        
        advanced_layout.addRow("Processing quality:", self.quality_combo)
        advanced_layout.addRow("Output format:", self.output_format_combo)
        
        self.advanced_widget.setVisible(False)
        settings_layout.addRow(self.advanced_widget)
        
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
        
        # Progress group
        progress_group = QGroupBox("Progress")
        progress_layout = QVBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_label = QLabel("Ready")
        self.progress_label.setAlignment(Qt.AlignCenter)
        
        progress_layout.addWidget(self.progress_label)
        progress_layout.addWidget(self.progress_bar)
        
        progress_group.setLayout(progress_layout)
        layout.addWidget(progress_group)
        
        # Output log
        output_group = QGroupBox("Output Log")
        output_layout = QVBoxLayout()
        
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setMaximumHeight(150)
        self.output_text.setStyleSheet("""
            QTextEdit {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                font-family: 'Monaco', 'Menlo', monospace;
                font-size: 11px;
            }
        """)
        
        output_layout.addWidget(self.output_text)
        output_group.setLayout(output_layout)
        layout.addWidget(output_group)
        
        # Button panel (macOS-style)
        button_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("🎯 Find Highlights")
        self.start_btn.clicked.connect(self.start_detection)
        self.start_btn.setMinimumHeight(36)
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.cancel_detection)
        self.cancel_btn.setEnabled(False)
        
        self.open_folder_btn = QPushButton("📁 Open Output Folder")
        self.open_folder_btn.clicked.connect(self.open_output_folder)
        self.open_folder_btn.setEnabled(False)
        
        button_layout.addWidget(self.start_btn)
        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.open_folder_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def browse_video_file(self):
        """Browse for video file with macOS native dialog"""
        default_folder = self.platform.get_default_video_folder()
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Video File",
            default_folder,
            "Video Files (*.mp4 *.mov *.avi *.mkv *.wmv *.flv *.m4v);;All Files (*.*)"
        )
        
        if file_path:
            self.video_path_edit.setText(file_path)
            self.update_video_info()
    
    def update_video_info(self):
        """Update video information display"""
        video_path = self.video_path_edit.text().strip()
        
        if not video_path or not os.path.exists(video_path):
            self.video_info_label.setText("No video selected")
            return
        
        try:
            # Get file size
            file_size = os.path.getsize(video_path)
            size_mb = file_size / (1024 * 1024)
            
            # Get file extension
            ext = Path(video_path).suffix.upper()[1:]
            
            self.video_info_label.setText(f"{ext} file, {size_mb:.1f} MB")
        except:
            self.video_info_label.setText("Video file selected")
    
    def toggle_advanced_options(self, checked):
        """Toggle advanced options visibility"""
        self.advanced_widget.setVisible(checked)
    
    def start_detection(self):
        """Start highlight detection"""
        video_path = self.video_path_edit.text().strip()
        
        if not video_path:
            QMessageBox.warning(self, "No Video Selected", 
                              "Please select a video file first.")
            return
        
        if not os.path.exists(video_path):
            QMessageBox.warning(self, "File Not Found",
                              "The selected video file does not exist.")
            return
        
        # Reset UI
        self.output_text.clear()
        self.progress_bar.setValue(0)
        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.open_folder_btn.setEnabled(False)
        
        # Get parameters
        num_clips = self.num_clips_spin.value()
        clip_duration = self.clip_duration_spin.value()
        audio_threshold = self.audio_threshold_spin.value()
        motion_threshold = self.motion_threshold_spin.value()
        
        # Create detector
        self.detector = HighlightDetector(self.platform)
        
        # Connect signals
        self.detector.progress_updated.connect(self.update_progress)
        self.detector.finished.connect(self.on_detection_finished)
        self.detector.error_occurred.connect(self.on_detection_error)
        
        # Start detection in thread
        from PyQt5.QtCore import QThread
        
        self.detector_thread = QThread()
        self.detector.moveToThread(self.detector_thread)
        
        self.detector_thread.started.connect(
            lambda: self.detector.detect_highlights(
                video_path, num_clips, clip_duration,
                audio_threshold, motion_threshold
            )
        )
        self.detector.finished.connect(self.detector_thread.quit)
        self.detector.error_occurred.connect(self.detector_thread.quit)
        
        self.detector_thread.start()
        
        self.output_text.append(f"🚀 Starting highlight detection...")
        self.output_text.append(f"Video: {Path(video_path).name}")
        self.output_text.append(f"Settings: {num_clips} clips, {clip_duration}s each")
        self.output_text.append("")
    
    def update_progress(self, value, message):
        """Update progress display"""
        self.progress_bar.setValue(value)
        self.progress_label.setText(message)
        self.output_text.append(f"[{value}%] {message}")
        
        # Auto-scroll to bottom
        scrollbar = self.output_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        
        # Emit status message for main window
        self.status_message.emit(message)
    
    def on_detection_finished(self, clips):
        """Handle detection completion"""
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.open_folder_btn.setEnabled(True)
        
        self.output_text.append("")
        self.output_text.append("✅ Highlight detection complete!")
        
        if clips:
            video_dir = Path(self.video_path_edit.text()).parent
            output_dir = video_dir / "Video Highlights"
            
            self.output_text.append(f"📁 Clips saved to: {output_dir}")
            self.output_text.append("")
            
            for clip in clips:
                clip_name = Path(clip['file']).name
                self.output_text.append(f"  • {clip_name} ({clip['duration']}s)")
            
            # Show macOS notification
            self.platform.show_notification(
                "Highlight Detection Complete",
                f"Found {len(clips)} highlight clips."
            )
        else:
            self.output_text.append("⚠️  No clips were generated.")
        
        self.status_message.emit(f"Found {len(clips)} highlight clips")
    
    def on_detection_error(self, error_message):
        """Handle detection error"""
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        
        self.output_text.append("")
        self.output_text.append(f"❌ Error: {error_message}")
        self.progress_label.setText("Error occurred")
        
        QMessageBox.critical(self, "Detection Error", 
                           f"Highlight detection failed:\n\n{error_message}")
        self.status_message.emit("Highlight detection failed")
        
        # Show macOS notification
        self.platform.show_notification(
            "Highlight Detection Failed",
            "Please check the error log."
        )
    
    def cancel_detection(self):
        """Cancel current detection process"""
        if self.detector:
            self.detector.cancel()
            self.output_text.append("")
            self.output_text.append("⚠️  Detection cancelled by user.")
            self.progress_label.setText("Cancelled")
            self.status_message.emit("Detection cancelled")
    
    def cancel_current_process(self):
        """Cancel any running process"""
        self.cancel_detection()
    
    def open_output_folder(self):
        """Open output folder in Finder"""
        video_path = self.video_path_edit.text().strip()
        if video_path and os.path.exists(video_path):
            output_dir = Path(video_path).parent / "Video Highlights"
            if output_dir.exists():
                self.platform.open_file_explorer(str(output_dir))
            else:
                QMessageBox.information(self, "Folder Not Found",
                                      "Output folder not found yet.")
        else:
            QMessageBox.warning(self, "No Video Selected",
                              "No video file selected.")