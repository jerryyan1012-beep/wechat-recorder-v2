# WeChat Call Recorder

微信通话录音工具 - 同时录制通话双方声音（Windows版）

## 功能特点

- 🎤 同时录制系统音频（对方声音）和麦克风（自己声音）
- 🔊 支持Windows WASAPI Loopback录音
- 📅 自动命名并保存到指定目录
- 🎨 简洁的PyQt6图形界面
- 🚀 一键开始/停止录音

## 安装说明

### 1. 安装Python
下载并安装 Python 3.10+ （勾选"Add Python to PATH"）
https://www.python.org/downloads/

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 运行程序
```bash
python main_gui.py
```

或双击 `start.bat`

## 使用方法

### GUI版本
1. 运行 `main_gui.py`
2. 点击 "Browse..." 设置保存目录
3. 点击 "Test Audio Devices" 检查音频设备
4. 点击 "START RECORDING" 开始录音
5. 通话结束后点击 "STOP" 保存

### 命令行版本
```bash
python recorder_core.py
```

## 文件说明

| 文件 | 说明 |
|------|------|
| `main_gui.py` | 主程序（GUI界面） |
| `recorder_core.py` | 录音核心模块 |
| `requirements.txt` | 依赖列表 |
| `start.bat` | Windows快速启动脚本 |

## 配置说明

### 默认保存路径
录音文件默保存到：
```
C:\Users\用户名\WeChatRecordings\
```

文件命名格式：
```
wechat_call_20240115_143022.wav
```

### 音频设备
程序会自动使用：
- 默认输出设备（系统音频/WASAPI Loopback）
- 默认输入设备（麦克风）

## 注意事项

1. **Windows系统**：需要Windows 10/11，支持WASAPI Loopback

2. **权限**：首次运行可能需要允许麦克风权限

3. **格式**：默认保存为WAV格式，可用其他软件转换为MP3

4. **存储**：1分钟通话约占10MB空间

## 常见问题

### Q: 提示"No audio devices found"
A: 检查是否有麦克风，是否被其他程序占用

### Q: 只录到自己的声音，没有对方声音
A: 检查Windows音频设置，确保"立体声混合器"已启用

### Q: 录音有噪音
A: 调整麦克风音量，避免过大

## 技术方案

- **GUI框架**: PyQt6
- **音频录制**: sounddevice + soundfile
- **音频格式**: WAV (PCM 16-bit, 44.1kHz, Stereo)

## 授权

本工具仅供个人学习和使用，请遵守当地法律法规。
