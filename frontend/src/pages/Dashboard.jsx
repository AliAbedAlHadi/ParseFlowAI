import React, { useState, useCallback } from 'react';
import { Upload, FileText, CheckCircle2, AlertTriangle, Download, Loader2, Sparkles, X, LayoutTemplate } from 'lucide-react';
import ThinkingPipeline from '../components/ThinkingPipeline';
import EditableTable from '../components/EditableTable';
import { processDocument, saveEditedData, exportEditedData } from '../services/api';

const Dashboard = () => {
  const [file, setFile] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [status, setStatus] = useState('idle'); // idle, processing, completed, error
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [customColumns, setCustomColumns] = useState('');
  const [sessionId, setSessionId] = useState(null);

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setFile(selectedFile);
      setResult(null);
      setError(null);
      setStatus('idle');
    }
  };

  const handleProcess = async () => {
    if (!file) return;

    setIsProcessing(true);
    setStatus('processing');
    setError(null);
    setResult(null);
    setSessionId(`session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`);

    try {
      // Split custom columns by comma and filter empty values
      const cols = customColumns.split(',').map(c => c.trim()).filter(c => c.length > 0);
      const data = await processDocument(file, cols.length > 0 ? JSON.stringify(cols) : null);
      setResult(data);
      setStatus('completed');
    } catch (err) {
      console.error('Processing error:', err);
      setError(err.response?.data?.detail || err.message || 'An error occurred during processing.');
      setStatus('error');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleSave = async (editedData) => {
    if (!sessionId) return;
    setIsSaving(true);
    try {
      await saveEditedData(sessionId, editedData);
      setResult({ ...result, structured_data: editedData });
    } catch (err) {
      console.error('Save error:', err);
      setError('Failed to save edited data');
    } finally {
      setIsSaving(false);
    }
  };

  const handleExport = async (editedData) => {
    try {
      const response = await exportEditedData(editedData);
      if (response.success && response.filename) {
        window.open(`http://127.0.0.1:8000/exports/${response.filename}`, '_blank');
      }
    } catch (err) {
      console.error('Export error:', err);
      setError('Failed to export edited data');
    }
  };

  const clearFile = () => {
    setFile(null);
    setResult(null);
    setError(null);
    setStatus('idle');
  };

  const downloadExcel = () => {
    if (result?.excel_file_path) {
      // Backend should serve static files from data/exports
      // Assuming it's available at http://127.0.0.1:8000/exports/filename
      const filename = result.excel_file_path.split(/[\\/]/).pop();
      window.open(`http://127.0.0.1:8000/exports/${filename}`, '_blank');
    }
  };

  return (
    <div className="space-y-12">
      {/* Header */}
      <div className="flex flex-col space-y-4 max-w-2xl">
        <h1 className="text-4xl font-bold tracking-tight text-gray-900 leading-tight">
          Document <span className="text-primary italic">Intelligence</span> Platform
        </h1>
        <p className="text-lg text-gray-500 font-medium">
          Transform unstructured business documents into structured data using local AI. 
          Fully offline, secure, and privacy-first.
        </p>
      </div>

      {/* Upload Section */}
      <div className={`relative transition-all duration-700 ${status === 'completed' ? 'opacity-50 scale-95 blur-[1px]' : 'opacity-100'}`}>
        <div className="space-y-6">
          {!file ? (
            <label className="flex flex-col items-center justify-center w-full h-80 border-2 border-dashed border-gray-200 rounded-3xl bg-white hover:bg-gray-50 hover:border-primary/50 cursor-pointer group transition-all duration-300">
              <div className="flex flex-col items-center justify-center p-8 text-center">
                <div className="w-16 h-16 bg-gray-50 text-gray-400 group-hover:text-primary group-hover:bg-primary/5 rounded-2xl flex items-center justify-center mb-6 transition-all duration-300">
                  <Upload className="w-8 h-8" />
                </div>
                <p className="mb-2 text-xl font-bold text-gray-900 tracking-tight">Drop your document here</p>
                <p className="text-sm text-gray-500 font-medium mb-6">PDF, PNG, JPG, Word, Excel, or Text</p>
                <div className="px-6 py-2.5 bg-primary text-white text-sm font-bold rounded-xl shadow-lg shadow-primary/20 group-hover:scale-105 transition-all duration-300">
                  Browse Files
                </div>
              </div>
              <input type="file" className="hidden" onChange={handleFileChange} accept=".pdf,.png,.jpg,.jpeg,.docx,.xlsx,.txt,.csv" />
            </label>
          ) : (
            <div className="bg-white p-8 rounded-3xl border border-gray-100 shadow-xl shadow-gray-100/50 flex items-center justify-between group transition-all">
              <div className="flex items-center space-x-6">
                <div className="w-16 h-16 bg-primary/5 text-primary rounded-2xl flex items-center justify-center flex-shrink-0">
                  <FileText className="w-8 h-8" />
                </div>
                <div>
                  <h3 className="text-xl font-bold text-gray-900 mb-1">{file.name}</h3>
                  <p className="text-sm text-gray-400 font-medium">{(file.size / 1024).toFixed(1)} KB • Ready to process</p>
                </div>
              </div>
              <div className="flex items-center space-x-4">
                <button 
                  onClick={clearFile}
                  disabled={isProcessing}
                  className="p-3 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-xl transition-all disabled:opacity-50"
                >
                  <X className="w-6 h-6" />
                </button>
                <button
                  onClick={handleProcess}
                  disabled={isProcessing}
                  className="flex items-center space-x-3 px-8 py-3.5 bg-gray-900 text-white font-bold rounded-2xl shadow-xl shadow-gray-900/10 hover:bg-gray-800 disabled:opacity-50 transition-all active:scale-95"
                >
                  {isProcessing ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <Sparkles className="w-5 h-5" />
                  )}
                  <span>{isProcessing ? 'Processing...' : 'Analyze Document'}</span>
                </button>
              </div>
            </div>
          )}

          <div className="bg-white p-8 rounded-3xl border border-gray-100 shadow-sm">
            <h3 className="text-sm font-bold text-gray-400 uppercase tracking-widest mb-4 flex items-center gap-2">
              <LayoutTemplate className="w-4 h-4" />
              Custom Excel Columns (Optional)
            </h3>
            <p className="text-xs text-gray-500 mb-4">
              Enter the columns you want in your final Excel, separated by commas. 
              Example: <code>Invoice Number, Total Amount, Date, Vendor Name</code>
            </p>
            <input 
              type="text" 
              placeholder="e.g. Total, Date, Company" 
              className="w-full px-4 py-3 bg-gray-50 border border-gray-100 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary/20 transition-all text-sm font-medium"
              value={customColumns}
              onChange={(e) => setCustomColumns(e.target.value)}
              disabled={isProcessing || status === 'completed'}
            />
          </div>
        </div>
      </div>

      {/* AI Pipeline Visualization */}
      {(status === 'processing' || status === 'completed') && (
        <ThinkingPipeline 
          status={status} 
          results={result ? {
            analysis: { type: result.document_type, hardware: result.hardware_profile },
            planning: result.extraction_schema,
            execution: result.structured_data
          } : null}
        />
      )}

      {/* Error Message */}
      {status === 'error' && (
        <div className="bg-red-50 border border-red-100 p-6 rounded-2xl flex items-start space-x-4">
          <AlertTriangle className="w-6 h-6 text-red-500 flex-shrink-0 mt-0.5" />
          <div>
            <h3 className="text-sm font-bold text-red-900 mb-1">Processing Failed</h3>
            <p className="text-sm text-red-600 font-medium">{error}</p>
          </div>
        </div>
      )}

      {/* Results Section */}
      {status === 'completed' && result && (
        <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
          {/* Editable Table */}
          <EditableTable
            data={result.structured_data}
            onSave={handleSave}
            onExport={handleExport}
            isSaving={isSaving}
          />

          {/* Warnings Section */}
          {result.warnings?.length > 0 && (
            <div className="bg-amber-50/50 border border-amber-100 p-8 rounded-3xl">
              <div className="flex items-center space-x-3 mb-4 text-amber-900">
                <AlertTriangle className="w-5 h-5" />
                <h3 className="text-sm font-bold uppercase tracking-widest">Pipeline Warnings</h3>
              </div>
              <ul className="space-y-2">
                {result.warnings.map((warning, i) => (
                  <li key={i} className="text-sm font-medium text-amber-700 flex items-start space-x-2">
                    <span className="mt-1.5 w-1 h-1 bg-amber-400 rounded-full flex-shrink-0" />
                    <span>{warning}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Execution Context */}
          <div className="bg-white p-8 rounded-3xl border border-gray-100 shadow-xl shadow-gray-100/50">
            <h3 className="text-sm font-bold text-gray-400 uppercase tracking-widest mb-6">Execution Context</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="flex justify-between items-center text-sm font-medium">
                <span className="text-gray-500">Document Type</span>
                <span className="text-gray-900 font-bold px-3 py-1 bg-gray-50 rounded-lg border border-gray-100">{result.document_type}</span>
              </div>
              <div className="flex justify-between items-center text-sm font-medium">
                <span className="text-gray-500">Compute Mode</span>
                <span className="text-primary font-bold px-3 py-1 bg-primary/5 rounded-lg border border-primary/10 uppercase tracking-tighter">{result.hardware_profile.mode}</span>
              </div>
              <div className="flex justify-between items-center text-sm font-medium">
                <span className="text-gray-500">Cores / RAM</span>
                <span className="text-gray-900 font-bold">{result.hardware_profile.cpu_cores} Cores • {result.hardware_profile.ram_gb}GB</span>
              </div>
            </div>
          </div>

          {/* New Document Button */}
          <button
            onClick={clearFile}
            className="w-full px-6 py-4 rounded-2xl border border-gray-200 text-gray-500 font-bold hover:bg-gray-50 transition-all"
          >
            Analyze Another Document
          </button>
        </div>
      )}
    </div>
  );
};

export default Dashboard;
