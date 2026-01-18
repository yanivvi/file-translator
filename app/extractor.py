"""
Content Extractor Module

Extracts structured content from documents for template population.
Works with PDF text extraction and structured data mapping.
"""

from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
import re
import json


@dataclass
class ExtractedContent:
    """Structured content extracted from a document."""
    raw_text: str = ""
    sections: Dict[str, Any] = field(default_factory=dict)
    tables: List[List[List[str]]] = field(default_factory=list)
    key_value_pairs: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


class TextExtractor:
    """
    Extracts text and structured content from PDF documents.
    """
    
    def __init__(self):
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Check if required libraries are available."""
        try:
            import fitz
            self.has_pymupdf = True
        except ImportError:
            self.has_pymupdf = False
    
    def extract_text(self, file_path: Path) -> str:
        """
        Extract all text from a PDF document.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Extracted text as string
        """
        if not self.has_pymupdf:
            raise ImportError("PyMuPDF (fitz) is required for text extraction")
        
        import fitz
        
        file_path = Path(file_path)
        doc = fitz.open(file_path)
        
        text_parts = []
        for page in doc:
            text_parts.append(page.get_text())
        
        doc.close()
        return "\n\n".join(text_parts)
    
    def extract_structured(self, file_path: Path) -> ExtractedContent:
        """
        Extract structured content from a PDF document.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            ExtractedContent with organized data
        """
        if not self.has_pymupdf:
            raise ImportError("PyMuPDF (fitz) is required for extraction")
        
        import fitz
        
        file_path = Path(file_path)
        doc = fitz.open(file_path)
        
        content = ExtractedContent()
        content.raw_text = self.extract_text(file_path)
        
        # Extract tables from each page
        for page_num, page in enumerate(doc):
            try:
                tables = page.find_tables()
                for table in tables:
                    table_data = table.extract()
                    if table_data:
                        content.tables.append(table_data)
            except Exception:
                pass  # Table detection may fail
        
        # Extract key-value pairs (common patterns)
        content.key_value_pairs = self._extract_key_values(content.raw_text)
        
        doc.close()
        return content
    
    def _extract_key_values(self, text: str) -> Dict[str, str]:
        """Extract key-value pairs from text using common patterns."""
        pairs = {}
        
        # Pattern: "Key: Value" or "Key - Value"
        patterns = [
            r'([A-Za-z\s]+):\s*([^\n]+)',
            r'([A-Za-z\s]+)\s*-\s*([^\n]+)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for key, value in matches:
                key = key.strip()
                value = value.strip()
                if key and value and len(key) < 50:
                    pairs[key] = value
        
        return pairs
    
    def extract_to_json(self, file_path: Path, output_path: Optional[Path] = None) -> Dict:
        """
        Extract content and save/return as JSON structure.
        
        This is useful for creating initial data mappings for templates.
        """
        content = self.extract_structured(file_path)
        
        data = {
            "source_file": str(file_path),
            "raw_text": content.raw_text,
            "tables": content.tables,
            "key_value_pairs": content.key_value_pairs,
            "metadata": content.metadata,
        }
        
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        
        return data


class TemplateDataMapper:
    """
    Maps extracted content to template placeholders.
    """
    
    def __init__(self, mapping_file: Optional[Path] = None):
        """
        Initialize with optional mapping file.
        
        Args:
            mapping_file: JSON file with field mappings
        """
        self.mappings: Dict[str, str] = {}
        if mapping_file and mapping_file.exists():
            self.load_mappings(mapping_file)
    
    def load_mappings(self, mapping_file: Path):
        """Load field mappings from JSON file."""
        with open(mapping_file, 'r', encoding='utf-8') as f:
            self.mappings = json.load(f)
    
    def save_mappings(self, mapping_file: Path):
        """Save field mappings to JSON file."""
        with open(mapping_file, 'w', encoding='utf-8') as f:
            json.dump(self.mappings, f, indent=2, ensure_ascii=False)
    
    def add_mapping(self, source_field: str, template_field: str):
        """Add a field mapping."""
        self.mappings[source_field] = template_field
    
    def map_content(self, extracted: ExtractedContent) -> Dict[str, Any]:
        """
        Map extracted content to template fields.
        
        Returns:
            Dictionary ready for template population
        """
        result = {}
        
        for source_field, template_field in self.mappings.items():
            if source_field in extracted.key_value_pairs:
                result[template_field] = extracted.key_value_pairs[source_field]
        
        return result
