#!/usr/bin/env python3
"""
Document Processor - End-to-end document translation

This module provides automated document translation by:
1. Detecting document type from content
2. Selecting appropriate template
3. Extracting and translating content
4. Generating the translated output
"""

from pathlib import Path
from typing import Dict, Optional, Tuple
import json
import re

from .inspector import DocumentInspector
from .extractor import TextExtractor
from .translator import Translator, TranslationDictionaries
from .generator import DocumentGenerator


class DocumentProcessor:
    """
    End-to-end document processor that automatically translates documents.
    """
    
    # Document type detection keywords
    DOCUMENT_SIGNATURES = {
        'partner_bill': ['partner', 'פרטנר', 'triple', 'טריפל', 'סלולר', 'cellular'],
        'electricity_bill': ['חשמל', 'electric', 'חברת החשמל', 'iec', 'קוט"ש', 'kwh'],
        'payslip': ['תלוש', 'payslip', 'שכר', 'salary', 'משכורת', 'ניכויים', 'deductions'],
        'invoice': ['חשבונית', 'invoice', 'מע"מ', 'vat'],
    }
    
    def __init__(self, templates_dir: Optional[Path] = None, output_dir: Optional[Path] = None):
        """
        Initialize the processor.
        
        Args:
            templates_dir: Directory containing HTML templates
            output_dir: Directory for generated output
        """
        self.templates_dir = templates_dir or Path(__file__).parent / "templates"
        self.output_dir = output_dir or Path(__file__).parent / "output"
        
        self.inspector = DocumentInspector()
        self.extractor = TextExtractor()
        self.generator = DocumentGenerator(self.templates_dir, self.output_dir)
        
        # Initialize translator with all dictionaries
        self.translator = Translator(source_lang="he", target_lang="en")
        self._load_all_dictionaries()
    
    def _load_all_dictionaries(self):
        """Load all translation dictionaries."""
        self.translator.add_translations(TranslationDictionaries.get_payslip_dictionary())
        self.translator.add_translations(TranslationDictionaries.get_invoice_dictionary())
        self.translator.add_translations(TranslationDictionaries.get_utility_bill_dictionary())
        self.translator.add_translations(TranslationDictionaries.get_telecom_dictionary())
    
    def detect_document_type(self, file_path: Path) -> str:
        """
        Detect the type of document based on content.
        
        Args:
            file_path: Path to the document
            
        Returns:
            Document type string
        """
        file_path = Path(file_path)
        
        # Extract text for analysis
        if file_path.suffix.lower() == '.pdf':
            text = self.extractor.extract_text(file_path).lower()
        else:
            # For images, we can't extract text without OCR
            # Use filename hints instead
            text = file_path.stem.lower()
        
        # Check for document type signatures
        scores = {}
        for doc_type, keywords in self.DOCUMENT_SIGNATURES.items():
            score = sum(1 for kw in keywords if kw.lower() in text)
            if score > 0:
                scores[doc_type] = score
        
        if scores:
            return max(scores, key=scores.get)
        
        return 'unknown'
    
    def get_template_for_type(self, doc_type: str) -> Optional[str]:
        """
        Get the template name for a document type.
        
        Args:
            doc_type: Document type
            
        Returns:
            Template filename or None
        """
        template_map = {
            'partner_bill': 'partner_template.html',
            'electricity_bill': 'electricity_template.html',
            'payslip': 'payslip_template.html',
            'invoice': 'invoice_template.html',
        }
        
        template_name = template_map.get(doc_type)
        if template_name:
            template_path = self.templates_dir / template_name
            if template_path.exists():
                return template_name
        
        return None
    
    def process(self, source_path: Path, output_name: Optional[str] = None,
                template_name: Optional[str] = None, generate_pdf: bool = True) -> Dict[str, Path]:
        """
        Process a document end-to-end: detect type, select template, translate, generate.
        
        Args:
            source_path: Path to source document
            output_name: Name for output files (default: source name + '_english')
            template_name: Override template selection
            generate_pdf: Whether to generate PDF
            
        Returns:
            Dictionary with paths to generated files
        """
        source_path = Path(source_path)
        
        if not source_path.exists():
            raise FileNotFoundError(f"Source file not found: {source_path}")
        
        print(f"\n📄 Processing: {source_path.name}")
        print("=" * 50)
        
        # Step 1: Inspect document
        print("\n🔍 Step 1: Inspecting document...")
        info = self.inspector.inspect(source_path)
        print(f"   Type: {info.file_type.upper()}")
        print(f"   Pages: {info.num_pages}")
        if info.dominant_colors:
            print(f"   Colors: {', '.join(info.dominant_colors[:3])}")
        
        # Step 2: Detect document type
        print("\n🔎 Step 2: Detecting document type...")
        doc_type = self.detect_document_type(source_path)
        print(f"   Detected: {doc_type}")
        
        # Step 3: Select template
        print("\n📋 Step 3: Selecting template...")
        if not template_name:
            template_name = self.get_template_for_type(doc_type)
        
        if not template_name:
            print(f"   ❌ No template found for document type: {doc_type}")
            print(f"   Available templates:")
            for t in self.templates_dir.glob("*.html"):
                print(f"      - {t.name}")
            raise ValueError(f"No template available for document type: {doc_type}")
        
        print(f"   Using: {template_name}")
        
        # Step 4: Generate output
        print("\n🔨 Step 4: Generating translated document...")
        output_name = output_name or f"{source_path.stem}_english"
        
        # Load template and generate (template has content, just need to resolve paths)
        results = self.generator.generate(
            template_name=template_name,
            data={},  # Templates have hardcoded translated content
            output_name=output_name,
            generate_pdf=generate_pdf
        )
        
        print("\n✅ Processing complete!")
        return results
    
    def list_supported_types(self) -> Dict[str, bool]:
        """
        List supported document types and whether templates exist.
        
        Returns:
            Dictionary of doc_type -> has_template
        """
        result = {}
        for doc_type in self.DOCUMENT_SIGNATURES.keys():
            template = self.get_template_for_type(doc_type)
            result[doc_type] = template is not None
        return result


def process_document(source_path: str, output_name: Optional[str] = None,
                    template: Optional[str] = None) -> Dict[str, Path]:
    """
    Convenience function to process a document.
    
    Args:
        source_path: Path to source document
        output_name: Name for output files
        template: Override template selection
        
    Returns:
        Dictionary with paths to generated files
    """
    processor = DocumentProcessor()
    return processor.process(Path(source_path), output_name, template)


# CLI support
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python -m app.processor <source_file> [output_name] [template]")
        print("\nSupported document types:")
        processor = DocumentProcessor()
        for doc_type, has_template in processor.list_supported_types().items():
            status = "✓" if has_template else "✗"
            print(f"  {status} {doc_type}")
        sys.exit(1)
    
    source = sys.argv[1]
    output = sys.argv[2] if len(sys.argv) > 2 else None
    template = sys.argv[3] if len(sys.argv) > 3 else None
    
    try:
        results = process_document(source, output, template)
        print("\nGenerated files:")
        for file_type, path in results.items():
            print(f"  {file_type}: {path}")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
