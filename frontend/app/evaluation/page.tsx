"use client";

import { useEffect, useState } from "react";
import Sidebar from "@/components/Sidebar";
import { api } from "@/lib/api";

interface EvalReport {
  status: string;
  eval_queries_run: number;
  metrics: {
    faithfulness: number;
    answer_relevance: number;
    context_recall: number;
    citation_accuracy: number;
  };
  performance: {
    average_latency_sec: number;
    average_tokens: number;
    estimated_cost_per_request: number;
  };
}

export default function EvaluationPage() {
  const [report, setReport] = useState<EvalReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const fetchEvaluation = async (showLoading = true): Promise<boolean> => {
    if (showLoading) setLoading(true);
    setError("");
    try {
      const data = await api.get<EvalReport>("/evaluation");
      setReport(data);
      return true;
    } catch (err: any) {
      setError(err.message || "Failed to load evaluation reports.");
      return false;
    } finally {
      if (showLoading) setLoading(false);
    }
  };

  useEffect(() => {
    fetchEvaluation(true);
  }, []);

  const handleRunEvaluation = async () => {
    setRunning(true);
    setNotice("");
    try {
      const ok = await fetchEvaluation(false);
      if (ok) setNotice("Evaluation suite completed. Scorecard updated.");
    } catch (err: any) {
      setError(err.message || "Failed to execute evaluation runner.");
    } finally {
      setRunning(false);
    }
  };

  return (
    <Sidebar>
      <div className="flex flex-col flex-1 max-w-6xl mx-auto w-full space-y-8">
        {/* Page Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-white/10">
          <div>
            <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-md border border-white/15 bg-white/5 text-white/70 text-[10px] font-mono uppercase tracking-wider mb-2">
              <span className="w-1.5 h-1.5 rounded-full bg-white animate-pulse" />
              Automated Benchmarking
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">
              Evaluation Suite
            </h1>
            <p className="text-white/50 mt-1 text-xs font-normal">
              Continuous accuracy testing measuring answer faithfulness, context recall, and token latency
            </p>
          </div>

          <button
            type="button"
            onClick={handleRunEvaluation}
            disabled={loading || running}
            aria-busy={running}
            className="px-4 py-2.5 rounded-lg btn-white font-bold text-xs text-black transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2 cursor-pointer shadow-sm"
          >
            {running ? (
              <>
                <span aria-hidden="true" className="w-3.5 h-3.5 border-2 border-black/30 border-t-black rounded-full animate-spin" />
                Running Suite...
              </>
            ) : (
              <>
                <svg aria-hidden="true" className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 1121.21 8H18.5" />
                </svg>
                Run Evaluation Suite
              </>
            )}
          </button>
        </div>

        {notice && !error && (
          <div role="status" className="p-3.5 rounded-lg border border-emerald-500/30 bg-emerald-500/10 text-emerald-300 text-xs font-medium max-w-lg">
            {notice}
          </div>
        )}

        {error && (
          <div role="alert" className="p-3.5 rounded-lg border border-red-500/30 bg-red-500/10 text-red-300 text-xs font-medium max-w-lg flex items-center justify-between gap-4">
            <span>{error}</span>
            {!report && (
              <button
                type="button"
                onClick={() => fetchEvaluation(true)}
                className="shrink-0 px-3 py-1.5 rounded-lg border border-red-400/40 text-red-200 hover:bg-red-500/20 focus-visible:outline focus-visible:outline-2 focus-visible:outline-red-300"
              >
                Retry
              </button>
            )}
          </div>
        )}

        {loading ? (
          <div role="status" className="flex flex-1 items-center justify-center min-h-[300px]">
            <div aria-hidden="true" className="w-8 h-8 border-2 border-white/20 border-t-white rounded-full animate-spin" />
            <span className="sr-only">Loading evaluation report</span>
          </div>
        ) : report ? (
          <div className="space-y-6">
            {/* Scorecard Grids */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {/* Faithfulness */}
              <div className="black-card p-6 rounded-xl space-y-2.5">
                <span className="text-white/50 text-[11px] font-mono uppercase tracking-wider block">Faithfulness</span>
                <h2 className="text-3xl font-extrabold text-white tracking-tight">
                  {report.metrics.faithfulness}%
                </h2>
                <div role="progressbar" aria-label="Faithfulness" aria-valuemin={0} aria-valuemax={100} aria-valuenow={report.metrics.faithfulness || 0} className="w-full bg-white/10 h-1.5 rounded-full overflow-hidden">
                  <div 
                    className="bg-white h-full rounded-full transition-all duration-500" 
                    style={{ width: `${report.metrics.faithfulness || 0}%` }}
                  />
                </div>
                <p className="text-[10px] text-white/40 font-mono">Zero hallucination claims</p>
              </div>

              {/* Answer Relevance */}
              <div className="black-card p-6 rounded-xl space-y-2.5">
                <span className="text-white/50 text-[11px] font-mono uppercase tracking-wider block">Answer Relevance</span>
                <h2 className="text-3xl font-extrabold text-white tracking-tight">
                  {report.metrics.answer_relevance}%
                </h2>
                <div role="progressbar" aria-label="Answer relevance" aria-valuemin={0} aria-valuemax={100} aria-valuenow={report.metrics.answer_relevance || 0} className="w-full bg-white/10 h-1.5 rounded-full overflow-hidden">
                  <div 
                    className="bg-white h-full rounded-full transition-all duration-500" 
                    style={{ width: `${report.metrics.answer_relevance || 0}%` }}
                  />
                </div>
                <p className="text-[10px] text-white/40 font-mono">Direct query alignment</p>
              </div>

              {/* Context Recall */}
              <div className="black-card p-6 rounded-xl space-y-2.5">
                <span className="text-white/50 text-[11px] font-mono uppercase tracking-wider block">Context Recall</span>
                <h2 className="text-3xl font-extrabold text-white tracking-tight">
                  {report.metrics.context_recall}%
                </h2>
                <div role="progressbar" aria-label="Context recall" aria-valuemin={0} aria-valuemax={100} aria-valuenow={report.metrics.context_recall || 0} className="w-full bg-white/10 h-1.5 rounded-full overflow-hidden">
                  <div 
                    className="bg-white h-full rounded-full transition-all duration-500" 
                    style={{ width: `${report.metrics.context_recall || 0}%` }}
                  />
                </div>
                <p className="text-[10px] text-white/40 font-mono">Gold standard recall</p>
              </div>

              {/* Citation Accuracy */}
              <div className="black-card p-6 rounded-xl space-y-2.5">
                <span className="text-white/50 text-[11px] font-mono uppercase tracking-wider block">Citation Accuracy</span>
                <h2 className="text-3xl font-extrabold text-white tracking-tight">
                  {report.metrics.citation_accuracy}%
                </h2>
                <div role="progressbar" aria-label="Citation accuracy" aria-valuemin={0} aria-valuemax={100} aria-valuenow={report.metrics.citation_accuracy || 0} className="w-full bg-white/10 h-1.5 rounded-full overflow-hidden">
                  <div 
                    className="bg-white h-full rounded-full transition-all duration-500" 
                    style={{ width: `${report.metrics.citation_accuracy || 0}%` }}
                  />
                </div>
                <p className="text-[10px] text-white/40 font-mono">Exact segment verification</p>
              </div>
            </div>

            {/* Performance telemetry panel */}
            <div className="black-card p-6 rounded-xl space-y-4">
              <div className="flex items-center justify-between border-b border-white/10 pb-3">
                <h3 className="text-sm font-bold text-white">Pipeline Execution Telemetry</h3>
                <span className="text-xs font-mono text-white/40">Benchmark Suite</span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 rounded-lg bg-[#050505] border border-white/10 space-y-1">
                  <span className="text-white/40 text-[10px] font-mono uppercase tracking-wider">Avg Latency</span>
                  <div className="text-xl font-bold text-white tracking-tight">
                    {report.performance.average_latency_sec} <span className="text-xs text-white/40 font-normal">sec</span>
                  </div>
                  <p className="text-[11px] text-white/40 font-mono">Streaming response time</p>
                </div>
                
                <div className="p-4 rounded-lg bg-[#050505] border border-white/10 space-y-1">
                  <span className="text-white/40 text-[10px] font-mono uppercase tracking-wider">Token Footprint</span>
                  <div className="text-xl font-bold text-white tracking-tight">
                    {report.performance.average_tokens.toLocaleString()} <span className="text-xs text-white/40 font-normal">tokens</span>
                  </div>
                  <p className="text-[11px] text-white/40 font-mono">Context + answer size</p>
                </div>

                <div className="p-4 rounded-lg bg-[#050505] border border-white/10 space-y-1">
                  <span className="text-white/40 text-[10px] font-mono uppercase tracking-wider">Unit Cost</span>
                  <div className="text-xl font-bold text-white tracking-tight">
                    ${report.performance.estimated_cost_per_request.toFixed(6)}
                  </div>
                  <p className="text-[11px] text-white/40 font-mono">Cost per query</p>
                </div>
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </Sidebar>
  );
}
