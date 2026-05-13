#!/usr/bin/env python3
"""
Main window for macOS with native look and feel
"""

from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QTabWidget, QStatusBar, QLabel, QPushButton,
                             QMessageBox, QMenuBar, QMenu, QAction, QSystemTrayIcon,
                             QApplication, QStyle)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QIcon, QFont, QPalette, QColor
import os

from gui.highlight_tab import HighlightTab
from gui.sync_tab import SyncTab
from gui.splitter_tab import SplitterTab

class MainWindow(QMainWindow):
    """Main window optimized for macOS"""
    
    def __init__(self, platform):
        super().__init__()
        self.platform = platform
        self.setWindowTitle("Audio-Video Tools")
        
        # Set window size based on macOS screen
        screen = QApplication.primaryScreen()
        screen_size = screen.size()
        self.setGeometry(100, 100, 1000, 700)
        
        self.init_ui()
        self.setup_macos_menu_bar()
        self.setup_styles()
        
        # Check dark mode
        if self.platform.is_dark_mode():
            self.apply_dark_theme()
    
    def init_ui(self):
        """Initialize UI components"""
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Header with macOS-style gradient
        header = QLabel("Audio-Video Tools")
        header_font = QFont(".AppleSystemUIFont", 24, QFont.Bold)
        header.setFont(header_font)
        header.setAlignment(Qt.AlignCenter)
        header.setStyleSheet("""
            QLabel {
                padding: 20px;
                color: #007AFF;
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #f8f9fa,
                    stop: 1 #ffffff
                );
                border-bottom: 1px solid #e0e0e0;
            }
        """)
        main_layout.addWidget(header)
        
        # Status indicator (macOS-style)
        status_widget = QWidget()
        status_layout = QHBoxLayout(status_widget)
        
        self.ffmpeg_status = QLabel()
        self.update_ffmpeg_status()
        status_layout.addWidget(self.ffmpeg_status)
        status_layout.addStretch()
        
        # macOS-style preferences button
        prefs_button = QPushButton("Preferences...")
        prefs_button.clicked.connect(self.show_preferences)
        prefs_button.setMaximumWidth(100)
        status_layout.addWidget(prefs_button)
        
        main_layout.addWidget(status_widget)
        
        # Create tabs with macOS style
        self.tab_widget = QTabWidget()
        self.tab_widget.setDocumentMode(True)  # macOS-style tabs
        
        # Highlight Detector Tab
        self.highlight_tab = HighlightTab(self.platform)
        self.tab_widget.addTab(self.highlight_tab, "🎯 Highlight Detector")
        
        # Audio-Video Sync Tab
        self.sync_tab = SyncTab(self.platform)
        self.tab_widget.addTab(self.sync_tab, "🔊 Audio-Video Sync")
        
        main_layout.addWidget(self.tab_widget)
        
        # Video Splitter Tab
        self.splitter_tab = SplitterTab(self.platform)
        self.tab_widget.addTab(self.splitter_tab, "✂️ Video Splitter")
        
        main_layout.addWidget(self.tab_widget)
        
        # macOS-style status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")
        
        # Connect signals
        self.highlight_tab.status_message.connect(self.update_status)
        self.sync_tab.status_message.connect(self.update_status)
    
    def setup_macos_menu_bar(self):
        """Setup native macOS menu bar"""
        menubar = self.menuBar()
        
        # App menu (macOS-specific)
        app_menu = menubar.addMenu("Audio-Video Tools")
        
        about_action = QAction("About Audio-Video Tools", self)
        about_action.triggered.connect(self.show_about)
        app_menu.addAction(about_action)
        
        app_menu.addSeparator()
        
        preferences_action = QAction("Preferences...", self)
        preferences_action.setShortcut("Cmd+,")
        preferences_action.triggered.connect(self.show_preferences)
        app_menu.addAction(preferences_action)
        
        app_menu.addSeparator()
        
        quit_action = QAction("Quit", self)
        quit_action.setShortcut("Cmd+Q")
        quit_action.triggered.connect(self.close)
        app_menu.addAction(quit_action)
        
        # File menu
        file_menu = menubar.addMenu("File")
        
        open_video_action = QAction("Open Video...", self)
        open_video_action.setShortcut("Cmd+O")
        open_video_action.triggered.connect(self.open_video_file)
        file_menu.addAction(open_video_action)
        
        open_audio_action = QAction("Open Audio...", self)
        open_audio_action.setShortcut("Cmd+Shift+O")
        open_audio_action.triggered.connect(self.open_audio_file)
        file_menu.addAction(open_audio_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Edit menu
        edit_menu = menubar.addMenu("Edit")
        
        undo_action = QAction("Undo", self)
        undo_action.setShortcut("Cmd+Z")
        edit_menu.addAction(undo_action)
        
        redo_action = QAction("Redo", self)
        redo_action.setShortcut("Cmd+Shift+Z")
        edit_menu.addAction(redo_action)
        
        edit_menu.addSeparator()
        
        cut_action = QAction("Cut", self)
        cut_action.setShortcut("Cmd+X")
        edit_menu.addAction(cut_action)
        
        copy_action = QAction("Copy", self)
        copy_action.setShortcut("Cmd+C")
        edit_menu.addAction(copy_action)
        
        paste_action = QAction("Paste", self)
        paste_action.setShortcut("Cmd+V")
        edit_menu.addAction(paste_action)
        
        split_menu = menubar.addMenu("Split")
        
        split_video_action = QAction("Split Video...", self)
        split_video_action.triggered.connect(self.open_splitter_tab)
        split_menu.addAction(split_video_action)
        
        # View menu
        view_menu = menubar.addMenu("View")
        
        dark_mode_action = QAction("Toggle Dark Mode", self)
        dark_mode_action.triggered.connect(self.toggle_dark_mode)
        view_menu.addAction(dark_mode_action)
        
        # Help menu
        help_menu = menubar.addMenu("Help")
        
        documentation_action = QAction("Documentation", self)
        documentation_action.triggered.connect(self.show_documentation)
        help_menu.addAction(documentation_action)
        
        help_menu.addSeparator()
        
        report_issue_action = QAction("Report Issue", self)
        report_issue_action.triggered.connect(self.report_issue)
        help_menu.addAction(report_issue_action)
    
    def open_splitter_tab(self):
        """Switch to splitter tab"""
        self.tab_widget.setCurrentWidget(self.splitter_tab)
    def setup_styles(self):
        """Setup macOS-native styles"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #ffffff;
            }
            
            QTabWidget::pane {
                border: 1px solid #c0c0c0;
                background-color: #ffffff;
                border-radius: 4px;
                margin: 4px;
            }
            
            QTabBar::tab {
                background-color: #f0f0f0;
                border: 1px solid #c0c0c0;
                border-bottom: none;
                padding: 8px 16px;
                margin-right: 2px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                color: #333333;
            }
            
            QTabBar::tab:selected {
                background-color: #ffffff;
                border-bottom: 2px solid #007AFF;
                color: #007AFF;
                font-weight: bold;
            }
            
            QTabBar::tab:hover {
                background-color: #e0e0e0;
            }
            
            QPushButton {
                background-color: #007AFF;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 6px;
                font-size: 13px;
            }
            
            QPushButton:hover {
                background-color: #0056CC;
            }
            
            QPushButton:pressed {
                background-color: #004499;
            }
            
            QPushButton:disabled {
                background-color: #c0c0c0;
                color: #808080;
            }
            
            QLabel {
                color: #333333;
                font-size: 13px;
            }
            
            QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {
                border: 1px solid #c0c0c0;
                border-radius: 4px;
                padding: 4px;
                background-color: white;
                font-size: 13px;
            }
            
            QGroupBox {
                font-weight: bold;
                border: 1px solid #c0c0c0;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 10px;
            }
            
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            
            QProgressBar {
                border: 1px solid #c0c0c0;
                border-radius: 4px;
                text-align: center;
                background-color: #f0f0f0;
            }
            
            QProgressBar::chunk {
                background-color: #007AFF;
                border-radius: 3px;
            }
            
            QStatusBar {
                background-color: #f0f0f0;
                color: #666666;
                border-top: 1px solid #c0c0c0;
            }
        """)
    
    def apply_dark_theme(self):
        """Apply dark theme for macOS Dark Mode"""
        dark_style = """
            QMainWindow {
                background-color: #1e1e1e;
            }
            
            QTabWidget::pane {
                border: 1px solid #404040;
                background-color: #2d2d2d;
            }
            
            QTabBar::tab {
                background-color: #333333;
                border: 1px solid #404040;
                color: #cccccc;
            }
            
            QTabBar::tab:selected {
                background-color: #2d2d2d;
                border-bottom: 2px solid #007AFF;
                color: #007AFF;
            }
            
            QTabBar::tab:hover {
                background-color: #404040;
            }
            
            QLabel {
                color: #cccccc;
            }
            
            QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {
                border: 1px solid #404040;
                background-color: #333333;
                color: #cccccc;
            }
            
            QGroupBox {
                border: 1px solid #404040;
                color: #cccccc;
            }
            
            QProgressBar {
                border: 1px solid #404040;
                background-color: #333333;
                color: #cccccc;
            }
            
            QStatusBar {
                background-color: #2d2d2d;
                color: #999999;
                border-top: 1px solid #404040;
            }
        """
        self.setStyleSheet(self.styleSheet() + dark_style)
    
    def update_ffmpeg_status(self):
        """Update FFmpeg status indicator"""
        if self.platform.ffmpeg_path:
            self.ffmpeg_status.setText("✓ FFmpeg: Ready")
            self.ffmpeg_status.setStyleSheet("color: #28A745; font-weight: bold;")
        else:
            self.ffmpeg_status.setText("✗ FFmpeg: Not Found")
            self.ffmpeg_status.setStyleSheet("color: #DC3545; font-weight: bold;")
    
    def update_status(self, message):
        """Update status bar message"""
        self.status_bar.showMessage(message, 3000)
        
        # Show macOS notification for important events
        if "complete" in message.lower() or "error" in message.lower():
            self.platform.show_notification("Audio-Video Tools", message)
    
    def show_about(self):
        """Show About dialog"""
        about_text = f"""
        <h2>Audio-Video Tools for macOS</h2>
        <p>Version 1.0.0</p>
        <p>A professional video processing application for macOS.</p>
        <p>Features:</p>
        <ul>
            <li>🎯 Automatic highlight detection in videos</li>
            <li>🔊 Audio-video synchronization</li>
            <li>🍎 Native macOS interface</li>
            <li>⚡ Fast processing with FFmpeg</li>
        </ul>
        <p>System Information:</p>
        <ul>
            <li>macOS Version: {self.platform.version}</li>
            <li>Architecture: {self.platform.arch}</li>
            <li>FFmpeg: {"Available" if self.platform.ffmpeg_path else "Not Found"}</li>
        </ul>
        <p>© 2024 Audio-Video Tools. All rights reserved.</p>
        """
        
        QMessageBox.about(self, "About Audio-Video Tools", about_text)
    
    def show_preferences(self):
        """Show Preferences dialog"""
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Preferences")
        dialog.setFixedSize(400, 300)
        
        layout = QVBoxLayout()
        
        # FFmpeg path
        ffmpeg_layout = QHBoxLayout()
        ffmpeg_label = QLabel("FFmpeg Path:")
        self.ffmpeg_path_edit = QLineEdit(self.platform.ffmpeg_path or "")
        ffmpeg_browse = QPushButton("Browse...")
        ffmpeg_browse.clicked.connect(lambda: self.browse_ffmpeg_path())
        
        ffmpeg_layout.addWidget(ffmpeg_label)
        ffmpeg_layout.addWidget(self.ffmpeg_path_edit)
        ffmpeg_layout.addWidget(ffmpeg_browse)
        layout.addLayout(ffmpeg_layout)
        
        # Default folders
        layout.addWidget(QLabel("<b>Default Folders:</b>"))
        
        video_layout = QHBoxLayout()
        video_label = QLabel("Video Folder:")
        self.video_folder_edit = QLineEdit(self.platform.get_default_video_folder())
        video_browse = QPushButton("Browse...")
        
        video_layout.addWidget(video_label)
        video_layout.addWidget(self.video_folder_edit)
        video_layout.addWidget(video_browse)
        layout.addLayout(video_layout)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_button = QPushButton("Save")
        save_button.clicked.connect(lambda: self.save_preferences(dialog))
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(dialog.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(save_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)
        
        dialog.setLayout(layout)
        dialog.exec_()
    
    def browse_ffmpeg_path(self):
        """Browse for FFmpeg executable"""
        from PyQt5.QtWidgets import QFileDialog
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select FFmpeg Executable",
            "/usr/local/bin",
            "Executable Files (ffmpeg ffprobe);;All Files (*)"
        )
        
        if file_path:
            self.ffmpeg_path_edit.setText(file_path)
    
    def save_preferences(self, dialog):
        """Save preferences"""
        # TODO: Implement preference saving
        dialog.accept()
        QMessageBox.information(self, "Preferences", "Preferences saved.")
    
    def toggle_dark_mode(self):
        """Toggle between dark and light mode"""
        # TODO: Implement theme toggle
        pass
    
    def show_documentation(self):
        """Open documentation"""
        import webbrowser
        webbrowser.open("https://github.com/yourusername/audio-video-tools/wiki")
    
    def report_issue(self):
        """Report an issue"""
        import webbrowser
        webbrowser.open("https://github.com/yourusername/audio-video-tools/issues")
    
    def open_video_file(self):
        """Open video file from menu"""
        self.highlight_tab.browse_video_file()
        self.tab_widget.setCurrentWidget(self.highlight_tab)
    
    def open_audio_file(self):
        """Open audio file from menu"""
        self.sync_tab.browse_audio_file()
        self.tab_widget.setCurrentWidget(self.sync_tab)
    
    def closeEvent(self, event):
        """Handle window close event"""
        # Stop any running processes
        self.highlight_tab.cancel_current_process()
        self.sync_tab.cancel_current_process()
        self.splitter_tab.cancel_current_process()
        
        # Save window state
        # TODO: Implement session saving
        
        event.accept()