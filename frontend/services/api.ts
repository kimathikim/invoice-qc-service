import { InvoiceRecord, ValidationStatus, InvoiceError } from '../types';

// Configuration
const API_BASE_URL = import.meta.env.PROD ? '' : 'http://localhost:8000';
const USE_DEMO_MODE = false; // Set to TRUE for UI demonstration without backend

/**
 * Simulates a delay for demo purposes
 */
const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

/**
 * Generates a mock invoice for demo purposes
 */
const generateMockInvoice = (id: number, fileName?: string): InvoiceRecord => {
  const isInvalid = Math.random() > 0.6;
  return {
    id: `req_${Math.random().toString(36).substr(2, 9)}`,
    fileName: fileName || `invoice_scan_${1000 + id}.pdf`,
    invoiceId: `INV-${202300 + id}`,
    vendorName: ['Acme Corp', 'Globex Inc', 'Soylent Corp', 'Umbrella Corp'][Math.floor(Math.random() * 4)],
    date: new Date().toISOString().split('T')[0],
    totalAmount: parseFloat((Math.random() * 5000).toFixed(2)),
    status: isInvalid ? ValidationStatus.INVALID : ValidationStatus.VALID,
    errors: isInvalid ? [
      { field: 'total_amount', message: 'Line items sum does not match total', severity: 'critical' as const },
      { field: 'po_number', message: 'Missing PO Number', severity: 'warning' as const }
    ] : [],
    uploadedAt: new Date(),
  };
};

/**
 * Parse backend validation errors into frontend format
 */
const parseErrors = (errors: string[]): InvoiceError[] => {
  return errors.map(err => {
    // Parse error format: "category: description"
    const [category, ...rest] = err.split(':');
    const message = rest.join(':').trim() || err;
    
    // Determine severity based on error category
    const severity: 'critical' | 'warning' = 
      category.includes('missing_field') || 
      category.includes('business_rule') || 
      category.includes('extraction_failed') ||
      category.includes('format_invalid')
        ? 'critical' 
        : 'warning';
    
    return {
      field: category.trim(),
      message: message,
      severity
    };
  });
};

export const InvoiceService = {
  /**
   * Check backend health
   */
  healthCheck: async (): Promise<boolean> => {
    try {
      const response = await fetch(`${API_BASE_URL}/health`);
      return response.ok;
    } catch {
      return false;
    }
  },

  /**
   * Upload PDFs to the backend for extraction and validation
   */
  uploadPdfs: async (files: File[]): Promise<InvoiceRecord[]> => {
    if (USE_DEMO_MODE) {
      await delay(1500);
      return files.map((file, i) => generateMockInvoice(i, file.name));
    }

    const formData = new FormData();
    files.forEach(file => formData.append('files', file));

    try {
      const response = await fetch(`${API_BASE_URL}/extract-and-validate-pdfs`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Upload failed');
      }
      
      const data = await response.json();
      
      // Map backend response to InvoiceRecord format
      // Backend returns: { extraction: {...}, validation: { summary, results }, extracted_invoices: [...] }
      const records: InvoiceRecord[] = [];
      
      // Create a map of invoice_id to extracted invoice data for quick lookup
      const extractedMap = new Map<string, any>();
      if (data.extracted_invoices) {
        data.extracted_invoices.forEach((inv: any) => {
          const key = inv.source_file || inv.invoice_number || '';
          if (key) {
            extractedMap.set(key, inv);
          }
        });
      }
      
      if (data.validation?.results) {
        data.validation.results.forEach((result: any) => {
          // Try to find matching extracted invoice by invoice_id (which could be filename for failed extractions)
          const extractedInvoice = extractedMap.get(result.invoice_id) || 
                                   Array.from(extractedMap.values()).find((inv: any) => 
                                     inv.source_file === result.invoice_id || 
                                     inv.invoice_number === result.invoice_id
                                   ) || {};
          
          // Check if this is a failed extraction (no extracted invoice data and has extraction_failed errors)
          const isFailedExtraction = result.errors?.some((err: string) => err.includes('extraction_failed'));
          
          records.push({
            id: `pdf_${Math.random().toString(36).substr(2, 9)}`,
            fileName: extractedInvoice.source_file || result.invoice_id,
            invoiceId: isFailedExtraction ? undefined : (result.invoice_id || extractedInvoice.invoice_number),
            vendorName: extractedInvoice.seller_name,
            date: extractedInvoice.invoice_date,
            totalAmount: extractedInvoice.gross_total,
            status: result.is_valid ? ValidationStatus.VALID : ValidationStatus.INVALID,
            errors: parseErrors(result.errors || []),
            uploadedAt: new Date(),
            rawJson: extractedInvoice.source_file ? JSON.stringify(extractedInvoice, null, 2) : undefined,
          });
        });
      }

      return records;

    } catch (error) {
      console.error("Upload failed:", error);
      throw error;
    }
  },

  /**
   * Validate raw JSON payload
   * Supports multiple formats:
   * 1. Extracted format: { "invoices": [...] }
   * 2. Array format: [...]
   * 3. Single object: {...}
   */
  validateJson: async (jsonString: string): Promise<InvoiceRecord[]> => {
    if (USE_DEMO_MODE) {
      await delay(800);
      try {
        const parsed = JSON.parse(jsonString);
        // Handle extracted format with "invoices" key
        let items: any[];
        if (parsed.invoices && Array.isArray(parsed.invoices)) {
          items = parsed.invoices;
        } else if (Array.isArray(parsed)) {
          items = parsed;
        } else {
          items = [parsed];
        }
        
        return items.map((item: any, idx: number) => ({
          id: `json_${Math.random().toString(36).substr(2, 9)}`,
          fileName: item._source_file || 'Manual JSON Input',
          invoiceId: item.invoice_number || item.invoice_id || `MANUAL-${idx}`,
          vendorName: item.seller_name || item.vendor_name || 'Unknown Vendor',
          totalAmount: item.gross_total || item.amount || 0,
          date: item.invoice_date || item.date || new Date().toISOString().split('T')[0],
          status: ValidationStatus.VALID,
          errors: [],
          uploadedAt: new Date(),
          rawJson: JSON.stringify(item, null, 2),
        }));
      } catch (e) {
        throw new Error("Invalid JSON syntax");
      }
    }

    try {
      // Parse JSON to ensure it's valid
      let invoices: any[];
      try {
        const parsed = JSON.parse(jsonString);
        
        // Handle different JSON formats
        if (parsed.invoices && Array.isArray(parsed.invoices)) {
          // Extracted format: { "invoices": [...] }
          invoices = parsed.invoices;
        } else if (Array.isArray(parsed)) {
          // Array format: [...]
          invoices = parsed;
        } else {
          // Single object: {...}
          invoices = [parsed];
        }
      } catch (e) {
        throw new Error("Invalid JSON syntax");
      }

      // Clean invoices: remove metadata fields (prefixed with _) before validation
      const cleanInvoices = invoices.map((inv: any) => {
        const clean: any = {};
        for (const [key, value] of Object.entries(inv)) {
          if (!key.startsWith('_')) {
            clean[key] = value;
          }
        }
        return clean;
      });

      // Call backend: POST /validate-json with { invoices: [...] }
      const response = await fetch(`${API_BASE_URL}/validate-json`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ invoices: cleanInvoices }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Validation failed');
      }

      const data = await response.json();
      
      // Map response: { summary: {...}, results: [...] }
      const records: InvoiceRecord[] = data.results.map((result: any, idx: number) => {
        // Find matching invoice from original input
        const originalInvoice = invoices[idx] || {};
        
        return {
          id: `json_${Math.random().toString(36).substr(2, 9)}`,
          fileName: originalInvoice._source_file || 'JSON Payload',
          invoiceId: result.invoice_id || originalInvoice.invoice_number,
          vendorName: originalInvoice.seller_name || originalInvoice.seller?.name || 'Unknown',
          date: originalInvoice.invoice_date,
          totalAmount: originalInvoice.gross_total,
          status: result.is_valid ? ValidationStatus.VALID : ValidationStatus.INVALID,
          errors: parseErrors(result.errors || []),
          uploadedAt: new Date(),
          rawJson: JSON.stringify(originalInvoice, null, 2),
        };
      });

      return records;

    } catch (error) {
      console.error("Validation failed:", error);
      throw error;
    }
  }
};
