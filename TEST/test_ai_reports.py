import asyncio
import os
from dotenv import load_dotenv
from optimized_workflow_manager_fixed import OptimizedWorkflowManager

async def test_with_ai():
    load_dotenv()
    api_key = os.getenv('OPENAI_API_KEY')
    print(f'API Key loaded: {api_key[:10] if api_key else None}...')
    
    manager = OptimizedWorkflowManager(api_key)
    
    # Run with regulatory_standard config (includes AI)
    old_pdf = 'INPUT/Regulatory Document 2021 CH-174-PHA- 1.pdf'
    new_pdf = 'INPUT/Regulatory Document 2024 CH-174-PHA- 1.pdf'
    
    print('🚀 Running with Regulatory Standard configuration (AI enabled)')
    results = await manager.run_optimized_comparison(old_pdf, new_pdf, 'regulatory_standard')
    
    if results.get('status') == 'success':
        print('✅ Success! HTML and PDF reports should be generated.')
        print(f'⏱️ Processing time: {results.get("processing_time", 0):.2f} seconds')
    else:
        print(f'❌ Failed: {results.get("error")}')

if __name__ == "__main__":
    asyncio.run(test_with_ai())