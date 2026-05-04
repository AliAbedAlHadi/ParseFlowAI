import React from 'react';
import { CheckCircle2, Circle, Loader2, Search, Settings, Cpu } from 'lucide-react';

const ThinkingPipeline = ({ status, results }) => {
  const steps = [
    {
      id: 'analysis',
      title: 'Step 1: Analysis',
      description: 'Understanding document structure and type',
      icon: Search,
    },
    {
      id: 'planning',
      title: 'Step 2: Planning',
      description: 'Building schema and extraction rules',
      icon: Settings,
    },
    {
      id: 'execution',
      title: 'Step 3: Execution',
      description: 'Extracting structured data from chunks',
      icon: Cpu,
    },
  ];

  return (
    <div className="space-y-6">
      <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider flex items-center gap-2">
        <Loader2 className={`w-4 h-4 animate-spin ${status === 'idle' ? 'hidden' : 'block'}`} />
        AI Thinking Pipeline
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {steps.map((step, index) => {
          const isCompleted = results?.[step.id] || (status === 'completed' && index < steps.length);
          const isActive = status === 'processing' && !isCompleted;
          const isPending = status === 'idle' || (!isCompleted && !isActive);

          return (
            <div
              key={step.id}
              className={`relative flex flex-col p-6 rounded-2xl border transition-all duration-500 ${
                isActive
                  ? 'bg-white border-primary shadow-xl shadow-primary/10 scale-105 z-10'
                  : isCompleted
                  ? 'bg-white border-green-100 opacity-100'
                  : 'bg-gray-50 border-gray-100 opacity-50'
              }`}
            >
              <div className="flex items-center justify-between mb-4">
                <div className={`p-3 rounded-xl ${
                  isActive ? 'bg-primary text-white' : 
                  isCompleted ? 'bg-green-100 text-green-600' : 'bg-gray-100 text-gray-400'
                }`}>
                  <step.icon className="w-5 h-5" />
                </div>
                {isCompleted ? (
                  <CheckCircle2 className="w-5 h-5 text-green-500" />
                ) : isActive ? (
                  <Loader2 className="w-5 h-5 text-primary animate-spin" />
                ) : (
                  <Circle className="w-5 h-5 text-gray-200" />
                )}
              </div>
              <h3 className={`font-semibold mb-1 ${isActive ? 'text-gray-900' : 'text-gray-700'}`}>
                {step.title}
              </h3>
              <p className="text-xs text-gray-500 leading-relaxed mb-4">
                {step.description}
              </p>
              
              {isCompleted && results?.[step.id] && (
                <div className="mt-auto">
                  <div className="text-[10px] font-mono text-gray-400 mb-1.5 uppercase tracking-tighter">Response Preview</div>
                  <pre className="text-[10px] font-mono bg-gray-50 p-3 rounded-lg overflow-x-auto max-h-32 text-gray-600 scrollbar-hide border border-gray-100">
                    {JSON.stringify(results[step.id], null, 2)}
                  </pre>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default ThinkingPipeline;
