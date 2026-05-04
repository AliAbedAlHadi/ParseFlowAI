import React, { useState, useEffect } from 'react';
import { History as HistoryIcon, FileText, Download, Calendar, Activity, Loader2, Search, ArrowRight, ExternalLink } from 'lucide-react';
import { getHistory } from '../services/api';

const History = () => {
  const [history, setHistory] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    fetchHistory();
  }, []);

  const fetchHistory = async () => {
    try {
      setIsLoading(true);
      const data = await getHistory();
      setHistory(data.items || []);
    } catch (err) {
      console.error('Failed to fetch history:', err);
      setError('Could not load processing history.');
    } finally {
      setIsLoading(false);
    }
  };

  const filteredHistory = history.filter(item => 
    item.document_type.toLowerCase().includes(searchTerm.toLowerCase()) ||
    item.created_at.includes(searchTerm)
  );

  const downloadExcel = (path) => {
    if (path) {
      const filename = path.split(/[\\/]/).pop();
      window.open(`http://127.0.0.1:8000/exports/${filename}`, '_blank');
    }
  };

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-[60vh] space-y-4">
        <Loader2 className="w-12 h-12 text-primary animate-spin" />
        <p className="text-gray-400 font-bold uppercase tracking-widest text-xs">Loading Archive</p>
      </div>
    );
  }

  return (
    <div className="space-y-12 animate-in fade-in duration-700">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 max-w-7xl mx-auto">
        <div className="space-y-4">
          <div className="flex items-center space-x-3">
            <div className="p-3 bg-gray-900 text-white rounded-2xl shadow-xl shadow-gray-900/10">
              <HistoryIcon className="w-6 h-6" />
            </div>
            <h1 className="text-4xl font-bold tracking-tight text-gray-900">Archive <span className="text-gray-400">& History</span></h1>
          </div>
          <p className="text-lg text-gray-500 font-medium max-w-xl">
            Access previous processing runs, download results, and audit AI extractions from your local secure storage.
          </p>
        </div>

        <div className="relative w-full md:w-80 group">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400 group-focus-within:text-primary transition-colors" />
          <input 
            type="text" 
            placeholder="Search documents..." 
            className="w-full pl-12 pr-4 py-4 bg-white border border-gray-100 rounded-2xl shadow-xl shadow-gray-100/50 focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all font-medium text-sm"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
      </div>

      {/* Stats Overview */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white p-8 rounded-3xl border border-gray-100 shadow-xl shadow-gray-100/30 flex items-center space-x-6">
          <div className="w-16 h-16 bg-primary/5 text-primary rounded-2xl flex items-center justify-center flex-shrink-0">
            <FileText className="w-8 h-8" />
          </div>
          <div>
            <p className="text-sm font-bold text-gray-400 uppercase tracking-widest mb-1">Total Processed</p>
            <h3 className="text-3xl font-black text-gray-900 leading-none">{history.length}</h3>
          </div>
        </div>
        <div className="bg-white p-8 rounded-3xl border border-gray-100 shadow-xl shadow-gray-100/30 flex items-center space-x-6">
          <div className="w-16 h-16 bg-green-50 text-green-600 rounded-2xl flex items-center justify-center flex-shrink-0">
            <Activity className="w-8 h-8" />
          </div>
          <div>
            <p className="text-sm font-bold text-gray-400 uppercase tracking-widest mb-1">Avg. Confidence</p>
            <h3 className="text-3xl font-black text-gray-900 leading-none">
              {(history.reduce((acc, curr) => acc + curr.confidence, 0) / (history.length || 1) * 100).toFixed(1)}%
            </h3>
          </div>
        </div>
        <div className="bg-white p-8 rounded-3xl border border-gray-100 shadow-xl shadow-gray-100/30 flex items-center space-x-6">
          <div className="w-16 h-16 bg-amber-50 text-amber-600 rounded-2xl flex items-center justify-center flex-shrink-0">
            <Activity className="w-8 h-8" />
          </div>
          <div>
            <p className="text-sm font-bold text-gray-400 uppercase tracking-widest mb-1">Compute Mode</p>
            <h3 className="text-3xl font-black text-gray-900 leading-none uppercase tracking-tighter">Mixed</h3>
          </div>
        </div>
      </div>

      {/* History Table/Grid */}
      <div className="bg-white rounded-3xl border border-gray-100 shadow-2xl shadow-gray-100/50 overflow-hidden">
        {filteredHistory.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-gray-50/50 border-b border-gray-100">
                  <th className="px-8 py-6 text-xs font-bold text-gray-400 uppercase tracking-widest">Document & ID</th>
                  <th className="px-8 py-6 text-xs font-bold text-gray-400 uppercase tracking-widest">Date & Time</th>
                  <th className="px-8 py-6 text-xs font-bold text-gray-400 uppercase tracking-widest text-center">Confidence</th>
                  <th className="px-8 py-6 text-xs font-bold text-gray-400 uppercase tracking-widest">Compute Profile</th>
                  <th className="px-8 py-6 text-xs font-bold text-gray-400 uppercase tracking-widest text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {filteredHistory.map((item) => (
                  <tr key={item.id} className="group hover:bg-gray-50/50 transition-all duration-300">
                    <td className="px-8 py-8">
                      <div className="flex items-center space-x-4">
                        <div className="w-12 h-12 bg-gray-100 text-gray-400 rounded-xl flex items-center justify-center group-hover:bg-primary/5 group-hover:text-primary transition-all duration-300">
                          <FileText className="w-6 h-6" />
                        </div>
                        <div>
                          <p className="font-bold text-gray-900 mb-1 capitalize">{item.document_type.replace(/_/g, ' ')}</p>
                          <p className="text-[10px] font-mono text-gray-400">ID: #{item.id.toString().padStart(6, '0')}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-8 py-8">
                      <div className="flex items-center space-x-3">
                        <Calendar className="w-4 h-4 text-gray-300" />
                        <span className="text-sm font-bold text-gray-700">{item.created_at}</span>
                      </div>
                    </td>
                    <td className="px-8 py-8 text-center">
                      <div className={`inline-flex px-4 py-1.5 rounded-full text-xs font-bold shadow-sm ${
                        item.confidence >= 0.8 ? 'bg-green-100 text-green-700 shadow-green-100/20' : 'bg-yellow-100 text-yellow-700 shadow-yellow-100/20'
                      }`}>
                        {(item.confidence * 100).toFixed(1)}%
                      </div>
                    </td>
                    <td className="px-8 py-8">
                      <div className="flex flex-col space-y-1">
                        <span className="text-xs font-bold text-primary uppercase tracking-tighter bg-primary/5 px-2 py-0.5 rounded border border-primary/10 self-start">
                          {item.hardware_profile.mode}
                        </span>
                        <span className="text-[10px] font-medium text-gray-400">
                          {item.hardware_profile.cpu_cores} Cores • {item.hardware_profile.ram_gb}GB
                        </span>
                      </div>
                    </td>
                    <td className="px-8 py-8 text-right">
                      <div className="flex items-center justify-end space-x-3 opacity-0 group-hover:opacity-100 transition-all duration-300 transform translate-x-4 group-hover:translate-x-0">
                        <button 
                          onClick={() => downloadExcel(item.excel_file_path)}
                          className="flex items-center space-x-2 px-4 py-2 bg-gray-900 text-white text-xs font-bold rounded-xl hover:bg-gray-800 transition-all active:scale-95"
                        >
                          <Download className="w-3 h-3" />
                          <span>Download</span>
                        </button>
                        <button className="p-2 bg-white border border-gray-200 text-gray-400 rounded-xl hover:text-primary hover:border-primary/50 transition-all">
                          <ExternalLink className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-20 text-center space-y-6">
            <div className="w-20 h-20 bg-gray-50 text-gray-200 rounded-3xl flex items-center justify-center mx-auto">
              <HistoryIcon className="w-10 h-10" />
            </div>
            <div className="max-w-xs mx-auto space-y-2">
              <h3 className="text-xl font-bold text-gray-900">No records found</h3>
              <p className="text-sm text-gray-400 font-medium leading-relaxed">
                You haven't processed any documents yet or your search query yielded no results.
              </p>
            </div>
            <button 
              onClick={() => window.location.href = '/'}
              className="px-8 py-3 bg-primary text-white font-bold rounded-2xl shadow-xl shadow-primary/20 hover:scale-105 transition-all"
            >
              Start Processing
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default History;
