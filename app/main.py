#!/usr/bin/env python3
"""
Document Translator - Main CLI Application

A tool for translating PDF and image documents to English while preserving
the original layout, structure, and styling.

Usage:
    python -m app.main inspect <file>           Inspect a document
    python -m app.main extract <file>           Extract text from document
    python -m app.main translate <file>         Translate a document
    python -m app.main generate <template>      Generate from template
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from .inspector import DocumentInspector
from .extractor import TextExtractor
from .translator import Translator, TranslationDictionaries
from .generator import DocumentGenerator
from .processor import DocumentProcessor
from .config import AppConfig, DocumentConfig


def cmd_inspect(args):
    """Inspect a document and display information."""
    inspector = DocumentInspector()
    
    file_path = Path(args.file)
    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        return 1
    
    print(f"\n📄 Inspecting: {file_path.name}")
    print("=" * 50)
    
    try:
        info = inspector.inspect(file_path)
        
        print(f"\nFile Type: {info.file_type.upper()}")
        print(f"Pages: {info.num_pages}")
        
        if info.fonts_used:
            print(f"\nFonts Used:")
            for font in info.fonts_used[:10]:
                print(f"  • {font}")
        
        if info.dominant_colors:
            print(f"\nDominant Colors:")
            for color in info.dominant_colors[:5]:
                print(f"  • {color}")
        
        print(f"\nHas Tables: {'Yes' if info.has_tables else 'No'}")
        print(f"Has Images: {'Yes' if info.has_images else 'No'}")
        
        if info.metadata:
            print(f"\nMetadata:")
            for key, value in info.metadata.items():
                if value:
                    print(f"  • {key}: {value}")
        
        # Save detailed info if requested
        if args.output:
            output_path = Path(args.output)
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "file_path": str(info.file_path),
                    "file_type": info.file_type,
                    "num_pages": info.num_pages,
                    "fonts_used": info.fonts_used,
                    "colors_used": info.colors_used,
                    "dominant_colors": info.dominant_colors,
                    "has_tables": info.has_tables,
                    "has_images": info.has_images,
                    "metadata": info.metadata,
                }, f, indent=2)
            print(f"\nDetailed info saved to: {output_path}")
        
        # Render preview if requested
        if args.preview and info.file_type == 'pdf':
            preview_path = file_path.parent / f"{file_path.stem}_preview.png"
            img_bytes = inspector.render_page_to_image(file_path, dpi=100)
            with open(preview_path, 'wb') as f:
                f.write(img_bytes)
            print(f"\nPreview saved to: {preview_path}")
        
    except Exception as e:
        print(f"Error inspecting file: {e}")
        return 1
    
    return 0


def cmd_extract(args):
    """Extract text from a document."""
    extractor = TextExtractor()
    
    file_path = Path(args.file)
    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        return 1
    
    print(f"\n📝 Extracting from: {file_path.name}")
    print("=" * 50)
    
    try:
        if args.json:
            # Extract structured data as JSON
            output_path = Path(args.output) if args.output else None
            data = extractor.extract_to_json(file_path, output_path)
            
            if output_path:
                print(f"\nExtracted data saved to: {output_path}")
            else:
                print("\nKey-Value Pairs Found:")
                for key, value in list(data.get("key_value_pairs", {}).items())[:20]:
                    print(f"  • {key}: {value[:50]}...")
                
                print(f"\nTables Found: {len(data.get('tables', []))}")
        else:
            # Extract plain text
            text = extractor.extract_text(file_path)
            
            if args.output:
                output_path = Path(args.output)
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(text)
                print(f"\nText saved to: {output_path}")
            else:
                print("\nExtracted Text (first 1000 chars):")
                print("-" * 40)
                print(text[:1000])
                if len(text) > 1000:
                    print(f"\n... ({len(text) - 1000} more characters)")
        
    except Exception as e:
        print(f"Error extracting text: {e}")
        return 1
    
    return 0


def cmd_translate(args):
    """Translate text or document."""
    translator = Translator(source_lang="he", target_lang="en")
    
    # Load dictionary
    if args.dictionary:
        dict_path = Path(args.dictionary)
        if dict_path.exists():
            translator.load_dictionary(dict_path)
            print(f"Loaded dictionary: {dict_path}")
    else:
        # Load default dictionaries based on document type
        if args.type == 'payslip':
            translator.add_translations(TranslationDictionaries.get_payslip_dictionary())
        elif args.type == 'invoice':
            translator.add_translations(TranslationDictionaries.get_invoice_dictionary())
        elif args.type == 'utility':
            translator.add_translations(TranslationDictionaries.get_utility_bill_dictionary())
        elif args.type == 'telecom':
            translator.add_translations(TranslationDictionaries.get_telecom_dictionary())
        else:
            # Load all dictionaries
            translator.add_translations(TranslationDictionaries.get_payslip_dictionary())
            translator.add_translations(TranslationDictionaries.get_invoice_dictionary())
            translator.add_translations(TranslationDictionaries.get_utility_bill_dictionary())
            translator.add_translations(TranslationDictionaries.get_telecom_dictionary())
    
    print(f"Dictionary size: {len(translator.dictionary)} terms")
    
    if args.text:
        # Translate provided text
        translated = translator.translate_text(args.text)
        print(f"\nOriginal: {args.text}")
        print(f"Translated: {translated}")
    
    elif args.file:
        # Translate text from file
        file_path = Path(args.file)
        
        if file_path.suffix == '.pdf':
            extractor = TextExtractor()
            text = extractor.extract_text(file_path)
        else:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
        
        translated = translator.translate_text(text)
        
        if args.output:
            output_path = Path(args.output)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(translated)
            print(f"\nTranslated text saved to: {output_path}")
        else:
            print("\nTranslated (first 500 chars):")
            print(translated[:500])
    
    # Show statistics
    stats = translator.get_statistics()
    print(f"\nTranslation Statistics:")
    print(f"  • Terms in dictionary: {stats['dictionary_size']}")
    print(f"  • Terms used: {stats['terms_used']}")
    
    return 0


def cmd_generate(args):
    """Generate document from template."""
    generator = DocumentGenerator(
        templates_dir=Path(args.templates_dir) if args.templates_dir else None,
        output_dir=Path(args.output_dir) if args.output_dir else None,
    )
    
    print(f"\n🔨 Generating from template: {args.template}")
    print("=" * 50)
    
    # Load data
    data = {}
    if args.data:
        data_path = Path(args.data)
        if data_path.exists():
            with open(data_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"Loaded data from: {data_path}")
    
    try:
        results = generator.generate(
            template_name=args.template,
            data=data,
            output_name=args.output or args.template.replace('.html', ''),
            generate_pdf=not args.html_only,
        )
        
        print("\n✅ Generation complete!")
        for file_type, path in results.items():
            print(f"  • {file_type.upper()}: {path}")
        
    except Exception as e:
        print(f"Error generating document: {e}")
        return 1
    
    return 0


def cmd_list_templates(args):
    """List available templates."""
    generator = DocumentGenerator(
        templates_dir=Path(args.templates_dir) if args.templates_dir else None,
    )
    
    print(f"\n📁 Templates in: {generator.templates_dir}")
    print("=" * 50)
    
    templates = list(generator.templates_dir.glob("*.html"))
    
    if templates:
        for template in sorted(templates):
            print(f"  • {template.name}")
    else:
        print("  No templates found.")
    
    return 0


def cmd_process(args):
    """Process a document end-to-end: detect, translate, generate."""
    processor = DocumentProcessor()
    
    file_path = Path(args.file)
    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        return 1
    
    try:
        results = processor.process(
            source_path=file_path,
            output_name=args.output,
            template_name=args.template,
            generate_pdf=not args.html_only,
        )
        
        print("\n📦 Generated files:")
        for file_type, path in results.items():
            print(f"  • {file_type.upper()}: {path}")
        
        return 0
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return 1


def cmd_supported(args):
    """List supported document types."""
    processor = DocumentProcessor()
    
    print("\n📋 Supported Document Types")
    print("=" * 50)
    
    for doc_type, has_template in processor.list_supported_types().items():
        status = "✓ ready" if has_template else "✗ no template"
        print(f"  {doc_type}: {status}")
    
    print("\nTo add support for a new document type:")
    print("  1. Create an HTML template in app/templates/")
    print("  2. Name it: <type>_template.html")
    print("  3. Run: python -m app.main process <file>")
    
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Document Translator - Translate PDF/image documents to English",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Inspect command
    inspect_parser = subparsers.add_parser('inspect', help='Inspect a document')
    inspect_parser.add_argument('file', help='Path to document (PDF or image)')
    inspect_parser.add_argument('-o', '--output', help='Save detailed info to JSON file')
    inspect_parser.add_argument('-p', '--preview', action='store_true', 
                               help='Generate preview image (PDF only)')
    inspect_parser.set_defaults(func=cmd_inspect)
    
    # Extract command
    extract_parser = subparsers.add_parser('extract', help='Extract text from document')
    extract_parser.add_argument('file', help='Path to PDF document')
    extract_parser.add_argument('-o', '--output', help='Save extracted text to file')
    extract_parser.add_argument('-j', '--json', action='store_true',
                               help='Extract structured data as JSON')
    extract_parser.set_defaults(func=cmd_extract)
    
    # Translate command
    translate_parser = subparsers.add_parser('translate', help='Translate text')
    translate_parser.add_argument('-t', '--text', help='Text to translate')
    translate_parser.add_argument('-f', '--file', help='File to translate')
    translate_parser.add_argument('-d', '--dictionary', help='Custom dictionary JSON file')
    translate_parser.add_argument('-o', '--output', help='Save translated text to file')
    translate_parser.add_argument('--type', choices=['payslip', 'invoice', 'utility', 'telecom'],
                                 help='Document type for default dictionary')
    translate_parser.set_defaults(func=cmd_translate)
    
    # Generate command
    generate_parser = subparsers.add_parser('generate', help='Generate document from template')
    generate_parser.add_argument('template', help='Template name')
    generate_parser.add_argument('-d', '--data', help='JSON file with template data')
    generate_parser.add_argument('-o', '--output', help='Output file name')
    generate_parser.add_argument('--templates-dir', help='Templates directory')
    generate_parser.add_argument('--output-dir', help='Output directory')
    generate_parser.add_argument('--html-only', action='store_true',
                                help='Generate HTML only (no PDF)')
    generate_parser.set_defaults(func=cmd_generate)
    
    # List templates command
    list_parser = subparsers.add_parser('list', help='List available templates')
    list_parser.add_argument('--templates-dir', help='Templates directory')
    list_parser.set_defaults(func=cmd_list_templates)
    
    # Process command (end-to-end)
    process_parser = subparsers.add_parser('process', help='Process document end-to-end (auto-detect, translate, generate)')
    process_parser.add_argument('file', help='Path to source document (PDF or image)')
    process_parser.add_argument('-o', '--output', help='Output file name')
    process_parser.add_argument('-t', '--template', help='Override template selection')
    process_parser.add_argument('--html-only', action='store_true',
                               help='Generate HTML only (no PDF)')
    process_parser.set_defaults(func=cmd_process)
    
    # Supported types command
    supported_parser = subparsers.add_parser('supported', help='List supported document types')
    supported_parser.set_defaults(func=cmd_supported)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 0
    
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
