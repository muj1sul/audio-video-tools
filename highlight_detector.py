#!/usr/bin/env python3
"""
Highlight detector optimized for macOS
"""

import numpy as np
import os
import subprocess
import tempfile
import json
from pathlib import Path
from PyQt5.QtCore import QObject, pyqtSignal
import shutil

class HighlightDetector(QObject):
    """Detect highlights in videos using audio and motion analysis"""
    
    progress_updated = pyqtSignal(int, str)
    finished = pyqtSignal(list)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, platform):
        super().__init__()
        self.platform = platform
        self.cancel_requested = False
        self.temp_dir = None
    
    def cancel(self):
        """Cancel the detection process"""
        self.cancel_requested = True
    
    def detect_highlights(self, video_path, num_clips=15, clip_duration=10,
                         audio_threshold=0.4, motion_threshold=0.3):
        """Main method to detect and extract highlights on macOS"""
        try:
            self.cancel_requested = False
            self.temp_dir = tempfile.mkdtemp(prefix="av_highlight_", dir="/tmp")
            
            self.progress_updated.emit(5, "Analyzing video file...")
            
            # Get video info with macOS-optimized command
            video_info = self._get_video_info_macos(video_path)
            if not video_info:
                raise Exception("Could not read video information")
            
            duration = video_info.get('duration', 0)
            self.progress_updated.emit(10, f"Video duration: {duration:.0f} seconds")
            
            # Detect audio peaks
            if self.cancel_requested:
                return []
                
            self.progress_updated.emit(20, "Analyzing audio peaks...")
            audio_peaks = self._detect_audio_peaks_macos(video_path, audio_threshold)
            
            # Detect motion
            if self.cancel_requested:
                return []
                
            self.progress_updated.emit(50, "Detecting motion scenes...")
            motion_events = self._detect_motion_macos(video_path, motion_threshold)
            
            # Find highlight candidates
            if self.cancel_requested:
                return []
                
            self.progress_updated.emit(70, "Selecting best moments...")
            highlights = self._find_highlight_candidates(
                audio_peaks, motion_events, num_clips, duration
            )
            
            # Extract clips
            if self.cancel_requested:
                return []
                
            clips = []
            total_highlights = len(highlights)
            
            for i, (time, score) in enumerate(highlights):
                if self.cancel_requested:
                    break
                    
                progress = 70 + int(30 * (i / total_highlights))
                self.progress_updated.emit(
                    progress,
                    f"Extracting clip {i+1}/{total_highlights}..."
                )
                
                clip = self._extract_clip_macos(video_path, time, clip_duration, i+1, duration)
                if clip:
                    clips.append(clip)
            
            self.progress_updated.emit(100, "Highlight detection complete!")
            self.finished.emit(clips)
            return clips
            
        except Exception as e:
            self.error_occurred.emit(f"Error: {str(e)}")
            return []
        finally:
            self._cleanup_temp()
    
    def _get_video_info_macos(self, video_path):
        """Get video information optimized for macOS"""
        try:
            # Use ffprobe to get video info
            cmd = [
                'ffprobe', '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode != 0:
                return None
            
            info = json.loads(result.stdout)
            
            # Extract duration
            duration = 0
            if 'format' in info and 'duration' in info['format']:
                duration = float(info['format']['duration'])
            elif 'streams' in info:
                for stream in info['streams']:
                    if 'duration' in stream:
                        duration = max(duration, float(stream['duration']))
            
            return {'duration': duration, 'info': info}
            
        except Exception:
            return None
    
    def _detect_audio_peaks_macos(self, video_path, threshold):
        """Detect audio peaks optimized for macOS"""
        temp_audio = os.path.join(self.temp_dir, "audio.wav")
        
        # Extract audio using macOS-optimized settings
        cmd = [
            'ffmpeg', '-i', video_path,
            '-ac', '1', '-ar', '16000',  # Lower sample rate for speed
            '-f', 'wav',
            '-y', temp_audio
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            return []
        
        # Read and analyze audio
        try:
            # Convert to raw for analysis
            temp_raw = os.path.join(self.temp_dir, "audio.raw")
            cmd = [
                'ffmpeg', '-i', temp_audio,
                '-f', 's16le',
                '-y', temp_raw
            ]
            subprocess.run(cmd, capture_output=True)
            
            with open(temp_raw, 'rb') as f:
                raw_data = f.read()
            
            if len(raw_data) < 1000:  # Minimum audio data
                return []
            
            audio_data = np.frombuffer(raw_data, dtype=np.int16).astype(np.float32)
            
            if np.max(np.abs(audio_data)) == 0:
                return []
            
            audio_data = audio_data / np.max(np.abs(audio_data))
            
            # Simple peak detection
            window_size = 32000  # 2 seconds at 16kHz
            peaks = []
            
            for i in range(0, len(audio_data) - window_size, window_size // 4):
                window = audio_data[i:i + window_size]
                max_amp = np.max(np.abs(window))
                
                if max_amp > threshold:
                    timestamp = i / 16000
                    peaks.append((timestamp, max_amp))
            
            return sorted(peaks, key=lambda x: x[1], reverse=True)[:20]
            
        except Exception:
            return []
    
    def _detect_motion_macos(self, video_path, threshold):
        """Detect motion scenes optimized for macOS"""
        motion_events = []
        
        try:
            # Use scene detection with macOS-optimized parameters
            cmd = [
                'ffmpeg', '-i', video_path,
                '-vf', f'select=gt(scene\\,{threshold})',
                '-vsync', 'vfr',
                '-f', 'null',
                '-'
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            # Parse output for timestamps
            for line in result.stderr.split('\n'):
                if 'frame=' in line and 'time=' in line:
                    try:
                        # Extract time from ffmpeg output
                        time_str = line.split('time=')[1].split()[0]
                        h, m, s = time_str.split(':')
                        timestamp = float(h) * 3600 + float(m) * 60 + float(s)
                        motion_events.append(timestamp)
                    except:
                        continue
                        
        except subprocess.TimeoutExpired:
            return []
        
        return motion_events
    
    def _find_highlight_candidates(self, audio_peaks, motion_events, num_clips, duration):
        """Find the best highlight moments"""
        candidates = {}
        
        # Score audio peaks
        for time, amplitude in audio_peaks:
            if time <= duration:
                candidates[time] = amplitude * 0.6
        
        # Score motion events
        for time in motion_events:
            if time <= duration:
                if time in candidates:
                    candidates[time] += 0.4
                else:
                    candidates[time] = 0.4
        
        if not candidates:
            # Fallback: evenly distributed points
            interval = duration / (num_clips + 1)
            return [(interval * (i + 1), 0.5) for i in range(num_clips)]
        
        # Sort and select non-overlapping candidates
        sorted_candidates = sorted(candidates.items(), key=lambda x: x[1], reverse=True)
        final_candidates = []
        used_times = set()
        
        for time, score in sorted_candidates:
            if len(final_candidates) >= num_clips:
                break
                
            # Ensure clips are at least 30 seconds apart
            too_close = any(abs(time - used_time) < 30 for used_time in used_times)
            if not too_close:
                final_candidates.append((time, score))
                used_times.add(time)
        
        return final_candidates[:num_clips]
    
    def _extract_clip_macos(self, video_path, peak_time, clip_duration, index, total_duration):
        """Extract a highlight clip optimized for macOS"""
        start_time = max(0, peak_time - clip_duration / 2)
        if start_time + clip_duration > total_duration:
            start_time = max(0, total_duration - clip_duration)
        
        # Create output directory
        video_dir = Path(video_path).parent
        output_dir = video_dir / "Video Highlights"
        output_dir.mkdir(exist_ok=True)
        
        output_file = output_dir / f"Highlight_{index:02d}.mp4"
        
        # macOS-optimized encoding settings
        cmd = [
            'ffmpeg',
            '-ss', str(start_time),
            '-i', video_path,
            '-t', str(clip_duration),
            '-c:v', 'libx264',  # H.264 for compatibility
            '-preset', 'fast',   # Balanced speed/quality
            '-crf', '23',        # Good quality
            '-c:a', 'aac',
            '-b:a', '128k',
            '-movflags', '+faststart',  # Quick start for streaming
            '-y', str(output_file)
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, timeout=clip_duration * 2)
            
            if output_file.exists() and output_file.stat().st_size > 0:
                return {
                    'file': str(output_file),
                    'start_time': start_time,
                    'peak_time': peak_time,
                    'index': index,
                    'duration': clip_duration
                }
        except Exception:
            pass
        
        return None
    
    def _cleanup_temp(self):
        """Clean up temporary files"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            try:
                shutil.rmtree(self.temp_dir)
            except:
                pass