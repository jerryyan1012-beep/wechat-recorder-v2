#!/usr/bin/env python3
"""
Build script for WeChat Call Recorder
Creates standalone Windows executable using PyInstaller
"""
import os
import sys
import subprocess
import shutil


def build():
    """Build executable"""
    print("=" * 50)
    print("WeChat Call Recorder - Build Script")
    print("=" * 50)
    
    # Check PyInstaller
    try:
        import PyInstaller
    except ImportError:
        print("Installing PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    # Clean old builds
    print("\nCleaning old builds...")
    for folder in ["build", "dist"]:
        if os.path.exists(folder):
            shutil.rmtree(folder)
    
    # Build command
    print("\nBuilding executable...")
    cmd = [
        "pyinstaller",
        "--onefile",
        "--windowed",
        "--name", "WeChatCallRecorder",
        "--add-data", "recorder_core.py;.",
        "--hidden-import", "sounddevice",
        "--hidden-import", "soundfile",
        "--hidden-import", "numpy",
        "main_gui.py"
    ]
    
    try:
        subprocess.check_call(cmd)
        print("\n" + "=" * 50)
        print("BUILD SUCCESSFUL!")
        print("=" * 50)
        print(f"\nExecutable location: dist/WeChatCallRecorder.exe")
        print("\nYou can distribute this file to users.")
        print("Note: Users still need audio drivers for recording.")
        
    except subprocess.CalledProcessError as e:
        print(f"\nBuild failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    build()
