"""
Enhanced Optimized Document Processor CLI
=========================================
Combines ultra-fast processing with interactive features from run_comparison.py
Includes auto-pairing, batch processing, and comprehensive workflows.

Usage:
    python enhanced_run_optimized.py                    # Interactive mode
    python enhanced_run_optimized.py --auto            # Auto-process first pair
    python enhanced_run_optimized.py --batch           # Process all pairs
    python enhanced_run_optimized.py old.pdf new.pdf   # Direct comparison
"""

import argparse
import asyncio
import os
import time
from pathlib import Path
from typing import List, Tuple, Optional
from optimized_workflow_manager import OptimizedWorkflowManager, run_maximum_speed_optimization
from comprehensive_comparator import ComprehensiveDocumentComparator

def print_banner():
    """Print enhanced application banner"""
    print("="*90)
    print("🚀 ENHANCED ULTRA-FAST DOCUMENT PROCESSOR")
    print("15-20x faster • Interactive workflows • Batch processing • Smart auto-pairing")
    print("="*90)

def get_pdf_files() -> List[Path]:
    """Get available PDF files from INPUT folder."""
    input_dir = Path('INPUT')
    if not input_dir.exists():
        print(f"❌ INPUT folder not found: {input_dir.absolute()}")
        input_dir.mkdir(exist_ok=True)
        print(f"✅ Created INPUT folder: {input_dir.absolute()}")
        return []
    
    pdf_files = list(input_dir.glob('*.pdf'))
    if len(pdf_files) < 2:
        print(f"❌ Need at least 2 PDF files in INPUT folder")
        print(f"   Found {len(pdf_files)} PDF files: {[f.name for f in pdf_files]}")
        return []
    
    return sorted(pdf_files)

def get_document_pairs(pdf_files: List[Path]) -> List[Tuple[str, str]]:
    """Smart document pairing based on filename patterns."""
    if len(pdf_files) < 2:
        return []
    
    pairs = []
    file_groups = {}
    
    # Group files by common words in their names
    for file in pdf_files:
        name = file.stem
        words = name.replace('-', ' ').replace('_', ' ').split()
        # Remove years, versions, and common document words
        key_words = [w for w in words if not (w.isdigit() and len(w) == 4) and 
                     w.lower() not in ['pdf', 'v1', 'v2', 'version', 'requirements']]
        
        if len(key_words) >= 2:
            group_key = ' '.join(key_words[:3])
        else:
            group_key = key_words[0] if key_words else name
            
        if group_key not in file_groups:
            file_groups[group_key] = []
        file_groups[group_key].append(file)
    
    # Create pairs from groups with multiple files
    for group_key, files in file_groups.items():
        if len(files) >= 2:
            sorted_files = sorted(files, key=lambda x: x.name)
            # Return relative paths from INPUT folder
            pairs.append((sorted_files[0].name, sorted_files[-1].name))
    
    # If no groups found, pair consecutive files
    if not pairs and len(pdf_files) >= 2:
        sorted_files = sorted(pdf_files, key=lambda x: x.name)
        pairs.append((sorted_files[0].name, sorted_files[1].name))
    
    return pairs

def display_file_pairs(pairs: List[Tuple[str, str]]):
    """Display available document pairs"""
    print(f"\n📄 Found {len(pairs)} document pair(s):")
    for i, (old_file, new_file) in enumerate(pairs, 1):
        print(f"   {i}. {old_file} → {new_file}")

def get_user_mode_selection(pairs: List[Tuple[str, str]]) -> Optional[str]:
    """Interactive mode selection"""
    print(f"\n🔍 Processing modes:")
    print("   1. Single comparison (first pair)")
    print("   2. Batch processing (all pairs)")
    print("   3. Custom comparison (select files)")
    print("   4. Benchmark all configurations")
    
    while True:
        try:
            choice = input("\n👉 Select mode (1-4) [default: 1]: ").strip()
            if not choice:
                return "single"
            mode_map = {1: "single", 2: "batch", 3: "custom", 4: "benchmark"}
            mode_num = int(choice)
            if mode_num in mode_map:
                return mode_map[mode_num]
            else:
                print("❌ Please enter 1, 2, 3, or 4")
        except ValueError:
            print("❌ Please enter a valid number")
        except KeyboardInterrupt:
            print("\n👋 Cancelled by user")
            return None

def get_custom_file_selection(pdf_files: List[Path]) -> Optional[Tuple[str, str]]:
    """Let user manually select files for comparison"""
    print(f"\n📁 Available PDF files:")
    for i, file in enumerate(pdf_files, 1):
        print(f"   {i}. {file.name}")
    
    def get_file_choice(prompt, exclude_index=None):
        while True:
            try:
                choice = input(prompt).strip()
                if not choice:
                    return None
                index = int(choice) - 1
                if 0 <= index < len(pdf_files):
                    if exclude_index is not None and index == exclude_index:
                        print("❌ Please select a different file")
                        continue
                    return index
                else:
                    print(f"❌ Please enter a number between 1 and {len(pdf_files)}")
            except ValueError:
                print("❌ Please enter a valid number")
            except KeyboardInterrupt:
                print("\n👋 Cancelled by user")
                return None
    
    old_index = get_file_choice("\n👉 Select OLD document (number): ")
    if old_index is None:
        return None
    
    new_index = get_file_choice("👉 Select NEW document (number): ", exclude_index=old_index)
    if new_index is None:
        return None
    
    return (pdf_files[old_index].name, pdf_files[new_index].name)

def get_configuration_choice() -> Tuple[str, bool]:
    """Let user choose configuration and processing mode"""
    configs = {
        1: ("regulatory_standard", "Regulatory Standard optimized (30-60s)"),
        2: ("maximum_speed", "Maximum speed (15-30s, no AI)"),
        3: ("accuracy_focused", "Accuracy focused (2-5min)"),
        4: ("large_documents", "Large documents (1-3min)"),
        5: ("comprehensive", "Full compatibility mode (uses ComprehensiveDocumentComparator)")
    }
    
    print(f"\n🔧 Configuration options:")
    for num, (config_name, description) in configs.items():
        print(f"   {num}. {description}")
    
    while True:
        try:
            choice = input("\n👉 Select configuration (1-5) [default: 1]: ").strip()
            if not choice:
                return "regulatory_standard", False
            config_num = int(choice)
            if config_num == 5:
                return "comprehensive", True  # Use comprehensive comparator
            elif config_num in configs:
                return configs[config_num][0], False  # Use optimized system
            else:
                print("❌ Please enter 1, 2, 3, 4, or 5")
        except ValueError:
            print("❌ Please enter a valid number")
        except KeyboardInterrupt:
            print("\n👋 Using default configuration")
            return "regulatory_standard", False

def print_comparison_results(results, pair_name=""):
    """Print comprehensive comparison results"""
    if results.get('status') != 'success':
        print(f"❌ {pair_name} failed: {results.get('error', 'Unknown error')}")
        return

    processing_time = results.get('processing_time', 0)
    print(f"\n✅ {pair_name} COMPLETED IN {processing_time:.2f}s")
    
    if results.get('comprehensive_mode'):
        print("🔧 Processed with comprehensive comparator")
        
    if 'statistics' in results:
        stats = results['statistics']
        changes = stats.get('changes_detected', {})
        
        total_changes = sum(changes.values())
        print(f"📋 Changes: {total_changes} total ({changes.get('added', 0)} added, {changes.get('removed', 0)} removed, {changes.get('modified', 0)} modified)")
    
    # Performance optimization data
    if 'performance_optimization' in results:
        perf_opt = results['performance_optimization']
        summary = perf_opt.get('optimization_summary', {})
        
        print(f"🚀 Performance: {summary.get('speed_increase', 'N/A')}, {summary.get('api_reduction', 'N/A')}")
    
    # Performance optimization data
    if 'performance_optimization' in results:
        perf_opt = results['performance_optimization']
        summary = perf_opt.get('optimization_summary', {})
        
        print(f"🚀 Performance: {summary.get('speed_increase', 'N/A')}, {summary.get('api_reduction', 'N/A')}")

async def run_single_comparison(old_file: str, new_file: str, config: str, api_key: str = None, use_comprehensive: bool = False):
    """Run single document comparison"""
    print(f"\n📄 Comparing: {old_file} → {new_file}")
    print(f"⚙️  Configuration: {config}")
    
    if use_comprehensive:
        # Use existing ComprehensiveDocumentComparator for full compatibility
        print("🔧 Using comprehensive comparator for full feature compatibility")
        
        comparator_config = {
            'openai': {'api_key': api_key or os.getenv('OPENAI_API_KEY')},
            's3': {'enabled': False},
            'processing': {'chunk_size': 25, 'max_workers': 2, 'memory_limit_mb': 1024},
            'workflow': {}
        }
        
        comparator = ComprehensiveDocumentComparator(comparator_config)
        
        options = {
            'enable_ai': bool(api_key or os.getenv('OPENAI_API_KEY')),
            'enable_semantic': config == 'accuracy_focused',
            'enable_workflow': False,
            'output_dir': 'OUTPUT',
            'user_id': 'enhanced_cli_user'
        }
        
        results = await comparator.compare_documents(old_file, new_file, options)
        
        # Convert comprehensive results to optimized format for consistent display
        if results.get('status') == 'success':
            comparison_results = results.get('comparison_results', {})
            summary = comparison_results.get('summary', {})
            
            # Convert to optimized format
            optimized_results = {
                'status': 'success',
                'processing_time': results.get('processing_time', 0),
                'session_id': results.get('session_id'),
                'statistics': {
                    'changes_detected': {
                        'added': summary.get('added', 0),
                        'removed': summary.get('removed', 0),
                        'modified': summary.get('modified', 0),
                        'unchanged': 0
                    },
                    'performance': {
                        'extraction_time': 0,
                        'change_detection_time': 0,
                        'ai_analysis_time': 0,
                        'api_calls': 0
                    }
                },
                'output_files': results.get('output_files', {}),
                'comprehensive_mode': True
            }
            return optimized_results
        else:
            return results
    
    else:
        # Use optimized workflow manager for enhanced performance
        print("🚀 Using optimized workflow manager for enhanced performance")
        
        manager = OptimizedWorkflowManager(api_key)
        results = await manager.run_optimized_comparison(
            f"INPUT/{old_file}",
            f"INPUT/{new_file}", 
            config
        )
        
        return results

async def run_batch_processing(pairs: List[Tuple[str, str]], config: str, api_key: str = None, use_comprehensive: bool = False):
    """Run batch processing of multiple document pairs"""
    print(f"\n🔄 BATCH PROCESSING {len(pairs)} pairs with {config} configuration")
    if use_comprehensive:
        print("🔧 Using comprehensive comparator")
    else:
        print("🚀 Using optimized workflow manager")
    print("="*60)
    
    batch_results = []
    total_start_time = time.time()
    
    for i, (old_file, new_file) in enumerate(pairs, 1):
        print(f"\n📄 Processing pair {i}/{len(pairs)}: {old_file} → {new_file}")
        
        try:
            results = await run_single_comparison(old_file, new_file, config, api_key, use_comprehensive)
            
            print_comparison_results(results, f"Pair {i}")
            batch_results.append({
                'pair': (old_file, new_file),
                'results': results,
                'success': results.get('status') == 'success'
            })
            
        except Exception as e:
            print(f"❌ Pair {i} failed: {e}")
            batch_results.append({
                'pair': (old_file, new_file),
                'results': {'status': 'error', 'error': str(e)},
                'success': False
            })
    
    total_time = time.time() - total_start_time
    successful = sum(1 for r in batch_results if r['success'])
    
    print(f"\n✅ BATCH PROCESSING COMPLETE!")
    print(f"   Total time: {total_time:.1f}s")
    print(f"   Successful: {successful}/{len(pairs)} pairs")
    print(f"   Average per pair: {total_time/len(pairs):.1f}s")
    
    return batch_results

async def run_benchmark_mode(pairs: List[Tuple[str, str]], api_key: str = None):
    """Run benchmark across all configurations"""
    from performance_benchmark import run_benchmark_suite
    
    if not pairs:
        print("❌ No document pairs available for benchmarking")
        return
    
    old_file, new_file = pairs[0]  # Use first pair for benchmark
    
    print(f"\n🏁 BENCHMARKING CONFIGURATIONS")
    print(f"📄 Using: {old_file} → {new_file}")
    print("="*60)
    
    results = await run_benchmark_suite(
        f"INPUT/{old_file}",
        f"INPUT/{new_file}",
        api_key
    )
    
    return results

async def interactive_mode():
    """Run full interactive mode with all features"""
    print_banner()
    
    # Check for PDF files
    pdf_files = get_pdf_files()
    if not pdf_files:
        print("\n📁 Please add PDF files to INPUT/ directory and try again.")
        return 1
    
    # Get document pairs
    pairs = get_document_pairs(pdf_files)
    display_file_pairs(pairs)
    
    # Get user mode selection
    mode = get_user_mode_selection(pairs)
    if mode is None:
        return 1
    
    # Get API key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("⚠️  No OpenAI API key found. AI analysis will be limited.")
    
    try:
        if mode == "single":
            config, use_comprehensive = get_configuration_choice()
            await run_single_comparison(pairs[0][0], pairs[0][1], config, api_key, use_comprehensive)
            
        elif mode == "batch":
            config, use_comprehensive = get_configuration_choice()
            await run_batch_processing(pairs, config, api_key, use_comprehensive)
            
        elif mode == "custom":
            custom_pair = get_custom_file_selection(pdf_files)
            if custom_pair:
                config, use_comprehensive = get_configuration_choice()
                await run_single_comparison(custom_pair[0], custom_pair[1], config, api_key, use_comprehensive)
            
        elif mode == "benchmark":
            await run_benchmark_mode(pairs, api_key)
        
        print(f"\n📁 Reports saved in OUTPUT/ directory")
        return 0
        
    except KeyboardInterrupt:
        print("\n⚠️  Processing interrupted by user")
        return 130
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return 1

async def main():
    """Enhanced main function with backward compatibility"""
    parser = argparse.ArgumentParser(
        description='Enhanced ultra-fast document processor with interactive features',
        epilog='Examples:\n'
               '  python enhanced_run_optimized.py                    # Interactive mode\n'
               '  python enhanced_run_optimized.py --auto            # Auto-process first pair\n'
               '  python enhanced_run_optimized.py --batch           # Process all pairs\n'
               '  python enhanced_run_optimized.py old.pdf new.pdf   # Direct comparison',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    # Positional arguments for direct comparison
    parser.add_argument('old_pdf', nargs='?', help='Path to the old PDF document')
    parser.add_argument('new_pdf', nargs='?', help='Path to the new PDF document')
    
    # Mode arguments
    parser.add_argument('--auto', action='store_true', help='Auto-process first document pair')
    parser.add_argument('--batch', action='store_true', help='Process all document pairs')
    parser.add_argument('--benchmark', action='store_true', help='Run performance benchmark')
    
    # Configuration arguments  
    parser.add_argument('--config', '-c', 
                       choices=['regulatory_standard', 'maximum_speed', 'accuracy_focused', 'large_documents'],
                       default='regulatory_standard',
                       help='Configuration preset (default: regulatory_standard)')
    parser.add_argument('--api-key', '-k', help='OpenAI API key')
    parser.add_argument('--output-dir', '-o', default='OUTPUT', help='Output directory')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    
    args = parser.parse_args()
    
    # Set up API key
    api_key = args.api_key or os.getenv('OPENAI_API_KEY')
    
    # Create output directory
    Path(args.output_dir).mkdir(exist_ok=True)
    
    try:
        # Direct comparison mode
        if args.old_pdf and args.new_pdf:
            print_banner()
            print(f"📄 Direct comparison mode")
            
            if not Path(args.old_pdf).exists():
                print(f"❌ File not found: {args.old_pdf}")
                return 1
            if not Path(args.new_pdf).exists():
                print(f"❌ File not found: {args.new_pdf}")
                return 1
            
            manager = OptimizedWorkflowManager(api_key)
            results = await manager.run_optimized_comparison(args.old_pdf, args.new_pdf, args.config)
            print_comparison_results(results)
            return 0 if results.get('status') == 'success' else 1
        
        # Get PDF files from INPUT directory
        pdf_files = get_pdf_files()
        if not pdf_files:
            print("📁 Please add PDF files to INPUT/ directory")
            return 1
        
        pairs = get_document_pairs(pdf_files)
        
        # Auto mode - process first pair
        if args.auto:
            print_banner()
            if pairs:
                print(f"📄 Auto-processing first pair: {pairs[0][0]} → {pairs[0][1]}")
                await run_single_comparison(pairs[0][0], pairs[0][1], args.config, api_key)
            return 0
        
        # Batch mode - process all pairs
        if args.batch:
            print_banner()
            await run_batch_processing(pairs, args.config, api_key)
            return 0
        
        # Benchmark mode
        if args.benchmark:
            print_banner()
            await run_benchmark_mode(pairs, api_key)
            return 0
        
        # Default: Interactive mode
        return await interactive_mode()
        
    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user")
        return 130
    except Exception as e:
        print(f"\n❌ Error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        exit(exit_code)
    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user")
        exit(130)