# 📄 Document Translator

Translate Hebrew PDF documents (bills, payslips, invoices) to English while preserving the original layout and styling.

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Clone the repo
git clone https://github.com/yanivvi/file-translator.git
cd file-translator

# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # On Mac/Linux
# OR
venv\Scripts\activate     # On Windows

# Install Python packages
pip install -r requirements.txt
```

**System dependencies** (required for PDF generation):

```bash
# Mac
brew install pango

# Ubuntu/Debian
sudo apt install libpango-1.0-0 libpangocairo-1.0-0

# Windows - usually bundled automatically
```

> ℹ️ Pango is a text rendering library that WeasyPrint uses to generate PDFs.

### 2. Translate a Document

```bash
# Put your PDF in the source_files folder, then run:
python -m app.main process source_files/your-document.pdf
```

That's it! ✅ Your translated PDF will be in `app/output/`

---

## 📋 Supported Document Types

Check what's supported:
```bash
python -m app.main supported
```

The app auto-detects document types based on content and selects the appropriate template.

---

## 🔧 Commands Reference

| Command | What it does |
|---------|--------------|
| `python -m app.main process <file>` | **Translate a document** (auto-detects type) |
| `python -m app.main supported` | List supported document types |
| `python -m app.main inspect <file>` | Analyze a document (colors, fonts, pages) |
| `python -m app.main list` | List available templates |

### Examples

```bash
# Translate a document
python -m app.main process source_files/bill.pdf

# Translate with custom output name
python -m app.main process source_files/bill.pdf -o my_translated_bill

# Generate HTML only (no PDF)
python -m app.main process source_files/bill.pdf --html-only

# Inspect a document to see its structure
python -m app.main inspect source_files/document.pdf --preview
```

---

## 📁 Project Structure

```
file-translator/
├── source_files/          # Put your source documents here
│   ├── your-document.pdf
│   ├── <company>_logo.png # Logos for templates
│   └── comsign_stamp.png
├── app/
│   ├── templates/         # HTML templates for each document type
│   ├── output/            # Generated translations go here
│   └── ...
└── README.md
```

---

## ➕ Adding Support for New Document Types

If your document type isn't supported yet:

### Step 1: Analyze the document
```bash
python -m app.main inspect your-document.pdf --preview -o analysis.json
```

### Step 2: Extract content
```bash
python -m app.main extract your-document.pdf --json -o content.json
```

### Step 3: Create a template

Create `app/templates/<type>_template.html` based on the original structure.
Use the colors from `analysis.json` and translate the content from `content.json`.

### Step 4: Register the document type

Edit `app/processor.py` and add detection keywords:
```python
DOCUMENT_SIGNATURES = {
    'my_new_type': ['keyword1', 'keyword2', 'עברית'],
    ...
}
```

### Step 5: Test it
```bash
python -m app.main process your-document.pdf
```

---

## 🐛 Troubleshooting

### "No template found for document type"
Your document type isn't supported yet. See "Adding Support for New Document Types" above.

### "WeasyPrint not installed"
```bash
pip install weasyprint
brew install pango  # Mac only
```

### Images not showing in PDF
Make sure image files exist in `source_files/` and paths in templates are correct.

### Hebrew text not extracting properly
The app works best with text-based PDFs. Scanned documents may need OCR preprocessing.

---

## 📜 License

MIT License
