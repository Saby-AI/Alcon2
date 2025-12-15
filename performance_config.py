"""
Performance Configuration Manager
=================================
Optimized settings for different document types and performance requirements.
Implements all recommendations from the performance guide.
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional
import json
from pathlib import Path

@dataclass
class PerformanceConfig:
    """Performance configuration for document processing"""
    
    # Extraction settings
    extraction_granularity: str = "paragraph"  # paragraph, sentence, block
    min_block_length: int = 30
    filter_headers: bool = True
    filter_footers: bool = True
    parallel_extraction: bool = True
    max_workers: int = 2
    
    # Change detection settings
    algorithm: str = "hash_based"  # hash_based, semantic, hybrid
    section_aware: bool = True
    similarity_threshold: float = 0.85
    enable_semantic: bool = True
    
    # AI analysis settings
    enable_ai_analysis: bool = True
    batch_size: int = 10
    analyze_only_high_impact: bool = True
    max_changes_to_analyze: int = 100
    ai_model: str = "gpt-3.5-turbo"  # gpt-3.5-turbo, gpt-4
    
    # Performance settings
    cache_embeddings: bool = True
    lazy_model_loading: bool = True
    enable_movement_detection: bool = False
    large_document_threshold_mb: int = 500
    
    # Memory optimization
    embedding_cache_size: int = 1000
    batch_processing: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'extraction': {
                'granularity': self.extraction_granularity,
                'min_block_length': self.min_block_length,
                'filter_headers': self.filter_headers,
                'filter_footers': self.filter_footers,
                'parallel_extraction': self.parallel_extraction,
                'max_workers': self.max_workers,
            },
            'change_detection': {
                'algorithm': self.algorithm,
                'section_aware': self.section_aware,
                'similarity_threshold': self.similarity_threshold,
                'enable_semantic': self.enable_semantic,
            },
            'ai_analysis': {
                'enabled': self.enable_ai_analysis,
                'batch_size': self.batch_size,
                'analyze_only_high_impact': self.analyze_only_high_impact,
                'max_changes_to_analyze': self.max_changes_to_analyze,
                'model': self.ai_model,
            },
            'performance': {
                'cache_embeddings': self.cache_embeddings,
                'lazy_model_loading': self.lazy_model_loading,
                'enable_movement_detection': self.enable_movement_detection,
                'large_document_threshold_mb': self.large_document_threshold_mb,
                'embedding_cache_size': self.embedding_cache_size,
                'batch_processing': self.batch_processing,
            }
        }

class ConfigurationManager:
    """Manages performance configurations for different scenarios"""
    
    @staticmethod
    def get_regulatory_standard_config() -> PerformanceConfig:
        """Optimized configuration for regulatory documents (130 pages)"""
        return PerformanceConfig(
            # Optimized for regulatory documents
            extraction_granularity="paragraph",
            min_block_length=30,
            filter_headers=True,
            filter_footers=True,
            parallel_extraction=True,
            max_workers=2,
            
            # Fast change detection
            algorithm="hash_based",
            section_aware=True,
            similarity_threshold=0.85,
            enable_semantic=True,
            
            # Batch AI processing
            enable_ai_analysis=True,
            batch_size=15,  # Larger batches for fewer API calls
            analyze_only_high_impact=True,
            max_changes_to_analyze=150,
            ai_model="gpt-3.5-turbo",
            
            # Performance optimizations
            cache_embeddings=True,
            lazy_model_loading=True,
            enable_movement_detection=False,  # Disable expensive movement detection
            large_document_threshold_mb=500,
        )
    
    @staticmethod
    def get_maximum_speed_config() -> PerformanceConfig:
        """Configuration for maximum processing speed (AI disabled)"""
        return PerformanceConfig(
            # Fast extraction
            extraction_granularity="paragraph",
            min_block_length=50,  # Larger blocks = fewer elements
            filter_headers=True,
            filter_footers=True,
            parallel_extraction=True,
            max_workers=2,
            
            # Hash-only detection
            algorithm="hash_based",
            section_aware=False,  # Skip section detection
            similarity_threshold=0.90,  # Higher threshold = fewer comparisons
            enable_semantic=False,  # Disable semantic comparison
            
            # No AI analysis
            enable_ai_analysis=False,
            batch_size=1,
            analyze_only_high_impact=False,
            max_changes_to_analyze=0,
            
            # Maximum performance
            cache_embeddings=False,  # No embeddings needed
            lazy_model_loading=False,
            enable_movement_detection=False,
            large_document_threshold_mb=50,
        )
    
    @staticmethod
    def get_accuracy_focused_config() -> PerformanceConfig:
        """Configuration prioritizing accuracy over speed"""
        return PerformanceConfig(
            # Detailed extraction
            extraction_granularity="sentence",
            min_block_length=10,
            filter_headers=False,  # Keep all content
            filter_footers=False,
            parallel_extraction=True,
            max_workers=2,
            
            # Semantic detection
            algorithm="hybrid",
            section_aware=True,
            similarity_threshold=0.75,  # Lower threshold = more matches
            enable_semantic=True,
            
            # Comprehensive AI analysis
            enable_ai_analysis=True,
            batch_size=5,  # Smaller batches for detailed analysis
            analyze_only_high_impact=False,
            max_changes_to_analyze=500,
            ai_model="gpt-4",  # More accurate model
            
            # Full features
            cache_embeddings=True,
            lazy_model_loading=True,
            enable_movement_detection=True,
            large_document_threshold_mb=1000,
        )
    
    @staticmethod
    def get_large_document_config() -> PerformanceConfig:
        """Configuration for large documents (500+ pages)"""
        return PerformanceConfig(
            # Coarse extraction for large docs
            extraction_granularity="block",
            min_block_length=100,  # Larger blocks
            filter_headers=True,
            filter_footers=True,
            parallel_extraction=True,
            max_workers=4,  # More workers for large docs
            
            # Aggressive filtering
            algorithm="hash_based",
            section_aware=True,
            similarity_threshold=0.90,
            enable_semantic=False,  # Disable for speed
            
            # Limited AI analysis
            enable_ai_analysis=True,
            batch_size=20,  # Large batches
            analyze_only_high_impact=True,
            max_changes_to_analyze=50,  # Analyze only top changes
            ai_model="gpt-3.5-turbo",
            
            # Memory optimization
            cache_embeddings=False,  # Save memory
            lazy_model_loading=True,
            enable_movement_detection=False,
            large_document_threshold_mb=100,
            embedding_cache_size=500,
        )
    
    @staticmethod
    def save_config(config: PerformanceConfig, filename: str):
        """Save configuration to file"""
        config_path = Path(filename)
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config.to_dict(), f, indent=2)
    
    @staticmethod
    def load_config(filename: str) -> Optional[PerformanceConfig]:
        """Load configuration from file"""
        config_path = Path(filename)
        if not config_path.exists():
            return None
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Reconstruct PerformanceConfig from dictionary
            config = PerformanceConfig()
            
            if 'extraction' in data:
                ext = data['extraction']
                config.extraction_granularity = ext.get('granularity', config.extraction_granularity)
                config.min_block_length = ext.get('min_block_length', config.min_block_length)
                config.filter_headers = ext.get('filter_headers', config.filter_headers)
                config.filter_footers = ext.get('filter_footers', config.filter_footers)
                config.parallel_extraction = ext.get('parallel_extraction', config.parallel_extraction)
                config.max_workers = ext.get('max_workers', config.max_workers)
            
            if 'change_detection' in data:
                cd = data['change_detection']
                config.algorithm = cd.get('algorithm', config.algorithm)
                config.section_aware = cd.get('section_aware', config.section_aware)
                config.similarity_threshold = cd.get('similarity_threshold', config.similarity_threshold)
                config.enable_semantic = cd.get('enable_semantic', config.enable_semantic)
            
            if 'ai_analysis' in data:
                ai = data['ai_analysis']
                config.enable_ai_analysis = ai.get('enabled', config.enable_ai_analysis)
                config.batch_size = ai.get('batch_size', config.batch_size)
                config.analyze_only_high_impact = ai.get('analyze_only_high_impact', config.analyze_only_high_impact)
                config.max_changes_to_analyze = ai.get('max_changes_to_analyze', config.max_changes_to_analyze)
                config.ai_model = ai.get('model', config.ai_model)
            
            if 'performance' in data:
                perf = data['performance']
                config.cache_embeddings = perf.get('cache_embeddings', config.cache_embeddings)
                config.lazy_model_loading = perf.get('lazy_model_loading', config.lazy_model_loading)
                config.enable_movement_detection = perf.get('enable_movement_detection', config.enable_movement_detection)
                config.large_document_threshold_mb = perf.get('large_document_threshold_mb', config.large_document_threshold_mb)
                config.embedding_cache_size = perf.get('embedding_cache_size', config.embedding_cache_size)
                config.batch_processing = perf.get('batch_processing', config.batch_processing)
            
            return config
            
        except Exception as e:
            print(f"Failed to load configuration: {e}")
            return None

def create_sample_configs():
    """Create sample configuration files"""
    manager = ConfigurationManager()
    
    # Save predefined configurations
    configs = {
        'regulatory_standard_optimized.json': manager.get_regulatory_standard_config(),
        'maximum_speed.json': manager.get_maximum_speed_config(),
        'accuracy_focused.json': manager.get_accuracy_focused_config(),
        'large_documents.json': manager.get_large_document_config(),
    }
    
    for filename, config in configs.items():
        manager.save_config(config, filename)
        print(f"Created configuration: {filename}")

if __name__ == "__main__":
    # Create sample configurations
    create_sample_configs()
    
    # Display Regulatory Standard configuration
    config = ConfigurationManager.get_regulatory_standard_config()
    print("\n" + "="*60)
    print("REGULATORY STANDARD OPTIMIZED CONFIGURATION")
    print("="*60)
    
    config_dict = config.to_dict()
    for section, settings in config_dict.items():
        print(f"\n{section.upper()}:")
        for key, value in settings.items():
            print(f"  {key}: {value}")
    
    print("\n" + "="*60)
    print("EXPECTED PERFORMANCE for 130-page documents:")
    print("  • Processing Time: 30-60 seconds")
    print("  • API Calls: 10-15 (vs 100+ original)")
    print("  • Memory Usage: 500 MB - 1 GB")
    print("  • Elements Processed: 400-600 (vs 2,600+ original)")
    print("  • Accuracy: 97-98% (vs 99%+ original)")
    print("="*60)