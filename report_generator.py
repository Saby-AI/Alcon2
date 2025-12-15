"""
Enhanced Report Generation Module with Redline Comparison Features

This module extends the original report generator with:
1. Strikethrough formatting for deletions (red)
2. Underline formatting for additions (green/blue)
3. Enhanced HTML styling with side-by-side comparison
4. PDF export functionality with formatting preserved
"""

import json
import time
from pathlib import Path
from typing import List, Dict, Any
try:
    from weasyprint import HTML, CSS
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False
    print("Warning: WeasyPrint not available. PDF export will be disabled.")

class EnhancedReportGenerator:
    """Enhanced report generator with redline comparison features."""

    def __init__(self, changes: List, metadata: Dict, summary: Dict):
        """
        Initialize the enhanced report generator.

        Args:
            changes: A list of ChangeEvent objects.
            metadata: A dictionary of document metadata.
            summary: A dictionary of comparison summary statistics.
        """
        self.changes = changes
        self.metadata = metadata
        self.summary = summary
        self.template_dir = Path(__file__).parent / 'templates'
        
        # Debug: Print metadata to see what we're receiving
        print(f"   🐛 ReportGenerator metadata: {metadata}")
        print(f"   🐛 old_document: '{metadata.get('old_document', 'KEY_MISSING')}'")
        print(f"   🐛 new_document: '{metadata.get('new_document', 'KEY_MISSING')}')")

    def generate_all_reports(self, output_dir: str) -> Dict[str, str]:
        """Generate all report types including enhanced versions."""
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)

        markdown_path = self.generate_markdown_report(output_dir)
        html_path = self.generate_enhanced_html_report(output_dir)
        redline_html_path = self.generate_redline_comparison(output_dir)

        reports = {
            "markdown_report": str(markdown_path),
            "enhanced_html_report": str(html_path),
            "redline_comparison": str(redline_html_path),
        }

        # Generate PDF if WeasyPrint is available
        if WEASYPRINT_AVAILABLE:
            pdf_path = self.export_html_to_pdf(redline_html_path, output_dir)
            reports["redline_pdf"] = str(pdf_path)

        return reports

    def generate_markdown_report(self, output_dir: Path) -> Path:
        """Generates a Markdown summary report."""
        report_path = output_dir / f"summary_{self.metadata['session_id']}.md"

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(self._get_markdown_content())

        return report_path

    def generate_enhanced_html_report(self, output_dir: Path) -> Path:
        """Generates an enhanced interactive HTML report with better styling."""
        report_path = output_dir / f"enhanced_report_{self.metadata['session_id']}.html"

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(self._get_enhanced_html_content())

        return report_path

    def generate_redline_comparison(self, output_dir: Path) -> Path:
        """Generates a redline-style comparison with strikethrough and underline."""
        report_path = output_dir / f"redline_comparison_{self.metadata['session_id']}.html"

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(self._get_redline_html_content())

        return report_path

    def export_html_to_pdf(self, html_path: Path, output_dir: Path) -> Path:
        """Export HTML comparison to PDF with formatting preserved."""
        if not WEASYPRINT_AVAILABLE:
            raise ImportError("WeasyPrint is required for PDF export. Install with: pip install weasyprint")

        pdf_path = output_dir / f"redline_comparison_{self.metadata['session_id']}.pdf"

        # Read HTML content
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()

        # Generate PDF
        HTML(string=html_content).write_pdf(pdf_path)

        return pdf_path

    def _get_markdown_content(self) -> str:
        """Constructs the content for the Markdown report."""

        md = f"# Document Comparison Summary\n\n"
        md += f"**Comparison Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        md += f"**Session ID:** `{self.metadata['session_id']}`\n\n"
        md += f"**Documents Compared:**\n"
        md += f"- **Old:** `{self.metadata['old_document']}`\n"
        md += f"- **New:** `{self.metadata['new_document']}`\n\n"

        md += "## Change Statistics\n\n"
        md += f"- **Total Changes:** {self.summary.get('total_changes', 0)}\n"
        md += f"- **Added:** {self.summary.get('added', 0)}\n"
        md += f"- **Removed:** {self.summary.get('removed', 0)}\n"
        md += f"- **Modified:** {self.summary.get('modified', 0)}\n"
        md += f"- **Moved:** {self.summary.get('moved', 0)}\n\n"

        impact_dist = self.summary.get('impact', {})
        md += "## Impact Assessment\n\n"
        md += f"- **Low Impact:** {impact_dist.get('low', 0)}\n"
        md += f"- **Medium Impact:** {impact_dist.get('medium', 0)}\n"
        md += f"- **High Impact:** {impact_dist.get('high', 0)}\n\n"

        md += "## Key Changes Summary\n\n"
        high_impact_changes = [c for c in self.changes if c.get('impact_level') in ['high', 'critical']]

        if not high_impact_changes:
            md += "No high-impact changes were detected.\n\n"
        else:
            for i, change in enumerate(high_impact_changes[:5], 1):
                ai_analysis = change.get('ai_analysis') or {}
                summary = ai_analysis.get('summary', 'No AI summary available.')

                change_type_data = change.get('change_type', 'Unknown')
                if isinstance(change_type_data, dict):
                    change_type_str = change_type_data.get('value', 'Unknown').replace('_', ' ').title()
                else:
                    change_type_str = str(change_type_data).replace('_', ' ').title()

                impact_level_str = change.get('impact_level', 'Unknown').title()

                md += f"### {i}. {change_type_str} - Impact: {impact_level_str}\n"
                md += f"> {summary}\n\n"

        md += "## Full Report\n\n"
        md += f"For a detailed, interactive view of all changes, open the [enhanced HTML report](enhanced_report_{self.metadata['session_id']}.html).\n"
        md += f"For a redline comparison view, open the [redline comparison](redline_comparison_{self.metadata['session_id']}.html).\n"

        return md

    def _get_enhanced_html_content(self) -> str:
        """Constructs enhanced HTML with better styling and PDF export button."""
        
        # Get document names and statistics
        old_doc = self.metadata.get('old_document', 'Unknown Document')
        new_doc = self.metadata.get('new_document', 'Unknown Document')
        session_id = self.metadata.get('session_id', 'unknown')
        
        # Extract statistics for charts
        added_count = self.summary.get('added', 0)
        removed_count = self.summary.get('removed', 0)
        modified_count = self.summary.get('modified', 0)
        moved_count = self.summary.get('moved', 0)
        total_changes = self.summary.get('total_changes', len(self.changes))
        
        impact_stats = self.summary.get('impact', {})
        high_impact = impact_stats.get('high', 0)
        medium_impact = impact_stats.get('medium', 0)
        low_impact = impact_stats.get('low', 0)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Enhanced Document Comparison</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            min-height: 800px;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            border: 1px solid #e0e0e0;
            overflow: hidden;
        }}

        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}

        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
            font-weight: bold;
        }}

        .header-info {{
            font-size: 1.1em;
            opacity: 0.95;
            margin-top: 15px;
        }}

        .toolbar {{
            background: #f8f9fa;
            padding: 20px 40px;
            border-bottom: 2px solid #e9ecef;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 15px;
        }}

        .stats-summary {{
            display: flex;
            gap: 30px;
            flex-wrap: wrap;
        }}

        .stat-badge {{
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 10px 20px;
            background: white;
            border-radius: 25px;
            border: 1px solid #e0e0e0;
            font-weight: 600;
        }}

        .stat-badge .count {{
            font-size: 1.3em;
            font-weight: bold;
        }}

        .stat-added .count {{ color: #4CAF50; }}
        .stat-removed .count {{ color: #f44336; }}
        .stat-modified .count {{ color: #ff9800; }}

        .action-buttons {{
            display: flex;
            gap: 10px;
        }}

        .btn {{
            padding: 12px 24px;
            border: none;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            text-decoration: none;
            display: inline-block;
        }}

        .btn-primary {{
            background: #667eea;
            color: white;
        }}

        .btn-primary:hover {{
            background: #5568d3;
            transform: translateY(-2px);
            border: 1px solid #4a5bcb;
        }}

        .btn-secondary {{
            background: #6c757d;
            color: white;
        }}

        .btn-secondary:hover {{
            background: #5a6268;
            transform: translateY(-2px);
        }}

        .btn-info {{
            background: #17a2b8;
            color: white;
        }}

        .btn-info:hover {{
            background: #138496;
            transform: translateY(-2px);
        }}
        
        .added-content {{
            background: #e8f5e9;
            padding: 15px;
            border-radius: 8px;
            border-left: 4px solid #4CAF50;
        }}
        
        .removed-content {{
            background: #ffebee;
            padding: 15px;
            border-radius: 8px;
            border-left: 4px solid #f44336;
        }}
        
        .comparison-box {{
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            margin-top: 10px;
        }}
        
        .before-content {{
            background: #ffebee;
            padding: 10px;
            border-radius: 5px;
            margin-bottom: 10px;
            border-left: 3px solid #f44336;
        }}
        
        .after-content {{
            background: #e8f5e9;
            padding: 10px;
            border-radius: 5px;
            border-left: 3px solid #4CAF50;
        }}

        .content {{
            padding: 40px;
        }}

        .comparison-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
            margin-bottom: 40px;
        }}

        .document-panel {{
            background: #f8f9fa;
            border-radius: 10px;
            padding: 25px;
            border: 1px solid #e0e0e0;
        }}

        .panel-title {{
            font-size: 1.4em;
            font-weight: bold;
            margin-bottom: 20px;
            padding-bottom: 15px;
            border-bottom: 3px solid #667eea;
            color: #333;
        }}

        .change-item {{
            background: white;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 15px;
            border-left: 5px solid #ddd;
            transition: all 0.3s ease;
        }}

        .change-item:hover {{
            transform: translateX(5px);
            border: 2px solid #667eea;
        }}

        .change-item.added {{
            border-left-color: #4CAF50;
            background: linear-gradient(to right, #e8f5e9 0%, white 10%);
        }}

        .change-item.removed {{
            border-left-color: #f44336;
            background: linear-gradient(to right, #ffebee 0%, white 10%);
        }}

        .change-item.modified {{
            border-left-color: #ff9800;
            background: linear-gradient(to right, #fff3e0 0%, white 10%);
        }}

        .change-item.moved {{
            border-left-color: #2196F3;
            background: linear-gradient(to right, #e3f2fd 0%, white 10%);
        }}

        .change-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }}

        .change-type {{
            font-weight: bold;
            font-size: 1.1em;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .impact-badge {{
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: bold;
            text-transform: uppercase;
        }}

        .impact-high {{
            background: #f44336;
            color: white;
        }}

        .impact-medium {{
            background: #ff9800;
            color: white;
        }}

        .impact-low {{
            background: #4CAF50;
            color: white;
        }}

        .change-content {{
            margin: 15px 0;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 5px;
            font-family: 'Courier New', monospace;
            font-size: 0.95em;
            line-height: 1.6;
        }}

        .content-label {{
            font-weight: bold;
            color: #666;
            margin-bottom: 5px;
            font-family: 'Segoe UI', sans-serif;
        }}

        .ai-summary {{
            margin-top: 15px;
            padding: 15px;
            background: #e3f2fd;
            border-left: 4px solid #2196F3;
            border-radius: 5px;
            font-style: italic;
            color: #1565c0;
        }}

        .ai-summary-label {{
            font-weight: bold;
            font-style: normal;
            margin-bottom: 8px;
            display: block;
        }}

        @media print {{
            body {{
                background: white;
                padding: 0;
            }}

            .toolbar, .action-buttons {{
                display: none;
            }}

            .container {{
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 Enhanced Document Comparison</h1>
            <div class="header-info">
                <div><strong>Session ID:</strong> {self.metadata['session_id']}</div>
                <div><strong>Comparison Date:</strong> {time.strftime('%Y-%m-%d %H:%M:%S')}</div>
            </div>
        </div>

        <div class="toolbar">
            <div class="stats-summary">
                <div class="stat-badge stat-added">
                    <span>✅ Added:</span>
                    <span class="count">{added_count}</span>
                </div>
                <div class="stat-badge stat-removed">
                    <span>❌ Removed:</span>
                    <span class="count">{removed_count}</span>
                </div>
                <div class="stat-badge stat-modified">
                    <span>✏️ Modified:</span>
                    <span class="count">{modified_count}</span>
                </div>
                <div class="stat-badge">
                    <span>📊 Total:</span>
                    <span class="count">{total_changes}</span>
                </div>
            </div>

            <div class="action-buttons">
                <a href="redline_comparison_{session_id}.html" class="btn btn-primary">
                    📝 View Redline Comparison
                </a>
                <button onclick="toggleCharts()" class="btn btn-info">
                    📊 Toggle Statistics
                </button>
                <button onclick="window.print()" class="btn btn-secondary">
                    🖨️ Print / Save as PDF
                </button>
            </div>
        </div>

        <div class="charts-section" id="chartsSection" style="display: none; padding: 40px; background: #f8f9fa;">
            <h2 style="text-align: center; margin-bottom: 30px; color: #333;">📊 Interactive Statistics</h2>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 40px; margin-bottom: 30px;">
                <div style="background: white; padding: 25px; border-radius: 15px; border: 2px solid #e0e0e0;">
                    <h3 style="text-align: center; margin-bottom: 20px; color: #667eea;">Change Distribution</h3>
                    <canvas id="changeChart" width="400" height="300"></canvas>
                </div>
                <div style="background: white; padding: 25px; border-radius: 15px; border: 2px solid #e0e0e0;">
                    <h3 style="text-align: center; margin-bottom: 20px; color: #667eea;">Impact Assessment</h3>
                    <canvas id="impactChart" width="400" height="300"></canvas>
                </div>
            </div>
        </div>

        <div class="content">
            <div class="comparison-grid">
                <div class="document-panel">
                    <div class="panel-title">📄 Original Document</div>
                    <p><strong>File:</strong> {old_doc}</p>
                </div>

                <div class="document-panel">
                    <div class="panel-title">📄 Updated Document</div>
                    <p><strong>File:</strong> {new_doc}</p>
                </div>
            </div>

            <h2 style="margin-bottom: 30px; color: #333;">All Changes ({len(self.changes)})</h2>
"""

        # Add all changes
        for i, change in enumerate(self.changes):
            change_type_data = change.get('change_type', 'unknown')
            if isinstance(change_type_data, dict):
                change_type = change_type_data.get('value', 'unknown')
            else:
                change_type = str(change_type_data)

            impact = change.get('impact_level', 'low')
            ai_analysis = change.get('ai_analysis') or {}
            summary = ai_analysis.get('summary', 'No AI summary available.')

            html += f'<div class="change-item {change_type}" id="change-{i}">'
            html += f'<div class="change-header">'
            html += f'<span class="change-type">{change_type}</span>'
            html += f'<span class="impact-badge impact-{impact}">{impact}</span>'
            html += f'</div>'

            if change_type == 'added':
                new_element = change.get('new_element') or {}
                content = new_element.get('content', 'N/A')
                page_num = new_element.get('page_number')
                page_info = f" (Page {page_num})" if page_num else ""
                html += f'<div class="change-content">'
                html += f'<div class="content-label">✅ New Content Added{page_info}:</div>'
                html += f'<div class="added-content">{self._escape_html(content)}</div>'
                html += f'</div>'
            elif change_type == 'removed':
                old_element = change.get('old_element') or {}
                content = old_element.get('content', 'N/A')
                page_num = old_element.get('page_number')
                page_info = f" (Was on Page {page_num})" if page_num else ""
                html += f'<div class="change-content">'
                html += f'<div class="content-label">🗑️ Content Removed{page_info}:</div>'
                html += f'<div class="removed-content">{self._escape_html(content)}</div>'
                html += f'</div>'
            elif change_type == 'modified':
                old_element = change.get('old_element') or {}
                new_element = change.get('new_element') or {}
                old_content = old_element.get('content', 'N/A')
                new_content = new_element.get('content', 'N/A')
                old_page = old_element.get('page_number')
                new_page = new_element.get('page_number')
                
                # Determine page movement context
                if old_page and new_page:
                    if old_page == new_page:
                        page_info = f" (Page {old_page})"
                        label = "📝 Content Modified"
                    else:
                        page_info = f" (Page {old_page} → {new_page})"
                        label = "📝 Content Modified & Relocated"
                else:
                    page_info = ""
                    label = "📝 Content Modified"
                    
                html += f'<div class="change-content">'
                html += f'<div class="content-label">{label}{page_info}:</div>'
                html += f'<div class="comparison-box">'
                html += f'<div class="before-content"><strong>Before:</strong> {self._escape_html(old_content)}</div>'
                html += f'<div class="after-content"><strong>After:</strong> {self._escape_html(new_content)}</div>'
                html += f'</div>'
                html += f'</div>'
            elif change_type == 'moved':
                new_element = change.get('new_element') or {}
                old_element = change.get('old_element') or {}
                old_content = old_element.get('content', 'N/A')
                new_content = new_element.get('content', 'N/A')
                old_page = old_element.get('page_number')
                new_page = new_element.get('page_number')
                
                # Check if this is actually a content modification rather than a move
                if old_content != new_content:
                    # This is content modification, not a pure move
                    if old_page and new_page:
                        if old_page == new_page:
                            page_info = f" (Page {old_page})"
                        else:
                            page_info = f" (Page {old_page} → {new_page})"
                    else:
                        page_info = ""
                    html += f'<div class="change-content">'
                    html += f'<div class="content-label">🔄 Modified Content{page_info}:</div>'
                    html += f'<div><strong>Before:</strong> {self._escape_html(old_content)}</div>'
                    html += f'<div><strong>After:</strong> {self._escape_html(new_content)}</div>'
                    html += f'</div>'
                elif old_page and new_page and old_page != new_page:
                    # Only show as moved if pages actually differ
                    page_info = f" (Moved from Page {old_page} to Page {new_page})"
                    html += f'<div class="change-content">'
                    html += f'<div class="content-label">🔄 Moved Content{page_info}:</div>'
                    html += f'<div>{self._escape_html(new_content)}</div>'
                    html += f'</div>'
                else:
                    # Same page or missing page info - treat as content change, not move
                    page_info = f" (Page {new_page})" if new_page else ""
                    html += f'<div class="change-content">'
                    html += f'<div class="content-label">🔄 Content Updated{page_info}:</div>'
                    html += f'<div>{self._escape_html(new_content)}</div>'
                    html += f'</div>'

            html += f'<div class="ai-summary">'
            html += f'<span class="ai-summary-label">🤖 AI Analysis:</span>'
            html += f'{self._escape_html(summary)}'
            html += f'</div>'
            html += '</div>'

        html += """
        </div>
    </div>

    <script>
        // Smooth scroll to changes
        document.querySelectorAll('a[href^="#change-"]').forEach(anchor => {
            anchor.addEventListener('click', function (e) {
                e.preventDefault();
                const target = document.querySelector(this.getAttribute('href'));
                if (target) {
                    target.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    target.style.animation = 'highlight 1s ease';
                }
            });
        });

        // Add highlight animation
        const style = document.createElement('style');
        style.textContent = `
            @keyframes highlight {
                0%, 100% { background: inherit; }
                50% { background: #fff3cd; }
            }
        `;
        document.head.appendChild(style);
        
        // Toggle charts visibility
        function toggleCharts() {{
            const chartsSection = document.getElementById('chartsSection');
            const isVisible = chartsSection.style.display !== 'none';
            chartsSection.style.display = isVisible ? 'none' : 'block';
            
            if (!isVisible && !window.chartsInitialized) {{
                initializeCharts();
                window.chartsInitialized = true;
            }}
        }}
        
        // Calculate statistics for charts
        const stats = calculateStats();
        
        function calculateStats() {{
            const added = {added_count};
            const removed = {removed_count};
            const modified = {modified_count};
            const moved = {moved_count};
            
            const high = {high_impact};
            const medium = {medium_impact};
            const low = {low_impact};
            
            return {{
                changes: [added, removed, modified, moved],
                impact: [high, medium, low]
            }};
        }}
        
        // Initialize interactive charts
        function initializeCharts() {{
            // Change Distribution Chart
            const changeCtx = document.getElementById('changeChart').getContext('2d');
            new Chart(changeCtx, {{
                type: 'doughnut',
                data: {{
                    labels: ['Added', 'Removed', 'Modified', 'Moved'],
                    datasets: [{{
                        data: stats.changes,
                        backgroundColor: ['#4CAF50', '#f44336', '#ff9800', '#2196F3'],
                        borderWidth: 2,
                        borderColor: '#fff'
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{
                            position: 'bottom',
                            labels: {{
                                padding: 15,
                                usePointStyle: true
                            }}
                        }}
                    }}
                }}
            }});
            
            // Impact Assessment Chart
            const impactCtx = document.getElementById('impactChart').getContext('2d');
            new Chart(impactCtx, {{
                type: 'bar',
                data: {{
                    labels: ['High Impact', 'Medium Impact', 'Low Impact'],
                    datasets: [{{
                        label: 'Number of Changes',
                        data: stats.impact,
                        backgroundColor: ['#dc3545', '#ffc107', '#28a745'],
                        borderColor: ['#dc3545', '#ffc107', '#28a745'],
                        borderWidth: 1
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
        }}
    </script>
</body>
</html>
"""
        return html

    def _get_redline_html_content(self) -> str:
        """Constructs redline-style HTML with strikethrough and underline formatting."""

        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Redline Document Comparison</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: 'Times New Roman', Times, serif;
            background: #f5f5f5;
            padding: 20px;
            line-height: 1.8;
        }}

        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border: 1px solid #ddd;
        }}

        .header {{
            background: #2c3e50;
            color: white;
            padding: 30px 40px;
            border-bottom: 5px solid #3498db;
        }}

        .header h1 {{
            font-size: 2em;
            margin-bottom: 15px;
        }}

        .header-info {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-top: 20px;
            font-size: 0.95em;
        }}

        .info-item {{
            background: rgba(255,255,255,0.1);
            padding: 10px 15px;
            border-radius: 5px;
        }}

        .info-label {{
            font-weight: bold;
            display: block;
            margin-bottom: 5px;
            opacity: 0.8;
        }}

        .toolbar {{
            background: #ecf0f1;
            padding: 15px 40px;
            border-bottom: 1px solid #bdc3c7;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}

        .legend {{
            display: flex;
            gap: 25px;
            flex-wrap: wrap;
        }}

        .legend-item {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.9em;
        }}

        .legend-sample {{
            padding: 3px 10px;
            border-radius: 3px;
            font-weight: bold;
        }}

        .sample-deleted {{
            text-decoration: line-through;
            color: #c0392b;
            background: #fadbd8;
        }}

        .sample-inserted {{
            text-decoration: underline;
            color: #27ae60;
            background: #d5f4e6;
        }}

        .sample-modified {{
            background: #fff3cd;
            color: #856404;
        }}

        .export-btn {{
            padding: 10px 20px;
            background: #3498db;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-weight: bold;
            transition: all 0.3s ease;
        }}

        .export-btn:hover {{
            background: #2980b9;
            transform: translateY(-2px);
        }}

        .document-content {{
            padding: 40px;
        }}

        .section {{
            margin-bottom: 30px;
            padding: 25px;
            background: #fafafa;
            border-radius: 8px;
            border: 1px solid #e0e0e0;
        }}

        .section-title {{
            font-size: 1.3em;
            font-weight: bold;
            margin-bottom: 20px;
            color: #2c3e50;
            padding-bottom: 10px;
            border-bottom: 2px solid #3498db;
        }}

        .comparison-text {{
            font-size: 1.05em;
            line-height: 2;
            padding: 20px;
            background: white;
            border-radius: 5px;
            border: 1px solid #e0e0e0;
        }}

        /* Redline formatting styles */
        .deleted {{
            text-decoration: line-through;
            color: #c0392b;
            background-color: #fadbd8;
            padding: 2px 4px;
            border-radius: 3px;
            font-weight: 500;
        }}

        .inserted {{
            text-decoration: underline;
            text-decoration-color: #27ae60;
            text-decoration-thickness: 2px;
            color: #27ae60;
            background-color: #d5f4e6;
            padding: 2px 4px;
            border-radius: 3px;
            font-weight: 500;
        }}

        .modified {{
            background-color: #fff3cd;
            padding: 2px 4px;
            border-radius: 3px;
            border-left: 3px solid #ffc107;
            padding-left: 8px;
        }}

        .modified .old-text {{
            text-decoration: line-through;
            color: #856404;
            margin-right: 8px;
        }}

        .modified .new-text {{
            text-decoration: underline;
            text-decoration-color: #856404;
            color: #856404;
            font-weight: 500;
        }}

        .change-marker {{
            display: inline-block;
            width: 20px;
            height: 20px;
            line-height: 20px;
            text-align: center;
            border-radius: 50%;
            font-size: 0.7em;
            font-weight: bold;
            color: white;
            margin-right: 5px;
            vertical-align: middle;
        }}

        .marker-add {{ background: #27ae60; }}
        .marker-del {{ background: #c0392b; }}
        .marker-mod {{ background: #f39c12; }}

        .side-by-side {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
            margin-top: 30px;
        }}

        .side-panel {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            border: 2px solid #e0e0e0;
        }}

        .side-panel-title {{
            font-weight: bold;
            font-size: 1.1em;
            margin-bottom: 15px;
            padding: 10px;
            background: #ecf0f1;
            border-radius: 5px;
            text-align: center;
        }}

        .old-version {{ border-color: #e74c3c; }}
        .new-version {{ border-color: #2ecc71; }}

        .old-version .side-panel-title {{ background: #fadbd8; color: #c0392b; }}
        .new-version .side-panel-title {{ background: #d5f4e6; color: #27ae60; }}

        @media print {{
            body {{ background: white; padding: 0; }}
            .toolbar {{ display: none; }}
            .container {{ border: none; }}
        }}

        @page {{
            margin: 2cm;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📝 Redline Document Comparison</h1>
            <div class="header-info">
                <div class="info-item">
                    <span class="info-label">Original Document:</span>
                    {self.metadata['old_document']}
                </div>
                <div class="info-item">
                    <span class="info-label">Updated Document:</span>
                    {self.metadata['new_document']}
                </div>
                <div class="info-item">
                    <span class="info-label">Session ID:</span>
                    {self.metadata['session_id']}
                </div>
                <div class="info-item">
                    <span class="info-label">Comparison Date:</span>
                    {time.strftime('%Y-%m-%d %H:%M:%S')}
                </div>
            </div>
        </div>

        <div class="toolbar">
            <div class="legend">
                <div class="legend-item">
                    <span class="legend-sample sample-deleted">Deleted Text</span>
                    <span>= Removed content (strikethrough, red)</span>
                </div>
                <div class="legend-item">
                    <span class="legend-sample sample-inserted">Inserted Text</span>
                    <span>= Added content (underline, green)</span>
                </div>
                <div class="legend-item">
                    <span class="legend-sample sample-modified">Modified</span>
                    <span>= Changed content (highlighted, yellow)</span>
                </div>
            </div>
            <button onclick="window.print()" class="export-btn">
                🖨️ Export to PDF
            </button>
        </div>

        <div class="document-content">
            <div class="section">
                <div class="section-title">📊 Summary of Changes</div>
                <div class="comparison-text">
                    <p><strong>Total Changes:</strong> {self.summary.get('total_changes', 0)}</p>
                    <p><strong>Additions:</strong> <span class="inserted">{self.summary.get('added', 0)} items added</span></p>
                    <p><strong>Deletions:</strong> <span class="deleted">{self.summary.get('removed', 0)} items removed</span></p>
                    <p><strong>Modifications:</strong> <span class="modified">{self.summary.get('modified', 0)} items modified</span></p>
                </div>
            </div>
"""

        # Group changes for better presentation
        added_changes = [c for c in self.changes if self._get_change_type(c) == 'added']
        removed_changes = [c for c in self.changes if self._get_change_type(c) == 'removed']
        modified_changes = [c for c in self.changes if self._get_change_type(c) == 'modified']

        # Unified view with inline changes
        html += '<div class="section">'
        html += '<div class="section-title">📄 Unified Document View (Redline Format)</div>'
        html += '<div class="comparison-text">'

        for i, change in enumerate(self.changes[:50]):  # Limit for readability
            change_type = self._get_change_type(change)

            if change_type == 'added':
                new_element = change.get('new_element') or {}
                content = new_element.get('content', 'N/A')
                html += f'<span class="change-marker marker-add">+</span>'
                html += f'<span class="inserted">{self._escape_html(content)}</span> '

            elif change_type == 'removed':
                old_element = change.get('old_element') or {}
                content = old_element.get('content', 'N/A')
                html += f'<span class="change-marker marker-del">-</span>'
                html += f'<span class="deleted">{self._escape_html(content)}</span> '

            elif change_type == 'modified':
                old_element = change.get('old_element') or {}
                new_element = change.get('new_element') or {}
                old_content = old_element.get('content', 'N/A')
                new_content = new_element.get('content', 'N/A')
                html += f'<span class="change-marker marker-mod">~</span>'
                html += f'<span class="modified">'
                html += f'<span class="old-text">{self._escape_html(old_content)}</span>'
                html += f'<span class="new-text">{self._escape_html(new_content)}</span>'
                html += f'</span> '

        html += '</div></div>'

        # Side-by-side comparison
        html += '<div class="section">'
        html += '<div class="section-title">👥 Side-by-Side Comparison</div>'
        html += '<div class="side-by-side">'

        # Old version panel
        html += '<div class="side-panel old-version">'
        html += f'<div class="side-panel-title">📄 Original Document</div>'
        html += f'<div style="padding: 15px; background: #f8f9fa; border-radius: 8px; margin-bottom: 15px;">'
        html += f'<p><strong>File:</strong> {self.metadata.get("old_document", "Unknown Document")}</p>'
        html += '</div>'
        html += '<div class="comparison-text">'

        for change in self.changes[:30]:
            change_type = self._get_change_type(change)
            if change_type in ['removed', 'modified']:
                old_element = change.get('old_element') or {}
                content = old_element.get('content', 'N/A')
                if content and content != 'N/A':
                    if change_type == 'removed':
                        html += f'<span class="deleted">{self._escape_html(content)}</span><br>'
                    else:
                        html += f'<span class="modified old-text">{self._escape_html(content)}</span><br>'

        html += '</div></div>'

        # New version panel
        html += '<div class="side-panel new-version">'
        html += f'<div class="side-panel-title">📄 Updated Document</div>'
        html += f'<div style="padding: 15px; background: #f8f9fa; border-radius: 8px; margin-bottom: 15px;">'
        html += f'<p><strong>File:</strong> {self.metadata.get("new_document", "Unknown Document")}</p>'
        html += '</div>'
        html += '<div class="comparison-text">'

        for change in self.changes[:30]:
            change_type = self._get_change_type(change)
            if change_type in ['added', 'modified']:
                new_element = change.get('new_element') or {}
                content = new_element.get('content', 'N/A')
                if content and content != 'N/A':
                    if change_type == 'added':
                        html += f'<span class="inserted">{self._escape_html(content)}</span><br>'
                    else:
                        html += f'<span class="modified new-text">{self._escape_html(content)}</span><br>'

        html += '</div></div>'
        html += '</div></div>'

        # Detailed changes list
        html += '<div class="section">'
        html += '<div class="section-title">📋 Detailed Changes List</div>'

        for i, change in enumerate(self.changes):
            change_type = self._get_change_type(change)
            impact = change.get('impact_level', 'low')
            ai_analysis = change.get('ai_analysis') or {}
            summary = ai_analysis.get('summary', 'No summary available.')

            # Determine color based on change type first
            if change_type == 'added':
                border_color = '#27ae60'
            elif change_type == 'removed':
                border_color = '#c0392b'
            elif change_type == 'modified':
                border_color = '#f39c12'
            else:
                border_color = '#3498db'
            
            # Generate complete CSS declaration
            html += f'<div style="margin: 20px 0; padding: 15px; background: white; border-radius: 5px; border-left: 4px solid {border_color};">'

            # Complete the CSS color and close the style attribute
            if change_type == 'added':
                new_element = change.get('new_element') or {}
                content = new_element.get('content', 'N/A')
                page_num = new_element.get('page_number')
                page_info = f" (Page {page_num})" if page_num else ""
                html += f'<div style="font-weight: bold; margin-bottom: 10px;">Change #{i+1}: Addition{page_info}</div>'
                html += f'<div class="comparison-text"><span class="inserted">{self._escape_html(content)}</span></div>'

            elif change_type == 'removed':
                old_element = change.get('old_element') or {}
                content = old_element.get('content', 'N/A')
                page_num = old_element.get('page_number')
                page_info = f" (Page {page_num})" if page_num else ""
                html += f'<div style="font-weight: bold; margin-bottom: 10px;">Change #{i+1}: Deletion{page_info}</div>'
                html += f'<div class="comparison-text"><span class="deleted">{self._escape_html(content)}</span></div>'

            elif change_type == 'modified':
                old_element = change.get('old_element') or {}
                new_element = change.get('new_element') or {}
                old_content = old_element.get('content', 'N/A')
                new_content = new_element.get('content', 'N/A')
                old_page = old_element.get('page_number')
                new_page = new_element.get('page_number')
                if old_page and new_page and old_page != new_page:
                    page_info = f" (Page {old_page} → {new_page})"
                elif old_page:
                    page_info = f" (Page {old_page})"
                else:
                    page_info = ""
                html += f'<div style="font-weight: bold; margin-bottom: 10px;">Change #{i+1}: Modification{page_info}</div>'
                html += f'<div class="comparison-text">'
                html += f'<div><strong>Before:</strong> <span class="deleted">{self._escape_html(old_content)}</span></div>'
                html += f'<div style="margin-top: 10px;"><strong>After:</strong> <span class="inserted">{self._escape_html(new_content)}</span></div>'
                html += f'</div>'
                
            elif change_type == 'moved':
                old_element = change.get('old_element') or {}
                new_element = change.get('new_element') or {}
                old_content = old_element.get('content', 'N/A')
                new_content = new_element.get('content', 'N/A')
                old_page = old_element.get('page_number')
                new_page = new_element.get('page_number')
                
                # Enhanced move detection logic
                if old_content != new_content:
                    # This is content modification, not a pure move
                    if old_page and new_page:
                        if old_page == new_page:
                            page_info = f" (Page {old_page})"
                        else:
                            page_info = f" (Page {old_page} → {new_page})"
                    else:
                        page_info = ""
                    html += f'<div style="font-weight: bold; margin-bottom: 10px;">Change #{i+1}: Modified{page_info}</div>'
                    html += f'<div class="comparison-text">'
                    html += f'<span style="background-color: #ffebee; padding: 2px 4px; border-radius: 3px; text-decoration: line-through;">{self._escape_html(old_content)}</span>'
                    html += f'<span style="margin: 0 10px;"> → </span>'
                    html += f'<span style="background-color: #e8f5e8; padding: 2px 4px; border-radius: 3px;">{self._escape_html(new_content)}</span>'
                    html += f'</div>'
                else:
                    # Check if this is actually a genuine move (same content, different pages)
                    if old_page and new_page and old_page != new_page and abs(old_page - new_page) > 1:
                        # Only report as moved if significant page difference AND content is identical
                        page_info = f" (Moved from Page {old_page} to Page {new_page})"
                        html += f'<div style="font-weight: bold; margin-bottom: 10px;">Change #{i+1}: Moved{page_info}</div>'
                        html += f'<div class="comparison-text">{self._escape_html(old_content)}</div>'
                    else:
                        # Treat as modification on same or adjacent pages
                        if old_page and new_page:
                            page_info = f" (Page {old_page})" if old_page == new_page else f" (Page {old_page} → {new_page})"
                        else:
                            page_info = ""
                        html += f'<div style="font-weight: bold; margin-bottom: 10px;">Change #{i+1}: Modified{page_info}</div>'
                        html += f'<div class="comparison-text">{self._escape_html(old_content)}</div>'

            html += f'<div style="margin-top: 10px; padding: 10px; background: #ecf0f1; border-radius: 3px; font-size: 0.9em;">'
            html += f'<strong>Impact:</strong> <span style="text-transform: uppercase; font-weight: bold;">{impact}</span> | '
            html += f'<strong>AI Analysis:</strong> {self._escape_html(summary)}'
            html += f'</div></div>'

        html += '</div>'

        html += """
        </div>
    </div>

    <script>
        // Add print functionality
        function exportToPDF() {
            window.print();
        }

        // Highlight changes on hover
        document.querySelectorAll('.deleted, .inserted, .modified').forEach(el => {
            el.addEventListener('mouseenter', function() {
                this.style.transform = 'scale(1.05)';
                this.style.transition = 'transform 0.2s ease';
            });
            el.addEventListener('mouseleave', function() {
                this.style.transform = 'scale(1)';
            });
        });
    </script>
</body>
</html>
"""
        return html

    def _get_change_type(self, change: Dict) -> str:
        """Extract change type from change object."""
        change_type_data = change.get('change_type', 'unknown')
        if isinstance(change_type_data, dict):
            return change_type_data.get('value', 'unknown').lower()
        return str(change_type_data).lower()

    def _escape_html(self, text: str) -> str:
        """Escape HTML special characters."""
        if not isinstance(text, str):
            text = str(text)
        return (text.replace('&', '&amp;')
                   .replace('<', '&lt;')
                   .replace('>', '&gt;')
                   .replace('"', '&quot;')
                   .replace("'", '&#39;'))
