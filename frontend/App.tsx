import React, { useState, useMemo, useRef } from 'react';
import { 
  UploadCloud, 
  FileJson, 
  FileText, 
  Filter, 
  Search, 
  ChevronDown, 
  ChevronRight, 
  AlertTriangle,
  Check,
  Loader2
} from 'lucide-react';

import { InvoiceRecord, ValidationStatus } from './types';
import { InvoiceService } from './services/api';
import { StatusBadge } from './components/StatusBadge';
import { StatsCard } from './components/StatsCard';

export default function App() {
  const [activeTab, setActiveTab] = useState<'upload' | 'json'>('upload');
  const [invoices, setInvoices] = useState<InvoiceRecord[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [filterStatus, setFilterStatus] = useState<ValidationStatus | 'ALL'>('ALL');
  const [expandedRows, setExpandedRows] = useState<Set<string>>(new Set());
  const [jsonInput, setJsonInput] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 6;
  
  // File input ref
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Stats
  const stats = useMemo(() => {
    return {
      total: invoices.length,
      valid: invoices.filter(i => i.status === ValidationStatus.VALID).length,
      invalid: invoices.filter(i => i.status === ValidationStatus.INVALID).length,
    };
  }, [invoices]);

  // Filtered Invoices
  const filteredInvoices = useMemo(() => {
    let filtered = invoices;
    
    // Filter by status
    if (filterStatus !== 'ALL') {
      filtered = filtered.filter(i => i.status === filterStatus);
    }
    
    // Filter by search query (invoice ID or vendor name)
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase().trim();
      filtered = filtered.filter(i => 
        (i.invoiceId?.toLowerCase().includes(query)) ||
        (i.vendorName?.toLowerCase().includes(query)) ||
        (i.fileName?.toLowerCase().includes(query))
      );
    }
    
    return filtered;
  }, [invoices, filterStatus, searchQuery]);

  // Paginated Invoices
  const paginatedInvoices = useMemo(() => {
    const startIndex = (currentPage - 1) * itemsPerPage;
    const endIndex = startIndex + itemsPerPage;
    return filteredInvoices.slice(startIndex, endIndex);
  }, [filteredInvoices, currentPage, itemsPerPage]);

  // Total pages
  const totalPages = Math.ceil(filteredInvoices.length / itemsPerPage);

  // Reset to page 1 when filters change
  React.useEffect(() => {
    setCurrentPage(1);
  }, [filterStatus, searchQuery]);

  // Handlers
  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files?.length) return;
    
    setIsLoading(true);
    const files = Array.from(e.target.files) as File[];
    
    try {
      const newInvoices = await InvoiceService.uploadPdfs(files);
      setInvoices(prev => [...newInvoices, ...prev]);
    } catch (err) {
      alert("Error uploading files. Check console.");
    } finally {
      setIsLoading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleJsonSubmit = async () => {
    if (!jsonInput.trim()) return;
    setIsLoading(true);
    try {
      const newInvoices = await InvoiceService.validateJson(jsonInput);
      setInvoices(prev => [...newInvoices, ...prev]);
      setJsonInput(''); // Clear on success
    } catch (err) {
      alert("Invalid JSON format or Server Error");
    } finally {
      setIsLoading(false);
    }
  };

  const toggleRow = (id: string) => {
    const newSet = new Set(expandedRows);
    if (newSet.has(id)) {
      newSet.delete(id);
    } else {
      newSet.add(id);
    }
    setExpandedRows(newSet);
  };

  const toggleFilter = (status: ValidationStatus | 'ALL') => {
    setFilterStatus(status);
  };

  return (
    <div className="flex h-screen bg-gray-50 text-slate-900 font-sans overflow-hidden">
      {/* Main Content */}
      <main className="w-full flex flex-col h-screen overflow-hidden">
        
        {/* Header */}
        <header className="h-16 bg-white border-b border-gray-200 flex items-center justify-between px-8 shadow-sm z-10">
          <h1 className="text-lg font-semibold text-gray-800">Validation Console</h1>
        </header>

        {/* Scrollable Content Area */}
        <div className="flex-1 overflow-y-auto custom-scrollbar p-8">
          
          {/* Stats Row */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <StatsCard 
              label="Total Invoices" 
              value={stats.total} 
              icon={FileText} 
              colorClass="text-brand-600" 
              bgClass="bg-brand-50" 
            />
            <StatsCard 
              label="Valid" 
              value={stats.valid} 
              icon={Check} 
              colorClass="text-emerald-600" 
              bgClass="bg-emerald-50" 
            />
            <StatsCard 
              label="Invalid" 
              value={stats.invalid} 
              icon={AlertTriangle} 
              colorClass="text-red-600" 
              bgClass="bg-red-50" 
            />
          </div>

          {/* Action Area */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 mb-8 overflow-hidden">
            <div className="border-b border-gray-200 flex">
              <button 
                onClick={() => setActiveTab('upload')}
                className={`flex items-center gap-2 px-6 py-4 text-sm font-medium transition-colors ${activeTab === 'upload' ? 'text-brand-600 border-b-2 border-brand-600 bg-brand-50/30' : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'}`}
              >
                <UploadCloud className="w-4 h-4" />
                Upload PDF
              </button>
              <button 
                onClick={() => setActiveTab('json')}
                className={`flex items-center gap-2 px-6 py-4 text-sm font-medium transition-colors ${activeTab === 'json' ? 'text-brand-600 border-b-2 border-brand-600 bg-brand-50/30' : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'}`}
              >
                <FileJson className="w-4 h-4" />
              </button>
            </div>

            <div className="p-8">
              {activeTab === 'upload' ? (
                <div 
                  className="border-2 border-dashed border-gray-300 rounded-xl p-12 text-center hover:border-brand-500 hover:bg-brand-50/20 transition-all cursor-pointer group"
                  onClick={() => fileInputRef.current?.click()}
                >
                  <input 
                    type="file" 
                    multiple 
                    accept=".pdf" 
                    className="hidden" 
                    ref={fileInputRef}
                    onChange={handleFileUpload}
                  />
                  <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4 group-hover:bg-white group-hover:shadow-md transition-all">
                    {isLoading ? <Loader2 className="w-8 h-8 text-brand-600 animate-spin" /> : <UploadCloud className="w-8 h-8 text-gray-400 group-hover:text-brand-600" />}
                  </div>
                  <h3 className="text-lg font-semibold text-gray-900 mb-1">Click to upload invoices</h3>
                  <p className="text-gray-500 text-sm max-w-sm mx-auto">
                    Support for single or bulk PDF upload. Maximum file size 10MB per file.
                  </p>
                </div>
              ) : (
                <div>
                  <textarea
                    className="w-full h-48 p-4 border border-gray-300 rounded-lg font-mono text-sm text-gray-900 bg-white focus:ring-2 focus:ring-brand-500 focus:border-brand-500 outline-none transition-all placeholder:text-gray-400"
                    placeholder='Paste invoice JSON here... e.g. [{ "invoice_number": "INV-001", "seller_name": "Acme Corp", "gross_total": 100.00 }]'
                    value={jsonInput}
                    onChange={(e) => setJsonInput(e.target.value)}
                  ></textarea>
                  <div className="flex justify-end mt-4">
                     <button 
                      onClick={handleJsonSubmit}
                      disabled={isLoading || !jsonInput.trim()}
                      className="px-6 py-2 bg-brand-600 hover:bg-brand-700 text-white font-medium rounded-lg shadow-sm disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center gap-2"
                    >
                      {isLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
                      Validate JSON
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Results Table */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden min-h-[400px]">
            {/* Toolbar */}
            <div className="px-6 py-4 border-b border-gray-200 flex flex-col md:flex-row md:items-center justify-between gap-4 bg-gray-50">
              <div className="flex items-center gap-2">
                <Filter className="w-4 h-4 text-gray-500" />
                <span className="text-sm font-medium text-gray-700">Filter:</span>
                <div className="flex bg-gray-100 p-1 rounded-lg">
                  {(['ALL', ValidationStatus.VALID, ValidationStatus.INVALID] as const).map((status) => (
                    <button
                      key={status}
                      onClick={() => toggleFilter(status)}
                      className={`px-3 py-1 text-xs font-medium rounded-md transition-all ${filterStatus === status ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-600 hover:text-gray-900'}`}
                    >
                      {status === 'ALL' ? 'All Invoices' : status === ValidationStatus.VALID ? 'Valid' : 'Invalid'}
                    </button>
                  ))}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <div className="relative">
                  <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input 
                    type="text" 
                    placeholder="Search invoice ID or vendor..." 
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="pl-9 pr-4 py-1.5 text-sm text-gray-900 bg-white border border-gray-300 rounded-lg focus:ring-2 focus:ring-brand-500 focus:border-brand-500 outline-none w-64 placeholder:text-gray-400"
                  />
                </div>
                {searchQuery && (
                  <button
                    onClick={() => setSearchQuery('')}
                    className="px-3 py-1.5 text-sm text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
                  >
                    Clear
                  </button>
                )}
              </div>
            </div>

            {/* Table Content */}
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider w-10"></th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Status</th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Invoice ID</th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Vendor</th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">Date</th>
                    <th className="px-6 py-3 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">Total</th>
                    <th className="px-6 py-3 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">Actions</th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {filteredInvoices.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="px-6 py-24 text-center text-gray-400">
                        <div className="flex flex-col items-center">
                           <div className="w-12 h-12 bg-gray-100 rounded-full flex items-center justify-center mb-3">
                             <FileText className="w-6 h-6 text-gray-300" />
                           </div>
                           <p>No invoices found matching criteria.</p>
                        </div>
                      </td>
                    </tr>
                  ) : (
                    paginatedInvoices.map((inv) => (
                      <React.Fragment key={inv.id}>
                        <tr 
                          onClick={() => toggleRow(inv.id)}
                          className={`hover:bg-gray-50 cursor-pointer transition-colors ${expandedRows.has(inv.id) ? 'bg-gray-50' : ''}`}
                        >
                          <td className="px-6 py-4 whitespace-nowrap text-gray-400">
                            {expandedRows.has(inv.id) ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap">
                            <StatusBadge status={inv.status} />
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap">
                            <div className="text-sm font-medium text-gray-900">{inv.invoiceId || 'N/A'}</div>
                            <div className="text-xs text-gray-500">{inv.fileName}</div>
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">
                            {inv.vendorName || 'Unknown'}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                            {inv.date || '-'}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-right font-medium text-gray-900">
                            {inv.totalAmount ? `$${inv.totalAmount.toFixed(2)}` : '-'}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                            <button className="text-brand-600 hover:text-brand-900 hover:underline">Review</button>
                          </td>
                        </tr>
                        {/* Expandable Details Row */}
                        {expandedRows.has(inv.id) && (
                          <tr className="bg-gray-50/50">
                            <td colSpan={7} className="px-6 py-4 border-t border-gray-100 inset-shadow-sm">
                              <div className="pl-10">
                                <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">Validation Details</h4>
                                {inv.errors.length > 0 ? (
                                  <div className="space-y-2 max-w-2xl">
                                    {inv.errors.map((err, idx) => (
                                      <div key={idx} className={`flex items-start gap-3 p-3 rounded-lg border ${err.severity === 'critical' ? 'bg-red-50 border-red-100 text-red-700' : 'bg-amber-50 border-amber-100 text-amber-700'}`}>
                                        <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
                                        <div>
                                          <p className="text-sm font-semibold capitalize">{err.field.replace('_', ' ')}</p>
                                          <p className="text-sm opacity-90">{err.message}</p>
                                        </div>
                                      </div>
                                    ))}
                                  </div>
                                ) : (
                                  <div className="flex items-center gap-2 text-emerald-600 bg-emerald-50 border border-emerald-100 p-3 rounded-lg max-w-md">
                                    <Check className="w-4 h-4" />
                                    <span className="text-sm font-medium">No validation errors found. Invoice is ready for export.</span>
                                  </div>
                                )}
                              </div>
                            </td>
                          </tr>
                        )}
                      </React.Fragment>
                    ))
                  )}
                </tbody>
              </table>
            </div>
            
            {/* Pagination Footer */}
            {totalPages > 0 && (
              <div className="px-6 py-4 border-t border-gray-200 flex items-center justify-between bg-gray-50">
                <p className="text-sm text-gray-600">
                  Showing <span className="font-medium">{(currentPage - 1) * itemsPerPage + 1}</span> to{' '}
                  <span className="font-medium">{Math.min(currentPage * itemsPerPage, filteredInvoices.length)}</span> of{' '}
                  <span className="font-medium">{filteredInvoices.length}</span> results
                </p>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
                    disabled={currentPage === 1}
                    className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-100 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    Previous
                  </button>
                  <span className="text-sm text-gray-600 px-2">
                    Page <span className="font-medium">{currentPage}</span> of <span className="font-medium">{totalPages}</span>
                  </span>
                  <button
                    onClick={() => setCurrentPage(prev => Math.min(totalPages, prev + 1))}
                    disabled={currentPage >= totalPages}
                    className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-100 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    Next
                  </button>
                </div>
              </div>
            )}

          </div>
        </div>
      </main>
    </div>
  );
}