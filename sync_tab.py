#!/usr/bin/env python3
"""
Audio-Video sync tab optimized for macOS
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QLineEdit, QDoubleSpinBox, QComboBox,
                             QProgressBar, QGroupBox, QFormLayout, QTextEdit,
                             QFileDialog, QMessageBox, QCheckBox)
from PyQt5.QtCore import Qt, pyqtSignal
import os
from pathlib import Path

from audio_syncer import AudioVideoSyncer

class SyncTab(QWidget):
    """Audio-Video sync tab for macOS"""
    
    status_message = pyqtSignal(str)
    
    def __init__(self, platform):
        super().__init__()
        self.platform = platform
        self.syncer = None
        self.syncer_thread = None
        self.sync_result = None
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()
        
        # File selection group
        file_group = QGroupBox("Files to Sync")
        file_layout = QFormLayout()
        
        # Video file
        video_layout = QHBoxLayout()
        self.video_path_edit = QLineEdit()
        self.video_path_edit.setPlaceholderText("Select video file...")
        video_browse_btn = QPushButton("Browse...")
        video_browse_btn.clicked.connect(self.browse_video_file)
        
        video_layout.addWidget(self.video_path_edit)
        video_layout.addWidget(video_browse_btn)
        file_layout.addRow("Video:", video_layout)
        
        # Audio file
        audio_layout = QHBoxLayout()
        self.audio_path_edit = QLineEdit()
        self.audio_path_edit.setPlaceholderText("Select external audio file...")
        audio_browse_btn = QPushButton("Browse...")
        audio_browse_btn.clicked.connect(self.browse_audio_file)
        
        audio_layout.addWidget(self.audio_path_edit)
        audio_layout.addWidget(audio_browse_btn)
        file_layout.addRow("External Audio:", audio_layout)
        
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)
        
        # Sync settings group
        settings_group = QGroupBox("Sync Settings")
        settings_layout = QFormLayout()
        
        self.sync_method_combo = QComboBox()
        self.sync_method_combo.addItems([
            "Auto (Recommended)",
            "Energy-based",
            "Manual offset"
        ])
        
        self.offset_spin = QDoubleSpinBox()
        self.offset_spin.setRange(-300, 300)
        self.offset_spin.setValue(0)
        self.offset_spin.setSuffix(" seconds")
        self.offset_spin.setEnabled(False)
        
        self.sync_method_combo.currentTextChanged.connect(self.on_sync_method_changed)
        
        self.preview_checkbox = QCheckBox("Preview sync after completion")
        self.preview_checkbox.setChecked(True)
        
        settings_layout.addRow("Sync method:", self.sync_method_combo)
        settings_layout.addRow("Manual offset:", self.offset_spin)
        settings_layout.addRow("", self.preview_checkbox)
        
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
        output_group = QGroupBox("Sync Log")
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
        
        # Button panel
        button_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("🔊 Sync Audio")
        self.start_btn.clicked.connect(self.start_sync)
        self.start_btn.setMinimumHeight(36)
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.cancel_sync)
        self.cancel_btn.setEnabled(False)
        
        self.preview_btn = QPushButton("▶️ Preview Sync")
        self.preview_btn.clicked.connect(self.preview_sync)
        self.preview_btn.setEnabled(False)
        
        self.open_folder_btn = QPushButton("📁 Open Output Folder")
        self.open_folder_btn.clicked.connect(self.open_output_folder)
        self.open_folder_btn.setEnabled(False)
        
        button_layout.addWidget(self.start_btn)
        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.preview_btn)
        button_layout.addWidget(self.open_folder_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def on_sync_method_changed(self, method):
        """Handle sync method change"""
        if "Manual" in method:
            self.offset_spin.setEnabled(True)
        else:
            self.offset_spin.setEnabled(False)
    
    def browse_video_file(self):
        """Browse for video file"""
        default_folder = self.platform.get_default_video_folder()
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Video File",
            default_folder,
            "Video Files (*.mp4 *.mov *.avi *.mkv *.wmv *.flv *.m4v);;All Files (*.*)"
        )
        
        if file_path:
            self.video_path_edit.setText(file_path)
    
    def browse_audio_file(self):
        """Browse for audio file"""
        default_folder = self.platform.get_default_audio_folder()
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Audio File",
            default_folder,
            "Audio Files (*.mp3 *.wav *.flac *.m4a *.aac *.ogg);;All Files (*.*)"
        )
        
        if file_path:
            self.audio_path_edit.setText(file_path)
    
    def start_sync(self):
        """Start audio-video synchronization"""
        video_path = self.video_path_edit.text().strip()
        audio_path = self.audio_path_edit.text().strip()
        
        if not video_path or not audio_path:
            QMessageBox.warning(self, "Missing Files",
                              "Please select both video and audio files.")
            return
        
        if not os.path.exists(video_path):
            QMessageBox.warning(self, "File Not Found",
                              "Video file does not exist.")
            return
        
        if not os.path.exists(audio_path):
            QMessageBox.warning(self, "File Not Found",
                              "Audio file does not exist.")
            return
        
        # Reset UI
        self.output_text.clear()
        self.progress_bar.setValue(0)
        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.preview_btn.setEnabled(False)
        self.open_folder_btn.setEnabled(False)
        
        # Get sync method
        method_text = self.sync_method_combo.currentText()
        if "Auto" in method_text:
            method = 'auto'
        elif "Energy" in method_text:
            method = 'energy'
        else:
            method = 'manual'
            # Use manual offset
            offset = self.offset_spin.value()
            # We'll handle this in the syncer
        
        # Create syncer
        self.syncer = AudioVideoSyncer(self.platform)
        
        # Connect signals
        self.syncer.progress_updated.connect(self.update_progress)
        self.syncer.finished.connect(self.on_sync_finished)
        self.syncer.error_occurred.connect(self.on_sync_error)
        
        # Start sync in thread
        from PyQt5.QtCore import QThread
        
        self.syncer_thread = QThread()
        self.syncer.moveToThread(self.syncer_thread)
        
        if method == 'manual':
            # For manual sync, we need a different approach
            offset = self.offset_spin.value()
            self.syncer_thread.started.connect(
                lambda: self.perform_manual_sync(video_path, audio_path, offset)
            )
        else:
            self.syncer_thread.started.connect(
                lambda: self.syncer.sync_audio(video_path, audio_path, method)
            )
        
        self.syncer.finished.connect(self.syncer_thread.quit)
        self.syncer.error_occurred.connect(self.syncer_thread.quit)
        
        self.syncer_thread.start()
        
        self.output_text.append(f"🚀 Starting audio-video sync...")
        self.output_text.append(f"Video: {Path(video_path).name}")
        self.output_text.append(f"Audio: {Path(audio_path).name}")
        self.output_text.append(f"Method: {method_text}")
        self.output_text.append("")
    
    def perform_manual_sync(self, video_path, audio_path, offset):
        """Perform manual sync with given offset"""
        try:
            self.syncer.progress_updated.emit(50, f"Using manual offset: {offset:.2f}s")
            output_file = self.syncer._create_synced_video_macos(video_path, audio_path, offset)
            
            result = {
                'offset': offset,
                'confidence': 1.0,
                'output_file': output_file,
                'method': 'manual',
                'success': True
            }
            
            self.syncer.finished.emit(result)
        except Exception as e:
            self.syncer.error_occurred.emit(str(e))
    
    def update_progress(self, value, message):
        """Update progress display"""
        self.progress_bar.setValue(value)
        self.progress_label.setText(message)
        self.output_text.append(f"[{value}%] {message}")
        
        # Auto-scroll to bottom
        scrollbar = self.output_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        
        # Emit status message
        self.status_message.emit(message)
    
    def on_sync_finished(self, result):
        """Handle sync completion"""
        self.sync_result = result
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.preview_btn.setEnabled(True)
        self.open_folder_btn.setEnabled(True)
        
        offset = result.get('offset', 0)
        confidence = result.get('confidence', 0)
        output_file = result.get('output_file', '')
        
        self.output_text.append("")
        self.output_text.append("✅ Audio sync complete!")
        self.output_text.append(f"📊 Offset: {offset:.2f} seconds")
        
        if 'confidence' in result:
            self.output_text.append(f"📈 Confidence: {confidence:.2f}")
        
        self.output_text.append(f"💾 Output: {Path(output_file).name}")
        
        # Show macOS notification
        self.platform.show_notification(
            "Audio Sync Complete",
            f"Sync completed with {offset:.2f}s offset."
        )
        
        # Ask for preview if enabled
        if self.preview_checkbox.isChecked() and output_file:
            reply = QMessageBox.question(
                self,
                "Preview Sync",
                "Would you like to preview the synchronized video?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            
            if reply == QMessageBox.Yes:
                self.preview_sync()
        
        self.status_message.emit(f"Audio sync complete (offset: {offset:.2f}s)")
    
    def on_sync_error(self, error_message):
        """Handle sync error"""
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.preview_btn.setEnabled(False)
        
        self.output_text.append("")
        self.output_text.append(f"❌ Sync error: {error_message}")
        self.progress_label.setText("Error occurred")
        
        QMessageBox.critical(self, "Sync Error",
                           f"Audio sync failed:\n\n{error_message}")
        self.status_message.emit("Audio sync failed")
        
        # Show macOS notification
        self.platform.show_notification(
            "Audio Sync Failed",
            "Please check the error log."
        )
    
    def cancel_sync(self):
        """Cancel current sync process"""
        if self.syncer:
            self.syncer.cancel()
            self.output_text.append("")
            self.output_text.append("⚠️  Sync cancelled by user.")
            self.progress_label.setText("Cancelled")
            self.status_message.emit("Sync cancelled")
    
    def cancel_current_process(self):
        """Cancel any running process"""
        self.cancel_sync()
    
    def preview_sync(self):
        """Preview the synchronized video"""
        if not self.sync_result or 'output_file' not in self.sync_result:
            QMessageBox.warning(self, "No Sync Result",
                              "No sync result available to preview.")
            return
        
        output_file = self.sync_result['output_file']
        
        if not os.path.exists(output_file):
            QMessageBox.warning(self, "File Not Found",
                              "Output file not found.")
            return
        
        # Open with default macOS video player
        self.platform.open_file_with_default(output_file)
    
    def open_output_folder(self):
        """Open output folder in Finder"""
        if self.sync_result and 'output_file' in self.sync_result:
            output_file = self.sync_result['output_file']
            if os.path.exists(output_file):
                self.platform.open_file_explorer(os.path.dirname(output_file))
            else:
                QMessageBox.information(self, "Folder Not Found",
                                      "Output folder not found.")
        else:
            QMessageBox.warning(self, "No Sync Result",
                              "No sync result available.")