"""
Document Inspector Module

Analyzes PDF and image documents to extract structure, layout, colors, and content.
"""

import io
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from collections import Counter


@dataclass
class TextBlock:
    """Represents a block of text in the document."""
    text: str
    bbox: Tuple[float, float, float, float]  # x0, y0, x1, y1
    font_name: Optional[str] = None
    font_size: Optional[float] = None
    color: Optional[str] = None
    is_bold: bool = False
    is_italic: bool = False
    page_num: int = 0


@dataclass
class ImageInfo:
    """Information about an image in the document."""
    bbox: Tuple[float, float, float, float]
    width: int
    height: int
    image_data: Optional[bytes] = None
    page_num: int = 0


@dataclass
class TableInfo:
    """Information about a table in the document."""
    bbox: Tuple[float, float, float, float]
    rows: int
    cols: int
    cells: List[List[str]] = field(default_factory=list)
    page_num: int = 0


@dataclass
class PageInfo:
    """Information about a single page."""
    page_num: int
    width: float
    height: float
    text_blocks: List[TextBlock] = field(default_factory=list)
    images: List[ImageInfo] = field(default_factory=list)
    tables: List[TableInfo] = field(default_factory=list)


@dataclass
class DocumentInfo:
    """Complete document analysis result."""
    file_path: Path
    file_type: str  # 'pdf', 'image'
    num_pages: int
    pages: List[PageInfo] = field(default_factory=list)
    fonts_used: List[str] = field(default_factory=list)
    colors_used: List[str] = field(default_factory=list)
    dominant_colors: List[str] = field(default_factory=list)
    has_tables: bool = False
    has_images: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


class DocumentInspector:
    """
    Inspects PDF and image documents to extract structure and content information.
    """
    
    SUPPORTED_EXTENSIONS = {'.pdf', '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff'}
    
    def __init__(self):
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Check if required libraries are available."""
        try:
            import fitz  # PyMuPDF
            self.has_pymupdf = True
        except ImportError:
            self.has_pymupdf = False
        
        try:
            from PIL import Image
            self.has_pil = True
        except ImportError:
            self.has_pil = False
    
    def inspect(self, file_path: Path) -> DocumentInfo:
        """
        Inspect a document and return detailed information.
        
        Args:
            file_path: Path to the document (PDF or image)
            
        Returns:
            DocumentInfo with extracted information
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        ext = file_path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {ext}")
        
        if ext == '.pdf':
            return self._inspect_pdf(file_path)
        else:
            return self._inspect_image(file_path)
    
    def _inspect_pdf(self, file_path: Path) -> DocumentInfo:
        """Inspect a PDF document."""
        if not self.has_pymupdf:
            raise ImportError("PyMuPDF (fitz) is required for PDF inspection")
        
        import fitz
        
        doc = fitz.open(file_path)
        
        pages = []
        all_fonts = []
        all_colors = []
        has_tables = False
        has_images = False
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            page_info = self._extract_page_info(page, page_num)
            pages.append(page_info)
            
            # Collect fonts and colors
            for block in page_info.text_blocks:
                if block.font_name:
                    all_fonts.append(block.font_name)
                if block.color:
                    all_colors.append(block.color)
            
            if page_info.images:
                has_images = True
            if page_info.tables:
                has_tables = True
        
        # Get unique fonts and dominant colors
        fonts_used = list(set(all_fonts))
        color_counts = Counter(all_colors)
        dominant_colors = [color for color, _ in color_counts.most_common(5)]
        
        # Extract metadata
        metadata = {
            "title": doc.metadata.get("title", ""),
            "author": doc.metadata.get("author", ""),
            "subject": doc.metadata.get("subject", ""),
            "creator": doc.metadata.get("creator", ""),
            "producer": doc.metadata.get("producer", ""),
        }
        
        doc.close()
        
        return DocumentInfo(
            file_path=file_path,
            file_type="pdf",
            num_pages=len(pages),
            pages=pages,
            fonts_used=fonts_used,
            colors_used=list(set(all_colors)),
            dominant_colors=dominant_colors,
            has_tables=has_tables,
            has_images=has_images,
            metadata=metadata,
        )
    
    def _extract_page_info(self, page, page_num: int) -> PageInfo:
        """Extract information from a single PDF page."""
        import fitz
        
        text_blocks = []
        images = []
        tables = []
        
        # Extract text with formatting
        blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]
        
        for block in blocks:
            if block["type"] == 0:  # Text block
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        text = span.get("text", "").strip()
                        if text:
                            # Convert color from RGB int to hex
                            color_int = span.get("color", 0)
                            color_hex = f"#{color_int:06x}" if color_int else "#000000"
                            
                            text_blocks.append(TextBlock(
                                text=text,
                                bbox=tuple(span.get("bbox", (0, 0, 0, 0))),
                                font_name=span.get("font", ""),
                                font_size=span.get("size", 12),
                                color=color_hex,
                                is_bold="bold" in span.get("font", "").lower(),
                                is_italic="italic" in span.get("font", "").lower(),
                                page_num=page_num,
                            ))
            
            elif block["type"] == 1:  # Image block
                images.append(ImageInfo(
                    bbox=tuple(block.get("bbox", (0, 0, 0, 0))),
                    width=block.get("width", 0),
                    height=block.get("height", 0),
                    page_num=page_num,
                ))
        
        # Try to detect tables
        try:
            page_tables = page.find_tables()
            for table in page_tables:
                table_data = table.extract()
                if table_data:
                    tables.append(TableInfo(
                        bbox=tuple(table.bbox),
                        rows=len(table_data),
                        cols=len(table_data[0]) if table_data else 0,
                        cells=table_data,
                        page_num=page_num,
                    ))
        except Exception:
            pass  # Table detection may not be available in all versions
        
        return PageInfo(
            page_num=page_num,
            width=page.rect.width,
            height=page.rect.height,
            text_blocks=text_blocks,
            images=images,
            tables=tables,
        )
    
    def _inspect_image(self, file_path: Path) -> DocumentInfo:
        """Inspect an image file."""
        if not self.has_pil:
            raise ImportError("Pillow is required for image inspection")
        
        from PIL import Image
        
        img = Image.open(file_path)
        width, height = img.size
        
        # Extract dominant colors from image
        dominant_colors = self._extract_dominant_colors(img)
        
        page_info = PageInfo(
            page_num=0,
            width=width,
            height=height,
            images=[ImageInfo(
                bbox=(0, 0, width, height),
                width=width,
                height=height,
                page_num=0,
            )],
        )
        
        return DocumentInfo(
            file_path=file_path,
            file_type="image",
            num_pages=1,
            pages=[page_info],
            dominant_colors=dominant_colors,
            has_images=True,
            metadata={
                "format": img.format,
                "mode": img.mode,
                "size": img.size,
            },
        )
    
    def _extract_dominant_colors(self, img, num_colors: int = 5) -> List[str]:
        """Extract dominant colors from an image."""
        from PIL import Image
        
        # Resize for faster processing
        img_small = img.copy()
        img_small.thumbnail((150, 150))
        
        # Convert to RGB if necessary
        if img_small.mode != 'RGB':
            img_small = img_small.convert('RGB')
        
        # Get colors
        pixels = list(img_small.getdata())
        color_counts = Counter(pixels)
        
        # Convert to hex
        dominant = []
        for color, _ in color_counts.most_common(num_colors):
            hex_color = f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}"
            dominant.append(hex_color)
        
        return dominant
    
    def render_page_to_image(self, file_path: Path, page_num: int = 0, 
                             dpi: int = 150) -> bytes:
        """
        Render a PDF page to an image.
        
        Args:
            file_path: Path to the PDF
            page_num: Page number to render
            dpi: Resolution in DPI
            
        Returns:
            PNG image as bytes
        """
        if not self.has_pymupdf:
            raise ImportError("PyMuPDF is required for PDF rendering")
        
        import fitz
        
        doc = fitz.open(file_path)
        page = doc[page_num]
        
        # Calculate zoom factor for desired DPI
        zoom = dpi / 72
        mat = fitz.Matrix(zoom, zoom)
        
        pix = page.get_pixmap(matrix=mat)
        img_bytes = pix.tobytes("png")
        
        doc.close()
        return img_bytes
    
    def extract_images(self, file_path: Path) -> List[Tuple[int, bytes, str]]:
        """
        Extract all images from a PDF.
        
        Returns:
            List of (page_num, image_bytes, extension)
        """
        if not self.has_pymupdf:
            raise ImportError("PyMuPDF is required for image extraction")
        
        import fitz
        
        doc = fitz.open(file_path)
        images = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            image_list = page.get_images()
            
            for img_index, img in enumerate(image_list):
                xref = img[0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]
                images.append((page_num, image_bytes, image_ext))
        
        doc.close()
        return images
