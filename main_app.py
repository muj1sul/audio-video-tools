#!/usr/bin/env python3
"""
Main macOS application for Audio-Video Tools
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QIcon, QFont

# Import platform
from mac_platform import MacOSPlatform  # Changed from .platform
from gui.main_window import MainWindow  # Changed from .gui.main_window

class AudioVideoToolsApp:
    """Main macOS application class"""
    
    def __init__(self):
        self.platform = None
        self.app = None
        self.window = None
        
    def setup_platform(self):
        """Setup macOS platform"""
        self.platform = MacOSPlatform()
        
        # Setup environment
        if not self.platform.setup_environment():
            return False
        
        # Check FFmpeg
        if not self.platform.check_ffmpeg():
            reply = QMessageBox.question(
                None,
                "FFmpeg Not Found",
                "FFmpeg is required for video processing. Would you like to install it now?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            
            if reply == QMessageBox.Yes:
                if self.platform.install_ffmpeg(None):
                    # Restart check
                    if self.platform.check_ffmpeg():
                        QMessageBox.information(None, "Success", "FFmpeg installed successfully!")
                    else:
                        QMessageBox.critical(None, "Error", "FFmpeg installation failed.")
                        return False
                else:
                    QMessageBox.critical(None, "Error", "FFmpeg installation failed.")
                    return False
            else:
                QMessageBox.information(
                    None,
                    "FFmpeg Required",
                    "You can install FFmpeg later using:\n\n"
                    "brew install ffmpeg\n\n"
                    "The application will now exit."
                )
                return False
        
        return True
    
    def setup_application(self):
        """Setup Qt application"""
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("Audio-Video Tools")
        self.app.setApplicationVersion("1.0.0")
        self.app.setOrganizationName("AudioVideoTools")
        
        # Set application style with macOS-specific optimizations
        self.app.setStyle('Fusion')
        
        # Set application icon
    def setup_application(self):
        """Setup Qt application"""
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("Audio-Video Tools")
        self.app.setApplicationVersion("1.0.0")
        self.app.setOrganizationName("AudioVideoTools")
        
        # Set application style with macOS-specific optimizations
        self.app.setStyle('Fusion')
        
        # Set application icon (if available)
        try:
            icon_path = self.platform.get_icon_path()
            if icon_path and os.path.exists(icon_path):
                self.app.setWindowIcon(QIcon(icon_path))
                print(f"✓ Using icon: {icon_path}")
            else:
                print("⚠ No icon found, using default")
        except AttributeError as e:
            print(f"⚠ Could not get icon: {e}")
        
        # Set high DPI scaling for Retina displays
        self.app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        self.app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
        
        # macOS-specific font settings
        font = QFont(".AppleSystemUIFont", 13)
        self.app.setFont(font)
        
        # Create main window with platform instance
        self.window = MainWindow(self.platform)
        
        # Set window properties
        self.window.setWindowTitle("Audio-Video Tools")
        
        return True
    
    def run(self):
        """Run the macOS application"""
        try:
            # Setup platform
            if not self.setup_platform():
                return 1
            
            # Setup application
            self.setup_application()
            
            # Show main window
            self.window.show()
            
            # Start event loop
            return self.app.exec_()
            
        except Exception as e:
            print(f"Error starting application: {e}")
            import traceback
            traceback.print_exc()
            
            # Show error message
            if self.app:
                QMessageBox.critical(
                    None,
                    "Application Error",
                    f"Failed to start Audio-Video Tools:\n\n{str(e)}\n\n"
                    "Please check the console for more details."
                )
            else:
                print(f"Application error: {str(e)}")
            
            return 1

def main():
    """Main entry point"""
    print("=" * 60)
    print("Audio-Video Tools for macOS")
    print("=" * 60)
    
    app = AudioVideoToolsApp()
    return app.run()

if __name__ == "__main__":
    sys.exit(main())