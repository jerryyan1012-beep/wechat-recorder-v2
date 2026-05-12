"""
WeChat Call Recorder - Core Module
Records both system audio (remote voice) and microphone (local voice)
"""
import os
import sys
import time
import threading
import wave
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple
import numpy as np

try:
    import sounddevice as sd
    import soundfile as sf
    AVAILABLE = True
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("Please run: pip install sounddevice soundfile numpy pydub")
    AVAILABLE = False


class WeChatRecorder:
    """WeChat call recorder with dual channel recording"""
    
    def __init__(self, output_dir: str = None):
        self.output_dir = output_dir or os.path.join(os.path.expanduser("~"), "WeChatRecordings")
        self.is_recording = False
        self.system_frames = []
        self.mic_frames = []
        self.sample_rate = 44100
        self.channels = 2
        self.dtype = np.int16
        self.recording_thread = None
        self._stop_event = threading.Event()
        
        os.makedirs(self.output_dir, exist_ok=True)
        
    def find_devices(self) -> Tuple[Optional[int], Optional[int]]:
        """Find system audio (loopback) and microphone devices"""
        try:
            print("\n=== Available Audio Devices ===")
            devices = sd.query_devices()
            
            for i, device in enumerate(devices):
                print(f"{i}: {device['name']}")
                print(f"   Input channels: {device['max_input_channels']}")
                print(f"   Output channels: {device['max_output_channels']}")
            
            # Find default output device (for system audio via WASAPI loopback)
            try:
                default_output = sd.query_devices(kind='output')
                system_device = default_output['index']
                print(f"\nSystem audio device: {default_output['name']} (ID: {system_device})")
            except:
                system_device = None
                print("\nWarning: Could not find default output device")
            
            # Find default input device (microphone)
            try:
                default_input = sd.query_devices(kind='input')
                mic_device = default_input['index']
                print(f"Microphone device: {default_input['name']} (ID: {mic_device})")
            except:
                mic_device = None
                print("Warning: Could not find default input device")
            
            return system_device, mic_device
            
        except Exception as e:
            print(f"Error finding devices: {e}")
            return None, None
    
    def start_recording(self) -> bool:
        """Start recording both system audio and microphone"""
        if not AVAILABLE:
            print("Error: Required libraries not available")
            return False
            
        if self.is_recording:
            print("Already recording...")
            return False
        
        system_device, mic_device = self.find_devices()
        
        if system_device is None and mic_device is None:
            print("Error: No audio devices found")
            return False
        
        self.system_frames = []
        self.mic_frames = []
        self._stop_event.clear()
        self.is_recording = True
        
        print(f"\n{'='*40}")
        print("STARTING RECORDING")
        print(f"{'='*40}")
        print(f"Sample rate: {self.sample_rate}Hz")
        print(f"Channels: {self.channels}")
        print(f"Output directory: {self.output_dir}")
        print(f"\nPress Ctrl+C to stop recording")
        print(f"{'='*40}\n")
        
        try:
            self.recording_thread = threading.Thread(
                target=self._record_worker,
                args=(system_device, mic_device)
            )
            self.recording_thread.start()
            return True
            
        except Exception as e:
            print(f"Failed to start recording: {e}")
            self.is_recording = False
            return False
    
    def _record_worker(self, system_device: Optional[int], mic_device: Optional[int]):
        """Recording worker thread"""
        
        def system_callback(indata, frames, time_info, status):
            if status:
                print(f"System audio status: {status}")
            if not self._stop_event.is_set():
                self.system_frames.append(indata.copy())
        
        def mic_callback(indata, frames, time_info, status):
            if status:
                print(f"Microphone status: {status}")
            if not self._stop_event.is_set():
                self.mic_frames.append(indata.copy())
        
        streams = []
        
        try:
            # Start system audio stream (WASAPI loopback on Windows)
            if system_device is not None:
                try:
                    # Try WASAPI loopback on Windows
                    if sys.platform == 'win32':
                        stream = sd.InputStream(
                            device=system_device,
                            channels=self.channels,
                            samplerate=self.sample_rate,
                            dtype=self.dtype,
                            callback=system_callback,
                            blocksize=1024
                        )
                        streams.append(stream)
                        print("System audio stream started")
                except Exception as e:
                    print(f"Warning: Could not start system audio: {e}")
            
            # Start microphone stream
            if mic_device is not None:
                try:
                    stream = sd.InputStream(
                        device=mic_device,
                        channels=1,  # Mono for microphone
                        samplerate=self.sample_rate,
                        dtype=self.dtype,
                        callback=mic_callback,
                        blocksize=1024
                    )
                    streams.append(stream)
                    print("Microphone stream started")
                except Exception as e:
                    print(f"Warning: Could not start microphone: {e}")
            
            # Start all streams
            for stream in streams:
                stream.start()
            
            # Wait for stop signal
            while not self._stop_event.is_set():
                time.sleep(0.1)
            
            # Stop all streams
            for stream in streams:
                stream.stop()
                stream.close()
                
        except Exception as e:
            print(f"Recording error: {e}")
            self.is_recording = False
    
    def stop_recording(self) -> Optional[str]:
        """Stop recording and save to file"""
        if not self.is_recording:
            print("Not currently recording")
            return None
        
        print("\n" + "="*40)
        print("STOPPING RECORDING")
        print("="*40)
        
        self._stop_event.set()
        self.is_recording = False
        
        if self.recording_thread:
            self.recording_thread.join(timeout=3)
        
        print(f"System audio frames: {len(self.system_frames)}")
        print(f"Microphone frames: {len(self.mic_frames)}")
        
        if self.system_frames or self.mic_frames:
            return self._save_audio()
        else:
            print("Error: No audio data recorded")
            return None
    
    def _save_audio(self) -> str:
        """Save recorded audio to WAV file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(self.output_dir, f"wechat_call_{timestamp}.wav")
        
        try:
            # Process system audio
            if self.system_frames:
                system_audio = np.concatenate(self.system_frames, axis=0)
            else:
                system_audio = np.zeros((0, self.channels), dtype=self.dtype)
            
            # Process microphone audio
            if self.mic_frames:
                mic_audio = np.concatenate(self.mic_frames, axis=0)
                # Convert mono to stereo
                if len(mic_audio.shape) == 1:
                    mic_audio = np.column_stack((mic_audio, mic_audio))
            else:
                mic_audio = np.zeros((0, self.channels), dtype=self.dtype)
            
            # Match lengths
            min_len = min(len(system_audio), len(mic_audio))
            if min_len == 0:
                # Use whichever has data
                combined = system_audio if len(system_audio) > 0 else mic_audio
            else:
                system_audio = system_audio[:min_len]
                mic_audio = mic_audio[:min_len]
                # Mix both channels
                combined = (system_audio * 0.7 + mic_audio * 0.7).astype(self.dtype)
            
            # Save as WAV
            with wave.open(output_file, 'wb') as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(self.sample_rate)
                wf.writeframes(combined.tobytes())
            
            print(f"\n✓ Saved: {output_file}")
            print(f"  Duration: {len(combined)/self.sample_rate:.1f} seconds")
            print(f"  Size: {os.path.getsize(output_file)/1024:.1f} KB")
            
            # Clear frames
            self.system_frames = []
            self.mic_frames = []
            
            return output_file
            
        except Exception as e:
            print(f"Error saving file: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def set_output_dir(self, path: str):
        """Set output directory"""
        self.output_dir = path
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"Output directory set to: {self.output_dir}")


if __name__ == "__main__":
    # Command line test mode
    if not AVAILABLE:
        sys.exit(1)
    
    recorder = WeChatRecorder()
    
    print("\n" + "="*40)
    print("WeChat Call Recorder - CLI Mode")
    print("="*40)
    
    while True:
        print("\nOptions:")
        print("1. Start recording")
        print("2. Set output directory")
        print("3. Exit")
        
        choice = input("\nSelect (1/2/3): ").strip()
        
        if choice == "1":
            if recorder.start_recording():
                try:
                    while recorder.is_recording:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\nStopping...")
                    recorder.stop_recording()
        
        elif choice == "2":
            path = input("Enter output directory: ").strip()
            if path:
                recorder.set_output_dir(path)
        
        elif choice == "3":
            if recorder.is_recording:
                recorder.stop_recording()
            print("Goodbye!")
            break
