#!/usr/bin/env python3
"""
macOS-specific platform implementation
"""

import os
import sys
import subprocess
import shutil
import tempfile
from pathlib import Path

# Import the standard library platform module
import platform as std_platform

class MacOSPlatform:
    """macOS platform implementation"""
    
    def __init__(self):
        self.name = "macos"
        
        # Check if we're actually on macOS
        if std_platform.system() != "Darwin":
            print("Warning: Not running on macOS, using mock values")
            self.version = "10.15"
            self.arch = "x86_64"
        else:
            self.version = std_platform.mac_ver()[0]
            # Get architecture
            if hasattr(std_platform, 'processor'):
                self.arch = "arm64" if std_platform.processor() == "arm" else "x86_64"
            else:
                # Fallback for older Python
                self.arch = "arm64" if "arm" in std_platform.machine() else "x86_64"
        
        self.ffmpeg_path = None
        self.icon_path = None
        self.app_data_dir = None
        
        # Common Homebrew paths based on architecture
        if self.arch == "arm64":
            self.brew_paths = [
                "/opt/homebrew/bin",
                "/usr/local/bin",
                "/usr/bin",
            ]
        else:
            self.brew_paths = [
                "/usr/local/bin",
                "/opt/homebrew/bin",
                "/usr/bin",
            ]
        
        print(f"macOS {self.version} ({self.arch}) detected")
    
    def setup_environment(self):
        """Setup macOS-specific environment variables"""
        # Set macOS-specific Qt environment variables
        os.environ["QT_MAC_WANTS_LAYER"] = "1"
        os.environ["QT_QPA_PLATFORM"] = "cocoa"
        
        # Enable high DPI support for Retina displays
        os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
        os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
        os.environ["QT_SCALE_FACTOR"] = "1"
        
        # Add Homebrew paths to PATH
        current_path = os.environ.get("PATH", "")
        for brew_path in self.brew_paths:
            if os.path.exists(brew_path) and brew_path not in current_path:
                os.environ["PATH"] = brew_path + ":" + current_path
        
        # Set application name for macOS menu bar
        os.environ["LANG"] = "en_US.UTF-8"
        
        # Create application support directory
        self._setup_app_data_dir()
        
        return True
    
    def _setup_app_data_dir(self):
        """Create and setup application data directory"""
        home = os.path.expanduser("~")
        app_dir = Path(home) / "Library" / "Application Support" / "AudioVideoTools"
        app_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (app_dir / "logs").mkdir(exist_ok=True)
        (app_dir / "config").mkdir(exist_ok=True)
        (app_dir / "temp").mkdir(exist_ok=True)
        
        self.app_data_dir = str(app_dir)
        return self.app_data_dir
    
    # def check_ffmpeg(self):
    #     """Check if FFmpeg is installed and accessible on macOS"""
    #     print("Checking for FFmpeg on macOS...")
        
    #     # First check if ffmpeg is in PATH
    #     for path in self.brew_paths:
    #         ffmpeg_exe = Path(path) / "ffmpeg"
    #         ffprobe_exe = Path(path) / "ffprobe"
            
    #         if ffmpeg_exe.exists() and ffprobe_exe.exists():
    #             self.ffmpeg_path = path
    #             print(f"✓ FFmpeg found at: {path}")
                
    #             # Test FFmpeg
    #             try:
    #                 result = subprocess.run(
    #                     [str(ffmpeg_exe), "-version"],
    #                     capture_output=True,
    #                     text=True,
    #                     timeout=5
    #                 )
    #                 if result.returncode == 0:
    #                     version_line = result.stdout.split('\n')[0]
    #                     print(f"✓ FFmpeg version: {version_line}")
    #                     return True
    #             except subprocess.TimeoutExpired:
    #                 print("⚠ FFmpeg check timed out")
        
    #     # Try which command
    #     ffmpeg_path = shutil.which("ffmpeg")
    #     ffprobe_path = shutil.which("ffprobe")
        
    #     if ffmpeg_path and ffprobe_path:
    #         self.ffmpeg_path = os.path.dirname(ffmpeg_path)
    #         print(f"✓ FFmpeg found via which: {self.ffmpeg_path}")
            
    #         # Test it works
    #         try:
    #             result = subprocess.run(
    #                 ["ffmpeg", "-version"],
    #                 capture_output=True,
    #                 text=True,
    #                 timeout=5
    #             )
    #             if result.returncode == 0:
    #                 return True
    #         except:
    #             pass
        
    #     print("✗ FFmpeg not found")
    #     return False
    
    def check_ffmpeg(self):
        """Check if FFmpeg is installed and accessible on macOS"""
        print("Checking for FFmpeg on macOS...")
        
        # Common Homebrew FFmpeg locations
        possible_paths = [
            # Apple Silicon (M1/M2/M3)
            "/opt/homebrew/bin/ffmpeg",
            "/opt/homebrew/bin/ffprobe",
            # Intel
            "/usr/local/bin/ffmpeg",
            "/usr/local/bin/ffprobe",
            # System (if installed via other means)
            "/usr/bin/ffmpeg",
            "/usr/bin/ffprobe",
        ]
        
        # Check each possible location
        ffmpeg_found = None
        ffprobe_found = None
        
        for path in possible_paths:
            if os.path.exists(path):
                if "ffmpeg" in path:
                    ffmpeg_found = path
                elif "ffprobe" in path:
                    ffprobe_found = path
        
        if ffmpeg_found and ffprobe_found:
            self.ffmpeg_path = os.path.dirname(ffmpeg_found)
            print(f"✓ FFmpeg found at: {ffmpeg_found}")
            print(f"✓ FFprobe found at: {ffprobe_found}")
            
            # Test FFmpeg
            try:
                result = subprocess.run(
                    [ffmpeg_found, "-version"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    version_line = result.stdout.split('\n')[0]
                    print(f"✓ FFmpeg version: {version_line}")
                    
                    # IMPORTANT: Update PATH for subprocess calls
                    brew_bin = os.path.dirname(ffmpeg_found)
                    current_path = os.environ.get("PATH", "")
                    if brew_bin not in current_path:
                        os.environ["PATH"] = brew_bin + ":" + current_path
                    
                    return True
            except subprocess.TimeoutExpired:
                print("⚠ FFmpeg check timed out")
        
        # Fallback: Try which command
        try:
            ffmpeg_path = shutil.which("ffmpeg")
            ffprobe_path = shutil.which("ffprobe")
            
            if ffmpeg_path and ffprobe_path:
                self.ffmpeg_path = os.path.dirname(ffmpeg_path)
                print(f"✓ FFmpeg found via which: {self.ffmpeg_path}")
                return True
        except:
            pass
        
        print("✗ FFmpeg not found")
        return False

    def get_icon_path(self):
        """Get macOS icon path"""
        # First check in project directory
        project_root = Path(__file__).parent.parent
        icon_paths = [
            project_root / "icons" / "app_icon.icns",
            project_root / "icons" / "app_icon.png",
            Path("icons/app_icon.icns"),
            Path("icons/app_icon.png"),
        ]
        
        for icon_path in icon_paths:
            if icon_path.exists():
                return str(icon_path)
        
        # Check in application bundle
        if getattr(sys, 'frozen', False):
            # Running as bundled app
            bundle_path = Path(sys.executable).parent.parent / "Resources"
            bundle_icons = [
                bundle_path / "app_icon.icns",
                bundle_path / "app_icon.png",
            ]
            for icon_path in bundle_icons:
                if icon_path.exists():
                    return str(icon_path)
        
        # Return None if no icon found
        return None
    
    def open_file_explorer(self, path):
        """Open macOS Finder at given path"""
        try:
            path = str(Path(path).resolve())
            if os.path.isdir(path):
                subprocess.run(["open", path])
            else:
                # Reveal file in Finder
                subprocess.run(["open", "-R", path])
            return True
        except Exception as e:
            print(f"Failed to open Finder: {e}")
            return False
    
    def open_file_with_default(self, filepath):
        """Open file with default macOS application"""
        try:
            filepath = str(Path(filepath).resolve())
            subprocess.run(["open", filepath])
            return True
        except Exception as e:
            print(f"Failed to open file: {e}")
            return False
    
    def show_notification(self, title, message):
        """Show macOS notification"""
        try:
            # Escape quotes in the message
            message = message.replace('"', '\\"')
            title = title.replace('"', '\\"')
            
            script = f'display notification "{message}" with title "{title}"'
            subprocess.run(["osascript", "-e", script])
            return True
        except Exception as e:
            print(f"Failed to show notification: {e}")
            return False
    
    def get_system_info(self):
        """Get detailed macOS system information"""
        info = {
            "platform": self.name,
            "version": self.version,
            "architecture": self.arch,
            "python_version": sys.version,
            "ffmpeg_path": self.ffmpeg_path,
            "app_data_dir": self.app_data_dir,
        }
        
        # Get processor info
        try:
            result = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], 
                                  capture_output=True, text=True)
            info["processor"] = result.stdout.strip()
        except:
            info["processor"] = "Unknown"
        
        # Get memory info
        try:
            result = subprocess.run(["sysctl", "-n", "hw.memsize"], 
                                  capture_output=True, text=True)
            mem_bytes = int(result.stdout.strip())
            info["memory_gb"] = round(mem_bytes / (1024**3), 1)
        except:
            info["memory_gb"] = "Unknown"
        
        return info
    
    def is_dark_mode(self):
        """Check if macOS is in dark mode"""
        try:
            result = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True,
                text=True
            )
            return result.returncode == 0 and "Dark" in result.stdout
        except:
            return False
    
    def get_default_video_folder(self):
        """Get macOS default video folder"""
        videos_dir = Path.home() / "Movies"
        if videos_dir.exists():
            return str(videos_dir)
        return str(Path.home())
    
    def get_default_audio_folder(self):
        """Get macOS default audio folder"""
        music_dir = Path.home() / "Music"
        if music_dir.exists():
            return str(music_dir)
        return str(Path.home())
    
    def install_ffmpeg(self, parent_window=None):
        """Install FFmpeg on macOS - simplified version"""
        print("Installing FFmpeg via Homebrew...")
        
        try:
            # Check if Homebrew is installed
            brew_path = shutil.which("brew")
            if not brew_path:
                print("Homebrew not found. Please install it manually:")
                print("  /bin/bash -c \"$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\"")
                return False
            
            # Install FFmpeg
            result = subprocess.run(
                [brew_path, "install", "ffmpeg"],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                print("FFmpeg installed successfully!")
                
                # Update PATH
                if self.arch == "arm64":
                    os.environ["PATH"] = "/opt/homebrew/bin:" + os.environ.get("PATH", "")
                else:
                    os.environ["PATH"] = "/usr/local/bin:" + os.environ.get("PATH", "")
                
                # Update ffmpeg path
                self.check_ffmpeg()
                return True
            else:
                print(f"FFmpeg installation failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            print("FFmpeg installation timed out")
            return False
        except Exception as e:
            print(f"FFmpeg installation error: {e}")
            return False