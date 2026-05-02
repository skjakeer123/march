"""
PDF processing utilities for insurance policy extraction.
Handles PDF type detection, preprocessing, and image rendering.
"""
import os
import tempfile
from typing import Dict, List, Tuple, Optional, Any
from pathlib import Path
import logging

import pdfplumber
import pypdfium2 as pdfium
from PIL import Image, ImageEnhance, ImageFilter
import cv2
import numpy as np

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Handles PDF preprocessing and type detection."""
    
    def __init__(self, render_dpi: int = 300):
        self.render_dpi = render_dpi
    
    def detect_pdf_type(self, file_path: str) -> Dict[str, Any]:
        """
        Detect if PDF is vector-based or scanned.
        Returns metadata about the PDF structure.
        """
        try:
            with pdfplumber.open(file_path) as pdf:
                total_pages = len(pdf.pages)
                pages_with_text = 0
                pages_with_images = 0
                total_text_chars = 0
                total_objects = 0
                
                for page in pdf.pages:
                    # Extract text
                    text = page.extract_text(x_tolerance=2.0, y_tolerance=2.0) or ""
                    if len(text.strip()) > 20:
                        pages_with_text += 1
                        total_text_chars += len(text)
                    
                    # Count objects
                    if hasattr(page, 'objects'):
                        total_objects += len(page.objects.get('char', []))
                        if page.objects.get('image'):
                            pages_with_images += 1
                
                # Classification logic
                text_ratio = pages_with_text / max(total_pages, 1)
                avg_chars_per_page = total_text_chars / max(pages_with_text, 1)
                
                is_scanned = (
                    text_ratio < 0.3 or  # Less than 30% pages have meaningful text
                    avg_chars_per_page < 100  # Very few characters per page
                )
                
                has_mixed_content = (
                    text_ratio > 0.1 and text_ratio < 0.8 and 
                    pages_with_images > 0
                )
                
                return {
                    'total_pages': total_pages,
                    'pages_with_text': pages_with_text,
                    'pages_with_images': pages_with_images,
                    'text_ratio': text_ratio,
                    'avg_chars_per_page': avg_chars_per_page,
                    'total_text_chars': total_text_chars,
                    'is_scanned': is_scanned,
                    'has_mixed_content': has_mixed_content,
                    'pdf_type': 'scanned' if is_scanned else 'vector',
                }
                
        except Exception as e:
            logger.error(f"Error detecting PDF type for {file_path}: {e}")
            return {
                'total_pages': 0,
                'is_scanned': True,
                'pdf_type': 'unknown',
                'error': str(e)
            }
    
    def extract_vector_text(self, file_path: str, page_numbers: Optional[List[int]] = None) -> Dict[int, Dict[str, Any]]:
        """
        Extract text from vector-based PDF pages.
        Returns text with positioning information.
        """
        results = {}
        
        try:
            with pdfplumber.open(file_path) as pdf:
                pages_to_process = page_numbers or list(range(1, len(pdf.pages) + 1))
                
                for page_num in pages_to_process:
                    if page_num < 1 or page_num > len(pdf.pages):
                        continue
                    
                    page = pdf.pages[page_num - 1]
                    
                    # Extract text with coordinates
                    text = page.extract_text(x_tolerance=2.0, y_tolerance=2.0) or ""
                    
                    # Extract characters with positions
                    chars = page.chars
                    
                    # Extract text boxes (words/lines)
                    words = page.extract_words(x_tolerance=2.0, y_tolerance=2.0)
                    
                    # Extract tables if present
                    tables = page.extract_tables()
                    
                    results[page_num] = {
                        'text': text.strip(),
                        'char_count': len(text),
                        'words': words,
                        'chars': chars,
                        'tables': tables,
                        'page_bbox': (0, 0, page.width, page.height),
                        'extraction_method': 'vector'
                    }
                    
        except Exception as e:
            logger.error(f"Error extracting vector text from {file_path}: {e}")
            
        return results
    
    def render_pages_to_images(self, file_path: str, page_numbers: Optional[List[int]] = None, 
                              enhance: bool = True) -> Dict[int, Image.Image]:
        """
        Render PDF pages to high-quality images for OCR.
        Applies preprocessing to improve OCR accuracy.
        """
        images = {}
        
        try:
            pdf = pdfium.PdfDocument(file_path)
            pages_to_process = page_numbers or list(range(1, len(pdf) + 1))
            
            for page_num in pages_to_process:
                if page_num < 1 or page_num > len(pdf):
                    continue
                
                page = pdf[page_num - 1]
                
                # Render at high DPI
                pil_image = page.render(scale=self.render_dpi/72.0).to_pil()
                
                if pil_image.mode != "RGB":
                    pil_image = pil_image.convert("RGB")
                
                if enhance:
                    pil_image = self._enhance_image_for_ocr(pil_image)
                
                images[page_num] = pil_image
                
        except Exception as e:
            logger.error(f"Error rendering pages from {file_path}: {e}")
            
        return images
    
    def _enhance_image_for_ocr(self, image: Image.Image) -> Image.Image:
        """
        Apply image enhancements to improve OCR accuracy.
        """
        try:
            # Convert to numpy array for OpenCV processing
            img_array = np.array(image)
            
            # Convert to grayscale for processing
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            
            # Apply adaptive thresholding to handle varying lighting
            binary = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
            )
            
            # Noise removal
            kernel = np.ones((1, 1), np.uint8)
            binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
            binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
            
            # Convert back to PIL Image
            enhanced_img = Image.fromarray(binary).convert("RGB")
            
            # Additional PIL enhancements
            enhancer = ImageEnhance.Contrast(enhanced_img)
            enhanced_img = enhancer.enhance(1.2)
            
            enhancer = ImageEnhance.Sharpness(enhanced_img)
            enhanced_img = enhancer.enhance(1.1)
            
            return enhanced_img
            
        except Exception as e:
            logger.warning(f"Error enhancing image: {e}, returning original")
            return image
    
    def detect_page_orientation(self, image: Image.Image) -> float:
        """
        Detect page orientation and return rotation angle.
        """
        try:
            # Convert to OpenCV format
            img_array = np.array(image)
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            
            # Use HoughLines to detect dominant line orientation
            edges = cv2.Canny(gray, 50, 150, apertureSize=3)
            lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)
            
            if lines is not None:
                angles = []
                for rho, theta in lines[:10]:  # Consider top 10 lines
                    angle = np.degrees(theta)
                    angles.append(angle)
                
                # Find most common angle
                if angles:
                    angle = np.median(angles)
                    # Normalize to [-90, 90] range
                    if angle > 90:
                        angle -= 180
                    return angle
            
        except Exception as e:
            logger.warning(f"Error detecting orientation: {e}")
        
        return 0.0
    
    def auto_rotate_image(self, image: Image.Image) -> Image.Image:
        """
        Auto-rotate image based on detected orientation.
        """
        try:
            angle = self.detect_page_orientation(image)
            if abs(angle) > 1.0:  # Only rotate if angle is significant
                return image.rotate(-angle, expand=True, fillcolor='white')
        except Exception as e:
            logger.warning(f"Error auto-rotating image: {e}")
        
        return image
    
    def extract_page_layout(self, file_path: str, page_num: int) -> Dict[str, Any]:
        """
        Extract basic layout information from a PDF page.
        """
        try:
            with pdfplumber.open(file_path) as pdf:
                if page_num < 1 or page_num > len(pdf.pages):
                    return {}
                
                page = pdf.pages[page_num - 1]
                
                # Extract different object types
                layout_info = {
                    'page_number': page_num,
                    'page_bbox': (0, 0, page.width, page.height),
                    'text_blocks': [],
                    'images': [],
                    'tables': [],
                    'lines': [],
                }
                
                # Text blocks (words grouped by proximity)
                words = page.extract_words()
                if words:
                    # Simple grouping by y-coordinate (lines)
                    words_by_line = {}
                    for word in words:
                        y = round(word['y0'], 1)
                        if y not in words_by_line:
                            words_by_line[y] = []
                        words_by_line[y].append(word)
                    
                    for y, line_words in words_by_line.items():
                        if len(line_words) > 0:
                            # Create bounding box for the line
                            x0 = min(w['x0'] for w in line_words)
                            y0 = min(w['y0'] for w in line_words)
                            x1 = max(w['x1'] for w in line_words)
                            y1 = max(w['y1'] for w in line_words)
                            
                            text = ' '.join(w['text'] for w in line_words)
                            
                            layout_info['text_blocks'].append({
                                'text': text,
                                'bbox': (x0, y0, x1, y1),
                                'type': 'text_line'
                            })
                
                # Images
                if hasattr(page, 'images'):
                    for img in page.images:
                        layout_info['images'].append({
                            'bbox': (img['x0'], img['y0'], img['x1'], img['y1']),
                            'type': 'image'
                        })
                
                # Tables
                tables = page.extract_tables()
                for i, table in enumerate(tables):
                    if table:
                        # Estimate table bbox
                        table_bbox = page.within_bbox(page.bbox).extract_tables()[i]
                        layout_info['tables'].append({
                            'table_data': table,
                            'bbox': page.bbox,  # Approximate
                            'type': 'table'
                        })
                
                # Lines (for form detection)
                if hasattr(page, 'lines'):
                    for line in page.lines:
                        layout_info['lines'].append({
                            'bbox': (line['x0'], line['y0'], line['x1'], line['y1']),
                            'type': 'line'
                        })
                
                return layout_info
                
        except Exception as e:
            logger.error(f"Error extracting layout from page {page_num} of {file_path}: {e}")
            return {}
    
    def save_page_image(self, image: Image.Image, output_path: str) -> bool:
        """
        Save rendered page image to file.
        """
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            image.save(output_path, 'PNG', optimize=True)
            return True
        except Exception as e:
            logger.error(f"Error saving image to {output_path}: {e}")
            return False
    
    def get_pdf_metadata(self, file_path: str) -> Dict[str, Any]:
        """
        Extract PDF metadata (title, author, creation date, etc.).
        """
        try:
            with pdfplumber.open(file_path) as pdf:
                metadata = pdf.metadata or {}
                
                # Clean and normalize metadata
                cleaned_metadata = {}
                for key, value in metadata.items():
                    if value and str(value).strip():
                        cleaned_metadata[key.lower()] = str(value).strip()
                
                return cleaned_metadata
                
        except Exception as e:
            logger.error(f"Error extracting metadata from {file_path}: {e}")
            return {}


def preprocess_pdf(file_path: str, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Main preprocessing function for PDF files.
    Returns comprehensive analysis of the PDF structure and content.
    """
    config = config or {}
    render_dpi = config.get('render_dpi', 300)
    
    processor = PDFProcessor(render_dpi=render_dpi)
    
    # Basic PDF analysis
    pdf_info = processor.detect_pdf_type(file_path)
    metadata = processor.get_pdf_metadata(file_path)
    
    result = {
        'file_path': file_path,
        'pdf_info': pdf_info,
        'metadata': metadata,
        'pages_data': {},
        'processing_notes': []
    }
    
    # Process pages based on PDF type
    total_pages = pdf_info.get('total_pages', 0)
    if total_pages == 0:
        return result
    
    max_pages = config.get('max_pages', -1)
    pages_to_process = list(range(1, min(total_pages + 1, max_pages + 1) if max_pages > 0 else total_pages + 1))
    
    try:
        if not pdf_info.get('is_scanned', True):
            # Vector PDF - extract text directly
            vector_data = processor.extract_vector_text(file_path, pages_to_process)
            
            for page_num, data in vector_data.items():
                layout_info = processor.extract_page_layout(file_path, page_num)
                result['pages_data'][page_num] = {
                    **data,
                    'layout': layout_info,
                    'needs_ocr': len(data.get('text', '')) < 50  # Still might need OCR for poor extraction
                }
        else:
            # Scanned PDF - render images for OCR
            result['processing_notes'].append("PDF detected as scanned, rendering pages for OCR")
            
            for page_num in pages_to_process:
                result['pages_data'][page_num] = {
                    'text': '',
                    'char_count': 0,
                    'extraction_method': 'ocr_pending',
                    'needs_ocr': True,
                    'layout': {}
                }
    
    except Exception as e:
        logger.error(f"Error preprocessing PDF {file_path}: {e}")
        result['processing_notes'].append(f"Error during preprocessing: {str(e)}")
    
    return result
