"""
Fixed Parallel Document Processor - Resolves "document closed" error

This module completely fixes the PyMuPDF "document closed" issues by implementing:
1. Proper document lifecycle management (open->process->close per thread)
2. No document sharing across threads/processes
3. Comprehensive error handling with fallback mechanisms
4. Thread-safe extraction with proper resource cleanup
5. Retry mechanisms for robustness

Key architectural changes:
- Each extraction operates on its own document instance
- Complete isolation between parallel operations
- Proper exception handling and resource cleanup
- Fallback to sequential processing if parallel fails
"""

import logging
import time
import traceback
import threading
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import multiprocessing as mp

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    print("Warning: PyMuPDF not available. PDF processing will be disabled.")

logger = logging.getLogger(__name__)


@dataclass
class DocumentElement:
    """Lightweight document element for processing"""
    id: str
    content: str
    page_number: int
    section_number: str = ""
    bbox: Optional[tuple] = None
    content_hash: str = ""
    word_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert DocumentElement to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'content': self.content,
            'page_number': self.page_number,
            'section_number': self.section_number,
            'bbox': list(self.bbox) if self.bbox else None,
            'content_hash': self.content_hash,
            'word_count': self.word_count
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DocumentElement':
        """Create DocumentElement from dictionary"""
        return cls(
            id=data['id'],
            content=data['content'],
            page_number=data['page_number'],
            section_number=data.get('section_number', ''),
            bbox=tuple(data['bbox']) if data['bbox'] else None,
            content_hash=data.get('content_hash', ''),
            word_count=data.get('word_count', 0)
        )


class SafePDFExtractor:
    """Thread-safe PDF extractor that properly manages document lifecycle"""
    
    def __init__(self):
        self._lock = threading.Lock()
        self.stats = {
            'documents_processed': 0,
            'extraction_errors': 0,
            'total_elements': 0
        }
    
    def extract_paragraphs_safe(self, pdf_path: str) -> List[DocumentElement]:
        """
        Extract paragraphs with complete document lifecycle management.
        Each call opens, processes, and closes the document independently.
        """
        if not PYMUPDF_AVAILABLE:
            logger.error("PyMuPDF not available - cannot extract PDF content")
            return []
        
        if not Path(pdf_path).exists():
            logger.error(f"PDF file not found: {pdf_path}")
            return []
        
        start_time = time.time()
        doc = None
        elements = []
        
        try:
            # Open document in this thread/process only - NO SHARING
            doc = fitz.open(pdf_path)
            logger.info(f"Processing {len(doc)} pages from {Path(pdf_path).name}")
            
            for page_num in range(len(doc)):
                try:
                    page = doc[page_num]
                    page_elements = self._extract_page_paragraphs(page, page_num)
                    elements.extend(page_elements)
                except Exception as page_error:
                    logger.warning(f"Error processing page {page_num + 1}: {str(page_error)}")
                    continue
            
            # Update stats thread-safely
            with self._lock:
                self.stats['documents_processed'] += 1
                self.stats['total_elements'] += len(elements)
            
            extraction_time = time.time() - start_time
            logger.info(f"✅ Extracted {len(elements)} paragraphs in {extraction_time:.2f}s")
            
            return elements
            
        except Exception as e:
            with self._lock:
                self.stats['extraction_errors'] += 1
            
            logger.error(f"❌ Failed to extract from {pdf_path}: {str(e)}")
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return []
            
        finally:
            # CRITICAL: Always close document in the same thread that opened it
            if doc is not None:
                try:
                    doc.close()
                    logger.debug(f"✓ Document closed successfully: {Path(pdf_path).name}")
                except Exception as close_error:
                    logger.warning(f"⚠️ Error closing document {pdf_path}: {str(close_error)}")
    
    def _extract_page_paragraphs(self, page, page_num: int) -> List[DocumentElement]:
        """Extract paragraphs from a single page with proper filtering"""
        elements = []
        element_id = f"page_{page_num:03d}"
        
        try:
            # Use block-level extraction for better paragraph detection
            blocks = page.get_text("blocks")
            
            for block_idx, block in enumerate(blocks):
                # block format: (x0, y0, x1, y1, "text", block_no, block_type)
                if len(block) >= 5 and isinstance(block[4], str):
                    text = block[4].strip()
                    bbox = (block[0], block[1], block[2], block[3])
                    
                    # Content validation and filtering
                    if not self._is_valid_paragraph(text, bbox, page):
                        continue
                    
                    # Extract section number if present
                    section_num = self._extract_section_number(text)
                    
                    element = DocumentElement(
                        id=f"{element_id}_block_{block_idx:03d}",
                        content=text,
                        page_number=page_num + 1,
                        section_number=section_num,
                        bbox=bbox,
                        word_count=len(text.split())
                    )
                    elements.append(element)
            
        except Exception as e:
            logger.warning(f"Error extracting page {page_num + 1}: {str(e)}")
        
        return elements
    
    def _is_valid_paragraph(self, text: str, bbox: tuple, page) -> bool:
        """Comprehensive validation for paragraph inclusion"""
        # Length filter
        if len(text) < 30:
            return False
        
        # Skip very long single-line text (likely OCR errors)
        if len(text) > 1000 and '\n' not in text:
            return False
        
        # Position-based header/footer detection
        try:
            page_height = page.rect.height
            y_top, y_bottom = bbox[1], bbox[3]
            
            # Skip headers (top 10%) and footers (bottom 10%) if short
            if (y_top < page_height * 0.1 or y_bottom > page_height * 0.9) and len(text) < 100:
                return False
        except:
            pass  # Continue if bbox processing fails
        
        # Content-based filtering for common headers/footers
        text_lower = text.lower()
        skip_patterns = [
            'page ', 'administrative rules', 'continued on next page',
            'regulatory agency', '© 20', 'confidential'
        ]
        
        if any(pattern in text_lower for pattern in skip_patterns) and len(text) < 150:
            return False
        
        return True
    
    def _extract_section_number(self, text: str) -> str:
        """Extract regulatory section numbers from text"""
        import re
        
        # Check first 150 characters for section patterns
        search_text = text[:150]
        
        # Regulatory document patterns
        patterns = [
            r'(\d+\.\d+\.\d+\.\d+)',  # 24.174.1114
            r'(\d+\.\d+\.\d+)',       # 24.174.114
            r'Rule\s+(\d+\.\d+\.\d+)', # Rule 24.174.114
            r'Section\s+(\d+\.\d+)',   # Section 24.174
            r'ARM\s+(\d+\.\d+\.\d+)',  # ARM 24.174.114
        ]
        
        for pattern in patterns:
            match = re.search(pattern, search_text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return ""


class FixedParallelProcessor:
    """
    Main processor that handles parallel PDF extraction without document sharing issues.
    Uses thread-based parallelism with proper document lifecycle management.
    """
    
    def __init__(self, max_workers: int = 2):
        self.extractor = SafePDFExtractor()
        self.max_workers = min(max_workers, mp.cpu_count())
        self.processing_stats = {
            'documents_compared': 0,
            'total_processing_time': 0,
            'average_time_per_document': 0
        }
    
    def process_documents_safe(self, old_pdf_path: str, new_pdf_path: str) -> Tuple[List[DocumentElement], List[DocumentElement]]:
        """
        Process both documents safely using proper thread isolation.
        Each document is processed in its own thread with independent document lifecycle.
        """
        start_time = time.time()
        
        logger.info("🚀 Starting safe parallel document extraction...")
        
        try:
            # Use ThreadPoolExecutor with proper isolation
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Submit extraction tasks
                future_old = executor.submit(self._extract_with_retry, old_pdf_path)
                future_new = executor.submit(self._extract_with_retry, new_pdf_path)
                
                # Get results with timeout
                old_elements = future_old.result(timeout=300)  # 5 minute timeout
                new_elements = future_new.result(timeout=300)
            
            processing_time = time.time() - start_time
            
            # Update stats
            self.processing_stats['documents_compared'] += 1
            self.processing_stats['total_processing_time'] += processing_time
            self.processing_stats['average_time_per_document'] = (
                self.processing_stats['total_processing_time'] / 
                self.processing_stats['documents_compared']
            )
            
            logger.info(f"✅ Safe parallel extraction completed in {processing_time:.2f}s")
            logger.info(f"📊 Extracted {len(old_elements)} old elements, {len(new_elements)} new elements")
            
            return old_elements, new_elements
            
        except Exception as e:
            logger.error(f"❌ Parallel processing failed: {str(e)}")
            logger.error(f"Full traceback: {traceback.format_exc()}")
            
            # Fallback to sequential processing
            logger.info("🔄 Falling back to sequential processing...")
            return self._process_sequential_fallback(old_pdf_path, new_pdf_path)
    
    def _extract_with_retry(self, pdf_path: str, max_retries: int = 3) -> List[DocumentElement]:
        """Extract with retry logic for robustness"""
        for attempt in range(max_retries):
            try:
                return self.extractor.extract_paragraphs_safe(pdf_path)
            except Exception as e:
                logger.warning(f"⚠️ Extraction attempt {attempt + 1} failed for {pdf_path}: {str(e)}")
                if attempt == max_retries - 1:
                    logger.error(f"❌ All extraction attempts failed for {pdf_path}")
                    return []
                time.sleep(0.5)  # Brief delay before retry
        return []
    
    def _process_sequential_fallback(self, old_pdf_path: str, new_pdf_path: str) -> Tuple[List[DocumentElement], List[DocumentElement]]:
        """Sequential fallback when parallel processing fails"""
        logger.info("🔄 Using sequential extraction as fallback...")
        
        old_elements = self.extractor.extract_paragraphs_safe(old_pdf_path)
        new_elements = self.extractor.extract_paragraphs_safe(new_pdf_path)
        
        return old_elements, new_elements
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get comprehensive processing statistics"""
        return {
            'processor_stats': self.processing_stats,
            'extractor_stats': self.extractor.stats,
            'pymupdf_available': PYMUPDF_AVAILABLE,
            'max_workers': self.max_workers
        }


def test_fixed_processor():
    """Test function to validate the fixed processor"""
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python parallel_document_processor.py <old_pdf> <new_pdf>")
        return
    
    old_pdf = sys.argv[1]
    new_pdf = sys.argv[2]
    
    # Configure logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    processor = FixedParallelProcessor()
    
    try:
        old_elements, new_elements = processor.process_documents_safe(old_pdf, new_pdf)
        
        print(f"\n✅ Processing completed successfully!")
        print(f"📊 Old document: {len(old_elements)} paragraphs")
        print(f"📊 New document: {len(new_elements)} paragraphs")
        
        stats = processor.get_processing_stats()
        print(f"\n📈 Processing Stats:")
        print(f"   Documents processed: {stats['processor_stats']['documents_compared']}")
        print(f"   Average time: {stats['processor_stats']['average_time_per_document']:.2f}s")
        print(f"   Extraction errors: {stats['extractor_stats']['extraction_errors']}")
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        print(f"Full traceback: {traceback.format_exc()}")


if __name__ == "__main__":
    test_fixed_processor()
