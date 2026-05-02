"""
Table extraction utilities for insurance policy documents.
Handles both vector-based and raster table detection and extraction.
"""
import logging
from typing import Dict, List, Tuple, Optional, Any, Union
import re
import json
from dataclasses import dataclass

import pdfplumber
from PIL import Image
import pandas as pd
import numpy as np

# Table detection and structure recognition
try:
    import camelot
    CAMELOT_AVAILABLE = True
except ImportError:
    CAMELOT_AVAILABLE = False
    logging.warning("Camelot not available for table extraction")

try:
    import tabula
    TABULA_AVAILABLE = True
except ImportError:
    TABULA_AVAILABLE = False
    logging.warning("Tabula not available for table extraction")

logger = logging.getLogger(__name__)


@dataclass
class TableRegion:
    """Represents a detected table region."""
    bbox: Tuple[float, float, float, float]  # x0, y0, x1, y1
    confidence: float
    page_number: int
    table_type: str = "unknown"  # benefits, premium, waiting_periods, etc.


@dataclass
class ExtractedTable:
    """Represents an extracted table with structure."""
    headers: List[str]
    rows: List[List[str]]
    bbox: Optional[Tuple[float, float, float, float]] = None
    page_number: Optional[int] = None
    confidence: float = 0.0
    extraction_method: str = "unknown"
    table_type: str = "unknown"
    raw_data: Optional[Any] = None


class TableExtractor:
    """Handles table detection and extraction from PDF documents."""
    
    def __init__(self):
        self.table_patterns = self._load_table_patterns()
    
    def _load_table_patterns(self) -> Dict[str, List[str]]:
        """Load patterns to identify different types of tables."""
        return {
            'benefits': [
                r'benefit[s]?\s*covered',
                r'coverage\s*detail[s]?',
                r'sum\s*insured',
                r'room\s*rent',
                r'hospital\s*cash',
                r'coverage\s*limit[s]?',
                r'benefit\s*amount',
            ],
            'premium': [
                r'premium\s*detail[s]?',
                r'premium\s*breakdown',
                r'base\s*premium',
                r'service\s*tax',
                r'total\s*premium',
                r'annual\s*premium',
                r'premium\s*schedule',
            ],
            'waiting_periods': [
                r'waiting\s*period[s]?',
                r'pre.*existing',
                r'specific.*waiting',
                r'initial.*waiting',
                r'disease.*waiting',
            ],
            'exclusions': [
                r'exclusion[s]?',
                r'not\s*covered',
                r'excluded',
                r'limitation[s]?',
            ],
            'sub_limits': [
                r'sub.*limit[s]?',
                r'per.*incident',
                r'annual.*limit',
                r'treatment.*limit',
                r'procedure.*limit',
            ],
            'claims': [
                r'claim[s]?\s*procedure',
                r'claim[s]?\s*process',
                r'claim[s]?\s*settlement',
                r'document[s]?\s*required',
                r'tpa\s*detail[s]?',
            ]
        }
    
    def detect_table_regions(self, file_path: str, page_number: int, 
                           method: str = "auto") -> List[TableRegion]:
        """
        Detect table regions on a PDF page.
        """
        regions = []
        
        try:
            with pdfplumber.open(file_path) as pdf:
                if page_number < 1 or page_number > len(pdf.pages):
                    return regions
                
                page = pdf.pages[page_number - 1]
                
                if method in ["auto", "pdfplumber"]:
                    # Use pdfplumber's built-in table detection
                    tables = page.find_tables()
                    
                    for i, table in enumerate(tables):
                        bbox = table.bbox
                        regions.append(TableRegion(
                            bbox=bbox,
                            confidence=0.8,  # pdfplumber doesn't provide confidence
                            page_number=page_number,
                            table_type="detected"
                        ))
                
                # Add heuristic detection for missed tables
                regions.extend(self._heuristic_table_detection(page, page_number))
                
        except Exception as e:
            logger.error(f"Error detecting table regions on page {page_number}: {e}")
        
        return regions
    
    def _heuristic_table_detection(self, page, page_number: int) -> List[TableRegion]:
        """
        Heuristic table detection based on text patterns and layout.
        """
        regions = []
        
        try:
            # Look for table-like patterns in text
            words = page.extract_words()
            if not words:
                return regions
            
            # Group words by approximate lines
            lines = self._group_words_by_lines(words)
            
            # Look for tabular structures
            potential_tables = self._find_tabular_structures(lines, page_number)
            regions.extend(potential_tables)
            
        except Exception as e:
            logger.error(f"Error in heuristic table detection: {e}")
        
        return regions
    
    def _group_words_by_lines(self, words: List[Dict]) -> List[List[Dict]]:
        """Group words into lines based on y-coordinates."""
        if not words:
            return []
        
        # Sort by y-coordinate (top to bottom)
        words_sorted = sorted(words, key=lambda w: -w['y0'])  # Negative for top-to-bottom
        
        lines = []
        current_line = [words_sorted[0]]
        
        for word in words_sorted[1:]:
            # Check if word is on the same line (within tolerance)
            if abs(word['y0'] - current_line[-1]['y0']) < 5:
                current_line.append(word)
            else:
                # Sort current line by x-coordinate (left to right)
                current_line.sort(key=lambda w: w['x0'])
                lines.append(current_line)
                current_line = [word]
        
        if current_line:
            current_line.sort(key=lambda w: w['x0'])
            lines.append(current_line)
        
        return lines
    
    def _find_tabular_structures(self, lines: List[List[Dict]], page_number: int) -> List[TableRegion]:
        """Find potential table structures in grouped text lines."""
        regions = []
        
        # Look for patterns indicating tables
        for i, line in enumerate(lines):
            line_text = ' '.join(word['text'] for word in line).lower()
            
            # Check for table headers
            table_type = self._classify_table_type(line_text)
            if table_type != "unknown":
                # Look ahead for table content
                table_end = self._find_table_end(lines, i + 1)
                
                if table_end > i + 1:  # At least 2 rows
                    # Calculate bounding box
                    all_words = []
                    for j in range(i, min(table_end + 1, len(lines))):
                        all_words.extend(lines[j])
                    
                    if all_words:
                        x0 = min(w['x0'] for w in all_words)
                        y0 = min(w['y0'] for w in all_words)
                        x1 = max(w['x1'] for w in all_words)
                        y1 = max(w['y1'] for w in all_words)
                        
                        regions.append(TableRegion(
                            bbox=(x0, y0, x1, y1),
                            confidence=0.6,
                            page_number=page_number,
                            table_type=table_type
                        ))
        
        return regions
    
    def _classify_table_type(self, text: str) -> str:
        """Classify table type based on header text."""
        text_lower = text.lower()
        
        for table_type, patterns in self.table_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    return table_type
        
        return "unknown"
    
    def _find_table_end(self, lines: List[List[Dict]], start_idx: int) -> int:
        """Find the end of a table structure."""
        if start_idx >= len(lines):
            return start_idx
        
        # Simple heuristic: table ends when line format changes significantly
        # or when we encounter section headers
        
        reference_line = lines[start_idx] if start_idx < len(lines) else []
        reference_word_count = len(reference_line)
        
        for i in range(start_idx, len(lines)):
            current_line = lines[i]
            current_text = ' '.join(word['text'] for word in current_line).lower()
            
            # Check for section breaks
            if any(keyword in current_text for keyword in 
                   ['section', 'chapter', 'part', 'clause', 'exclusion', 'condition']):
                return i - 1
            
            # Check for significant format change
            if abs(len(current_line) - reference_word_count) > reference_word_count * 0.5:
                return i - 1
            
            # Stop after reasonable number of rows
            if i - start_idx > 20:
                return i
        
        return len(lines) - 1
    
    def extract_table_vector(self, file_path: str, region: TableRegion) -> Optional[ExtractedTable]:
        """
        Extract table from vector PDF using pdfplumber.
        """
        try:
            with pdfplumber.open(file_path) as pdf:
                page = pdf.pages[region.page_number - 1]
                
                # Crop page to table region
                cropped_page = page.within_bbox(region.bbox)
                
                # Extract table
                tables = cropped_page.extract_tables()
                
                if tables and len(tables) > 0:
                    table_data = tables[0]  # Take the first table
                    
                    if not table_data or len(table_data) < 2:
                        return None
                    
                    # Clean and structure the data
                    headers = [str(cell).strip() if cell else "" for cell in table_data[0]]
                    rows = []
                    
                    for row_data in table_data[1:]:
                        row = [str(cell).strip() if cell else "" for cell in row_data]
                        if any(cell for cell in row):  # Skip empty rows
                            rows.append(row)
                    
                    return ExtractedTable(
                        headers=headers,
                        rows=rows,
                        bbox=region.bbox,
                        page_number=region.page_number,
                        confidence=region.confidence,
                        extraction_method="pdfplumber",
                        table_type=region.table_type,
                        raw_data=table_data
                    )
                
        except Exception as e:
            logger.error(f"Error extracting vector table: {e}")
        
        return None
    
    def extract_table_camelot(self, file_path: str, page_number: int, 
                             region: Optional[TableRegion] = None) -> List[ExtractedTable]:
        """
        Extract tables using Camelot library.
        """
        if not CAMELOT_AVAILABLE:
            return []
        
        tables = []
        
        try:
            # Camelot parameters
            camelot_kwargs = {
                'pages': str(page_number),
                'flavor': 'lattice',  # Try lattice first
                'line_scale': 40,
                'copy_text': ['v'],
            }
            
            if region:
                # Convert bbox to Camelot format (x1,y1,x2,y2)
                x0, y0, x1, y1 = region.bbox
                camelot_kwargs['table_areas'] = [f"{x0},{y0},{x1},{y1}"]
            
            # Try lattice method first
            try:
                camelot_tables = camelot.read_pdf(file_path, **camelot_kwargs)
            except:
                # Fallback to stream method
                camelot_kwargs['flavor'] = 'stream'
                camelot_tables = camelot.read_pdf(file_path, **camelot_kwargs)
            
            for i, table in enumerate(camelot_tables):
                if table.accuracy > 50:  # Only use tables with reasonable accuracy
                    df = table.df
                    
                    if not df.empty:
                        headers = [str(col).strip() for col in df.columns]
                        rows = []
                        
                        for _, row in df.iterrows():
                            row_data = [str(cell).strip() for cell in row.values]
                            if any(cell for cell in row_data):
                                rows.append(row_data)
                        
                        tables.append(ExtractedTable(
                            headers=headers,
                            rows=rows,
                            page_number=page_number,
                            confidence=table.accuracy / 100.0,
                            extraction_method="camelot",
                            table_type=region.table_type if region else "unknown",
                            raw_data=table
                        ))
                        
        except Exception as e:
            logger.error(f"Error with Camelot extraction: {e}")
        
        return tables
    
    def extract_table_tabula(self, file_path: str, page_number: int,
                            region: Optional[TableRegion] = None) -> List[ExtractedTable]:
        """
        Extract tables using Tabula library.
        """
        if not TABULA_AVAILABLE:
            return []
        
        tables = []
        
        try:
            tabula_kwargs = {
                'pages': page_number,
                'multiple_tables': True,
                'pandas_options': {'header': 0}
            }
            
            if region:
                # Convert bbox for tabula (top, left, bottom, right)
                x0, y0, x1, y1 = region.bbox
                tabula_kwargs['area'] = [y0, x0, y1, x1]
            
            dfs = tabula.read_pdf(file_path, **tabula_kwargs)
            
            for df in dfs:
                if not df.empty and len(df) > 1:
                    headers = [str(col).strip() for col in df.columns]
                    rows = []
                    
                    for _, row in df.iterrows():
                        row_data = [str(cell).strip() for cell in row.values]
                        if any(cell for cell in row_data):
                            rows.append(row_data)
                    
                    tables.append(ExtractedTable(
                        headers=headers,
                        rows=rows,
                        page_number=page_number,
                        confidence=0.7,  # Tabula doesn't provide confidence
                        extraction_method="tabula",
                        table_type=region.table_type if region else "unknown",
                        raw_data=df
                    ))
                    
        except Exception as e:
            logger.error(f"Error with Tabula extraction: {e}")
        
        return tables
    
    def extract_tables_from_page(self, file_path: str, page_number: int, 
                                method: str = "auto") -> List[ExtractedTable]:
        """
        Extract all tables from a PDF page using the specified method.
        """
        all_tables = []
        
        # First, detect table regions
        regions = self.detect_table_regions(file_path, page_number, method)
        
        if method == "auto":
            # Try multiple methods and combine results
            methods = ["pdfplumber"]
            if CAMELOT_AVAILABLE:
                methods.append("camelot")
            if TABULA_AVAILABLE:
                methods.append("tabula")
        else:
            methods = [method]
        
        for extraction_method in methods:
            try:
                if extraction_method == "pdfplumber":
                    for region in regions:
                        table = self.extract_table_vector(file_path, region)
                        if table:
                            all_tables.append(table)
                
                elif extraction_method == "camelot":
                    if regions:
                        for region in regions:
                            tables = self.extract_table_camelot(file_path, page_number, region)
                            all_tables.extend(tables)
                    else:
                        # Extract all tables on the page
                        tables = self.extract_table_camelot(file_path, page_number)
                        all_tables.extend(tables)
                
                elif extraction_method == "tabula":
                    if regions:
                        for region in regions:
                            tables = self.extract_table_tabula(file_path, page_number, region)
                            all_tables.extend(tables)
                    else:
                        # Extract all tables on the page
                        tables = self.extract_table_tabula(file_path, page_number)
                        all_tables.extend(tables)
                        
            except Exception as e:
                logger.error(f"Error with {extraction_method} on page {page_number}: {e}")
        
        # Deduplicate and rank tables
        return self._deduplicate_tables(all_tables)
    
    def _deduplicate_tables(self, tables: List[ExtractedTable]) -> List[ExtractedTable]:
        """
        Remove duplicate tables and keep the best quality ones.
        """
        if len(tables) <= 1:
            return tables
        
        unique_tables = []
        
        for table in sorted(tables, key=lambda t: -t.confidence):
            is_duplicate = False
            
            for existing in unique_tables:
                if self._tables_similar(table, existing):
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_tables.append(table)
        
        return unique_tables
    
    def _tables_similar(self, table1: ExtractedTable, table2: ExtractedTable, 
                       threshold: float = 0.8) -> bool:
        """
        Check if two tables are similar (likely duplicates).
        """
        # Compare dimensions
        if abs(len(table1.headers) - len(table2.headers)) > 2:
            return False
        
        if abs(len(table1.rows) - len(table2.rows)) > 2:
            return False
        
        # Compare content similarity
        similarity_score = 0.0
        comparisons = 0
        
        # Compare headers
        for i, (h1, h2) in enumerate(zip(table1.headers, table2.headers)):
            comparisons += 1
            if h1.lower().strip() == h2.lower().strip():
                similarity_score += 1.0
            elif self._text_similarity(h1, h2) > 0.7:
                similarity_score += 0.7
        
        # Compare first few rows
        for i in range(min(3, len(table1.rows), len(table2.rows))):
            for j in range(min(len(table1.rows[i]), len(table2.rows[i]))):
                comparisons += 1
                if table1.rows[i][j].lower().strip() == table2.rows[i][j].lower().strip():
                    similarity_score += 1.0
                elif self._text_similarity(table1.rows[i][j], table2.rows[i][j]) > 0.7:
                    similarity_score += 0.7
        
        if comparisons == 0:
            return False
        
        return (similarity_score / comparisons) >= threshold
    
    def _text_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate simple text similarity between two strings.
        """
        if not text1 or not text2:
            return 0.0
        
        text1 = text1.lower().strip()
        text2 = text2.lower().strip()
        
        if text1 == text2:
            return 1.0
        
        # Simple character-based similarity
        longer = text1 if len(text1) > len(text2) else text2
        shorter = text2 if len(text1) > len(text2) else text1
        
        if len(longer) == 0:
            return 1.0
        
        # Count matching characters
        matches = sum(1 for c in shorter if c in longer)
        return matches / len(longer)
    
    def normalize_table_data(self, table: ExtractedTable) -> ExtractedTable:
        """
        Normalize and clean table data.
        """
        # Clean headers
        normalized_headers = []
        for header in table.headers:
            clean_header = re.sub(r'\s+', ' ', header.strip())
            clean_header = re.sub(r'[^\w\s\-\(\)]', '', clean_header)
            normalized_headers.append(clean_header)
        
        # Clean rows
        normalized_rows = []
        for row in table.rows:
            clean_row = []
            for cell in row:
                clean_cell = re.sub(r'\s+', ' ', str(cell).strip())
                # Handle common formatting issues
                clean_cell = clean_cell.replace('Rs.', '₹').replace('Rs ', '₹')
                clean_cell = re.sub(r'₹\s*(\d)', r'₹\1', clean_cell)
                clean_row.append(clean_cell)
            
            # Skip completely empty rows
            if any(cell.strip() for cell in clean_row):
                normalized_rows.append(clean_row)
        
        return ExtractedTable(
            headers=normalized_headers,
            rows=normalized_rows,
            bbox=table.bbox,
            page_number=table.page_number,
            confidence=table.confidence,
            extraction_method=table.extraction_method,
            table_type=table.table_type,
            raw_data=table.raw_data
        )
    
    def extract_tables_from_document(self, file_path: str, 
                                   max_pages: Optional[int] = None) -> Dict[int, List[ExtractedTable]]:
        """
        Extract all tables from a PDF document.
        """
        all_tables = {}
        
        try:
            with pdfplumber.open(file_path) as pdf:
                total_pages = len(pdf.pages)
                pages_to_process = range(1, min(total_pages + 1, max_pages + 1) if max_pages else total_pages + 1)
                
                for page_num in pages_to_process:
                    logger.info(f"Extracting tables from page {page_num}")
                    tables = self.extract_tables_from_page(file_path, page_num)
                    
                    if tables:
                        # Normalize tables
                        normalized_tables = [self.normalize_table_data(table) for table in tables]
                        all_tables[page_num] = normalized_tables
                        
        except Exception as e:
            logger.error(f"Error extracting tables from document {file_path}: {e}")
        
        return all_tables


def extract_tables_from_pdf(file_path: str, config: Optional[Dict[str, Any]] = None) -> Dict[int, List[ExtractedTable]]:
    """
    Main function to extract tables from a PDF file.
    """
    config = config or {}
    max_pages = config.get('max_pages')
    
    extractor = TableExtractor()
    return extractor.extract_tables_from_document(file_path, max_pages)
