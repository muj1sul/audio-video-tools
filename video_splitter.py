#!/usr/bin/env python3
"""
Video splitter module optimized for macOS
Splits videos into 1-minute clips with various output formats
"""

import os
import subprocess
import tempfile
import json
from pathlib import Path
from PyQt5.QtCore import QObject, pyqtSignal
import shutil

class VideoSplitter(QObject):
    """Split videos into 1-minute clips"""
    
    progress_updated = pyqtSignal(int, str)
    finished = pyqtSignal(list)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, platform):
        super().__init__()
        self.platform = platform
        self.cancel_requested = False
        self.temp_dir = None
    
    def cancel(self):
        """Cancel the splitting process"""
        self.cancel_requested = True
    
    def split_video(self, video_path, output_format='horizontal', segment_length=60, 
                   custom_start=None, custom_end=None, create_vertical=False):
        """Split video into segments"""
        try:
            self.cancel_requested = False
            self.temp_dir = tempfile.mkdtemp(prefix="av_split_", dir="/tmp")
            
            self.progress_updated.emit(5, "Analyzing video file...")
            
            # Get video info
            video_info = self._get_video_info(video_path)
            if not video_info:
                raise Exception("Could not read video information")
            
            duration = video_info.get('duration', 0)
            if duration == 0:
                raise Exception("Could not determine video duration")
            
            self.progress_updated.emit(10, f"Video duration: {self._format_duration(duration)}")
            
            # Calculate segments
            segments = self._calculate_segments(duration, segment_length, custom_start, custom_end)
            
            if self.cancel_requested:
                return []
                
            clips = []
            total_segments = len(segments)
            
            for i, (start_time, end_time) in enumerate(segments):
                if self.cancel_requested:
                    break
                    
                progress = 10 + int(90 * (i / total_segments))
                self.progress_updated.emit(
                    progress,
                    f"Creating segment {i+1}/{total_segments}..."
                )
                
                # Create segment
                clip = self._create_segment(
                    video_path, start_time, end_time, i, 
                    output_format, create_vertical
                )
                if clip:
                    clips.append(clip)
            
            self.progress_updated.emit(100, "Video splitting complete!")
            self.finished.emit(clips)
            return clips
            
        except Exception as e:
            self.error_occurred.emit(f"Error: {str(e)}")
            return []
        finally:
            self._cleanup_temp()
    
    def _get_video_info(self, video_path):
        """Get video information"""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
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
            
            return {'duration': duration, 'info': info}
            
        except Exception:
            return None
    
    def _format_duration(self, seconds):
        """Format seconds to HH:MM:SS"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def _calculate_segments(self, duration, segment_length, custom_start=None, custom_end=None):
        """Calculate segment start and end times"""
        segments = []
        
        # Convert custom times to seconds if provided
        start_seconds = 0
        end_seconds = duration
        
        if custom_start:
            start_seconds = self._time_to_seconds(custom_start)
        if custom_end:
            end_seconds = min(self._time_to_seconds(custom_end), duration)
        
        # Calculate number of segments
        segment_duration = min(segment_length, end_seconds - start_seconds)
        num_segments = int((end_seconds - start_seconds) / segment_duration)
        
        # Create segments
        for i in range(num_segments):
            segment_start = start_seconds + (i * segment_duration)
            segment_end = min(segment_start + segment_duration, end_seconds)
            
            # Don't create empty segments
            if segment_end - segment_start > 1:
                segments.append((segment_start, segment_end))
        
        return segments
    
    def _time_to_seconds(self, time_str):
        """Convert HH:MM:SS or MM:SS to seconds"""
        parts = time_str.split(':')
        
        if len(parts) == 3:  # HH:MM:SS
            hours, minutes, seconds = parts
            return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
        elif len(parts) == 2:  # MM:SS
            minutes, seconds = parts
            return int(minutes) * 60 + float(seconds)
        elif len(parts) == 1:  # SS
            return float(parts[0])
        else:
            return 0
    
    def _create_segment(self, video_path, start_time, end_time, index, 
                       output_format='horizontal', create_vertical=False):
        """Create a single video segment"""
        # Create output directory
        video_dir = Path(video_path).parent
        base_name = Path(video_path).stem
        
        if create_vertical:
            output_dir = video_dir / f"{base_name} - Vertical Clips"
        else:
            output_dir = video_dir / f"{base_name} - Clips"
        
        output_dir.mkdir(exist_ok=True)
        
        # Determine output filename
        segment_num = index + 1
        if create_vertical:
            output_file = output_dir / f"vertical_part_{segment_num:02d}.mp4"
        else:
            output_file = output_dir / f"part_{segment_num:02d}.mp4"
        
        # Build ffmpeg command
        cmd = [
            'ffmpeg',
            '-ss', str(start_time),
            '-to', str(end_time),
            '-i', video_path,
        ]
        
        # Add video filter for vertical format
        if create_vertical:
            cmd.extend([
                '-vf', 'scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black',
                '-c:a', 'copy',
            ])
        else:
            cmd.extend([
                '-c', 'copy',  # Copy codec for horizontal format
            ])
        
        cmd.extend([
            '-y', str(output_file)
        ])
        
        try:
            # Calculate expected duration for timeout
            segment_duration = end_time - start_time
            timeout = segment_duration * 2 + 30  # 2x duration + 30 seconds buffer
            
            subprocess.run(cmd, capture_output=True, timeout=timeout)
            
            if output_file.exists() and output_file.stat().st_size > 0:
                return {
                    'file': str(output_file),
                    'start_time': start_time,
                    'end_time': end_time,
                    'duration': segment_duration,
                    'index': segment_num,
                    'is_vertical': create_vertical
                }
        except subprocess.TimeoutExpired:
            print(f"Segment {segment_num} creation timed out")
        except Exception as e:
            print(f"Error creating segment {segment_num}: {e}")
        
        return None
    
    def _cleanup_temp(self):
        """Clean up temporary files"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            try:
                shutil.rmtree(self.temp_dir)
            except:
                pass