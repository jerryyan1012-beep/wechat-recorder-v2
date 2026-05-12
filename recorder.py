"""
微信通话录音工具 - 核心模块
功能：同时录制系统音频（对方声音）和麦克风（自己声音），合并保存为MP3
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
    from pydub import AudioSegment
    AVAILABLE = True
except ImportError as e:
    print(f"缺少依赖: {e}")
    print("请运行: pip install sounddevice soundfile pydub numpy")
    AVAILABLE = False


class WeChatRecorder:
    """微信通话录音器"""
    
    def __init__(self, output_dir: str = None):
        self.output_dir = output_dir or os.path.join(os.path.expanduser("~"), "WeChatRecordings")
        self.is_recording = False
        self.system_stream = None
        self.mic_stream = None
        self.system_frames = []
        self.mic_frames = []
        self.sample_rate = 44100
        self.channels = 2
        self.dtype = np.int16
        self.recording_thread = None
        self._stop_event = threading.Event()
        
        # 确保输出目录存在
        os.makedirs(self.output_dir, exist_ok=True)
        
    def find_loopback_device(self) -> Optional[int]:
        """查找WASAPI Loopback设备（用于录制系统音频）"""
        try:
            devices = sd.query_devices()
            print("
=== 可用音频设备 ===")
            for i, device in enumerate(devices):
                print(f"{i}: {device['name']} (inputs: {device['max_input_channels']}, outputs: {device['max_output_channels']})")
            
            # 查找默认输出设备（通常支持Loopback）
            default_output = sd.query_devices(kind='output')
            if default_output:
                device_id = default_output['index']
            print(f"使用默认输出设备: {default_output['name']} (ID: {device_id})")
                return device_id
                
        except Exception as e:
            print(f"查找设备失败: {e}")
        return None
    
    def find_mic_device(self) -> Optional[int]:
        """查找麦克风设备"""
        try:
            default_input = sd.query_devices(kind='input')
            if default_input:
                device_id = default_input['index']
                print(f"使用默认输入设备: {default_input['name']} (ID: {device_id})")
                return device_id
        except Exception as e:
            print(f"查找麦克风失败: {e}")
        return None
    
    def start_recording(self) -> bool:
        """开始录音"""
        if not AVAILABLE:
            print("错误: 缺少必要的依赖库")
            return False
            
        if self.is_recording:
            print("已在录音中...")
            return False
        
        # 查找设备
        system_device = self.find_loopback_device()
        mic_device = self.find_mic_device()
        
        if system_device is None:
            print("错误: 未找到系统音频设备")
            return False
        if mic_device is None:
            print("错误: 未找到麦克风设备")
            return False
        
        # 清空之前的数据
        self.system_frames = []
        self.mic_frames = []
        self._stop_event.clear()
        self.is_recording = True
        
        print(f"
=== 开始录音 ===")
        print(f"系统音频设备: {system_device}")
        print(f"麦克风设备: {mic_device}")
        print(f"采样率: {self.sample_rate}Hz")
        print(f"声道: {self.channels}")
        print(f"输出目录: {self.output_dir}")
        print("按 Ctrl+C 停止录音")
        print("=" * 40)
        
        try:
            # 创建并行录音线程
            self.recording_thread = threading.Thread(target=self._record_both, 
                                                      args=(system_device, mic_device))
            self.recording_thread.start()
            return True
            
        except Exception as e:
            print(f"启动录音失败: {e}")
            self.is_recording = False
            return False
    
    def _record_both(self, system_device: int, mic_device: int):
        """同时录制系统音频和麦克风"""
        
        def system_callback(indata, frames, time_info, status):
            """系统音频回调"""
            if status:
                print(f"系统音频状态: {status}")
            if not self._stop_event.is_set():
                self.system_frames.append(indata.copy())
        
        def mic_callback(indata, frames, time_info, status):
            """麦克风回调"""
            if status:
                print(f"麦克风状态: {status}")
            if not self._stop_event.is_set():
                self.mic_frames.append(indata.copy())
        
        try:
            # 使用WASAPI Loopback模式录制系统音频
            # 注意: Windows下需要sounddevice支持WASAPI
            with sd.InputStream(device=system_device, 
                               channels=self.channels,
                               samplerate=self.sample_rate,
                               dtype=self.dtype,
                               callback=system_callback,
                               blocksize=1024):
                
                with sd.InputStream(device=mic_device,
                                   channels=1,  # 麦克风通常是单声道
                                   samplerate=self.sample_rate,
                                   dtype=self.dtype,
                                   callback=mic_callback,
                                   blocksize=1024):
                    
                    # 等待停止信号
                    while not self._stop_event.is_set():
                        time.sleep(0.1)
                        
        except Exception as e:
            print(f"录音过程中出错: {e}")
            self.is_recording = False
    
    def stop_recording(self) -> Optional[str]:
        """停止录音并保存文件
        返回: 保存的文件路径
        """
        if not self.is_recording:
            print("没有正在进行的录音")
            return None
        
        print("\n=== 正在停止录音 ===")
        self._stop_event.set()
        self.is_recording = False
        
        # 等待录音线程结束
        if self.recording_thread:
            self.recording_thread.join(timeout=2)
        
        print(f"系统音频帧数: {len(self.system_frames)}")
        print(f"麦克风帧数: {len(self.mic_frames)}")
        
        # 合并保存
        if self.system_frames or self.mic_frames:
            return self._save_recording()
        else:
            print("错误: 没有录到任何音频")
            return None
    
    def _save_recording(self) -> str:
        """保存录音文件（合并系统音频和麦克风）"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(self.output_dir, f"wechat_call_{timestamp}.mp3")
        
        try:
            # 合并音频帧
            if self.system_frames:
                system_audio = np.concatenate(self.system_frames, axis=0)
            else:
                system_audio = np.zeros((0, self.channels), dtype=self.dtype)
            
            if self.mic_frames:
                mic_audio = np.concatenate(self.mic_frames, axis=0)
                # 将单声道扩展为双声道
                if len(mic_audio.shape) == 1:
                    mic_audio = np.column_stack((mic_audio, mic_audio))
            else:
                mic_audio = np.zeros((0, self.channels), dtype=self.dtype)
            
            # 确保两个音频长度相同
            min_length = min(len(system_audio), len(mic_audio))
            if min_length == 0:
                # 如果其中一个没有数据，使用另一个
                if len(system_audio) > 0:
                    combined = system_audio
                else:
                    combined = mic_audio
            else:
                system_audio = system_audio[:min_length]
                mic_audio = mic_audio[:min_length]
                # 混音（混合两路音频）
                combined = (system_audio * 0.7 + mic_audio * 0.7).astype(self.dtype)
            
            # 先保存为WAV（临时文件）
            temp_wav = os.path.join(tempfile.gettempdir(), f"temp_{timestamp}.wav")
            with wave.open(temp_wav, 'wb') as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(self.sample_rate)
                wf.writeframes(combined.tobytes())
            
            # 转换为MP3
            try:
                audio = AudioSegment.from_wav(temp_wav)
                audio.export(output_file, format="mp3", bitrate="192k")
                print(f"✓ 已保存为MP3: {output_file}")
            except Exception as e:
                # 如果转换失败，保留WAV文件
                output_file = output_file.replace('.mp3', '.wav')
                os.rename(temp_wav, output_file)
                print(f"⚠ 转换MP3失败，保存为WAV: {output_file}")
            finally:
                # 清理临时文件
                if os.path.exists(temp_wav):
                    os.remove(temp_wav)
            
            # 清空帧数据
            self.system_frames = []
            self.mic_frames = []
            
            return output_file
            
        except Exception as e:
            print(f"保存文件失败: {e}")
            return None
    
    def set_output_dir(self, path: str):
        """设置输出目录"""
        self.output_dir = path
        os.makedirs(self.output_dir, exist_ok=True)
        print(f"输出目录已设置为: {self.output_dir}")


# 简单测试（命令行版本）
if __name__ == "__main__":
    if not AVAILABLE:
        sys.exit(1)
    
    recorder = WeChatRecorder()
    
    print("微信通话录音工具 - 命令行版本")
    print("=" * 40)
    print("1. 开始录音")
    print("2. 设置输出目录")
    print("3. 退出")
    print("=" * 40)
    
    while True:
        choice = input("\n请选择 (1/2/3): ").strip()
        
        if choice == "1":
            if recorder.start_recording():
                try:
                    while recorder.is_recording:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\n用户中断录音...")
                    file_path = recorder.stop_recording()
                    if file_path:
                        print(f"\n录音文件: {file_path}")
        
        elif choice == "2":
            path = input("请输入输出目录路径: ").strip()
            if path:
                recorder.set_output_dir(path)
        
        elif choice == "3":
            if recorder.is_recording:
                recorder.stop_recording()
            print("退出程序")
            break
        
        else:
            print("无效选择")