"""
Configuration settings for the Document Translator application.
"""

from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Dict, List
import json


@dataclass
class DocumentConfig:
    """Configuration for a specific document type."""
    name: str
    template_name: str
    color_scheme: Dict[str, str] = field(default_factory=dict)
    fonts: Dict[str, str] = field(default_factory=dict)
    logo_path: Optional[str] = None
    stamp_path: Optional[str] = None
    translation_dict: Dict[str, str] = field(default_factory=dict)


@dataclass
class AppConfig:
    """Main application configuration."""
    # Paths
    app_dir: Path = field(default_factory=lambda: Path(__file__).parent)
    templates_dir: Path = field(default_factory=lambda: Path(__file__).parent / "templates")
    output_dir: Path = field(default_factory=lambda: Path(__file__).parent / "output")
    
    # Default settings
    default_language: str = "en"
    page_size: str = "A4"
    page_margin: str = "10mm"
    
    # Document type configurations
    document_types: Dict[str, DocumentConfig] = field(default_factory=dict)
    
    def __post_init__(self):
        """Ensure directories exist."""
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def register_document_type(self, config: DocumentConfig):
        """Register a new document type configuration."""
        self.document_types[config.name] = config
    
    def get_document_config(self, name: str) -> Optional[DocumentConfig]:
        """Get configuration for a document type."""
        return self.document_types.get(name)
    
    def save_config(self, path: Path):
        """Save configuration to JSON file."""
        config_dict = {
            "default_language": self.default_language,
            "page_size": self.page_size,
            "page_margin": self.page_margin,
            "document_types": {
                name: {
                    "name": doc.name,
                    "template_name": doc.template_name,
                    "color_scheme": doc.color_scheme,
                    "fonts": doc.fonts,
                    "logo_path": doc.logo_path,
                    "stamp_path": doc.stamp_path,
                    "translation_dict": doc.translation_dict,
                }
                for name, doc in self.document_types.items()
            }
        }
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(config_dict, f, indent=2, ensure_ascii=False)
    
    @classmethod
    def load_config(cls, path: Path) -> 'AppConfig':
        """Load configuration from JSON file."""
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        config = cls(
            default_language=data.get("default_language", "en"),
            page_size=data.get("page_size", "A4"),
            page_margin=data.get("page_margin", "10mm"),
        )
        
        for name, doc_data in data.get("document_types", {}).items():
            config.register_document_type(DocumentConfig(**doc_data))
        
        return config


# Default configuration instance
default_config = AppConfig()
