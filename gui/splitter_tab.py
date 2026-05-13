#!/usr/bin/env python3
"""
Video splitter tab for macOS
Allows splitting videos into 1-minute clips with vertical/horizontal options
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QLineEdit, QSpinBox, QComboBox,
                             QProgressBar, QGroupBox, QFormLayout, QTextEdit,
                             QFileDialog, QMessageBox, QCheckBox, QTimeEdit)
from PyQt5.QtCore import Qt, pyqtSignal, QTime
import os
from pathlib import Path

from video_splitter import VideoSplitter

class SplitterTab(QWidget):
    """Video splitter tab for macOS"""
    
    status_message = pyqtSignal(str)
    
    def __init__(self, platform):
        super().__init__()
        self.platform = platform
        self.splitter = None
        self.splitter_thread = None
        self.split_result = None
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()
        
        # File selection group
        file_group = QGroupBox("Video File")
        file_layout = QVBoxLayout()
        
        # Video path
        path_layout = QHBoxLayout()
        self.video_path_edit = QLineEdit()
        self.video_path_edit.setPlaceholderText("Select video file...")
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
        
        # Split settings group
        settings_group = QGroupBox("Split Settings")
        settings_layout = QFormLayout()
        
        # Segment length
        self.segment_length_spin = QSpinBox()
        self.segment_length_spin.setRange(10, 600)  # 10 seconds to 10 minutes
        self.segment_length_spin.setValue(60)
        self.segment_length_spin.setSuffix(" seconds")
        
        # Custom time range
        self.use_custom_range_checkbox = QCheckBox("Use custom time range")
        self.use_custom_range_checkbox.toggled.connect(self.toggle_custom_range)
        
        # Start time
        start_layout = QHBoxLayout()
        self.start_time_edit = QTimeEdit()
        self.start_time_edit.setDisplayFormat("HH:mm:ss")
        self.start_time_edit.setTime(QTime(0, 0, 0))
        self.start_time_edit.setEnabled(False)
        
        start_layout.addWidget(QLabel("Start:"))
        start_layout.addWidget(self.start_time_edit)
        start_layout.addStretch()
        
        # End time
        end_layout = QHBoxLayout()
        self.end_time_edit = QTimeEdit()
        self.end_time_edit.setDisplayFormat("HH:mm:ss")
        self.end_time_edit.setTime(QTime(1, 0, 0))  # Default 1 hour
        self.end_time_edit.setEnabled(False)
        
        end_layout.addWidget(QLabel("End:"))
        end_layout.addWidget(self.end_time_edit)
        end_layout.addStretch()
        
        # Output format
        self.output_format_combo = QComboBox()
        self.output_format_combo.addItems([
            "Horizontal (Original)",
            "Vertical (Shorts/TikTok)",
            "Both formats"
        ])
        
        settings_layout.addRow("Segment length:", self.segment_length_spin)
        settings_layout.addRow("", self.use_custom_range_checkbox)
        settings_layout.addRow("", start_layout)
        settings_layout.addRow("", end_layout)
        settings_layout.addRow("Output format:", self.output_format_combo)
        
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
        output_group = QGroupBox("Split Log")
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
        
        self.start_btn = QPushButton("✂️ Split Video")
        self.start_btn.clicked.connect(self.start_splitting)
        self.start_btn.setMinimumHeight(36)
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.cancel_splitting)
        self.cancel_btn.setEnabled(False)
        
        self.preview_btn = QPushButton("▶️ Preview First Clip")
        self.preview_btn.clicked.connect(self.preview_first_clip)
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
    
    def toggle_custom_range(self, checked):
        """Toggle custom time range controls"""
        self.start_time_edit.setEnabled(checked)
        self.end_time_edit.setEnabled(checked)
    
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
            
            # Get duration (simplified - would need ffprobe for accurate duration)
            self.video_info_label.setText(f"{ext} file, {size_mb:.1f} MB")
        except:
            self.video_info_label.setText("Video file selected")
    
    def start_splitting(self):
        """Start video splitting process"""
        video_path = self.video_path_edit.text().strip()
        
        if not video_path:
            QMessageBox.warning(self, "No Video Selected",
                              "Please select a video file first.")
            return
        
        if not os.path.exists(video_path):
            QMessageBox.warning(self, "File Not Found",
                              "The selected video file does not exist.")
            return
        
        # Get settings
        segment_length = self.segment_length_spin.value()
        output_format = self.output_format_combo.currentText()
        
        # Get custom time range if enabled
        custom_start = None
        custom_end = None
        
        if self.use_custom_range_checkbox.isChecked():
            start_time = self.start_time_edit.time()
            end_time = self.end_time_edit.time()
            
            custom_start = f"{start_time.hour():02d}:{start_time.minute():02d}:{start_time.second():02d}"
            custom_end = f"{end_time.hour():02d}:{end_time.minute():02d}:{end_time.second():02d}"
        
        # Determine if we need vertical format
        create_vertical = False
        create_both = False
        
        if "Vertical" in output_format:
            create_vertical = True
        elif "Both" in output_format:
            create_both = True
        
        # Reset UI
        self.output_text.clear()
        self.progress_bar.setValue(0)
        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.preview_btn.setEnabled(False)
        self.open_folder_btn.setEnabled(False)
        
        # Create splitter
        self.splitter = VideoSplitter(self.platform)
        
        # Connect signals
        self.splitter.progress_updated.connect(self.update_progress)
        self.splitter.finished.connect(self.on_splitting_finished)
        self.splitter.error_occurred.connect(self.on_splitting_error)
        
        # Start splitting in thread
        from PyQt5.QtCore import QThread
        
        self.splitter_thread = QThread()
        self.splitter.moveToThread(self.splitter_thread)
        
        if create_both:
            # Need to handle both formats - we'll do horizontal first, then vertical
            self.split_result = {'clips': [], 'format': 'both'}
            self.splitter_thread.started.connect(
                lambda: self.split_both_formats(
                    video_path, segment_length, custom_start, custom_end
                )
            )
        else:
            self.splitter_thread.started.connect(
                lambda: self.splitter.split_video(
                    video_path, output_format, segment_length,
                    custom_start, custom_end, create_vertical
                )
            )
        
        self.splitter.finished.connect(self.splitter_thread.quit)
        self.splitter.error_occurred.connect(self.splitter_thread.quit)
        
        self.splitter_thread.start()
        
        self.output_text.append(f"🚀 Starting video splitting...")
        self.output_text.append(f"Video: {Path(video_path).name}")
        self.output_text.append(f"Segment length: {segment_length} seconds")
        
        if custom_start and custom_end:
            self.output_text.append(f"Time range: {custom_start} to {custom_end}")
        
        self.output_text.append(f"Output format: {output_format}")
        self.output_text.append("")
    
    def split_both_formats(self, video_path, segment_length, custom_start, custom_end):
        """Split video into both horizontal and vertical formats"""
        try:
            # First create horizontal clips
            self.splitter.progress_updated.emit(25, "Creating horizontal clips...")
            horizontal_clips = self.splitter.split_video(
                video_path, 'horizontal', segment_length,
                custom_start, custom_end, False
            )
            
            if self.cancel_requested:
                return
            
            # Then create vertical clips
            self.splitter.progress_updated.emit(75, "Creating vertical clips...")
            vertical_clips = self.splitter.split_video(
                video_path, 'vertical', segment_length,
                custom_start, custom_end, True
            )
            
            # Combine results
            all_clips = horizontal_clips + vertical_clips
            self.splitter.finished.emit(all_clips)
            
        except Exception as e:
            self.splitter.error_occurred.emit(str(e))
    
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
    
    def on_splitting_finished(self, clips):
        """Handle splitting completion"""
        self.split_result = {'clips': clips}
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.preview_btn.setEnabled(True)
        self.open_folder_btn.setEnabled(True)
        
        self.output_text.append("")
        self.output_text.append("✅ Video splitting complete!")
        
        if clips:
            # Group clips by format
            horizontal_clips = [c for c in clips if not c.get('is_vertical', False)]
            vertical_clips = [c for c in clips if c.get('is_vertical', False)]
            
            if horizontal_clips:
                self.output_text.append(f"📁 Horizontal clips: {len(horizontal_clips)} created")
            
            if vertical_clips:
                self.output_text.append(f"📱 Vertical clips: {len(vertical_clips)} created")
            
            # Show first output directory
            if clips[0]:
                output_dir = Path(clips[0]['file']).parent
                self.output_text.append(f"📂 Output folder: {output_dir}")
            
            # Show macOS notification
            total_clips = len(clips)
            self.platform.show_notification(
                "Video Splitting Complete",
                f"Created {total_clips} video clips."
            )
        else:
            self.output_text.append("⚠️  No clips were created.")
        
        self.status_message.emit(f"Created {len(clips)} video clips")
    
    def on_splitting_error(self, error_message):
        """Handle splitting error"""
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.preview_btn.setEnabled(False)
        
        self.output_text.append("")
        self.output_text.append(f"❌ Error: {error_message}")
        self.progress_label.setText("Error occurred")
        
        QMessageBox.critical(self, "Splitting Error",
                           f"Video splitting failed:\n\n{error_message}")
        self.status_message.emit("Video splitting failed")
        
        # Show macOS notification
        self.platform.show_notification(
            "Video Splitting Failed",
            "Please check the error log."
        )
    
    def cancel_splitting(self):
        """Cancel current splitting process"""
        if self.splitter:
            self.splitter.cancel()
            self.output_text.append("")
            self.output_text.append("⚠️  Splitting cancelled by user.")
            self.progress_label.setText("Cancelled")
            self.status_message.emit("Splitting cancelled")
    
    def cancel_current_process(self):
        """Cancel any running process"""
        self.cancel_splitting()
    
    def preview_first_clip(self):
        """Preview the first created clip"""
        if not self.split_result or 'clips' not in self.split_result:
            QMessageBox.warning(self, "No Split Result",
                              "No split result available to preview.")
            return
        
        clips = self.split_result['clips']
        if not clips:
            QMessageBox.warning(self, "No Clips",
                              "No clips were created.")
            return
        
        first_clip = clips[0]
        clip_file = first_clip.get('file', '')
        
        if not os.path.exists(clip_file):
            QMessageBox.warning(self, "File Not Found",
                              "Clip file not found.")
            return
        
        # Open with default macOS video player
        self.platform.open_file_with_default(clip_file)
    
    def open_output_folder(self):
        """Open output folder in Finder"""
        if self.split_result and 'clips' in self.split_result and self.split_result['clips']:
            first_clip = self.split_result['clips'][0]
            clip_file = first_clip.get('file', '')
            
            if clip_file and os.path.exists(clip_file):
                self.platform.open_file_explorer(os.path.dirname(clip_file))
            else:
                QMessageBox.information(self, "Folder Not Found",
                                      "Output folder not found.")
        else:
            QMessageBox.warning(self, "No Split Result",
                              "No split result available.")