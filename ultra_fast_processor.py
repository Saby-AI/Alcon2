"""
Ultra-Fast Document Processor
=============================
Implements all advanced optimizations from the performance guide:
- Batch AI analysis (10+ changes per call)
- Hash-based change detection (O(1) lookup)
- Parallel PDF extraction
- Persistent embedding cache
- Section-aware comparison
- Paragraph-level extraction (not sentence)

Expected Performance: 30-60 seconds for 130-page documents
"""

import asyncio
import hashlib
import json
import logging
import pickle
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Tuple, Set, Optional
import fitz  # PyMuPDF
import openai
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# Import the fixed processor to avoid document closed issues
try:
    from parallel_document_processor import FixedParallelProcessor, SafePDFExtractor
    FIXED_PROCESSOR_AVAILABLE = True
    logger = logging.getLogger(__name__)
    logger.info("Using fixed parallel processor to prevent document closed errors")
except ImportError:
    FIXED_PROCESSOR_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("Fixed parallel processor not available, using fallback implementation")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EmbeddingCache:
    """Persistent disk cache for embeddings"""
    
    def __init__(self, cache_dir=".cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.cache_file = self.cache_dir / "embeddings_cache.pkl"
        self.cache = self._load_cache()
    
    def _load_cache(self) -> Dict[str, np.ndarray]:
        """Load cache from disk"""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'rb') as f:
                    cache = pickle.load(f)
                logger.info(f"Loaded {len(cache)} cached embeddings")
                return cache
            except Exception as e:
                logger.warning(f"Failed to load cache: {e}")
        return {}
    
    def save_cache(self):
        """Save cache to disk"""
        try:
            with open(self.cache_file, 'wb') as f:
                pickle.dump(self.cache, f)
            logger.info(f"Saved {len(self.cache)} embeddings to cache")
        except Exception as e:
            logger.warning(f"Failed to save cache: {e}")
    
    def get(self, text_hash: str) -> Optional[np.ndarray]:
        """Get embedding from cache"""
        return self.cache.get(text_hash)
    
    def set(self, text_hash: str, embedding: np.ndarray):
        """Set embedding in cache"""
        self.cache[text_hash] = embedding

class DocumentElement:
    """Represents a paragraph-level document element with enhanced metadata"""
    
    def __init__(self, content: str, page_num: int, bbox: Tuple[float, float, float, float], 
                 element_type: str = "paragraph"):
        self.content = content.strip()
        self.page_num = page_num
        self.bbox = bbox
        self.element_type = element_type
        self.section = self._detect_section()
        # Use normalized content for hash to avoid false positives
        normalized = self._normalize_content()
        self.content_hash = hashlib.md5(normalized.encode()).hexdigest()
        self.normalized_content = normalized
        self.embedding = None
    
    def to_dict(self) -> Dict:
        """Convert DocumentElement to dictionary for JSON serialization"""
        return {
            'content': self.content,
            'page_num': self.page_num,
            'bbox': list(self.bbox) if self.bbox else None,
            'element_type': self.element_type,
            'section': self.section,
            'content_hash': self.content_hash,
            'normalized_content': self.normalized_content
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'DocumentElement':
        """Create DocumentElement from dictionary"""
        element = cls(
            content=data['content'],
            page_num=data['page_num'],
            bbox=tuple(data['bbox']) if data['bbox'] else None,
            element_type=data.get('element_type', 'paragraph')
        )
        return element
    
    def _normalize_content(self) -> str:
        """Normalize content for better matching"""
        import re
        # Remove extra whitespace and normalize case
        normalized = re.sub(r'\s+', ' ', self.content.lower())
        # Remove special characters but keep alphanumeric and basic punctuation
        normalized = re.sub(r'[^\w\s.,;:!?()-]', '', normalized)
        # Normalize common regulatory patterns
        normalized = re.sub(r'rule\s+', 'rule ', normalized)
        normalized = re.sub(r'section\s+', 'section ', normalized)
        normalized = re.sub(r'chapter\s+', 'chapter ', normalized)
        # Remove redundant spaces and trim
        normalized = re.sub(r'\s+', ' ', normalized)
        return normalized.strip()
    
    def _detect_section(self) -> str:
        """Detect document section based on content patterns"""
        content_lower = self.content.lower()
        
        # Header patterns
        if any(pattern in content_lower for pattern in 
               ['chapter', 'section', 'article', 'part ', 'title']):
            return "header"
        
        # Table/list patterns
        if any(pattern in self.content for pattern in 
               ['\t', '  •', '  -', '1.', '2.', 'a)', 'b)']):
            return "list"
        
        # Footer patterns
        if any(pattern in content_lower for pattern in 
               ['page', 'copyright', '©', 'all rights reserved']):
            return "footer"
        
        return "body"

class UltraFastProcessor:
    """Ultra-fast document processor with all optimizations"""
    
    def __init__(self, openai_api_key: str = None, enable_ai_analysis: bool = True,
                 enable_semantic: bool = True, batch_size: int = 10):
        self.openai_api_key = openai_api_key
        self.enable_ai_analysis = enable_ai_analysis
        self.enable_semantic = enable_semantic
        self.batch_size = batch_size
        
        # Use fixed processor if available to prevent document closed errors
        if FIXED_PROCESSOR_AVAILABLE:
            self.fixed_processor = FixedParallelProcessor()
            self.use_fixed_extraction = True
            logger.info("✅ Using fixed parallel processor for document extraction")
        else:
            self.use_fixed_extraction = False
            logger.warning("⚠️ Using fallback extraction method")
        
        # Lazy loading of expensive models
        self._embedder = None
        self._embedding_cache = EmbeddingCache()
        
        # Performance tracking
        self.stats = {
            'extraction_time': 0,
            'change_detection_time': 0,
            'ai_analysis_time': 0,
            'total_elements': 0,
            'api_calls': 0
        }
    
    @property
    def embedder(self) -> SentenceTransformer:
        """Lazy-load sentence transformer model"""
        if self._embedder is None:
            logger.info("Loading SentenceTransformer model...")
            start_time = time.time()
            self._embedder = SentenceTransformer('all-MiniLM-L6-v2')
            load_time = time.time() - start_time
            logger.info(f"Model loaded in {load_time:.2f}s")
        return self._embedder
    
    def extract_paragraphs_parallel(self, pdf_path: str) -> List[DocumentElement]:
        """Extract paragraphs with optimized block-level extraction"""
        start_time = time.time()
        
        doc = None
        elements = []
        
        try:
            doc = fitz.open(pdf_path)
        
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Use block-level extraction (faster than line/span level)
                blocks = page.get_text("dict")["blocks"]
                
                for block in blocks:
                    if "lines" not in block:  # Skip image blocks
                        continue
                    
                    # Combine all lines in block into paragraph
                    paragraph_text = ""
                    bbox = block["bbox"]
                    
                    for line in block["lines"]:
                        line_text = ""
                        for span in line["spans"]:
                            line_text += span["text"]
                        paragraph_text += line_text + " "
                    
                    paragraph_text = paragraph_text.strip()
                    
                    # Filter out short fragments and headers/footers
                    if len(paragraph_text) < 30:  # Skip short blocks
                        continue
                    
                    # Skip likely headers/footers based on position
                    page_height = page.rect.height
                    if bbox[1] < page_height * 0.1 or bbox[3] > page_height * 0.9:
                        if len(paragraph_text) < 100:  # Only skip short header/footer text
                            continue
                    
                    elements.append(DocumentElement(
                        content=paragraph_text,
                        page_num=page_num + 1,
                        bbox=bbox
                    ))
            
            extraction_time = time.time() - start_time
            self.stats['extraction_time'] += extraction_time
            
            logger.info(f"Extracted {len(elements)} paragraphs from {len(doc)} pages")
            return elements
            
        except Exception as e:
            logger.error(f"Error extracting paragraphs from {pdf_path}: {str(e)}")
            return []
        
        finally:
            if doc is not None:
                try:
                    doc.close()
                except Exception as e:
                    logger.warning(f"Error closing document: {str(e)}")
    
    def extract_documents_parallel(self, old_path: str, new_path: str) -> Tuple[List[DocumentElement], List[DocumentElement]]:
        """Extract both documents using the best available method"""
        start_time = time.time()
        
        if self.use_fixed_extraction:
            # Use the fixed processor to avoid document closed errors
            logger.info("🚀 Using fixed parallel extraction...")
            old_elements, new_elements = self.fixed_processor.process_documents_safe(old_path, new_path)
            
            # Convert to compatible format if needed
            old_elements = [self._convert_to_document_element(elem, idx) for idx, elem in enumerate(old_elements)]
            new_elements = [self._convert_to_document_element(elem, idx) for idx, elem in enumerate(new_elements)]
        else:
            # Fallback to sequential extraction to avoid document sharing issues
            logger.info("🔄 Using sequential extraction fallback...")
            old_elements = self.extract_paragraphs_parallel(old_path)
            new_elements = self.extract_paragraphs_parallel(new_path)
        
        total_time = time.time() - start_time
        logger.info(f"✅ Document extraction completed in {total_time:.2f}s")
        
        return old_elements, new_elements
    
    def _convert_to_document_element(self, elem, idx: int) -> 'DocumentElement':
        """Convert fixed processor element to UltraFastProcessor format"""
        if hasattr(elem, 'content') and hasattr(elem, 'page_number'):
            # Convert from fixed processor format
            return DocumentElement(
                content=elem.content,
                page_num=elem.page_number,  # Convert page_number to page_num
                bbox=getattr(elem, 'bbox', None)
            )
        elif hasattr(elem, 'content') and hasattr(elem, 'page_num'):
            # Already in correct format
            return elem
        else:
            # Create compatible element from dict
            return DocumentElement(
                content=elem.get('content', ''),
                page_num=elem.get('page_number', elem.get('page_num', 1)),
                bbox=elem.get('bbox', None)
            )
    
    def hash_based_change_detection(self, old_elements: List[DocumentElement], 
                                   new_elements: List[DocumentElement]) -> Dict:
        """O(1) hash-based change detection"""
        start_time = time.time()
        
        # Create hash mappings for O(1) lookup
        old_by_hash = {elem.content_hash: elem for elem in old_elements}
        new_by_hash = {elem.content_hash: elem for elem in new_elements}
        
        old_hashes = set(old_by_hash.keys())
        new_hashes = set(new_by_hash.keys())
        
        # Instant set operations
        unchanged_hashes = old_hashes & new_hashes
        added_hashes = new_hashes - old_hashes
        removed_hashes = old_hashes - new_hashes
        
        # Build changes
        changes = {
            'unchanged': [old_by_hash[h] for h in unchanged_hashes],
            'added': [new_by_hash[h] for h in added_hashes],
            'removed': [old_by_hash[h] for h in removed_hashes],
            'modified': []
        }
        
        # For remaining elements, use fast similarity for potential modifications
        if self.enable_semantic:
            # First, deduplicate regulatory rules that appear in both documents
            changes = self._deduplicate_regulatory_rules(changes)
            
            changes['modified'] = self._detect_modifications_semantic(
                changes['removed'], changes['added']
            )
            
            # Remove modified elements from added/removed
            modified_old = {m['old_element'].content_hash for m in changes['modified']}
            modified_new = {m['new_element'].content_hash for m in changes['modified']}
            
            changes['removed'] = [e for e in changes['removed'] if e.content_hash not in modified_old]
            changes['added'] = [e for e in changes['added'] if e.content_hash not in modified_new]
        
        detection_time = time.time() - start_time
        self.stats['change_detection_time'] = detection_time
        
        total_changes = len(changes['added']) + len(changes['removed']) + len(changes['modified'])
        logger.info(f"Detected {total_changes} changes: {len(changes['added'])} added, "
                   f"{len(changes['removed'])} removed, {len(changes['modified'])} modified")
        
        return changes
    
    def _deduplicate_regulatory_rules(self, changes: Dict) -> Dict:
        """Remove false positives where same regulatory rule appears as both added and removed"""
        import re
        
        # Extract rule patterns from removed and added elements
        removed_rules = {}
        added_rules = {}
        
        # Pattern to match regulatory rules like "24.174.303", "Rule 24.174.201", etc.
        # Enhanced to catch "Rules X and Y reserved" patterns
        rule_pattern = re.compile(r'(?:rules?\s+)?(\d+\.\d+\.\d+)(?:\s+(?:and|&)\s+(\d+\.\d+\.\d+))?', re.IGNORECASE)
        
        # Map rules to elements
        for elem in changes['removed']:
            matches = rule_pattern.findall(elem.content)
            for match in matches:
                # Handle both single and double rule patterns
                if isinstance(match, tuple):
                    rule_nums = [r for r in match if r]  # Filter out empty groups
                else:
                    rule_nums = [match]
                
                for rule_num in rule_nums:
                    if rule_num not in removed_rules:
                        removed_rules[rule_num] = []
                    removed_rules[rule_num].append(elem)
        
        for elem in changes['added']:
            matches = rule_pattern.findall(elem.content)
            for match in matches:
                # Handle both single and double rule patterns
                if isinstance(match, tuple):
                    rule_nums = [r for r in match if r]  # Filter out empty groups
                else:
                    rule_nums = [match]
                
                for rule_num in rule_nums:
                    if rule_num not in added_rules:
                        added_rules[rule_num] = []
                    added_rules[rule_num].append(elem)
        
        # Find rules that appear in both (potential false positives)
        common_rules = set(removed_rules.keys()) & set(added_rules.keys())
        
        logger.info(f"Found {len(common_rules)} common rules for potential deduplication")
        
        # For each common rule, check if they're substantially the same
        elements_to_remove_from_removed = []
        elements_to_remove_from_added = []
        
        for rule_num in common_rules:
            removed_elements = removed_rules[rule_num]
            added_elements = added_rules[rule_num]
            
            # Enhanced logic: handle multiple instances per rule with comprehensive matching
            for removed_elem in removed_elements:
                best_match = None
                best_similarity = 0
                
                # Find the best matching added element for this removed element
                for added_elem in added_elements:
                    if added_elem in elements_to_remove_from_added:
                        continue  # Already matched
                    
                    # Check if they're substantially similar
                    is_similar = self._elements_substantially_similar(removed_elem, added_elem)
                    
                    if is_similar:
                        # Calculate actual similarity score for tie-breaking
                        from difflib import SequenceMatcher
                        similarity = SequenceMatcher(None, removed_elem.normalized_content, added_elem.normalized_content).ratio()
                        if similarity > best_similarity:
                            best_match = added_elem
                            best_similarity = similarity
                
                # If we found a good match, mark both for removal
                if best_match and removed_elem not in elements_to_remove_from_removed:
                    elements_to_remove_from_removed.append(removed_elem)
                    elements_to_remove_from_added.append(best_match)
                    logger.info(f"Deduplicating false positive: Rule {rule_num} (similarity: {best_similarity:.2f})")
        
        # Remove the false positives
        changes['removed'] = [e for e in changes['removed'] if e not in elements_to_remove_from_removed]
        changes['added'] = [e for e in changes['added'] if e not in elements_to_remove_from_added]
        
        total_removed = len(elements_to_remove_from_removed) + len(elements_to_remove_from_added)
        if total_removed > 0:
            logger.info(f"Removed {total_removed} false positive regulatory rule changes")
        
        return changes
    
    def _elements_substantially_similar(self, elem1: DocumentElement, elem2: DocumentElement, 
                                      threshold: float = 0.8) -> bool:
        """Check if two elements are substantially similar (to avoid false positives)"""
        # Compare normalized content
        norm1 = elem1.normalized_content
        norm2 = elem2.normalized_content
        
        # If normalized content is identical, they're the same
        if norm1 == norm2:
            return True
        
        # Extract rule numbers from both elements
        import re
        rule_pattern = re.compile(r'(\d+\.\d+\.\d+)', re.IGNORECASE)
        rules1 = rule_pattern.findall(norm1)
        rules2 = rule_pattern.findall(norm2)
        
        # If both contain the same rule number, they're likely the same rule
        if rules1 and rules2:
            common_rules = set(rules1) & set(rules2)
            if common_rules:
                # Same rule number found - now check content similarity more aggressively
                
                # For rules with status markers, be very permissive
                status_markers = ['repealed', 'reserved', 'amended', 'revised', 'effective', 'superseded', 'transferred']
                has_status1 = any(status.lower() in norm1.lower() for status in status_markers)
                has_status2 = any(status.lower() in norm2.lower() for status in status_markers)
                
                if has_status1 or has_status2:
                    # If either has a status marker and they share a rule number, likely same rule
                    return True
                
                # For regular rules with same number, check content similarity with lower threshold
                from difflib import SequenceMatcher
                similarity = SequenceMatcher(None, norm1, norm2).ratio()
                if similarity >= 0.6:  # Lower threshold for same rule numbers
                    return True
                
                # Check if one is a header/title version of the other
                if self._is_regulatory_header_match(norm1, norm2):
                    return True
        
        # Special case: Check if one is a header/title and the other is the full section
        # Common in regulatory documents where titles appear separately from content
        if self._is_regulatory_header_match(norm1, norm2):
            return True
        
        # For shorter content, be more strict but allow regulatory rule matches
        if len(norm1) < 50 or len(norm2) < 50:
            # Check if they share rule numbers (already done above)
            if rules1 and rules2 and (set(rules1) & set(rules2)):
                return True
            # Allow header-to-content matches for regulatory rules
            if any(word in norm1.lower() and word in norm2.lower() 
                   for word in ['rule', 'section', 'chapter', 'schedule']):
                return len(set(norm1.split()) & set(norm2.split())) >= 3
            return False
        
        # Use similarity check for longer content without rule numbers
        from difflib import SequenceMatcher
        similarity = SequenceMatcher(None, norm1, norm2).ratio()
        return similarity >= threshold
    
    def _is_regulatory_header_match(self, norm1: str, norm2: str) -> bool:
        """Check if one element is a regulatory header and the other is the full section"""
        import re
        
        # Pattern for regulatory rule numbers
        rule_pattern = re.compile(r'(\d+\.\d+\.\d+)')
        
        # Find rule numbers in both
        rules1 = rule_pattern.findall(norm1)
        rules2 = rule_pattern.findall(norm2)
        
        # Must have the same rule number
        if not (rules1 and rules2 and rules1[0] == rules2[0]):
            return False
        
        # Special handling for "reserved" rules - they're often identical with same rule number
        if 'reserved' in norm1.lower() and 'reserved' in norm2.lower():
            return True
        
        # Check if one is substantially shorter (likely a header)
        len1, len2 = len(norm1), len(norm2)
        if min(len1, len2) == 0:
            return False
        
        ratio = min(len1, len2) / max(len1, len2)
        
        # If one is much shorter and contains the same key terms, it's likely a header
        if ratio < 0.3:
            shorter = norm1 if len1 < len2 else norm2
            longer = norm2 if len1 < len2 else norm1
            
            # Check if the shorter one's key terms appear in the longer one
            shorter_words = set(shorter.split())
            longer_words = set(longer.split())
            
            # Remove common words
            common_words = {'the', 'and', 'or', 'of', 'to', 'a', 'an', 'in', 'on', 'at', 'by', 'for'}
            shorter_words -= common_words
            longer_words -= common_words
            
            # If most key words from shorter appear in longer, it's likely a header match
            if shorter_words and len(shorter_words & longer_words) / len(shorter_words) >= 0.7:
                return True
        
        return False
    
    def _detect_modifications_semantic(self, removed_elements: List[DocumentElement],
                                     added_elements: List[DocumentElement]) -> List[Dict]:
        """Fast semantic modification detection with caching"""
        if not removed_elements or not added_elements:
            return []
        
        modifications = []
        
        # Section-aware comparison (only compare within same sections)
        removed_by_section = {}
        added_by_section = {}
        
        for elem in removed_elements:
            section = elem.section
            if section not in removed_by_section:
                removed_by_section[section] = []
            removed_by_section[section].append(elem)
        
        for elem in added_elements:
            section = elem.section
            if section not in added_by_section:
                added_by_section[section] = []
            added_by_section[section].append(elem)
        
        # Compare only within sections
        for section in removed_by_section:
            if section in added_by_section:
                section_modifications = self._compare_elements_cached(
                    removed_by_section[section],
                    added_by_section[section]
                )
                modifications.extend(section_modifications)
        
        return modifications
    
    def _compare_elements_cached(self, old_elements: List[DocumentElement],
                                new_elements: List[DocumentElement],
                                threshold: float = 0.85) -> List[Dict]:
        """Fast comparison using cached embeddings"""
        modifications = []
        
        # Get embeddings for all elements (with caching)
        old_embeddings = self._get_cached_embeddings(old_elements)
        new_embeddings = self._get_cached_embeddings(new_elements)
        
        if old_embeddings.size == 0 or new_embeddings.size == 0:
            return modifications
        
        # Fast cosine similarity computation
        similarity_matrix = cosine_similarity(old_embeddings, new_embeddings)
        
        # Find best matches above threshold
        used_new_indices = set()
        
        for old_idx, old_elem in enumerate(old_elements):
            best_new_idx = np.argmax(similarity_matrix[old_idx])
            best_similarity = similarity_matrix[old_idx][best_new_idx]
            
            if best_similarity >= threshold and best_new_idx not in used_new_indices:
                used_new_indices.add(best_new_idx)
                
                modifications.append({
                    'old_element': old_elem,
                    'new_element': new_elements[best_new_idx],
                    'similarity': float(best_similarity)
                })
        
        return modifications
    
    def _get_cached_embeddings(self, elements: List[DocumentElement]) -> np.ndarray:
        """Get embeddings with disk caching"""
        embeddings = []
        texts_to_embed = []
        indices_to_embed = []
        
        for i, elem in enumerate(elements):
            cached_embedding = self._embedding_cache.get(elem.content_hash)
            if cached_embedding is not None:
                embeddings.append(cached_embedding)
            else:
                embeddings.append(None)
                texts_to_embed.append(elem.normalized_content)
                indices_to_embed.append(i)
        
        # Batch embed missing embeddings
        if texts_to_embed:
            logger.info(f"Computing {len(texts_to_embed)} new embeddings")
            new_embeddings = self.embedder.encode(texts_to_embed, convert_to_numpy=True)
            
            # Cache new embeddings
            for i, embedding in enumerate(new_embeddings):
                elem_idx = indices_to_embed[i]
                elem = elements[elem_idx]
                embeddings[elem_idx] = embedding
                self._embedding_cache.set(elem.content_hash, embedding)
            
            # Save cache to disk
            self._embedding_cache.save_cache()
        
        return np.array([emb for emb in embeddings if emb is not None])
    
    async def batch_ai_analysis(self, changes: Dict) -> Dict:
        """Batch AI analysis with async processing"""
        if not self.enable_ai_analysis or not self.openai_api_key:
            return {'ai_analysis': 'disabled'}
        
        start_time = time.time()
        
        # Prepare changes for batch analysis
        all_changes = []
        
        # Process ALL changes for comprehensive AI analysis
        for change in changes['added']:  # All additions
            all_changes.append({
                'type': 'added',
                'content': change.content[:500],  # Truncate for API efficiency
                'page': change.page_num
            })
        
        for change in changes['removed']:  # All removals
            all_changes.append({
                'type': 'removed',
                'content': change.content[:500],
                'page': change.page_num
            })
        
        for change in changes['modified']:  # All modifications
            all_changes.append({
                'type': 'modified',
                'old_content': change['old_element'].content[:300],
                'new_content': change['new_element'].content[:300],
                'page': change['new_element'].page_num
            })
        
        # Process in batches
        analyses = []
        batch_tasks = []
        
        for i in range(0, len(all_changes), self.batch_size):
            batch = all_changes[i:i + self.batch_size]
            task = self._analyze_batch_async(batch, i // self.batch_size + 1)
            batch_tasks.append(task)
        
        # Process all batches concurrently
        batch_results = await asyncio.gather(*batch_tasks)
        
        # Combine results
        for batch_result in batch_results:
            analyses.extend(batch_result)
        
        analysis_time = time.time() - start_time
        self.stats['ai_analysis_time'] = analysis_time
        self.stats['api_calls'] = len(batch_tasks)
        
        logger.info(f"AI analysis completed in {analysis_time:.2f}s with {len(batch_tasks)} API calls")
        
        return {
            'ai_analysis': analyses,
            'summary': {
                'total_analyzed': len(all_changes),
                'batches_processed': len(batch_tasks),
                'processing_time': analysis_time
            }
        }
    
    async def _analyze_batch_async(self, batch_changes: List[Dict], batch_num: int) -> List[Dict]:
        """Analyze a batch of changes asynchronously"""
        try:
            client = openai.AsyncOpenAI(api_key=self.openai_api_key)
            
            # Create batch prompt
            prompt = f"""Analyze the following {len(batch_changes)} document changes and provide a concise summary:

Changes:
"""
            for i, change in enumerate(batch_changes, 1):
                if change['type'] == 'modified':
                    prompt += f"{i}. MODIFIED (Page {change['page']}): '{change['old_content'][:200]}...' → '{change['new_content'][:200]}...'\n"
                else:
                    prompt += f"{i}. {change['type'].upper()} (Page {change['page']}): '{change['content'][:200]}...'\n"
            
            prompt += """
Provide analysis in this JSON format:
{
    "critical_changes": [list of most important change indices],
    "impact_level": "high|medium|low",
    "summary": "brief description of overall changes",
    "recommendations": ["action 1", "action 2"]
}"""
            
            response = await client.chat.completions.create(
                model="gpt-3.5-turbo",  # Faster and cheaper than GPT-4
                messages=[
                    {"role": "system", "content": "You are a document analysis expert. Provide concise, actionable analysis."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.3
            )
            
            analysis = response.choices[0].message.content
            
            # Try to parse JSON, fallback to text
            try:
                analysis_data = json.loads(analysis)
                # Ensure we have the expected structure
                if not isinstance(analysis_data, dict):
                    analysis_data = {"summary": str(analysis_data), "impact_level": "low", "recommendations": []}
            except:
                # Clean up the raw response for better display
                clean_analysis = analysis.strip()
                if clean_analysis.startswith('{') and clean_analysis.endswith('}'):
                    # It looks like JSON but failed to parse, provide a cleaner fallback
                    clean_analysis = "AI analysis format error - please check response structure"
                
                analysis_data = {
                    "summary": clean_analysis, 
                    "impact_level": "low",
                    "recommendations": [],
                    "batch_num": batch_num
                }
            
            analysis_data['batch_num'] = batch_num
            analysis_data['changes_count'] = len(batch_changes)
            
            return [analysis_data]
            
        except Exception as e:
            logger.error(f"Batch {batch_num} analysis failed: {e}")
            return [{
                "error": str(e),
                "batch_num": batch_num,
                "changes_count": len(batch_changes)
            }]
    
    async def process_documents(self, old_pdf_path: str, new_pdf_path: str) -> Dict:
        """Main processing pipeline with all optimizations"""
        start_time = time.time()
        session_id = f"ultra_{int(start_time)}"
        
        logger.info(f"Starting ultra-fast processing - Session: {session_id}")
        
        try:
            # Step 1: Parallel document extraction
            logger.info("Extracting documents in parallel...")
            old_elements, new_elements = self.extract_documents_parallel(old_pdf_path, new_pdf_path)
            
            self.stats['total_elements'] = len(old_elements) + len(new_elements)
            
            # Step 2: Hash-based change detection
            logger.info("Detecting changes with hash-based algorithm...")
            changes = self.hash_based_change_detection(old_elements, new_elements)
            
            # Step 3: Batch AI analysis
            logger.info("Running batch AI analysis...")
            ai_results = await self.batch_ai_analysis(changes)
            
            # Compile results
            total_time = time.time() - start_time
            
            results = {
                'session_id': session_id,
                'status': 'success',
                'processing_time': total_time,
                'statistics': {
                    'old_pages': max([e.page_num for e in old_elements]) if old_elements else 0,
                    'new_pages': max([e.page_num for e in new_elements]) if new_elements else 0,
                    'total_elements': self.stats['total_elements'],
                    'changes_detected': {
                        'added': len(changes['added']),
                        'removed': len(changes['removed']),
                        'modified': len(changes['modified']),
                        'unchanged': len(changes['unchanged'])
                    },
                    'performance': {
                        'extraction_time': self.stats['extraction_time'],
                        'change_detection_time': self.stats['change_detection_time'],
                        'ai_analysis_time': self.stats['ai_analysis_time'],
                        'api_calls': self.stats['api_calls']
                    }
                },
                'changes': changes,
                'ai_analysis': ai_results
            }
            
            # Save results
            output_dir = Path("OUTPUT")
            output_dir.mkdir(exist_ok=True)
            output_file = output_dir / f"ultra_analysis_{session_id}.json"
            
            # Convert elements to serializable format
            serializable_results = self._make_serializable(results)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(serializable_results, f, indent=2, ensure_ascii=False)
            
            logger.info(f"✅ Ultra-fast processing completed in {total_time:.2f}s")
            logger.info(f"Report saved: {output_file}")
            
            return results
            
        except Exception as e:
            logger.error(f"Processing failed: {e}")
            return {
                'session_id': session_id,
                'status': 'error',
                'error': str(e),
                'processing_time': time.time() - start_time
            }
    
    def _make_serializable(self, obj):
        """Convert objects to JSON-serializable format"""
        # Handle both DocumentElement classes
        if hasattr(obj, '__class__') and 'DocumentElement' in obj.__class__.__name__:
            if hasattr(obj, 'to_dict'):
                # Use the to_dict method if available
                element_dict = obj.to_dict()
            else:
                # Fallback for older DocumentElement format
                element_dict = {
                    'content': getattr(obj, 'content', ''),
                    'page_num': getattr(obj, 'page_num', getattr(obj, 'page_number', 0)),
                    'section': getattr(obj, 'section', getattr(obj, 'section_number', '')),
                    'element_type': getattr(obj, 'element_type', 'paragraph'),
                    'bbox': getattr(obj, 'bbox', None),
                    'content_hash': getattr(obj, 'content_hash', '')
                }
            # Truncate content for readability in reports
            if 'content' in element_dict and len(element_dict['content']) > 500:
                element_dict['content'] = element_dict['content'][:500] + '...'
            return element_dict
        elif isinstance(obj, dict):
            # Handle special cases where values might contain DocumentElements
            serialized_dict = {}
            for key, value in obj.items():
                serialized_dict[key] = self._make_serializable(value)
            return serialized_dict
        elif isinstance(obj, list):
            return [self._make_serializable(item) for item in obj]
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif hasattr(obj, 'to_dict'):
            # Handle any object with to_dict method
            return obj.to_dict()
        else:
            # Try to convert to string for unknown types
            try:
                json.dumps(obj)  # Test if it's already serializable
                return obj
            except (TypeError, ValueError):
                return str(obj)

async def main():
    """Test the ultra-fast processor"""
    # Set up API key (replace with your key)
    api_key = "your-openai-api-key"  # Replace with actual key
    
    processor = UltraFastProcessor(
        openai_api_key=api_key,
        enable_ai_analysis=True,
        enable_semantic=True,
        batch_size=15  # Larger batches for fewer API calls
    )
    
    # Dynamically find available PDF files
    from pathlib import Path
    input_dir = Path('INPUT')
    pdf_files = sorted(list(input_dir.glob('*.pdf')))
    
    if len(pdf_files) >= 2:
        old_pdf = str(pdf_files[0])
        new_pdf = str(pdf_files[1])
        print(f"Using files: {old_pdf} vs {new_pdf}")
    else:
        print(f"Need at least 2 PDF files in INPUT/. Found: {len(pdf_files)} files")
        return
    
    results = await processor.process_documents(old_pdf, new_pdf)
    
    print("\n" + "="*80)
    print("ULTRA-FAST PROCESSING COMPLETED!")
    print("="*80)
    print(f"Status: {results['status']}")
    print(f"Processing Time: {results.get('processing_time', 0):.2f}s")
    
    if 'statistics' in results:
        stats = results['statistics']
        changes = stats['changes_detected']
        perf = stats['performance']
        
        print(f"Total Changes: {sum(changes.values())}")
        print(f"  • Added: {changes['added']}")
        print(f"  • Removed: {changes['removed']}")
        print(f"  • Modified: {changes['modified']}")
        print(f"  • Unchanged: {changes['unchanged']}")
        
        print(f"\nPerformance Breakdown:")
        print(f"  • Extraction: {perf['extraction_time']:.2f}s")
        print(f"  • Change Detection: {perf['change_detection_time']:.2f}s")
        print(f"  • AI Analysis: {perf['ai_analysis_time']:.2f}s")
        print(f"  • API Calls: {perf['api_calls']}")

if __name__ == "__main__":
    # Test with fallback for missing documents
    import os
    
    # Dynamically find any two PDF files in INPUT directory
    input_dir = Path('INPUT')
    if input_dir.exists():
        pdf_files = sorted(list(input_dir.glob('*.pdf')))
        available_files = (str(pdf_files[0]), str(pdf_files[1])) if len(pdf_files) >= 2 else None
    else:
        available_files = None
    
    if available_files:
        print(f"Testing with: {available_files[0]} vs {available_files[1]}")
        asyncio.run(main())
    else:
        print("No test files found. Please place at least 2 PDF files in INPUT/ directory")
        print("Files will be automatically paired alphabetically (first file = old, second = new)")
        
        # Create a simple test without AI
        async def simple_test():
            processor = UltraFastProcessor(enable_ai_analysis=False, enable_semantic=False)
            print("\n✅ Ultra-fast processor initialized successfully!")
            print("📁 Place your PDF files in INPUT/ directory to test")
            print("📄 Expected format: old_document.pdf, new_document.pdf")
            
        asyncio.run(simple_test())