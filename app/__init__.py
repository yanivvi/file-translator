"""
Document Translator Application

A generic application for translating PDF and image documents to English,
preserving the original layout, structure, and styling.
"""

__version__ = "1.0.0"
__author__ = "Document Translator"

from .inspector import DocumentInspector
from .extractor import TextExtractor
from .translator import Translator
from .generator import DocumentGenerator
from .processor import DocumentProcessor, process_document

__all__ = [
    "DocumentInspector",
    "TextExtractor", 
    "Translator",
    "DocumentGenerator",
    "DocumentProcessor",
    "process_document",
]
