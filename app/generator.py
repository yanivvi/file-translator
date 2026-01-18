"""
Document Generator Module

Generates translated documents from HTML templates and outputs PDF.
"""

from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import re
from string import Template


@dataclass
class GeneratorConfig:
    """Configuration for document generation."""
    page_size: str = "A4"
    page_margin: str = "10mm"
    base_font_size: str = "10px"
    font_family: str = "Arial, Helvetica, sans-serif"


class DocumentGenerator:
    """
    Generates HTML documents and converts them to PDF.
    """
    
    def __init__(self, templates_dir: Optional[Path] = None, 
                 output_dir: Optional[Path] = None):
        """
        Initialize the generator.
        
        Args:
            templates_dir: Directory containing HTML templates
            output_dir: Directory for generated output files
        """
        self.templates_dir = templates_dir or Path(__file__).parent / "templates"
        self.output_dir = output_dir or Path(__file__).parent / "output"
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Check if weasyprint is available."""
        try:
            from weasyprint import HTML
            self.has_weasyprint = True
        except ImportError:
            self.has_weasyprint = False
    
    def load_template(self, template_name: str) -> str:
        """
        Load an HTML template from file.
        
        Args:
            template_name: Name of template file (with or without .html)
            
        Returns:
            Template content as string
        """
        if not template_name.endswith('.html'):
            template_name += '.html'
        
        template_path = self.templates_dir / template_name
        
        if not template_path.exists():
            raise FileNotFoundError(f"Template not found: {template_path}")
        
        with open(template_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    def save_template(self, template_name: str, content: str):
        """Save an HTML template to file."""
        if not template_name.endswith('.html'):
            template_name += '.html'
        
        template_path = self.templates_dir / template_name
        
        with open(template_path, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def populate_template(self, template: str, data: Dict[str, Any]) -> str:
        """
        Populate a template with data.
        
        Supports {{placeholder}} syntax.
        
        Args:
            template: HTML template string
            data: Dictionary of placeholder -> value
            
        Returns:
            Populated HTML string
        """
        result = template
        
        for key, value in data.items():
            placeholder = f"{{{{{key}}}}}"
            result = result.replace(placeholder, str(value))
        
        return result
    
    def resolve_image_paths(self, html: str, base_path: Path) -> str:
        """
        Convert relative image paths to absolute file:// URLs.
        
        This is required for weasyprint to properly load images.
        
        Args:
            html: HTML content
            base_path: Base path for resolving relative paths
            
        Returns:
            HTML with absolute image paths
        """
        # Find all src="..." attributes
        pattern = r'src="([^"]+)"'
        
        def replace_path(match):
            src = match.group(1)
            # Skip if already absolute or data URL
            if src.startswith(('http://', 'https://', 'file://', 'data:')):
                return match.group(0)
            
            # Convert to absolute path
            abs_path = (base_path / src).resolve()
            if abs_path.exists():
                return f'src="file://{abs_path}"'
            return match.group(0)
        
        return re.sub(pattern, replace_path, html)
    
    def generate_html(self, template_name: str, data: Dict[str, Any],
                      output_name: Optional[str] = None) -> Path:
        """
        Generate HTML file from template and data.
        
        Args:
            template_name: Name of the template to use
            data: Data to populate the template
            output_name: Name for output file (default: template_name)
            
        Returns:
            Path to generated HTML file
        """
        template = self.load_template(template_name)
        html = self.populate_template(template, data)
        
        # Resolve image paths
        html = self.resolve_image_paths(html, self.templates_dir.parent)
        
        output_name = output_name or template_name.replace('.html', '_output.html')
        if not output_name.endswith('.html'):
            output_name += '.html'
        
        output_path = self.output_dir / output_name
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        return output_path
    
    def generate_pdf(self, html_path: Path, output_name: Optional[str] = None) -> Path:
        """
        Generate PDF from HTML file.
        
        Args:
            html_path: Path to HTML file
            output_name: Name for output PDF (default: same as HTML)
            
        Returns:
            Path to generated PDF file
        """
        if not self.has_weasyprint:
            raise ImportError("weasyprint is required for PDF generation. "
                            "Install with: pip install weasyprint")
        
        from weasyprint import HTML
        
        output_name = output_name or html_path.stem + '.pdf'
        if not output_name.endswith('.pdf'):
            output_name += '.pdf'
        
        output_path = self.output_dir / output_name
        
        HTML(filename=str(html_path)).write_pdf(str(output_path))
        
        return output_path
    
    def generate(self, template_name: str, data: Dict[str, Any],
                 output_name: str, generate_pdf: bool = True) -> Dict[str, Path]:
        """
        Generate both HTML and PDF from template.
        
        Args:
            template_name: Name of the template to use
            data: Data to populate the template
            output_name: Base name for output files
            generate_pdf: Whether to also generate PDF
            
        Returns:
            Dictionary with paths to generated files
        """
        results = {}
        
        # Generate HTML
        html_path = self.generate_html(template_name, data, f"{output_name}.html")
        results['html'] = html_path
        print(f"Generated HTML: {html_path}")
        
        # Generate PDF
        if generate_pdf and self.has_weasyprint:
            pdf_path = self.generate_pdf(html_path, f"{output_name}.pdf")
            results['pdf'] = pdf_path
            print(f"Generated PDF: {pdf_path}")
        elif generate_pdf:
            print("Warning: weasyprint not available, skipping PDF generation")
        
        return results


class TemplateBuilder:
    """
    Helper class for building HTML templates programmatically.
    """
    
    def __init__(self, config: Optional[GeneratorConfig] = None):
        self.config = config or GeneratorConfig()
        self.styles: List[str] = []
        self.body_content: List[str] = []
    
    def add_style(self, css: str):
        """Add CSS styles."""
        self.styles.append(css)
    
    def add_content(self, html: str):
        """Add HTML content to body."""
        self.body_content.append(html)
    
    def get_base_styles(self) -> str:
        """Get base CSS styles for document."""
        return f'''
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        @page {{
            size: {self.config.page_size};
            margin: {self.config.page_margin};
        }}
        
        body {{
            font-family: {self.config.font_family};
            font-size: {self.config.base_font_size};
            line-height: 1.4;
            color: #333;
        }}
        
        .page {{
            page-break-after: always;
        }}
        
        .page:last-child {{
            page-break-after: avoid;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        
        th, td {{
            padding: 4px 8px;
            text-align: left;
            border: 1px solid #ddd;
        }}
        
        th {{
            background-color: #f5f5f5;
            font-weight: bold;
        }}
        '''
    
    def build(self, title: str = "Document") -> str:
        """Build the complete HTML template."""
        all_styles = self.get_base_styles() + "\n".join(self.styles)
        all_content = "\n".join(self.body_content)
        
        return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
{all_styles}
    </style>
</head>
<body>
{all_content}
</body>
</html>'''
