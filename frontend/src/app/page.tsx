"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import Image from "next/image";
import { 
  ReactFlow, 
  Background, 
  Controls, 
  useNodesState, 
  useEdgesState,
  Node,
  Edge
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { Zap, MessageSquare, Share2, Activity, CheckCircle2, AlertCircle, Trash2, Cpu } from "lucide-react";

interface Message {
  role: "user" | "assistant";
  content: string;
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [ingestStatus, setIngestStatus] = useState("idle"); // idle, processing, completed, error
  const [isLoading, setIsLoading] = useState(false);
  
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  
  const scrollRef = useRef<HTMLDivElement>(null);
  const statusInterval = useRef<NodeJS.Timeout | null>(null);

  // Auto-scroll chat
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  // Fetch graph data
  const fetchGraph = useCallback(async () => {
    try {
      const res = await fetch("http://localhost:8000/api/graph-data");
      const data = await res.json();
      
      // Simple layout: circular or grid distribution for demo
      const positionedNodes = data.nodes.map((node: any, idx: number) => ({
        ...node,
        position: { 
          x: Math.cos(idx * 0.5) * 300 + 400, 
          y: Math.sin(idx * 0.5) * 300 + 300 
        }
      }));

      setNodes(positionedNodes);
      setEdges(data.edges);
    } catch (error) {
      console.error("Failed to fetch graph:", error);
    }
  }, [setNodes, setEdges]);

  // Poll ingestion status
  const checkStatus = useCallback(async () => {
    try {
      const res = await fetch("http://localhost:8000/api/ingest/status");
      const data = await res.json();
      setIngestStatus(data.status);
      
      if (data.status === "completed") {
        if (statusInterval.current) clearInterval(statusInterval.current);
        fetchGraph();
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: "Codebase analysis complete! I've mapped out the relationships in your repository. You can explore the graph on the right." },
        ]);
      } else if (data.status.startsWith("error")) {
        if (statusInterval.current) clearInterval(statusInterval.current);
      }
    } catch (error) {
      console.error("Status check failed:", error);
    }
  }, [fetchGraph]);

  const handleIngest = async (demoPath?: string) => {
    setIngestStatus("processing");
    try {
      await fetch("http://localhost:8000/api/ingest", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ repo_path: demoPath }),
      });
      
      // Start polling
      statusInterval.current = setInterval(checkStatus, 2000);
    } catch (error) {
      setIngestStatus("error");
      console.error("Ingestion start failed:", error);
    }
  };

  const handleReset = async () => {
    if (!confirm("Are you sure you want to clear all indexed data?")) return;
    
    try {
      await fetch("http://localhost:8000/api/reset", { method: "POST" });
      setIngestStatus("idle");
      setNodes([]);
      setEdges([]);
      setMessages([{ role: "assistant", content: "Database cleared! You can now index a new codebase." }]);
    } catch (error) {
      console.error("Reset failed:", error);
    }
  };

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMsg = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMsg }]);
    setIsLoading(true);

    try {
      const res = await fetch("http://localhost:8000/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMsg }),
      });
      const data = await res.json();
      setMessages((prev) => [...prev, { role: "assistant", content: data.response }]);
    } catch (error) {
      console.error("Chat failed:", error);
      setMessages((prev) => [...prev, { role: "assistant", content: "Sorry, I'm having trouble connecting to the backend." }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-screen w-full bg-zinc-50 font-sans dark:bg-black text-black dark:text-white overflow-hidden">
      
      {/* 1. Left Sidebar: Controls & Status */}
      <aside className="w-72 border-r border-zinc-200 dark:border-zinc-800 p-6 flex flex-col gap-8 bg-zinc-50 dark:bg-zinc-950">
        <div className="flex items-center gap-3">
          <div className="bg-black dark:bg-white p-1.5 rounded-lg">
             <Share2 size={20} className="text-white dark:text-black" />
          </div>
          <span className="font-bold text-xl tracking-tighter">GraphRAG</span>
        </div>

        <nav className="flex flex-col gap-6">
          <div className="flex flex-col gap-3">
            <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-widest flex items-center gap-2">
              <Activity size={14} /> Pipeline
            </h3>
            <button
              onClick={() => handleIngest()}
              disabled={ingestStatus === "processing" || ingestStatus === "completed"}
              className={`w-full py-3 px-4 rounded-xl text-sm font-semibold transition-all flex items-center justify-center gap-2 ${
                ingestStatus === "completed"
                  ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800"
                  : "bg-black text-white dark:bg-white dark:text-black hover:opacity-90 active:scale-[0.98]"
              }`}
            >
              {ingestStatus === "processing" ? (
                <>
                  <div className="w-4 h-4 border-2 border-white dark:border-black border-t-transparent rounded-full animate-spin"></div>
                  Analyzing...
                </>
              ) : ingestStatus === "completed" ? (
                <>
                  <CheckCircle2 size={16} /> Fully Indexed
                </>
              ) : (
                <>
                  <Zap size={16} fill="currentColor" /> Index Codebase
                </>
              )}
            </button>

            {/* Demo Button */}
            {ingestStatus === "idle" && (
                <button
                  onClick={() => handleIngest("/Users/avani/Desktop/ai-projects/.venv/lib/python3.9/site-packages/requests")}
                  className="w-full py-2 px-4 rounded-xl text-[11px] font-bold transition-all flex items-center justify-center gap-2 bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 hover:bg-zinc-200 dark:hover:bg-zinc-800"
                >
                  <Cpu size={14} /> Demo: Index 'requests'
                </button>
            )}
          </div>

          <div className="bg-zinc-100 dark:bg-zinc-900 rounded-2xl p-4 border border-zinc-200 dark:border-zinc-800 space-y-3">
            <h4 className="text-[11px] font-bold text-zinc-400 uppercase tracking-tight">Intelligence Specs</h4>
            <div className="space-y-2">
              <div className="flex justify-between text-[11px]">
                <span className="text-zinc-500">LLM Engine</span>
                <span className="font-medium">Gemini 1.5 Pro</span>
              </div>
              <div className="flex justify-between text-[11px]">
                <span className="text-zinc-500">Vector Engine</span>
                <span className="font-medium">Qdrant Memory</span>
              </div>
              <div className="flex justify-between text-[11px]">
                <span className="text-zinc-500">Knowledge Graph</span>
                <span className="font-medium">Neo4j Bolt</span>
              </div>
            </div>
          </div>

          {(ingestStatus === "completed" || ingestStatus.startsWith("error")) && (
              <button
                onClick={handleReset}
                className="w-full py-3 px-4 rounded-xl text-[11px] font-bold transition-all flex items-center justify-center gap-2 text-zinc-500 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-950/20"
              >
                <Trash2 size={14} /> Reset Data & Start Over
              </button>
          )}
        </nav>

        {ingestStatus.startsWith("error") && (
          <div className="mt-auto bg-red-100 dark:bg-red-950 p-3 rounded-xl border border-red-200 dark:border-red-900 flex items-start gap-2">
            <AlertCircle size={14} className="text-red-600 mt-0.5" />
            <div className="text-[11px] text-red-700 dark:text-red-300 leading-tight">
               Indexing failed. Check connectivity to Neo4j and your Google API key.
            </div>
          </div>
        )}
      </aside>

      {/* 2. Middle: Chat Experience */}
      <section className="w-[450px] border-r border-zinc-200 dark:border-zinc-800 flex flex-col relative bg-white dark:bg-black">
        <header className="h-16 border-b border-zinc-100 dark:border-zinc-900 flex items-center px-6 gap-2">
          <MessageSquare size={16} className="text-zinc-400" />
          <h1 className="text-sm font-semibold tracking-tight">Code Oracle</h1>
        </header>

        <div ref={scrollRef} className="flex-1 overflow-y-auto p-6 space-y-6 scroll-smooth">
          {messages.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-[280px] mx-auto gap-4 py-10 opacity-60">
              <div className="w-10 h-10 rounded-xl bg-zinc-100 dark:bg-zinc-900 flex items-center justify-center text-xl">
                ✨
              </div>
              <div className="space-y-1">
                <h2 className="text-sm font-bold">Ask anything about the code</h2>
                <p className="text-[11px] text-zinc-500">
                  Ask about inheritance, function call chains, or logic flow.
                </p>
              </div>
            </div>
          )}
          {messages.map((msg, idx) => (
            <div key={idx} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start animate-in fade-in slide-in-from-bottom-2"}`}>
              <div
                className={`max-w-[90%] px-4 py-3 rounded-2xl text-xs leading-relaxed ${
                  msg.role === "user"
                    ? "bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 font-medium"
                    : "bg-white dark:bg-black border border-transparent"
                }`}
              >
                {msg.content}
              </div>
            </div>
          ))}
          {isLoading && (
            <div className="flex justify-start">
              <div className="bg-white dark:bg-black p-3 rounded-2xl flex gap-1 items-center">
                <div className="w-1 h-1 bg-zinc-300 dark:bg-zinc-700 rounded-full animate-bounce"></div>
                <div className="w-1 h-1 bg-zinc-300 dark:bg-zinc-700 rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                <div className="w-1 h-1 bg-zinc-300 dark:bg-zinc-700 rounded-full animate-bounce [animation-delay:-0.3s]"></div>
              </div>
            </div>
          )}
        </div>

        <footer className="p-6">
          <div className="relative">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSend()}
              placeholder={ingestStatus === "completed" ? "Message Code Oracle..." : "Index codebase first..."}
              disabled={ingestStatus !== "completed" || isLoading}
              className="w-full bg-zinc-100 dark:bg-zinc-900 border-none rounded-2xl px-5 py-4 text-xs focus:ring-2 focus:ring-black dark:focus:ring-white transition-all disabled:opacity-40"
            />
            <button
              onClick={handleSend}
              disabled={ingestStatus !== "completed" || isLoading}
              className="absolute right-2 top-2 bottom-2 bg-black dark:bg-white text-white dark:text-black px-4 rounded-xl text-[10px] font-black hover:opacity-80 active:scale-95 disabled:opacity-30 transition-all uppercase tracking-widest"
            >
              Send
            </button>
          </div>
        </footer>
      </section>

      {/* 3. Right: Interactive Graph Explorer */}
      <main className="flex-1 bg-zinc-50 dark:bg-zinc-950 relative">
        <header className="absolute top-4 left-4 z-10 flex items-center gap-2 bg-white/80 dark:bg-black/80 backdrop-blur-md px-3 py-1.5 rounded-full border border-zinc-200 dark:border-zinc-800 shadow-sm">
           <div className={`w-1.5 h-1.5 rounded-full ${ingestStatus === "completed" ? "bg-emerald-500 animate-pulse" : "bg-zinc-300"}`}></div>
           <span className="text-[10px] font-bold text-zinc-500 uppercase tracking-tighter">Topology Graph</span>
        </header>

        {ingestStatus === "completed" ? (
          <ReactFlow 
            nodes={nodes} 
            edges={edges} 
            onNodesChange={onNodesChange} 
            onEdgesChange={onEdgesChange}
            colorMode={typeof window !== 'undefined' && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'}
            fitView
          >
            <Background />
            <Controls />
          </ReactFlow>
        ) : (
          <div className="h-full flex flex-col items-center justify-center opacity-30 select-none pointer-events-none">
             <Share2 size={64} strokeWidth={1} className="mb-4" />
             <p className="text-xs font-medium uppercase tracking-[0.2em]">Map currently unavailable</p>
          </div>
        )}
      </main>
    </div>
  );
}
