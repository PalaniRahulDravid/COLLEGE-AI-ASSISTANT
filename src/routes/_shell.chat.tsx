import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { Plus, Send, Sparkles, Trash2, MessagesSquare, FileText } from "lucide-react";
import { cn } from "@/lib/utils";
import { api, type Citation } from "@/services/api";

export const Route = createFileRoute("/_shell/chat")({
  component: ChatPage,
});

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
}

interface Session {
  id: string;
  title: string;
  updatedAt: string;
  messages: Message[];
}

const seedSessions: Session[] = [
  {
    id: "s1",
    title: "Attendance policy for final year",
    updatedAt: "Just now",
    messages: [
      { id: "m1", role: "user", content: "What's the attendance policy for final year students?" },
      {
        id: "m2",
        role: "assistant",
        content:
          "Final-year students require **75% minimum attendance** per subject to be eligible for end-semester examinations. Students falling below this threshold may apply for a medical waiver with supporting documentation.",
      },
    ],
  },
  { id: "s2", title: "Fee refund timeline", updatedAt: "2 hr ago", messages: [] },
  { id: "s3", title: "Library book renewal rules", updatedAt: "Yesterday", messages: [] },
  { id: "s4", title: "Placement drive eligibility", updatedAt: "2 days ago", messages: [] },
];

function ChatPage() {
  const [sessions, setSessions] = useState<Session[]>(seedSessions);
  const [activeId, setActiveId] = useState<string>(seedSessions[0].id);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  const active = sessions.find((s) => s.id === activeId) ?? sessions[0];

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [active?.messages.length, isTyping]);

  const newChat = () => {
    const id = "s" + Date.now();
    const s: Session = { id, title: "New chat", updatedAt: "now", messages: [] };
    setSessions((p) => [s, ...p]);
    setActiveId(id);
  };

  const deleteChat = (id: string) => {
    setSessions((p) => {
      const next = p.filter((s) => s.id !== id);
      if (id === activeId && next[0]) setActiveId(next[0].id);
      return next.length ? next : seedSessions;
    });
  };

  const send = async () => {
    const text = input.trim();
    if (!text) return;
    const userMsg: Message = { id: "u" + Date.now(), role: "user", content: text };
    setSessions((p) =>
      p.map((s) =>
        s.id === activeId
          ? { ...s, messages: [...s.messages, userMsg], title: s.messages.length ? s.title : text.slice(0, 40) }
          : s,
      ),
    );
    setInput("");
    setIsTyping(true);
    try {
      const res = await api.chat(text);
      const aiMsg: Message = {
        id: "a" + Date.now(),
        role: "assistant",
        content: res.reply,
        citations: res.citations,
      };
      setSessions((p) =>
        p.map((s) => (s.id === activeId ? { ...s, messages: [...s.messages, aiMsg] } : s)),
      );
    } catch (e: any) {
      const aiMsg: Message = {
        id: "a" + Date.now(),
        role: "assistant",
        content: `_Error reaching the assistant: ${e?.message ?? "unknown error"}_`,
      };
      setSessions((p) =>
        p.map((s) => (s.id === activeId ? { ...s, messages: [...s.messages, aiMsg] } : s)),
      );
    } finally {
      setIsTyping(false);
    }
  };

  return (
    <div className="flex h-[calc(100vh-4rem)] w-full">
      {/* Chat sidebar */}
      <aside className="hidden w-72 shrink-0 flex-col border-r border-border bg-surface md:flex">
        <div className="p-3">
          <button
            onClick={newChat}
            className="flex w-full items-center gap-2 rounded-xl bg-primary px-3.5 py-2.5 text-sm font-medium text-primary-foreground transition-transform hover:-translate-y-0.5"
          >
            <Plus className="h-4 w-4" /> New chat
          </button>
        </div>
        <div className="px-3 pb-2 font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
          Recent
        </div>
        <div className="flex-1 overflow-y-auto px-2 pb-3">
          {sessions.map((s) => (
            <div
              key={s.id}
              onClick={() => setActiveId(s.id)}
              className={cn(
                "group mb-1 flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2.5 text-sm transition-colors",
                s.id === activeId
                  ? "bg-accent text-accent-foreground"
                  : "text-muted-foreground hover:bg-accent/60 hover:text-foreground",
              )}
            >
              <MessagesSquare className="h-4 w-4 shrink-0" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm">{s.title}</p>
                <p className="font-mono text-[10px] text-muted-foreground">{s.updatedAt}</p>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  deleteChat(s.id);
                }}
                className="opacity-0 transition-opacity group-hover:opacity-100"
                aria-label="Delete chat"
              >
                <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-destructive" />
              </button>
            </div>
          ))}
        </div>
      </aside>

      {/* Chat surface */}
      <section className="flex min-w-0 flex-1 flex-col">
        <div ref={scrollRef} className="flex-1 overflow-y-auto">
          <div className="mx-auto max-w-3xl px-6 py-8">
            {active.messages.length === 0 ? (
              <div className="mt-24 text-center">
                <div className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-gradient-to-br from-brand to-brand-glow text-brand-foreground shadow-lg shadow-brand/20">
                  <Sparkles className="h-6 w-6" strokeWidth={2} />
                </div>
                <h2 className="mt-6 font-display text-4xl">Ask your college anything.</h2>
                <p className="mt-3 text-muted-foreground">
                  Grounded in your uploaded documents. Cited, verifiable, private.
                </p>
                <div className="mt-10 grid gap-2 text-left sm:grid-cols-2">
                  {[
                    "What is the fee refund policy?",
                    "When are semester exams scheduled?",
                    "Show library borrowing rules",
                    "Placement eligibility criteria",
                  ].map((q) => (
                    <button
                      key={q}
                      onClick={() => setInput(q)}
                      className="rounded-xl border border-border bg-card px-4 py-3 text-sm text-foreground transition-colors hover:border-brand/40 hover:bg-accent"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="space-y-6">
                {active.messages.map((m) => (
                  <div key={m.id} className={cn("flex gap-4", m.role === "user" && "flex-row-reverse")}>
                    <div
                      className={cn(
                        "grid h-8 w-8 shrink-0 place-items-center rounded-full text-xs font-semibold",
                        m.role === "user"
                          ? "bg-primary text-primary-foreground"
                          : "bg-brand/15 text-brand",
                      )}
                    >
                      {m.role === "user" ? "AK" : <Sparkles className="h-4 w-4" />}
                    </div>
                    <div className={cn("max-w-[80%]", m.role === "user" && "flex flex-col items-end")}>
                      <div
                        className={cn(
                          "rounded-2xl px-4 py-2.5 text-sm leading-relaxed",
                          m.role === "user"
                            ? "rounded-br-md bg-primary text-primary-foreground"
                            : "rounded-bl-md bg-surface text-foreground",
                        )}
                        dangerouslySetInnerHTML={{
                          __html: m.content
                            .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
                            .replace(/_(.+?)_/g, "<em>$1</em>"),
                        }}
                      />
                      {m.role === "assistant" && m.citations && m.citations.length > 0 && (
                        <div className="mt-2 space-y-1">
                          <p className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
                            Sources
                          </p>
                          <div className="flex flex-wrap gap-1.5">
                            {m.citations.map((c, i) => (
                              <span
                                key={i}
                                className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card px-2 py-1 text-[11px] text-muted-foreground"
                              >
                                <FileText className="h-3 w-3 text-brand" />
                                <span className="text-foreground">{c.document_name}</span>
                                {c.sheet_name && <span>· {c.sheet_name}</span>}
                                {c.paragraph_number != null && <span>· ¶{c.paragraph_number}</span>}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                {isTyping && (
                  <div className="flex gap-4">
                    <div className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-brand/15 text-brand">
                      <Sparkles className="h-4 w-4" />
                    </div>
                    <div className="rounded-2xl rounded-bl-md bg-surface px-4 py-3">
                      <div className="flex gap-1">
                        <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground [animation-delay:-0.3s]" />
                        <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground [animation-delay:-0.15s]" />
                        <span className="h-2 w-2 animate-bounce rounded-full bg-muted-foreground" />
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Composer */}
        <div className="border-t border-border bg-background/80 p-4 backdrop-blur-xl">
          <div className="mx-auto max-w-3xl">
            <div className="glass flex items-end gap-2 rounded-2xl p-2">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    send();
                  }
                }}
                placeholder="Ask about your documents…"
                rows={1}
                className="flex-1 resize-none bg-transparent px-3 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none"
                style={{ maxHeight: 160 }}
              />
              <button
                onClick={send}
                disabled={!input.trim() || isTyping}
                className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-primary text-primary-foreground transition-transform hover:-translate-y-0.5 disabled:opacity-40 disabled:hover:translate-y-0"
                aria-label="Send"
              >
                <Send className="h-4 w-4" />
              </button>
            </div>
            <p className="mt-2 text-center font-mono text-[10px] text-muted-foreground">
              Grounded responses. No hallucinations. Every citation traceable to source.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
