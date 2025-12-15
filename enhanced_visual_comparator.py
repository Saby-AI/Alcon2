"""
Enhanced Visual Document Comparator
Implements professional document comparison features with visual analytics

NOTE: This is an independent implementation using open-source libraries.
No proprietary software licenses or Adobe products are required.
"""

import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont
import base64
import io


@dataclass
class ChangeStatistics:
    """Statistics for document changes with professional visualization"""
    total_changes: int = 0
    insertions: int = 0
    deletions: int = 0
    replacements: int = 0
    style_changes: int = 0
    image_changes: int = 0
    annotation_changes: int = 0


class EnhancedVisualComparator:
    """Enhanced visual comparator with professional document analysis features"""
    
    def __init__(self):
        self.change_colors = {
            'insertion': '#4CAF50',      # Green
            'deletion': '#f44336',       # Red  
            'replacement': '#FFC107',    # Yellow/Orange
            'modification': '#FF9800',   # Orange
            'style_change': '#9C27B0',   # Purple
            'image_change': '#2196F3'    # Blue
        }
    
    def generate_visual_comparison_report(self, comparison_results: Dict[str, Any], 
                                        output_dir: str) -> Dict[str, str]:
        """Generate enhanced visual comparison report"""
        
        # Calculate statistics
        stats = self._calculate_change_statistics(comparison_results.get('changes', []))
        
        # Generate summary page
        summary_html = self._generate_summary_page(stats, comparison_results)
        
        # Generate side-by-side comparison
        sidebyside_html = self._generate_sidebyside_comparison(comparison_results)
        
        # Generate interactive dashboard
        dashboard_html = self._generate_interactive_dashboard(stats, comparison_results)
        
        # Save files
        output_path = Path(output_dir)
        
        summary_file = output_path / f"comparison_summary_{comparison_results.get('session_id', 'unknown')}.html"
        sidebyside_file = output_path / f"sidebyside_comparison_{comparison_results.get('session_id', 'unknown')}.html"
        dashboard_file = output_path / f"interactive_dashboard_{comparison_results.get('session_id', 'unknown')}.html"
        
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write(summary_html)
        
        with open(sidebyside_file, 'w', encoding='utf-8') as f:
            f.write(sidebyside_html)
            
        with open(dashboard_file, 'w', encoding='utf-8') as f:
            f.write(dashboard_html)
        
        return {
            'summary_report': str(summary_file),
            'sidebyside_comparison': str(sidebyside_file),
            'interactive_dashboard': str(dashboard_file)
        }
    
    def _calculate_change_statistics(self, changes: List[Dict]) -> ChangeStatistics:
        """Calculate detailed change statistics"""
        stats = ChangeStatistics()
        
        for change in changes:
            stats.total_changes += 1
            
            change_type = change.get('change_type', '')
            if isinstance(change_type, dict):
                change_type = change_type.get('value', '')
            
            change_type = str(change_type).lower()
            
            if 'insert' in change_type or 'add' in change_type:
                stats.insertions += 1
            elif 'delet' in change_type or 'remov' in change_type:
                stats.deletions += 1
            elif 'replac' in change_type or 'modif' in change_type:
                stats.replacements += 1
            elif 'style' in change_type or 'format' in change_type:
                stats.style_changes += 1
            elif 'image' in change_type or 'graphic' in change_type:
                stats.image_changes += 1
        
        return stats
    
    def _generate_summary_page(self, stats: ChangeStatistics, 
                             comparison_results: Dict[str, Any]) -> str:
        """Generate professional document comparison summary page"""
        
        metadata = comparison_results.get('metadata', {})
        
        # Generate pie chart data for changes
        chart_data = self._generate_chart_data(stats)
        
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Document Comparison Summary</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            min-height: 100vh;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            padding: 40px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
        }}
        .header {{
            text-align: center;
            margin-bottom: 40px;
            padding-bottom: 20px;
            border-bottom: 3px solid #667eea;
        }}
        .header h1 {{
            color: #667eea;
            font-size: 2.5em;
            margin: 0;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
        }}
        .summary-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 40px;
            margin-bottom: 40px;
        }}
        .stats-card {{
            background: linear-gradient(45deg, #f8f9fa, #e9ecef);
            padding: 30px;
            border-radius: 15px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }}
        .stats-card h2 {{
            color: #495057;
            margin-top: 0;
            font-size: 1.5em;
        }}
        .chart-container {{
            position: relative;
            height: 300px;
            margin: 20px 0;
        }}
        .stat-item {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 15px 0;
            border-bottom: 1px solid #dee2e6;
        }}
        .stat-item:last-child {{
            border-bottom: none;
        }}
        .stat-label {{
            font-weight: 600;
            color: #495057;
        }}
        .stat-value {{
            font-size: 1.2em;
            font-weight: bold;
            padding: 8px 15px;
            border-radius: 20px;
            color: white;
        }}
        .insertion {{ background: {self.change_colors['insertion']}; }}
        .deletion {{ background: {self.change_colors['deletion']}; }}
        .replacement {{ background: {self.change_colors['replacement']}; }}
        .style {{ background: {self.change_colors['style_change']}; }}
        .image {{ background: {self.change_colors['image_change']}; }}
        .document-info {{
            background: #f8f9fa;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
        }}
        .document-info h3 {{
            margin-top: 0;
            color: #495057;
        }}
        .nav-buttons {{
            text-align: center;
            margin-top: 40px;
        }}
        .nav-btn {{
            display: inline-block;
            padding: 15px 30px;
            margin: 0 10px;
            background: linear-gradient(45deg, #667eea, #764ba2);
            color: white;
            text-decoration: none;
            border-radius: 25px;
            font-weight: bold;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        }}
        .nav-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 Document Comparison Results</h1>
            <p style="font-size: 1.2em; color: #6c757d; margin: 10px 0;">
                Session: {metadata.get('session_id', 'N/A')} | 
                Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}
            </p>
        </div>

        <div class="document-info">
            <h3>📄 Documents Compared</h3>
            <p><strong>Original:</strong> {metadata.get('old_document', 'N/A')}</p>
            <p><strong>Updated:</strong> {metadata.get('new_document', 'N/A')}</p>
        </div>

        <div class="summary-grid">
            <div class="stats-card">
                <h2>📈 Change Statistics</h2>
                <div class="stat-item">
                    <span class="stat-label">Total Changes</span>
                    <span class="stat-value" style="background: #333;">{stats.total_changes}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Insertions</span>
                    <span class="stat-value insertion">{stats.insertions}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Deletions</span>
                    <span class="stat-value deletion">{stats.deletions}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Replacements</span>
                    <span class="stat-value replacement">{stats.replacements}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Style Changes</span>
                    <span class="stat-value style">{stats.style_changes}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Image Changes</span>
                    <span class="stat-value image">{stats.image_changes}</span>
                </div>
            </div>

            <div class="stats-card">
                <h2>🎯 Change Distribution</h2>
                <div class="chart-container">
                    <canvas id="changeChart"></canvas>
                </div>
            </div>
        </div>

        <div class="nav-buttons">
            <a href="sidebyside_comparison_{metadata.get('session_id', 'unknown')}.html" class="nav-btn">
                👀 View Side-by-Side Comparison
            </a>
            <a href="interactive_dashboard_{metadata.get('session_id', 'unknown')}.html" class="nav-btn">
                🎛️ Interactive Dashboard
            </a>
        </div>
    </div>

    <script>
        // Generate pie chart
        const ctx = document.getElementById('changeChart').getContext('2d');
        new Chart(ctx, {{
            type: 'doughnut',
            data: {{
                labels: ['Insertions', 'Deletions', 'Replacements', 'Style Changes', 'Image Changes'],
                datasets: [{{
                    data: [{stats.insertions}, {stats.deletions}, {stats.replacements}, {stats.style_changes}, {stats.image_changes}],
                    backgroundColor: [
                        '#4CAF50',  // Green for insertions
                        '#f44336',  // Red for deletions
                        '#FFC107',  // Yellow for replacements
                        '#9C27B0',  // Purple for style changes
                        '#2196F3'   // Blue for image changes
                    ],
                    borderWidth: 3,
                    borderColor: '#ffffff'
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{
                        position: 'bottom',
                        labels: {{
                            padding: 20,
                            font: {{
                                size: 14
                            }}
                        }}
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>
"""
        return html
    
    def _generate_sidebyside_comparison(self, comparison_results: Dict[str, Any]) -> str:
        """Generate professional side-by-side comparison interface"""
        
        metadata = comparison_results.get('metadata', {})
        changes = comparison_results.get('changes', [])
        
        # Group changes by page if possible
        changes_by_page = self._group_changes_by_page(changes)
        
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Professional Document Comparison</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 0;
            background: #f5f5f5;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            text-align: center;
            position: sticky;
            top: 0;
            z-index: 100;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .controls {{
            background: white;
            padding: 15px;
            border-bottom: 1px solid #ddd;
            display: flex;
            justify-content: space-between;
            align-items: center;
            position: sticky;
            top: 80px;
            z-index: 99;
        }}
        .filter-buttons {{
            display: flex;
            gap: 10px;
        }}
        .filter-btn {{
            padding: 8px 16px;
            border: 2px solid #667eea;
            background: white;
            color: #667eea;
            border-radius: 20px;
            cursor: pointer;
            transition: all 0.3s ease;
            font-size: 14px;
        }}
        .filter-btn.active {{
            background: #667eea;
            color: white;
        }}
        .navigation {{
            display: flex;
            gap: 10px;
        }}
        .nav-btn {{
            padding: 10px 20px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-weight: bold;
        }}
        .comparison-container {{
            display: grid;
            grid-template-columns: 1fr 300px 1fr;
            gap: 20px;
            padding: 20px;
            min-height: calc(100vh - 160px);
        }}
        .document-pane {{
            background: white;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 4px 10px rgba(0,0,0,0.1);
            overflow-y: auto;
        }}
        .document-title {{
            font-weight: bold;
            font-size: 1.2em;
            color: #333;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #667eea;
        }}
        .changes-panel {{
            background: white;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 4px 10px rgba(0,0,0,0.1);
            overflow-y: auto;
        }}
        .change-item {{
            padding: 15px;
            margin: 10px 0;
            border-radius: 8px;
            border-left: 4px solid;
            cursor: pointer;
            transition: all 0.3s ease;
            background: #f8f9fa;
        }}
        .change-item:hover {{
            transform: translateX(5px);
            box-shadow: 0 3px 8px rgba(0,0,0,0.2);
        }}
        .change-item.insertion {{
            border-left-color: {self.change_colors['insertion']};
        }}
        .change-item.deletion {{
            border-left-color: {self.change_colors['deletion']};
        }}
        .change-item.replacement {{
            border-left-color: {self.change_colors['replacement']};
        }}
        .change-item.modification {{
            border-left-color: {self.change_colors['modification']};
        }}
        .change-summary {{
            font-weight: bold;
            margin-bottom: 5px;
        }}
        .change-details {{
            font-size: 0.9em;
            color: #666;
            line-height: 1.4;
        }}
        .highlight {{
            padding: 3px 6px;
            border-radius: 4px;
            margin: 2px 0;
            display: inline-block;
        }}
        .highlight.insertion {{
            background: rgba(33, 150, 243, 0.2);
            border: 1px solid {self.change_colors['insertion']};
        }}
        .highlight.deletion {{
            background: rgba(244, 67, 54, 0.2);
            border: 1px solid {self.change_colors['deletion']};
            text-decoration: line-through;
        }}
        .highlight.replacement {{
            background: rgba(255, 193, 7, 0.2);
            border: 1px solid {self.change_colors['replacement']};
        }}
        .page-separator {{
            margin: 30px 0;
            padding: 10px;
            background: #e9ecef;
            border-radius: 5px;
            text-align: center;
            font-weight: bold;
            color: #495057;
        }}
        @media (max-width: 1200px) {{
            .comparison-container {{
                grid-template-columns: 1fr;
                gap: 10px;
            }}
            .changes-panel {{
                order: -1;
            }}
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>📄 Side-by-Side Document Comparison</h1>
        <p>Session: {metadata.get('session_id', 'N/A')}</p>
    </div>

    <div class="controls">
        <div class="filter-buttons">
            <button class="filter-btn active" onclick="filterChanges('all')">All Changes</button>
            <button class="filter-btn" onclick="filterChanges('insertion')">Insertions</button>
            <button class="filter-btn" onclick="filterChanges('deletion')">Deletions</button>
            <button class="filter-btn" onclick="filterChanges('replacement')">Replacements</button>
        </div>
        <div class="navigation">
            <button class="nav-btn" onclick="previousChange()">⬆ Previous</button>
            <button class="nav-btn" onclick="nextChange()">⬇ Next</button>
            <span id="changeCounter">Change 1 of {len(changes)}</span>
        </div>
    </div>

    <div class="comparison-container">
        <div class="document-pane">
            <div class="document-title">📄 Original Document</div>
            <div id="oldDocument">
                {self._render_document_content(changes, 'old')}
            </div>
        </div>

        <div class="changes-panel">
            <h3>🔍 Changes Detected ({len(changes)})</h3>
            <div id="changesList">
                {self._render_changes_list(changes)}
            </div>
        </div>

        <div class="document-pane">
            <div class="document-title">📄 Updated Document</div>
            <div id="newDocument">
                {self._render_document_content(changes, 'new')}
            </div>
        </div>
    </div>

    <script>
        let currentChangeIndex = 0;
        let filteredChanges = document.querySelectorAll('.change-item');
        
        function filterChanges(type) {{
            // Update filter button states
            document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
            event.target.classList.add('active');
            
            // Filter changes
            const changes = document.querySelectorAll('.change-item');
            filteredChanges = [];
            
            changes.forEach(change => {{
                if (type === 'all' || change.classList.contains(type)) {{
                    change.style.display = 'block';
                    filteredChanges.push(change);
                }} else {{
                    change.style.display = 'none';
                }}
            }});
            
            currentChangeIndex = 0;
            updateChangeCounter();
            if (filteredChanges.length > 0) highlightChange(0);
        }}
        
        function nextChange() {{
            if (currentChangeIndex < filteredChanges.length - 1) {{
                currentChangeIndex++;
                highlightChange(currentChangeIndex);
                updateChangeCounter();
            }}
        }}
        
        function previousChange() {{
            if (currentChangeIndex > 0) {{
                currentChangeIndex--;
                highlightChange(currentChangeIndex);
                updateChangeCounter();
            }}
        }}
        
        function highlightChange(index) {{
            // Remove previous highlights
            document.querySelectorAll('.change-item').forEach(item => {{
                item.style.background = '#f8f9fa';
            }});
            
            // Highlight current change
            if (filteredChanges[index]) {{
                filteredChanges[index].style.background = '#fff3cd';
                filteredChanges[index].scrollIntoView({{ behavior: 'smooth', block: 'center' }});
            }}
        }}
        
        function updateChangeCounter() {{
            document.getElementById('changeCounter').textContent = 
                `Change ${{currentChangeIndex + 1}} of ${{filteredChanges.length}}`;
        }}
        
        // Initialize
        updateChangeCounter();
        if (filteredChanges.length > 0) highlightChange(0);
    </script>
</body>
</html>
"""
        return html
    
    def _generate_interactive_dashboard(self, stats: ChangeStatistics, 
                                      comparison_results: Dict[str, Any]) -> str:
        """Generate interactive dashboard"""
        
        metadata = comparison_results.get('metadata', {})
        changes = comparison_results.get('changes', [])
        
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Interactive Comparison Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: #333;
            min-height: 100vh;
        }}
        .dashboard {{
            max-width: 1400px;
            margin: 0 auto;
        }}
        .dashboard-header {{
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }}
        .dashboard-header h1 {{
            font-size: 2.5em;
            margin: 0;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}
        .widgets-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .widget {{
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 8px 25px rgba(0,0,0,0.15);
            transition: transform 0.3s ease;
        }}
        .widget:hover {{
            transform: translateY(-5px);
        }}
        .widget-title {{
            font-size: 1.3em;
            font-weight: bold;
            margin-bottom: 20px;
            color: #2a5298;
        }}
        .metric {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 15px 0;
            border-bottom: 1px solid #eee;
        }}
        .metric:last-child {{
            border-bottom: none;
        }}
        .metric-label {{
            font-weight: 600;
        }}
        .metric-value {{
            font-size: 1.5em;
            font-weight: bold;
            color: #2a5298;
        }}
        .chart-widget {{
            grid-column: span 2;
        }}
        .chart-container {{
            position: relative;
            height: 400px;
        }}
        .changes-timeline {{
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 8px 25px rgba(0,0,0,0.15);
            margin-bottom: 20px;
        }}
        .timeline-item {{
            display: flex;
            align-items: center;
            padding: 15px;
            margin: 10px 0;
            border-radius: 8px;
            transition: all 0.3s ease;
        }}
        .timeline-item:hover {{
            background: #f8f9fa;
            transform: translateX(10px);
        }}
        .timeline-marker {{
            width: 20px;
            height: 20px;
            border-radius: 50%;
            margin-right: 15px;
            flex-shrink: 0;
        }}
        .timeline-content {{
            flex-grow: 1;
        }}
        .timeline-title {{
            font-weight: bold;
            margin-bottom: 5px;
        }}
        .timeline-details {{
            font-size: 0.9em;
            color: #666;
        }}
        .export-section {{
            text-align: center;
            margin-top: 30px;
        }}
        .export-btn {{
            display: inline-block;
            padding: 15px 30px;
            margin: 0 10px;
            background: linear-gradient(45deg, #667eea, #764ba2);
            color: white;
            text-decoration: none;
            border-radius: 25px;
            font-weight: bold;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        }}
        .export-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
        }}
    </style>
</head>
<body>
    <div class="dashboard">
        <div class="dashboard-header">
            <h1>🎛️ Interactive Comparison Dashboard</h1>
            <p style="font-size: 1.2em; opacity: 0.9;">
                Comprehensive analysis of document changes
            </p>
        </div>

        <div class="widgets-grid">
            <div class="widget">
                <div class="widget-title">📊 Quick Stats</div>
                <div class="metric">
                    <span class="metric-label">Total Changes</span>
                    <span class="metric-value">{stats.total_changes}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">High Impact</span>
                    <span class="metric-value">{len([c for c in changes if c.get('impact_level', '').lower() in ['high', 'critical']])}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Processing Time</span>
                    <span class="metric-value">{comparison_results.get('processing_time', 0):.1f}s</span>
                </div>
            </div>

            <div class="widget">
                <div class="widget-title">🎯 Change Breakdown</div>
                <div class="metric">
                    <span class="metric-label">Insertions</span>
                    <span class="metric-value" style="color: {self.change_colors['insertion']};">{stats.insertions}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Deletions</span>
                    <span class="metric-value" style="color: {self.change_colors['deletion']};">{stats.deletions}</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Replacements</span>
                    <span class="metric-value" style="color: {self.change_colors['replacement']};">{stats.replacements}</span>
                </div>
            </div>

            <div class="widget chart-widget">
                <div class="widget-title">📈 Change Distribution Analysis</div>
                <div class="chart-container">
                    <canvas id="distributionChart"></canvas>
                </div>
            </div>
        </div>

        <div class="changes-timeline">
            <div class="widget-title">⏱️ Changes Timeline</div>
            {self._render_changes_timeline(changes)}
        </div>

        <div class="export-section">
            <a href="comparison_summary_{metadata.get('session_id', 'unknown')}.html" class="export-btn">
                📋 View Summary Report
            </a>
            <a href="sidebyside_comparison_{metadata.get('session_id', 'unknown')}.html" class="export-btn">
                👥 Side-by-Side View
            </a>
            <a href="#" onclick="exportToPDF()" class="export-btn">
                📄 Export to PDF
            </a>
        </div>
    </div>

    <script>
        // Generate advanced chart
        const ctx = document.getElementById('distributionChart').getContext('2d');
        new Chart(ctx, {{
            type: 'bar',
            data: {{
                labels: ['Insertions', 'Deletions', 'Replacements', 'Style Changes', 'Image Changes'],
                datasets: [{{
                    label: 'Number of Changes',
                    data: [{stats.insertions}, {stats.deletions}, {stats.replacements}, {stats.style_changes}, {stats.image_changes}],
                    backgroundColor: [
                        '#4CAF50',  // Green for insertions
                        '#f44336',  // Red for deletions
                        '#FFC107',  // Yellow for replacements
                        '#9C27B0',  // Purple for style changes
                        '#2196F3'   // Blue for image changes
                    ],
                    borderRadius: 10,
                    borderSkipped: false,
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{
                        display: false
                    }}
                }},
                scales: {{
                    y: {{
                        beginAtZero: true,
                        ticks: {{
                            stepSize: 1
                        }}
                    }}
                }}
            }}
        }});
        
        function exportToPDF() {{
            window.print();
        }}
    </script>
</body>
</html>
"""
        return html
    
    def _generate_chart_data(self, stats: ChangeStatistics) -> Dict:
        """Generate chart data for visualization"""
        return {
            'labels': ['Insertions', 'Deletions', 'Replacements', 'Style Changes', 'Image Changes'],
            'data': [stats.insertions, stats.deletions, stats.replacements, 
                    stats.style_changes, stats.image_changes]
        }
    
    def _group_changes_by_page(self, changes: List[Dict]) -> Dict[int, List[Dict]]:
        """Group changes by page number"""
        changes_by_page = {}
        
        for change in changes:
            # Try to extract page number from change data
            page = change.get('page', 1)
            if isinstance(page, dict):
                page = page.get('number', 1)
            
            if page not in changes_by_page:
                changes_by_page[page] = []
            changes_by_page[page].append(change)
        
        return changes_by_page
    
    def _render_document_content(self, changes: List[Dict], doc_type: str) -> str:
        """Render document content with highlighted changes"""
        content = ""
        
        for i, change in enumerate(changes[:20]):  # Limit for demo
            change_type_data = change.get('change_type', 'unknown')
            if isinstance(change_type_data, dict):
                change_type = change_type_data.get('value', 'unknown')
            else:
                change_type = str(change_type_data)
            
            change_type = change_type.lower()
            
            if doc_type == 'old':
                element = change.get('old_element') or {}
                if 'delet' in change_type or 'remov' in change_type:
                    text = element.get('content', f'Deleted content {i+1}')
                    content += f'<div class="highlight deletion" id="change-{i}">{text}</div><br>'
                elif 'replac' in change_type:
                    text = element.get('content', f'Original text {i+1}')
                    content += f'<div class="highlight replacement" id="change-{i}">{text}</div><br>'
                else:
                    content += f'<div id="change-{i}">Original context for change {i+1}</div><br>'
            else:  # new document
                element = change.get('new_element') or {}
                if 'insert' in change_type or 'add' in change_type:
                    text = element.get('content', f'Inserted content {i+1}')
                    content += f'<div class="highlight insertion" id="change-{i}">{text}</div><br>'
                elif 'replac' in change_type:
                    text = element.get('content', f'Updated text {i+1}')
                    content += f'<div class="highlight replacement" id="change-{i}">{text}</div><br>'
                else:
                    content += f'<div id="change-{i}">Updated context for change {i+1}</div><br>'
        
        return content if content else "<p>No changes detected in this view.</p>"
    
    def _render_changes_list(self, changes: List[Dict]) -> str:
        """Render the changes list panel"""
        content = ""
        
        for i, change in enumerate(changes):
            change_type_data = change.get('change_type', 'unknown')
            if isinstance(change_type_data, dict):
                change_type = change_type_data.get('value', 'unknown')
            else:
                change_type = str(change_type_data)
            
            change_class = change_type.lower()
            ai_analysis = change.get('ai_analysis') or {}
            summary = ai_analysis.get('summary', 'No summary available')
            
            content += f'''
            <div class="change-item {change_class}" onclick="scrollToChange({i})">
                <div class="change-summary">{change_type.title()} #{i+1}</div>
                <div class="change-details">{summary}</div>
            </div>
            '''
        
        return content
    
    def _render_changes_timeline(self, changes: List[Dict]) -> str:
        """Render changes timeline"""
        content = ""
        
        for i, change in enumerate(changes[:10]):  # Limit for readability
            change_type_data = change.get('change_type', 'unknown')
            if isinstance(change_type_data, dict):
                change_type = change_type_data.get('value', 'unknown')
            else:
                change_type = str(change_type_data)
            
            color = self.change_colors.get(change_type.lower(), '#999')
            ai_analysis = change.get('ai_analysis') or {}
            summary = ai_analysis.get('summary', 'Change detected')
            
            content += f'''
            <div class="timeline-item">
                <div class="timeline-marker" style="background: {color};"></div>
                <div class="timeline-content">
                    <div class="timeline-title">{change_type.title()}</div>
                    <div class="timeline-details">{summary}</div>
                </div>
            </div>
            '''
        
        return content