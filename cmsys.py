# Content Moderation System - cmsys.py
import streamlit as st
import cv2
import numpy as np
from PIL import Image
import tempfile
import os
from typing import List, Dict, Tuple
import base64
import io
import torch
import torchvision.transforms as transforms
from torchvision import models
import torch.nn as nn
import torch.nn.functional as F

class ContentModerationModel:
    """
    A content moderation model that analyzes images for inappropriate content.
    This is a simplified implementation - for production use, you'd want to use
    specialized NSFW detection models or commercial APIs.
    """
    
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = self._load_model()
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])
        
    def _load_model(self):
        """Load a pre-trained model for content classification"""
        # Using ResNet18 as base - in production, use specialized NSFW models
        model = models.resnet18(weights=None)
        model.fc = nn.Linear(model.fc.in_features, 2)  # Binary classification
        model.eval()
        return model.to(self.device)
    
    def analyze_image(self, image: Image.Image) -> Dict:
        """
        Analyze an image for inappropriate content
        Returns confidence scores for different categories
        """
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Simple rule-based analysis (placeholder for actual ML model)
        analysis = self._rule_based_analysis(image)
        
        return analysis
    
    def _rule_based_analysis(self, image: Image.Image) -> Dict:
        """
        Enhanced rule-based analysis with better detection methods
        """
        # Convert to numpy array for analysis
        img_array = np.array(image)
        
        # Multiple detection methods
        skin_ratio = self._detect_skin_percentage(img_array)
        flesh_tones = self._detect_flesh_tones(img_array)
        edge_density = self._calculate_edge_density(img_array)
        color_diversity = self._calculate_color_diversity(img_array)
        
        # Enhanced scoring algorithm
        explicit_score = 0.0
        
        # Skin detection scoring - HIGHER thresholds
        if skin_ratio > 0.25:  # Increased from 0.15
            explicit_score += min(skin_ratio * 1.2, 0.5)  # Reduced multiplier
        
        # Flesh tone detection - HIGHER threshold
        if flesh_tones > 0.20:  # Increased from 0.1
            explicit_score += min(flesh_tones * 1.5, 0.3)  # Reduced multiplier
        
        # Low edge density - MORE restrictive
        if edge_density < 0.05 and skin_ratio > 0.3:  # Combined condition
            explicit_score += 0.2  # Reduced from 0.3
        
        # Low color diversity - MORE restrictive  
        if color_diversity < 0.2 and skin_ratio > 0.25:  # Combined condition
            explicit_score += 0.15  # Reduced from 0.2
        
        # Ensure score is between 0 and 1
        explicit_score = min(explicit_score, 1.0)
        
        return {
            'explicit_score': explicit_score,
            'skin_percentage': skin_ratio,
            'flesh_tones': flesh_tones,
            'edge_density': edge_density,
            'color_diversity': color_diversity,
            'brightness': np.mean(img_array) / 255.0,
            'contrast': np.std(img_array) / 255.0,
            'is_explicit': explicit_score > 0.6,  # Increased from 0.4
            'confidence': min(explicit_score * 2, 1.0)
        }
    
    def _detect_skin_percentage(self, img_array: np.ndarray) -> float:
        """
        Simple skin detection using HSV color space
        This is a basic implementation - production systems use more sophisticated methods
        """
        # Convert BGR to HSV
        hsv = cv2.cvtColor(img_array, cv2.COLOR_RGB2HSV)
        
        # Define skin color ranges in HSV
        lower_skin = np.array([0, 20, 70])
        upper_skin = np.array([20, 255, 255])
        
        # Create mask for skin pixels
        mask = cv2.inRange(hsv, lower_skin, upper_skin)
        
        # Calculate percentage of skin pixels
        skin_pixels = np.sum(mask > 0)
        total_pixels = mask.shape[0] * mask.shape[1]
        
        return skin_pixels / total_pixels if total_pixels > 0 else 0.0
    
    def _detect_flesh_tones(self, img_array: np.ndarray) -> float:
        """Enhanced flesh tone detection using multiple color spaces"""
        # Convert to different color spaces
        hsv = cv2.cvtColor(img_array, cv2.COLOR_RGB2HSV)
        lab = cv2.cvtColor(img_array, cv2.COLOR_RGB2LAB)
        
        # Multiple flesh tone ranges
        # Range 1: Light skin
        lower1 = np.array([0, 10, 60])
        upper1 = np.array([20, 150, 255])
        mask1 = cv2.inRange(hsv, lower1, upper1)
        
        # Range 2: Medium skin  
        lower2 = np.array([0, 20, 70])
        upper2 = np.array([25, 255, 255])
        mask2 = cv2.inRange(hsv, lower2, upper2)
        
        # Range 3: Darker skin
        lower3 = np.array([0, 25, 40])
        upper3 = np.array([30, 255, 200])
        mask3 = cv2.inRange(hsv, lower3, upper3)
        
        # Combine all masks
        combined_mask = cv2.bitwise_or(mask1, cv2.bitwise_or(mask2, mask3))
        
        # Calculate flesh tone percentage
        flesh_pixels = np.sum(combined_mask > 0)
        total_pixels = combined_mask.shape[0] * combined_mask.shape[1]
        
        return flesh_pixels / total_pixels if total_pixels > 0 else 0.0
    
    def _calculate_edge_density(self, img_array: np.ndarray) -> float:
        """Calculate edge density using Canny edge detection"""
        # Convert to grayscale
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        
        # Apply Canny edge detection
        edges = cv2.Canny(gray, 50, 150)
        
        # Calculate edge density
        edge_pixels = np.sum(edges > 0)
        total_pixels = edges.shape[0] * edges.shape[1]
        
        return edge_pixels / total_pixels if total_pixels > 0 else 0.0
    
    def _calculate_color_diversity(self, img_array: np.ndarray) -> float:
        """Calculate color diversity using histogram analysis"""
        # Convert to HSV for better color analysis
        hsv = cv2.cvtColor(img_array, cv2.COLOR_RGB2HSV)
        
        # Calculate histogram for hue channel
        hist = cv2.calcHist([hsv], [0], None, [180], [0, 180])
        
        # Normalize histogram
        hist_norm = hist / np.sum(hist)
        
        # Calculate entropy (diversity measure)
        # Remove zero values to avoid log(0)
        hist_norm = hist_norm[hist_norm > 0]
        entropy = -np.sum(hist_norm * np.log2(hist_norm))
        
        # Normalize entropy to 0-1 range (max entropy for 180 bins ≈ 7.49)
        max_entropy = np.log2(180)
        normalized_entropy = entropy / max_entropy
        
        return normalized_entropy

class VideoProcessor:
    """Process videos by extracting frames for analysis"""
    
    def __init__(self, frame_interval: float = 0.5):
        self.frame_interval = frame_interval
        self.moderation_model = ContentModerationModel()
    
    def extract_frames(self, video_path: str) -> List[np.ndarray]:
        """Extract frames from video at specified intervals"""
        frames = []
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            st.error("Error opening video file")
            return frames
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_skip = int(fps * self.frame_interval)
        
        frame_count = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_count % frame_skip == 0:
                # Convert BGR to RGB
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frames.append(frame_rgb)
            
            frame_count += 1
        
        cap.release()
        return frames
    
    def analyze_video(self, video_path: str) -> Dict:
        """Analyze entire video by processing extracted frames"""
        frames = self.extract_frames(video_path)
        
        if not frames:
            return {"error": "No frames extracted from video"}
        
        frame_analyses = []
        explicit_frames = 0
        
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        for i, frame in enumerate(frames):
            status_text.text(f'Analyzing frame {i+1}/{len(frames)}')
            progress_bar.progress((i + 1) / len(frames))
            
            # Convert numpy array to PIL Image
            pil_image = Image.fromarray(frame)
            analysis = self.moderation_model.analyze_image(pil_image)
            analysis['frame_index'] = i
            analysis['timestamp'] = i * self.frame_interval
            
            frame_analyses.append(analysis)
            
            if analysis['is_explicit']:
                explicit_frames += 1
        
        progress_bar.empty()
        status_text.empty()
        
        # Overall video analysis
        avg_explicit_score = np.mean([a['explicit_score'] for a in frame_analyses])
        explicit_percentage = (explicit_frames / len(frames)) * 100
        
        return {
            'total_frames': len(frames),
            'explicit_frames': explicit_frames,
            'explicit_percentage': explicit_percentage,
            'average_explicit_score': avg_explicit_score,
            'is_explicit_video': explicit_percentage > 10 or avg_explicit_score > 0.6,
            'frame_analyses': frame_analyses,
            'confidence': np.mean([a['confidence'] for a in frame_analyses])
        }

def main():
    st.set_page_config(
        page_title="Content Moderation Dashboard",
        page_icon="🔍",
        layout="wide"
    )
    
    st.title("🔍 Content Moderation Dashboard")
    st.markdown("Upload images or videos to analyze for inappropriate content")
    
    # Sidebar for settings
    st.sidebar.header("Settings")
    sensitivity = st.sidebar.slider(
        "Detection Sensitivity",
        min_value=0.1,
        max_value=1.0,
        value=0.5,
        step=0.1,
        help="Higher values = more sensitive detection"
    )
    
    frame_interval = st.sidebar.slider(
        "Video Frame Interval (seconds)",
        min_value=0.1,
        max_value=2.0,
        value=0.5,
        step=0.1,
        help="How often to extract frames from video"
    )
    
    # Create tabs for different upload types
    tab1, tab2 = st.tabs(["📷 Image Analysis", "🎥 Video Analysis"])
    
    with tab1:
        st.header("Image Content Moderation")
        
        uploaded_image = st.file_uploader(
            "Choose an image file",
            type=['png', 'jpg', 'jpeg', 'bmp', 'tiff'],
            key="image_uploader"
        )
        
        if uploaded_image is not None:
            # Display the uploaded image
            image = Image.open(uploaded_image)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Original Image")
                st.image(image, caption="Uploaded Image", use_column_width=True)
            
            with col2:
                st.subheader("Analysis Results")
                
                # Analyze the image
                moderation_model = ContentModerationModel()
                
                with st.spinner("Analyzing image..."):
                    analysis = moderation_model.analyze_image(image)
                
                # Adjust threshold based on sensitivity
                is_explicit = analysis['explicit_score'] > sensitivity
                
                # Display results
                if is_explicit:
                    st.error("⚠️ EXPLICIT CONTENT DETECTED")
                else:
                    st.success("✅ CONTENT APPEARS SAFE")
                
                # Metrics
                col2_1, col2_2 = st.columns(2)
                with col2_1:
                    st.metric("Explicit Score", f"{analysis['explicit_score']:.2f}")
                    st.metric("Skin Percentage", f"{analysis['skin_percentage']:.1%}")
                    st.metric("Flesh Tones", f"{analysis['flesh_tones']:.1%}")
                
                with col2_2:
                    st.metric("Confidence", f"{analysis['confidence']:.2f}")
                    st.metric("Edge Density", f"{analysis['edge_density']:.2f}")
                    st.metric("Color Diversity", f"{analysis['color_diversity']:.2f}")
                
                # Detailed analysis
                st.subheader("Detailed Analysis")
                st.json(analysis)
    
    with tab2:
        st.header("Video Content Moderation")
        
        uploaded_video = st.file_uploader(
            "Choose a video file",
            type=['mp4', 'avi', 'mov', 'wmv', 'flv'],
            key="video_uploader"
        )
        
        if uploaded_video is not None:
            # Save uploaded video to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tmp_file:
                tmp_file.write(uploaded_video.read())
                video_path = tmp_file.name
            
            try:
                st.subheader("Original Video")
                st.video(uploaded_video)
                
                st.subheader("Analysis Results")
                
                # Process video
                video_processor = VideoProcessor(frame_interval=frame_interval)
                
                with st.spinner("Processing video... This may take a while."):
                    video_analysis = video_processor.analyze_video(video_path)
                
                if "error" in video_analysis:
                    st.error(video_analysis["error"])
                else:
                    # Adjust threshold based on sensitivity
                    is_explicit_video = (
                        video_analysis['explicit_percentage'] > (sensitivity * 20) or 
                        video_analysis['average_explicit_score'] > sensitivity
                    )
                    
                    # Display overall results
                    if is_explicit_video:
                        st.error("⚠️ EXPLICIT CONTENT DETECTED IN VIDEO")
                    else:
                        st.success("✅ VIDEO APPEARS SAFE")
                    
                    # Video metrics
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Total Frames", video_analysis['total_frames'])
                    with col2:
                        st.metric("Explicit Frames", video_analysis['explicit_frames'])
                    with col3:
                        st.metric("Explicit %", f"{video_analysis['explicit_percentage']:.1f}%")
                    with col4:
                        st.metric("Avg. Score", f"{video_analysis['average_explicit_score']:.2f}")
                    
                    # Frame-by-frame analysis
                    st.subheader("Frame Analysis Timeline")
                    
                    frame_data = []
                    for analysis in video_analysis['frame_analyses']:
                        frame_data.append({
                            'Frame': analysis['frame_index'],
                            'Time (s)': analysis['timestamp'],
                            'Explicit Score': analysis['explicit_score'],
                            'Is Explicit': analysis['is_explicit']
                        })
                    
                    st.dataframe(frame_data)
                    
                    # Show problematic frames
                    explicit_frames = [f for f in video_analysis['frame_analyses'] if f['is_explicit']]
                    
                    if explicit_frames:
                        st.subheader(f"⚠️ Flagged Frames ({len(explicit_frames)} found)")
                        
                        for frame_analysis in explicit_frames[:5]:  # Show first 5 flagged frames
                            st.warning(
                                f"Frame {frame_analysis['frame_index']} at {frame_analysis['timestamp']:.1f}s "
                                f"(Score: {frame_analysis['explicit_score']:.2f})"
                            )
            
            finally:
                # Clean up temporary file
                if os.path.exists(video_path):
                    os.unlink(video_path)
    
    # Information section
    st.markdown("---")
    st.header("ℹ️ About This System")
    st.markdown("""
    This content moderation system analyzes images and videos for potentially inappropriate content including:
    
    - **Explicit or pornographic content**
    - **Nudity or excessive skin exposure**
    - **Inappropriate clothing or poses**
    
    ### How it works:
    - **Images**: Direct analysis using computer vision techniques
    - **Videos**: Frame extraction every 0.5 seconds (configurable) followed by individual frame analysis
    
    ### Important Notes:
    - This is a demonstration system using basic detection methods
    - For production use, consider commercial APIs like Google Vision AI, Amazon Rekognition, or specialized NSFW detection services
    - Results may not be 100% accurate - human review is recommended for critical applications
    - Adjust sensitivity based on your specific requirements
    
    ### Privacy:
    - All processing is done locally - no data is sent to external services
    - Uploaded files are processed in memory and not permanently stored
    """)

if __name__ == "__main__":
    main()
