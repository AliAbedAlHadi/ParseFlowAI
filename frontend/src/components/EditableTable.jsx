import React, { useState, useEffect } from 'react';
import { Save, Download, X, Check, Edit2 } from 'lucide-react';

const EditableTable = ({ data, onSave, onExport, isSaving }) => {
  const [tableData, setTableData] = useState([]);
  const [editedCells, setEditedCells] = useState(new Set());
  const [hasChanges, setHasChanges] = useState(false);
  const [columnWidths, setColumnWidths] = useState({});

  useEffect(() => {
    if (data && data.length > 0) {
      setTableData(data);
      setEditedCells(new Set());
      setHasChanges(false);

      // Calculate column widths based on content
      const columns = Object.keys(data[0]);
      const widths = {};
      columns.forEach(column => {
        const headerLength = column.length;
        const maxContentLength = data.reduce((max, row) => {
          const value = String(row[column] || '');
          return Math.max(max, value.length);
        }, 0);
        // Width is max of header and content, with minimum of 120px and max of 400px
        const charWidth = Math.max(headerLength, maxContentLength);
        const pixelWidth = Math.min(Math.max(charWidth * 8 + 40, 120), 400);
        widths[column] = pixelWidth;
      });
      setColumnWidths(widths);
    }
  }, [data]);

  const handleCellEdit = (rowIndex, columnKey, newValue) => {
    const updatedData = [...tableData];
    updatedData[rowIndex][columnKey] = newValue;
    setTableData(updatedData);

    const cellKey = `${rowIndex}-${columnKey}`;
    setEditedCells(prev => new Set([...prev, cellKey]));
    setHasChanges(true);
  };

  const handleSave = () => {
    onSave(tableData);
    setEditedCells(new Set());
    setHasChanges(false);
  };

  const handleExport = () => {
    onExport(tableData);
  };

  const handleDiscard = () => {
    setTableData(data);
    setEditedCells(new Set());
    setHasChanges(false);
  };

  if (!data || data.length === 0) {
    return (
      <div className="text-center py-12 text-gray-500">
        <p>No data to display</p>
      </div>
    );
  }

  const columns = Object.keys(data[0]);

  return (
    <div className="space-y-4">
      {/* Toolbar */}
      <div className="flex items-center justify-between bg-white p-4 rounded-2xl border border-gray-100 shadow-sm">
        <div className="flex items-center space-x-2">
          <Edit2 className="w-4 h-4 text-gray-400" />
          <span className="text-sm font-bold text-gray-400 uppercase tracking-widest">
            Editable Data Table
          </span>
          {hasChanges && (
            <span className="px-2 py-1 bg-amber-100 text-amber-700 text-xs font-bold rounded-full">
              Unsaved Changes
            </span>
          )}
        </div>
        <div className="flex items-center space-x-2">
          {hasChanges && (
            <>
              <button
                onClick={handleDiscard}
                className="flex items-center space-x-2 px-4 py-2 text-gray-500 hover:bg-gray-50 rounded-xl transition-all text-sm font-bold"
              >
                <X className="w-4 h-4" />
                <span>Discard</span>
              </button>
              <button
                onClick={handleSave}
                disabled={isSaving}
                className="flex items-center space-x-2 px-4 py-2 bg-primary text-white rounded-xl hover:bg-primary/90 transition-all text-sm font-bold disabled:opacity-50"
              >
                {isSaving ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    <span>Saving...</span>
                  </>
                ) : (
                  <>
                    <Save className="w-4 h-4" />
                    <span>Save</span>
                  </>
                )}
              </button>
            </>
          )}
          <button
            onClick={handleExport}
            className="flex items-center space-x-2 px-4 py-2 bg-gray-900 text-white rounded-xl hover:bg-gray-800 transition-all text-sm font-bold"
          >
            <Download className="w-4 h-4" />
            <span>Export Excel</span>
          </button>
        </div>
      </div>

      {/* Table */}
      <div className="bg-white rounded-2xl border border-gray-100 shadow-xl shadow-gray-100/50 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full" style={{ tableLayout: 'fixed' }}>
            <colgroup>
              {columns.map((column) => (
                <col key={column} style={{ width: `${columnWidths[column] || 150}px` }} />
              ))}
            </colgroup>
            <thead>
              <tr className="bg-gray-50 border-b border-gray-100">
                {columns.map((column) => (
                  <th
                    key={column}
                    className="px-4 py-3 text-left text-xs font-bold text-gray-400 uppercase tracking-widest whitespace-nowrap"
                  >
                    {column}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {tableData.map((row, rowIndex) => (
                <tr key={rowIndex} className="border-b border-gray-50 hover:bg-gray-50/50 transition-colors">
                  {columns.map((column) => {
                    const cellKey = `${rowIndex}-${column}`;
                    const isEdited = editedCells.has(cellKey);
                    const value = row[column];

                    return (
                      <td
                        key={column}
                        className={`px-4 py-3 text-sm ${isEdited ? 'bg-amber-50/50' : ''}`}
                      >
                        <input
                          type="text"
                          value={value || ''}
                          onChange={(e) => handleCellEdit(rowIndex, column, e.target.value)}
                          className="w-full bg-transparent border-none focus:outline-none focus:ring-2 focus:ring-primary/20 rounded px-2 py-1 text-gray-900 font-medium placeholder-gray-300"
                          placeholder="N/A"
                        />
                        {isEdited && (
                          <div className="flex items-center space-x-1 mt-1">
                            <Check className="w-3 h-3 text-amber-500" />
                            <span className="text-[10px] font-bold text-amber-500 uppercase tracking-tight">
                              Edited
                            </span>
                          </div>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Stats */}
      <div className="flex items-center justify-between text-xs text-gray-400 font-medium">
        <span>{tableData.length} rows</span>
        <span>{columns.length} columns</span>
      </div>
    </div>
  );
};

export default EditableTable;
