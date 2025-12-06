export enum ValidationStatus {
  VALID = 'VALID',
  INVALID = 'INVALID',
  PROCESSING = 'PROCESSING',
  ERROR = 'ERROR' // System error (network, etc)
}

export interface InvoiceError {
  field: string;
  message: string;
  severity: 'critical' | 'warning';
}

export interface InvoiceRecord {
  id: string; // Internal UUID or generated ID
  fileName?: string; // If uploaded via PDF
  invoiceId?: string; // Extracted Invoice Number
  vendorName?: string;
  date?: string;
  totalAmount?: number;
  status: ValidationStatus;
  errors: InvoiceError[];
  uploadedAt: Date;
  rawJson?: string; // For debugging
}

export interface ValidationSummary {
  total: number;
  valid: number;
  invalid: number;
  processing: number;
}

export interface BackendResponse {
    success: boolean;
    data?: any;
    errors?: string[];
}