#!/usr/bin/env python3
"""
Optimized launcher for faster startup
"""

import sys
import os
import time
import threading
from pathlib import Path

def preload_heavy_modules():
    """Preload heavy modules in background thread"""
    def load():
        try:
            # Preload numpy (can be slow)
            import numpy as np
            # Create small array to force initialization
            _ = np.array([1, 2, 3])
        except:
            pass
        
        try:
            # Preload PyQt5 core
            from PyQt5 import QtCore
            # Initialize some Qt types
            _ = QtCore.QTimer()
        except:
            pass
    
    thread = threading.Thread(target=load, daemon=True)
    thread.start()
    return thread

def setup_optimized_environment():
    """Setup environment for optimal performance"""
    # Disable Python bytecode generation
    sys.dont_write_bytecode = True
    
    # Set optimization level
    os.environ["PYTHONOPTIMIZE"] = "2"
    
    # Set Qt environment for macOS
    os.environ["QT_MAC_WANTS_LAYER"] = "1"
    os.environ["QT_QPA_PLATFORM"] = "cocoa"
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
    
    # For bundled app, add resources to path
    if getattr(sys, 'frozen', False):
        # Running from .app bundle
        if hasattr(sys, '_MEIPASS'):
            # PyInstaller onefile mode
            sys.path.insert(0, sys._MEIPASS)
        else:
            # PyInstaller onedir mode
            app_dir = Path(sys.executable).parent.parent
            sys.path.insert(0, str(app_dir / 'Contents' / 'Resources'))
    else:
        # Running from source
        src_dir = Path(__file__).parent
        sys.path.insert(0, str(src_dir))

def main():
    """Main entry point"""
    start_time = time.time()
    
    # Setup environment
    setup_optimized_environment()
    
    # Start preloading modules in background
    print("🚀 Starting Audio-Video Tools...")
    preload_thread = preload_heavy_modules()
    
    # Import main app
    try:
        from main_app import AudioVideoToolsApp
    except ImportError as e:
        print(f"Error importing main app: {e}")
        
        # Try alternative import path
        try:
            # Check if we need to add src to path
            current_dir = Path(__file__).parent
            if str(current_dir) not in sys.path:
                sys.path.insert(0, str(current_dir))
            
            from main_app import AudioVideoToolsApp
        except ImportError:
            print("Cannot import main application")
            return 1
    
    # Wait for preloading to complete (but don't wait too long)
    if preload_thread:
        preload_thread.join(timeout=1.0)
    
    # Create and run application
    app = AudioVideoToolsApp()
    
    # Calculate and display startup time
    startup_time = time.time() - start_time
    if startup_time > 1.0:  # Only show if it took significant time
        print(f"✓ Started in {startup_time:.1f} seconds")
    
    return app.run()

if __name__ == "__main__":
    sys.exit(main())