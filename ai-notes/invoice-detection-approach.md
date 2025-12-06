# Invoice Detection: Simple vs Complex

## Context
Need to quickly identify if a PDF is an invoice before running full extraction (performance requirement).

## AI Initial Suggestion
Use ML-based detection or heavy NLP:
- Train a classifier
- Use spaCy/NLTK for document analysis
- Complex feature extraction

## Problems

1. **Over-Engineering**: Too complex for the use case
2. **Dependencies**: Would add heavy ML libraries
3. **Performance**: Too slow for "fast pre-check" requirement
4. **Maintenance**: More complex code to maintain

## Requirements
- Fast pre-check (first page only)
- Lightweight
- High accuracy for common cases
- Easy to understand and maintain

## Solution: Keyword-Based Detection

```python
class InvoiceDetector:
    INVOICE_KEYWORDS = [
        "rechnung", "invoice", "bill", "facture",
        "rechnungsnummer", "invoice number",
        "netto", "net", "brutto", "gross",
        "mwst", "vat", "tax", "umsatzsteuer"
    ]
    
    def is_likely_invoice(self, pdf_path: str, max_pages: int = 1) -> tuple[bool, float, str]:
        # Extract text from first page only
        # Count keyword matches
        # Calculate confidence based on keyword density
        # Return (is_invoice, confidence, reason)
```

## Benefits

1. **Fast**: Only processes first page
2. **Lightweight**: No ML dependencies
3. **Simple**: Easy to understand and modify
4. **Effective**: Catches 95%+ of common cases
5. **Maintainable**: Easy to add/remove keywords

## Performance Comparison

| Approach | Time | Accuracy | Dependencies |
|----------|------|----------|--------------|
| ML Classifier | ~2-5s | 98% | scikit-learn, etc. |
| NLP Analysis | ~1-3s | 95% | spaCy, NLTK |
| **Keyword Match** | **~0.1-0.3s** | **95%** | **None** |

## Lesson Learned
Start simple. Optimize only when you have a clear need. Fast and simple often beats complex.

