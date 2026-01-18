"""
Translator Module

Handles translation of document content using dictionary mappings.
Supports custom translation dictionaries for different document types.
"""

from pathlib import Path
from typing import Dict, List, Optional, Set
import json
import re


class Translator:
    """
    Translates text content using dictionary-based translation.
    Designed for document translation where consistent terminology is important.
    """
    
    def __init__(self, source_lang: str = "he", target_lang: str = "en"):
        """
        Initialize translator.
        
        Args:
            source_lang: Source language code (e.g., 'he' for Hebrew)
            target_lang: Target language code (e.g., 'en' for English)
        """
        self.source_lang = source_lang
        self.target_lang = target_lang
        self.dictionary: Dict[str, str] = {}
        self.used_terms: Set[str] = set()
        self.unknown_terms: Set[str] = set()
    
    def load_dictionary(self, dict_path: Path):
        """
        Load translation dictionary from JSON file.
        
        Expected format:
        {
            "source_term": "translated_term",
            ...
        }
        """
        with open(dict_path, 'r', encoding='utf-8') as f:
            self.dictionary = json.load(f)
    
    def save_dictionary(self, dict_path: Path):
        """Save translation dictionary to JSON file."""
        with open(dict_path, 'w', encoding='utf-8') as f:
            json.dump(self.dictionary, f, indent=2, ensure_ascii=False)
    
    def add_translation(self, source: str, target: str):
        """Add a translation pair to the dictionary."""
        self.dictionary[source] = target
    
    def add_translations(self, translations: Dict[str, str]):
        """Add multiple translation pairs."""
        self.dictionary.update(translations)
    
    def translate_text(self, text: str, track_unknown: bool = True) -> str:
        """
        Translate text using the dictionary.
        
        Args:
            text: Text to translate
            track_unknown: Whether to track terms not found in dictionary
            
        Returns:
            Translated text
        """
        if not text:
            return text
        
        result = text
        
        # Sort by length (longest first) to avoid partial replacements
        sorted_terms = sorted(self.dictionary.keys(), key=len, reverse=True)
        
        for source_term in sorted_terms:
            if source_term in result:
                target_term = self.dictionary[source_term]
                result = result.replace(source_term, target_term)
                self.used_terms.add(source_term)
        
        return result
    
    def translate_dict(self, data: Dict[str, str]) -> Dict[str, str]:
        """
        Translate all values in a dictionary.
        
        Args:
            data: Dictionary with string values
            
        Returns:
            Dictionary with translated values
        """
        return {key: self.translate_text(value) for key, value in data.items()}
    
    def translate_template(self, template: str, data: Dict[str, str]) -> str:
        """
        Populate a template with translated data.
        
        Replaces {{placeholder}} with corresponding translated values.
        
        Args:
            template: HTML template with {{placeholders}}
            data: Dictionary of placeholder -> value
            
        Returns:
            Populated template
        """
        result = template
        
        for placeholder, value in data.items():
            # Translate the value
            translated_value = self.translate_text(str(value))
            # Replace in template
            result = result.replace(f"{{{{{placeholder}}}}}", translated_value)
        
        return result
    
    def get_statistics(self) -> Dict[str, int]:
        """Get translation statistics."""
        return {
            "dictionary_size": len(self.dictionary),
            "terms_used": len(self.used_terms),
            "unknown_terms": len(self.unknown_terms),
        }
    
    def export_unknown_terms(self, output_path: Path):
        """Export unknown terms for manual translation."""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(
                {term: "" for term in sorted(self.unknown_terms)},
                f, indent=2, ensure_ascii=False
            )


class TranslationDictionaries:
    """
    Pre-built translation dictionaries for common document types.
    """
    
    @staticmethod
    def get_payslip_dictionary() -> Dict[str, str]:
        """Hebrew to English payslip terms."""
        return {
            "תלוש שכר": "Payslip",
            "שם העובד": "Employee Name",
            "מספר עובד": "Employee ID",
            "חודש": "Month",
            "שנה": "Year",
            "שכר בסיס": "Base Salary",
            "שעות נוספות": "Overtime",
            "בונוס": "Bonus",
            "ניכויים": "Deductions",
            "מס הכנסה": "Income Tax",
            "ביטוח לאומי": "National Insurance",
            "ביטוח בריאות": "Health Insurance",
            "קרן פנסיה": "Pension Fund",
            "נטו לתשלום": "Net Pay",
            "ברוטו": "Gross",
            "נטו": "Net",
            "סה\"כ": "Total",
            "תאריך": "Date",
            "כתובת": "Address",
            "טלפון": "Phone",
        }
    
    @staticmethod
    def get_invoice_dictionary() -> Dict[str, str]:
        """Hebrew to English invoice/bill terms."""
        return {
            "חשבונית": "Invoice",
            "חשבונית מס": "Tax Invoice",
            "קבלה": "Receipt",
            "לקוח": "Customer",
            "מספר לקוח": "Customer No.",
            "תאריך": "Date",
            "מועד תשלום": "Due Date",
            "סכום לתשלום": "Amount Due",
            "סה\"כ לתשלום": "Total to Pay",
            "מע\"מ": "VAT",
            "לפני מע\"מ": "Before VAT",
            "כולל מע\"מ": "Including VAT",
            "פירוט": "Details",
            "תיאור": "Description",
            "כמות": "Quantity",
            "מחיר": "Price",
            "סכום": "Amount",
            "יתרה קודמת": "Previous Balance",
            "תשלום": "Payment",
            "יתרה": "Balance",
        }
    
    @staticmethod
    def get_utility_bill_dictionary() -> Dict[str, str]:
        """Hebrew to English utility bill terms."""
        return {
            "חשבון חשמל": "Electricity Bill",
            "חשבון מים": "Water Bill",
            "חשבון גז": "Gas Bill",
            "צריכה": "Consumption",
            "קריאה נוכחית": "Current Reading",
            "קריאה קודמת": "Previous Reading",
            "תעריף": "Rate",
            "קוט\"ש": "kWh",
            "מ\"ק": "Cubic Meters",
            "תקופת חיוב": "Billing Period",
            "מועד אחרון לתשלום": "Payment Due Date",
            "חברת החשמל": "Electric Company",
            "דו-חודשי": "Bi-Monthly",
        }
    
    @staticmethod
    def get_telecom_dictionary() -> Dict[str, str]:
        """Hebrew to English telecom bill terms."""
        return {
            "חשבון טלפון": "Phone Bill",
            "חבילה": "Plan",
            "דקות": "Minutes",
            "הודעות": "Messages",
            "גלישה": "Data",
            "ג'יגה": "GB",
            "מנוי": "Subscription",
            "שיחות": "Calls",
            "שיחות נכנסות": "Incoming Calls",
            "שיחות יוצאות": "Outgoing Calls",
            "רואמינג": "Roaming",
            "חו\"ל": "International",
            "סלולר": "Cellular",
            "אינטרנט": "Internet",
            "טלוויזיה": "Television",
            "סיבים": "Fiber",
        }
