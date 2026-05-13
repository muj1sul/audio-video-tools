#!/usr/bin/env python3
"""
Audio-Video syncer optimized for macOS
"""

import numpy as np
from scipy import signal
import os
import subprocess
import tempfile
import shutil
from pathlib import Path
from PyQt5.QtCore import QObject, pyqtSignal

class AudioVideoSyncer(QObject):
    """Synchronize external audio with video on macOS"""
    
    progress_updated = pyqtSignal(int, str)
    finished = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, platform):
        super().__init__()
        self.platform = platform
        self.cancel_requested = False
        self.temp_dir = None
    
    def cancel(self):
        """Cancel the synchronization process"""
        self.cancel_requested = True
    
    def sync_audio(self, video_path, audio_path, method='auto'):
        """Main synchronization method for macOS"""
        try:
            self.cancel_requested = False
            self.temp_dir = tempfile.mkdtemp(prefix="av_sync_", dir="/tmp")
            
            self.progress_updated.emit(10, "Extracting audio from video...")
            video_audio = self._extract_audio_data(video_path)
            
            if self.cancel_requested:
                return {}
                
            self.progress_updated.emit(30, "Extracting external audio...")
            external_audio = self._extract_audio_data(audio_path)
            
            if self.cancel_requested:
                return {}
                
            self.progress_updated.emit(50, f"Finding sync offset ({method})...")
            
            if method == 'auto':
                offset, confidence = self._find_sync_offset_correlation(video_audio, external_audio)
            else:
                offset = self._find_sync_offset_energy(video_audio, external_audio)
                confidence = 1.0
            
            self.progress_updated.emit(70, f"Offset found: {offset:.2f}s (confidence: {confidence:.2f})")
            
            # Create synced video with macOS-optimized settings
            output_file = self._create_synced_video_macos(video_path, audio_path, offset)
            
            result = {
                'offset': offset,
                'confidence': confidence,
                'output_file': output_file,
                'method': method,
                'success': True
            }
            
            self.progress_updated.emit(100, "Audio synchronization complete!")
            self.finished.emit(result)
            return result
            
        except Exception as e:
            self.error_occurred.emit(f"Sync error: {str(e)}")
            return {'success': False, 'error': str(e)}
        finally:
            self._cleanup_temp()
    
    def _extract_audio_data(self, media_path, sample_rate=8000):
        """Extract audio data optimized for macOS"""
        temp_raw = os.path.join(self.temp_dir, f"audio_{Path(media_path).stem}.raw")
        
        # Use macOS-optimized audio extraction
        cmd = [
            'ffmpeg',
            '-i', media_path,
            '-ac', '1',  # Mono
            '-ar', str(sample_rate),  # Low sample rate for speed
            '-f', 's16le',
            '-y', temp_raw
        ]
        
        try:
            subprocess.run(cmd, capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            raise Exception("Audio extraction timed out")
        
        # Read and normalize audio
        with open(temp_raw, 'rb') as f:
            raw_data = f.read()
        
        if len(raw_data) == 0:
            raise Exception("No audio data extracted")
        
        audio_data = np.frombuffer(raw_data, dtype=np.int16).astype(np.float32)
        
        if np.max(np.abs(audio_data)) == 0:
            raise Exception("Audio is silent")
        
        return audio_data / np.max(np.abs(audio_data))
    
    def _find_sync_offset_correlation(self, audio1, audio2, max_offset_seconds=30):
        """Find sync offset using cross-correlation"""
        sample_rate = 8000
        max_offset_samples = int(max_offset_seconds * sample_rate)
        
        # Use shorter segments for faster processing on macOS
        segment_length = min(len(audio1), len(audio2), sample_rate * 60)
        segment1 = audio1[:segment_length]
        segment2 = audio2[:segment_length]
        
        correlation = signal.correlate(segment1, segment2, mode='full')
        peak_index = np.argmax(np.abs(correlation))
        
        offset_samples = peak_index - len(segment2) + 1
        offset_samples = np.clip(offset_samples, -max_offset_samples, max_offset_samples)
        
        # Calculate confidence
        peak_value = correlation[peak_index]
        rms = np.sqrt(np.mean(correlation**2))
        confidence = abs(peak_value) / (rms * 10) if rms > 0 else 0
        
        return offset_samples / sample_rate, confidence
    
    def _find_sync_offset_energy(self, audio1, audio2):
        """Find sync offset using energy peaks (alternative method)"""
        sample_rate = 8000
        chunk_duration = 5  # seconds
        chunk_samples = chunk_duration * sample_rate
        
        # Find highest energy chunk in second audio
        max_energy = 0
        best_position = 0
        
        for i in range(0, len(audio2) - chunk_samples, chunk_samples // 2):
            if self.cancel_requested:
                break
                
            chunk = audio2[i:i + chunk_samples]
            energy = np.sum(chunk**2)
            
            if energy > max_energy:
                max_energy = energy
                best_position = i
        
        # Find this chunk in first audio
        search_chunk = audio2[best_position:best_position + chunk_samples]
        correlation = signal.correlate(audio1, search_chunk, mode='valid')
        peak_index = np.argmax(np.abs(correlation))
        
        offset_seconds = (best_position - peak_index) / sample_rate
        return offset_seconds
    
    def _create_synced_video_macos(self, video_path, audio_path, offset):
        """Create synced video with macOS-optimized encoding"""
        # Create output directory
        video_dir = Path(video_path).parent
        output_dir = video_dir / "Synced Videos"
        output_dir.mkdir(exist_ok=True)
        
        base_name = Path(video_path).stem
        output_file = output_dir / f"{base_name}_synced.mov"  # .mov for better macOS compatibility
        
        if offset >= 0:
            # Audio starts after video
            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-itsoffset', str(offset),
                '-i', audio_path,
                '-c:v', 'copy',  # Copy video stream
                '-c:a', 'aac',   # AAC audio for macOS
                '-b:a', '192k',  # Good audio quality
                '-map', '0:v:0',
                '-map', '1:a:0',
                '-shortest',
                '-movflags', '+faststart',
                '-y', str(output_file)
            ]
        else:
            # Audio starts before video, need to trim
            temp_audio = os.path.join(self.temp_dir, "trimmed_audio.m4a")
            trim_start = abs(offset)
            
            # Trim audio with macOS-compatible format
            cmd_trim = [
                'ffmpeg',
                '-ss', str(trim_start),
                '-i', audio_path,
                '-c:a', 'aac',
                '-b:a', '192k',
                '-y', temp_audio
            ]
            
            subprocess.run(cmd_trim, capture_output=True, timeout=60)
            
            # Combine with video
            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-i', temp_audio,
                '-c:v', 'copy',
                '-c:a', 'copy',
                '-map', '0:v:0',
                '-map', '1:a:0',
                '-shortest',
                '-movflags', '+faststart',
                '-y', str(output_file)
            ]
        
        try:
            subprocess.run(cmd, capture_output=True, timeout=300)
            
            if not output_file.exists() or output_file.stat().st_size == 0:
                raise Exception("Failed to create synced video")
            
            return str(output_file)
            
        except subprocess.TimeoutExpired:
            raise Exception("Video creation timed out")
    
    def _cleanup_temp(self):
        """Clean up temporary files"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            try:
                shutil.rmtree(self.temp_dir)
            except:
                pass