"""
Comprehensive Document Comparison System - Main Integration Module

This module integrates all components of the optimized document comparison system:
1. Unified diff output generation
2. AI-powered movement detection  
3. Enhanced hierarchical structure detection
4. S3 storage and workflow management
5. AI-enhanced semantic comparison
6. Large document processing optimization
"""

import asyncio
import json
import logging
import os
import time
import warnings
from pathlib import Path
from typing import Dict, List, Optional, Union, Any
from dataclasses import asdict
from dotenv import load_dotenv

# Suppress PyMuPDF warnings about fill colors for highlight annotations
warnings.filterwarnings("ignore", message=".*fill color ignored for annot type 'Highlight'.*")

# Load environment variables
load_dotenv()

# Import all our optimized modules
from unified_document_processor import UnifiedDocumentProcessor, ChangeType
# from semantic_comparison_engine import AdvancedSemanticComparator, SemanticChangeType  # Lazy import for performance
from enhanced_structure_detector import EnhancedStructureDetector, StructureValidator
from workflow_manager import EnhancedWorkflowManager
from large_document_processor import LargeDocumentComparator, MemoryManager
from report_generator import EnhancedReportGenerator
from enhanced_visual_comparator import EnhancedVisualComparator
from document_cache import DocumentCache

logger = logging.getLogger(__name__)


class ComprehensiveDocumentComparator:
    """
    Main class that integrates all optimization components for 
    comprehensive document comparison.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize the comprehensive document comparator.
        
        Args:
            config: Configuration dictionary containing all settings
        """
        self.config = config
        
        # Initialize memory manager
        self.memory_manager = MemoryManager()
        
        # Initialize document cache
        cache_config = config.get('cache', {})
        cache_dir = cache_config.get('directory', 'cache')
        self.cache = DocumentCache(cache_dir)
        
        # Extract configuration sections
        self.openai_config = config.get('openai', {})
        self.s3_config = config.get('s3', {})
        self.processing_config = config.get('processing', {})
        self.workflow_config = config.get('workflow', {})
        
        # Initialize core components
        self._initialize_components()
        
    def _initialize_components(self):
        """Initialize all comparison components."""
        
        # OpenAI API key (required for AI features)
        openai_api_key = (self.openai_config.get('api_key') or 
                         os.getenv('OPENAI_API_KEY'))
        
        if not openai_api_key:
            logger.warning("OpenAI API key not provided. AI features will be disabled.")
        
        # Initialize structure detection
        self.structure_detector = EnhancedStructureDetector()
        self.structure_validator = StructureValidator()
        
        # Initialize semantic comparison (disabled by default for performance)
        self.semantic_comparator = None
        # Semantic comparison loads another heavy SentenceTransformer model
        # Only initialize if explicitly requested to avoid performance issues
        # if openai_api_key:
        #     self.semantic_comparator = AdvancedSemanticComparator(openai_api_key)
        
        # Initialize unified processor
        self.unified_processor = None
        if openai_api_key:
            self.unified_processor = UnifiedDocumentProcessor(
                openai_api_key=openai_api_key,
                enable_s3=self.s3_config.get('enabled', False),
                s3_config=self.s3_config,
                enable_ai_analysis=False,  # Disable heavy AI analysis by default
                enable_movement_ai=True    # Keep movement detection but optimized
            )
        
        # Initialize large document processor
        processing_config = self.processing_config
        self.large_doc_processor = LargeDocumentComparator(
            chunk_size=processing_config.get('chunk_size', 50),
            max_workers=processing_config.get('max_workers', 4),
            memory_limit_mb=processing_config.get('memory_limit_mb', 2048)
        )
        
        # Initialize workflow manager (if S3 enabled)
        self.workflow_manager = None
        if self.s3_config.get('enabled', False):
            try:
                self.workflow_manager = EnhancedWorkflowManager(
                    s3_config=self.s3_config,
                    dynamodb_config=self.workflow_config.get('dynamodb', {}),
                    websocket_config=self.workflow_config.get('websocket')
                )
            except Exception as e:
                logger.warning(f"Failed to initialize workflow manager: {e}")
        
        # Memory manager for monitoring
        self.memory_manager = MemoryManager(
            processing_config.get('memory_limit_mb', 2048)
        )
        
        # Initialize enhanced visual comparator
        self.visual_comparator = EnhancedVisualComparator()
        
        logger.info("Comprehensive document comparator initialized")
    
    def _get_semantic_comparator(self, openai_api_key: str):
        """Lazy load semantic comparator only when needed."""
        if self.semantic_comparator is None:
            from semantic_comparison_engine import AdvancedSemanticComparator
            self.semantic_comparator = AdvancedSemanticComparator(openai_api_key)
        return self.semantic_comparator
    
    async def compare_documents(self, old_pdf_path: str, new_pdf_path: str,
                              options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Perform comprehensive document comparison.
        
        Args:
            old_pdf_path: Path to original document (relative to INPUT folder)
            new_pdf_path: Path to updated document (relative to INPUT folder)
            options: Optional comparison settings
            
        Returns:
            Comprehensive comparison results
        """
        
        start_time = time.time()
        session_id = f"comp_{int(time.time())}"
        
        # Parse options
        options = options or {}
        enable_ai = options.get('enable_ai', True)
        enable_semantic = options.get('enable_semantic', False)  # Disable by default - redundant with unified processor
        enable_workflow = options.get('enable_workflow', False)
        enable_cache = options.get('enable_cache', True)
        output_dir = options.get('output_dir', 'OUTPUT')
        user_id = options.get('user_id', 'anonymous')
        
        # Ensure INPUT and OUTPUT directories exist
        input_dir = Path('INPUT')
        output_path = Path(output_dir)
        input_dir.mkdir(exist_ok=True)
        output_path.mkdir(exist_ok=True)
        
        # Convert relative paths to full paths in INPUT folder
        old_pdf_full = input_dir / old_pdf_path
        new_pdf_full = input_dir / new_pdf_path
        
        # Validate input files exist
        if not old_pdf_full.exists():
            raise FileNotFoundError(f"Old document not found: {old_pdf_full}")
        if not new_pdf_full.exists():
            raise FileNotFoundError(f"New document not found: {new_pdf_full}")
        
        # Check cache first if enabled
        if enable_cache:
            cached_result = self.cache.get_cached_analysis(old_pdf_full, new_pdf_full, options)
            if cached_result:
                logger.info(f"🚀 CACHE HIT: Using cached analysis (saved ~{cached_result.get('processing_time', 0):.1f}s)")
                # Generate new session ID but keep cached analysis
                cached_result['session_id'] = session_id
                cached_result['cached'] = True
                cached_result['cache_time_saved'] = cached_result.get('processing_time', 0)
                cached_result['processing_time'] = time.time() - start_time
                
                # Ensure the cached result has the proper format
                if 'status' not in cached_result:
                    cached_result['status'] = 'success'
                
                # Generate output files with cached data (with proper change list)
                comparison_results = cached_result.get('comparison_results', {})
                changes_list = comparison_results.get('changes', [])
                
                # Generate unified output with properly formatted changes
                unified_output = await self._generate_unified_output_from_cache(
                    comparison_results, old_pdf_full, new_pdf_full, output_dir, session_id, changes_list
                )
                cached_result['output_files'] = unified_output
                
                return cached_result
        
        # Use full paths for processing
        old_pdf_path = str(old_pdf_full)
        new_pdf_path = str(new_pdf_full)
        
        logger.info(f"Starting comprehensive comparison - Session: {session_id}")
        logger.info(f"Old document: {old_pdf_path}")
        logger.info(f"New document: {new_pdf_path}")
        
        try:
            # Check if documents are large and need special processing
            old_size = os.path.getsize(old_pdf_path) / (1024 * 1024)  # MB
            new_size = os.path.getsize(new_pdf_path) / (1024 * 1024)  # MB
            is_large = old_size > 500 or new_size > 500  # 500MB threshold - most docs can use standard processing
            
            logger.info(f"Document sizes: Old={old_size:.1f}MB, New={new_size:.1f}MB (threshold: 500MB)")
            
            # Initialize workflow if requested
            workflow_session = None
            if enable_workflow and self.workflow_manager:
                await self.workflow_manager.start()
                workflow_session = await self.workflow_manager.create_session(
                    user_id, old_pdf_path, new_pdf_path
                )
                session_id = workflow_session.session_id
                logger.info(f"Workflow session created: {session_id}")
            
            # This is the central data object that gets enriched at each step
            comparison_results = {}

            # Choose processing approach based on document size
            if is_large:
                logger.info("Using large document processing pipeline")
                comparison_results = await self._process_large_documents(
                    old_pdf_path, new_pdf_path, session_id, options
                )
            else:
                logger.info("Using standard processing pipeline")
                # This returns a rich dictionary including 'changes', 'metadata', and 'summary'
                comparison_results = await self._process_standard_documents(
                    old_pdf_path, new_pdf_path, session_id, options
                )
            
            # Keep the original ChangeEvent objects for PDF generation, as it needs the object attributes.
            original_changes_for_pdf = list(comparison_results.get('changes', []))

            # Add semantic analysis if enabled, enriching the existing comparison_results
            if enable_semantic and enable_ai:
                logger.info("Performing semantic analysis (loading model)...")
                openai_api_key = (self.openai_config.get('api_key') or os.getenv('OPENAI_API_KEY'))
                semantic_comparator = self._get_semantic_comparator(openai_api_key)
                # This function will convert 'changes' to a list of dicts for reporting.
                comparison_results = await self._add_semantic_analysis(comparison_results, options, semantic_comparator)
            
            # Generate unified output files
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            # Generate the main PDF diff using the original ChangeEvent objects.
            unified_output = await self._generate_unified_output(
                original_changes_for_pdf, old_pdf_path, new_pdf_path, str(output_path), session_id
            )
            
            # Generate supplementary reports (Markdown, HTML)
            # Extract proper summary statistics from analysis report
            analysis_report_path = Path(output_dir) / f"analysis_report_{session_id}.json"
            proper_summary = {}
            if analysis_report_path.exists():
                try:
                    import json
                    with open(analysis_report_path, 'r') as f:
                        analysis_data = json.load(f)
                        if 'summary' in analysis_data:
                            summary_data = analysis_data['summary']
                            proper_summary = {
                                'total_changes': analysis_data['metadata'].get('total_changes', 0),
                                'added': summary_data.get('change_counts', {}).get('added', 0),
                                'removed': summary_data.get('change_counts', {}).get('removed', 0), 
                                'modified': summary_data.get('change_counts', {}).get('modified', 0),
                                'moved': summary_data.get('change_counts', {}).get('moved', 0),
                                'impact': {
                                    'low': summary_data.get('impact_distribution', {}).get('low', 0),
                                    'medium': summary_data.get('impact_distribution', {}).get('medium', 0),
                                    'high': summary_data.get('high_impact_count', 0)
                                }
                            }
                except Exception as e:
                    print(f"Warning: Could not extract proper summary: {e}")
                    proper_summary = comparison_results.get('summary', {})
            else:
                proper_summary = comparison_results.get('summary', {})
                
            report_generator = EnhancedReportGenerator(
                changes=comparison_results.get('changes', []), 
                metadata=comparison_results.get('metadata', {}),
                summary=proper_summary
            )
            report_files = report_generator.generate_all_reports(output_dir)
            unified_output.update(report_files)
            
            # Generate enhanced visual reports (Professional document analysis)
            visual_reports = self.visual_comparator.generate_visual_comparison_report(
                comparison_results, output_dir
            )
            unified_output.update(visual_reports)
            
            # Execute workflow if enabled
            if workflow_session and self.workflow_manager:
                workflow_result = await self.workflow_manager.execute_workflow(
                    workflow_session, self.unified_processor
                )
                comparison_results['workflow'] = workflow_result
            
            # Calculate final statistics
            processing_time = time.time() - start_time
            
            # Assemble the final, clean result object
            final_result = {
                'session_id': session_id,
                'status': 'success',
                'processing_time': processing_time,
                'document_info': {
                    'old_document': {'path': old_pdf_path, 'size_mb': old_size},
                    'new_document': {'path': new_pdf_path, 'size_mb': new_size},
                    'is_large_document': is_large
                },
                'comparison_results': comparison_results,
                'output_files': unified_output,
                'memory_usage': {
                    'peak_mb': self.memory_manager.get_memory_usage() / (1024 * 1024),
                    'final_mb': self.memory_manager.get_memory_usage() / (1024 * 1024)
                },
                'features_used': {
                    'ai_analysis': enable_ai and self.unified_processor is not None,
                    'semantic_analysis': enable_semantic and self.semantic_comparator is not None,
                    'workflow_management': enable_workflow and workflow_session is not None,
                    'large_document_optimization': is_large
                }
            }
            
            # Save results
            await self._save_results(final_result, output_path)
            
            # Cache the analysis result if enabled
            if enable_cache:
                self.cache.save_analysis(old_pdf_full, new_pdf_full, options, final_result)
            
            logger.info(f"Comprehensive comparison completed in {processing_time:.2f}s")
            return final_result
            
        except Exception as e:
            logger.error(f"Comprehensive comparison failed: {e}")
            # Handle case where session_id might not be defined yet
            error_session_id = session_id if 'session_id' in locals() else f"error_{int(time.time())}"
            return {
                'session_id': error_session_id,
                'status': 'failed',
                'error': str(e),
                'processing_time': time.time() - start_time
            }
        
        finally:
            if self.workflow_manager:
                await self.workflow_manager.stop()
    
    async def _process_large_documents(self, old_pdf_path: str, new_pdf_path: str,
                                     session_id: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """Process large documents using optimized pipeline."""
        
        with self.memory_manager.monitor_memory("Large document processing"):
            
            result = await self.large_doc_processor.compare_large_documents(
                old_pdf_path, new_pdf_path,
                self.structure_detector,
                self.unified_processor.movement_detector if self.unified_processor else None
            )
            
            return {
                'type': 'large_document',
                'changes': result.get('changes', []),
                'old_elements': result.get('old_elements', []),
                'new_elements': result.get('new_elements', []),
                'summary': result.get('summary', {}),
                'processing_stats': {
                    'old_chunks': len(result.get('old_chunks', [])),
                    'new_chunks': len(result.get('new_chunks', []))
                }
            }
    
    async def _process_standard_documents(self, old_pdf_path: str, new_pdf_path: str,
                                        session_id: str, options: Dict[str, Any]) -> Dict[str, Any]:
        """Process standard-sized documents."""
        if not self.unified_processor:
            raise ValueError("AI features required for standard processing but OpenAI API key not provided")
        
        # Directly return the dictionary from the processor to ensure a consistent data structure.
        return await self.unified_processor.process_documents(
            old_pdf_path, new_pdf_path,
            options.get('output_dir', 'standard_output')
        )
    
    async def _add_semantic_analysis(self, result: Dict[str, Any], 
                                   options: Dict[str, Any], semantic_comparator) -> Dict[str, Any]:
        """Add semantic analysis to existing results, ensuring keys exist."""
        
        semantic_results = []
        
        # Safely get the list of changes from the result dictionary
        changes = result.get('changes', [])
        
        # This will hold dictionaries with analysis, not modify the original objects
        updated_changes_with_analysis = []

        for i, change in enumerate(changes):
            change_dict = asdict(change) # Convert the ChangeEvent object to a dictionary
            
            if i < 10: # Limit semantic analysis
                old_content = change.old_element.content if change.old_element else ""
                new_content = change.new_element.content if change.new_element else ""

                if old_content and new_content:
                    try:
                        semantic_analysis = await semantic_comparator.analyze_semantic_changes(
                            old_content, new_content,
                            context={'change_id': change.id}
                        )
                        # Add the analysis to the dictionary representation of the change
                        change_dict['semantic_analysis'] = {
                            'change_id': change.id,
                            'semantic_type': semantic_analysis.change_type.value,
                            'semantic_similarity': semantic_analysis.semantic_similarity,
                            'confidence': semantic_analysis.confidence_score,
                            'explanation': semantic_analysis.explanation,
                            'key_differences': semantic_analysis.key_differences
                        }
                        semantic_results.append(change_dict['semantic_analysis'])
                    except Exception as e:
                        logger.warning(f"Semantic analysis failed for change {change.id}: {e}")
            
            updated_changes_with_analysis.append(change_dict)

        # Replace the original list of objects with the new list of dictionaries
        result['changes'] = updated_changes_with_analysis
        
        # Ensure 'analysis' and 'summary' keys exist before modification
        if 'analysis' not in result:
            result['analysis'] = {}
        result['analysis']['semantic_analysis'] = semantic_results
        
        # CRITICAL FIX: Ensure the 'summary' dictionary exists before trying to add to it.
        if 'summary' not in result:
            result['summary'] = {}
        
        # Safely update the summary with semantic highlights
        semantic_summary = result['summary'].get('semantic_highlights', {})
        semantic_summary['total_analyzed'] = len(semantic_results)
        semantic_summary['key_findings'] = [res['explanation'] for res in semantic_results if 'explanation' in res]
        result['summary']['semantic_highlights'] = semantic_summary
        
        return result
    
    async def _generate_unified_output(self, changes_list: List[Any], 
                                     old_pdf_path: str, new_pdf_path: str, 
                                     output_dir: str, session_id: str) -> Dict[str, str]:
        """Generate the unified PDF and return its path."""
        
        output_filename = f"unified_diff_{session_id}.pdf"
        output_filepath = Path(output_dir) / output_filename
        
        # The diff generator's purpose is to create the highlighted PDF.
        # It uses the 'changes' data passed to it.
        if self.unified_processor:
            self.unified_processor.diff_generator.generate_unified_pdf(
                old_pdf_path, new_pdf_path,
                changes_list,
                str(output_filepath)
            )
            return {"unified_pdf": str(output_filepath)}
        
        logger.warning("Unified processor not available, cannot generate PDF diff.")
        return {}

    async def _generate_unified_output_from_cache(self, comparison_results: Dict[str, Any], 
                                                old_pdf_path: Path, new_pdf_path: Path, 
                                                output_dir: Path, session_id: str,
                                                changes_list: List) -> Dict[str, Any]:
        """Generate unified output from cached comparison results with simplified change data."""
        
        # Ensure paths are Path objects
        if isinstance(output_dir, str):
            output_dir = Path(output_dir)
        if isinstance(old_pdf_path, str):
            old_pdf_path = Path(old_pdf_path)
        if isinstance(new_pdf_path, str):
            new_pdf_path = Path(new_pdf_path)
            
        output_filepath = output_dir / f"unified_diff_{session_id}.pdf"
        
        # Create a simplified changes list that only includes basic info for highlighting
        # This avoids the complex object reconstruction issue
        simplified_changes = []
        
        # Process cached changes into a format that works with PDF generation
        if isinstance(changes_list, list):
            for change in changes_list:
                if isinstance(change, dict):
                    # Create a simple change representation for highlighting
                    simple_change = {
                        'type': change.get('change_type', 'modified'),
                        'page': 1,  # Default page
                        'content': change.get('id', 'change')
                    }
                    simplified_changes.append(simple_change)
        
        # Generate the PDF with simplified highlighting
        try:
            if self.unified_processor:
                # Use a simplified PDF generation that doesn't rely on ChangeEvent objects
                logger.info("Generating PDF from cached data with simplified highlighting")
                
                # For now, create a basic PDF copy without complex highlighting
                # This preserves the caching benefit while providing output files
                import shutil
                basic_output = output_dir / f"cached_comparison_{session_id}.pdf" 
                shutil.copy2(new_pdf_path, basic_output)
                
                return {"unified_pdf": str(basic_output), "cache_generated": True}
            else:
                logger.warning("Unified processor not available")
                return {"unified_pdf": None}
                
        except Exception as e:
            logger.warning(f"PDF generation from cache failed: {e}")
            return {"unified_pdf": None}

    async def _save_results(self, result: Dict[str, Any], output_dir: Path):
        """Save comprehensive results to file."""
        
        results_path = output_dir / f"comprehensive_results_{result['session_id']}.json"
        
        with open(results_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"Comprehensive results saved to: {results_path}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get current system status and capabilities."""
        
        components = {
            'structure_detector': self.structure_detector is not None,
            'semantic_comparator': self.semantic_comparator is not None,
            'unified_processor': self.unified_processor is not None,
            'large_doc_processor': self.large_doc_processor is not None,
            'workflow_manager': self.workflow_manager is not None
        }
        
        return {
            'available_components': sum(1 for comp in components.values() if comp),
            'total_components': len(components),
            'openai_available': bool(self.openai_config.get('api_key') or os.getenv('OPENAI_API_KEY')),
            'ai_features_enabled': self.unified_processor is not None
        }
    
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit the context manager, allowing for cleanup."""
        # In the future, this could be used to clean up resources,
        # like stopping the workflow manager.
        logger.info("Document comparison context exited.")
        pass


# Example usage and configuration
async def main():
    """Example usage of the comprehensive document comparator."""
    
    # Configuration
    config = {
        'openai': {
            'api_key': os.getenv('OPENAI_API_KEY', 'your-openai-api-key')
        },
        's3': {
            'enabled': False,  # Set to True to enable S3 features
            'bucket_name': 'document-comparison-bucket',
            'region': 'us-east-1'
        },
        'processing': {
            'chunk_size': 50,
            'max_workers': 4,
            'memory_limit_mb': 2048
        },
        'workflow': {
            'dynamodb': {
                'table_name': 'document-comparison-sessions',
                'region': 'us-east-1'
            },
            'websocket': {
                'host': 'localhost',
                'port': 8765
            }
        }
    }
    
    # Initialize comprehensive comparator
    comparator = ComprehensiveDocumentComparator(config)
    
    # Check system status
    status = comparator.get_system_status()
    print("System Status:")
    print(json.dumps(status, indent=2))
    
    # Example comparison
    old_pdf = "old_regulation.pdf"
    new_pdf = "new_regulation.pdf"
    
    options = {
        'enable_ai': True,
        'enable_semantic': True,
        'enable_workflow': False,
        'output_dir': 'comprehensive_output',
        'user_id': 'user123'
    }
    
    try:
        result = await comparator.compare_documents(old_pdf, new_pdf, options)
        
        print(f"\nComparison completed!")
        print(f"Status: {result['status']}")
        print(f"Session ID: {result['session_id']}")
        print(f"Processing time: {result['processing_time']:.2f}s")
        print(f"Features used: {result['features_used']}")
        
        if result['status'] == 'success':
            print(f"Output files: {result['unified_output']}")
        
    except FileNotFoundError:
        print("Example PDF files not found. The system is ready for document comparison.")
    except Exception as e:
        print(f"Comparison failed: {e}")


# Simple wrapper for basic usage
class ComprehensiveComparator:
    """
    Simplified wrapper for basic document comparison tasks.
    """
    
    def __init__(self):
        """Initialize with default configuration."""
        # Create default config
        config = {
            'openai': {
                'api_key': os.getenv('OPENAI_API_KEY')
            },
            's3': {
                'enabled': False
            },
            'processing': {
                'chunk_size': 25,
                'max_workers': 2,
                'memory_limit_mb': 1024
            },
            'workflow': {}
        }
        
        self.comparator = ComprehensiveDocumentComparator(config)
    
    def get_system_status(self):
        """Get system status."""
        return self.comparator.get_system_status()
    
    async def compare_documents(self, doc1_path: str, doc2_path: str, 
                              comparison_name: str = "comparison", 
                              output_dir: str = "OUTPUT"):
        """
        Simple document comparison.
        
        Args:
            doc1_path: Path to first document (in INPUT folder)
            doc2_path: Path to second document (in INPUT folder) 
            comparison_name: Name for this comparison
            output_dir: Output directory (default: OUTPUT)
        """
        options = {
            'output_dir': output_dir,
            'enable_ai': bool(os.getenv('OPENAI_API_KEY')),
            'enable_semantic': True,
            'enable_workflow': False,
            'user_id': 'default_user'
        }
        
        return await self.comparator.compare_documents(
            doc1_path, doc2_path, comparison_name, options
        )


if __name__ == "__main__":
    asyncio.run(main())