"use client";

export const dynamic = "force-dynamic";

import { useCallback, useEffect, useRef, useState } from "react";
import { Bot, MessageSquarePlus, Send, User } from "lucide-react";
import { apiFetch, apiFetchPage } from "@/lib/api";
import { StudentHeader } from "@/components/student-header";
import { Badge, ErrorAlert, Spinner } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import type {
  AIChatResponse,
  ChatMessage,
  ConversationDetail,
  ConversationSummary,
} from "@/lib/ai";

export default function AITutorPage() {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const loadConversations = useCallback(async () => {
    try {
      const page = await apiFetchPage<ConversationSummary>(
        "/api/v1/ai/conversations?limit=50"
      );
      setConversations(page.items);
      return page.items;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load conversations");
      return [];
    }
  }, []);

  const loadConversation = useCallback(async (id: string) => {
    try {
      const detail = await apiFetch<ConversationDetail>(
        `/api/v1/ai/conversations/${id}`
      );
      setActiveId(id);
      setMessages(detail.messages);
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load conversation");
    }
  }, []);

  useEffect(() => {
    void (async () => {
      setLoading(true);
      const items = await loadConversations();
      if (items.length > 0) {
        await loadConversation(items[0].id);
      }
      setLoading(false);
    })();
  }, [loadConversations, loadConversation]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  function startNewChat() {
    setActiveId(null);
    setMessages([]);
    setInput("");
    setError("");
  }

  async function send(event?: React.FormEvent) {
    event?.preventDefault();
    const message = input.trim();
    if (!message || sending) return;
    setSending(true);
    setError("");
    const optimistic: ChatMessage = {
      id: `local-${Date.now()}`,
      role: "user",
      content: message,
      citations: [],
      created_at: new Date().toISOString(),
    };
    setMessages((current) => [...current, optimistic]);
    setInput("");
    try {
      const response = await apiFetch<AIChatResponse>("/api/v1/ai/chat", {
        method: "POST",
        body: JSON.stringify({
          message,
          conversation_id: activeId,
        }),
      });
      setActiveId(response.conversation_id);
      const detail = await apiFetch<ConversationDetail>(
        `/api/v1/ai/conversations/${response.conversation_id}`
      );
      setMessages(detail.messages);
      await loadConversations();
    } catch (e) {
      setMessages((current) =>
        current.filter((item) => item.id !== optimistic.id)
      );
      setError(e instanceof Error ? e.message : "The tutor could not reply");
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="min-h-screen bg-muted/40">
      <StudentHeader />
      <main className="mx-auto max-w-6xl px-4 py-6">
        <div className="mb-4">
          <h1 className="text-2xl font-bold tracking-tight">AI study tutor</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Answers use only your recorded results and approved source material.
          </p>
        </div>
        <ErrorAlert message={error} />

        <div className="mt-4 grid gap-4 lg:grid-cols-[280px_1fr]">
          <aside className="rounded-xl border bg-card p-3 shadow-sm">
            <Button className="w-full" onClick={startNewChat} variant="outline">
              <MessageSquarePlus className="h-4 w-4" />
              New chat
            </Button>
            <div className="mt-3 space-y-1">
              {loading ? (
                <div className="flex justify-center py-6">
                  <Spinner />
                </div>
              ) : conversations.length === 0 ? (
                <p className="px-2 py-4 text-sm text-muted-foreground">
                  No conversations yet.
                </p>
              ) : (
                conversations.map((conversation) => (
                  <button
                    key={conversation.id}
                    type="button"
                    onClick={() => void loadConversation(conversation.id)}
                    className={
                      activeId === conversation.id
                        ? "w-full rounded-md bg-accent px-3 py-2 text-left text-sm font-medium"
                        : "w-full rounded-md px-3 py-2 text-left text-sm hover:bg-accent"
                    }
                  >
                    <span className="block truncate">{conversation.title}</span>
                    <span className="mt-0.5 block text-xs text-muted-foreground">
                      {conversation.last_message_at
                        ? new Date(conversation.last_message_at).toLocaleDateString()
                        : "New"}
                    </span>
                  </button>
                ))
              )}
            </div>
          </aside>

          <section className="flex min-h-[65vh] flex-col rounded-xl border bg-card shadow-sm">
            <div className="flex-1 space-y-4 overflow-y-auto p-4">
              {messages.length === 0 ? (
                <div className="flex h-full flex-col items-center justify-center px-6 py-12 text-center">
                  <span className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10 text-primary">
                    <Bot className="h-6 w-6" />
                  </span>
                  <h2 className="mt-4 font-semibold">Ask about your preparation</h2>
                  <p className="mt-2 max-w-md text-sm text-muted-foreground">
                    Try “Which topic should I revise first?”, “Explain my weakest
                    topic using the sources”, or “How was my last test?”.
                  </p>
                </div>
              ) : (
                messages.map((message) => (
                  <div
                    key={message.id}
                    className={
                      message.role === "user"
                        ? "ml-auto max-w-[85%] rounded-xl bg-primary px-4 py-3 text-primary-foreground"
                        : "mr-auto max-w-[90%] rounded-xl border bg-background px-4 py-3"
                    }
                  >
                    <div className="mb-1 flex items-center gap-2 text-xs opacity-80">
                      {message.role === "user" ? (
                        <User className="h-3.5 w-3.5" />
                      ) : (
                        <Bot className="h-3.5 w-3.5" />
                      )}
                      {message.role === "user" ? "You" : "AssessIQ tutor"}
                    </div>
                    <p className="whitespace-pre-wrap text-sm leading-relaxed">
                      {message.content}
                    </p>
                    {message.citations.length > 0 && (
                      <div className="mt-3 space-y-2 border-t pt-3">
                        <p className="text-xs font-medium text-muted-foreground">
                          Sources
                        </p>
                        {message.citations.map((citation) => (
                          <div
                            key={`${message.id}-${citation.chunk_id}`}
                            className="rounded-md bg-muted/60 p-2 text-xs"
                          >
                            <Badge variant="secondary">{citation.source_title}</Badge>
                            <p className="mt-1 line-clamp-3 text-muted-foreground">
                              {citation.excerpt}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
              {sending && (
                <div className="mr-auto flex items-center gap-2 rounded-xl border bg-background px-4 py-3 text-sm text-muted-foreground">
                  <Spinner /> Thinking from your records…
                </div>
              )}
              <div ref={bottomRef} />
            </div>

            <form onSubmit={send} className="border-t p-3">
              <div className="flex items-end gap-2">
                <Textarea
                  value={input}
                  onChange={(event) => setInput(event.target.value)}
                  placeholder="Ask your tutor a question…"
                  className="min-h-[44px] resize-none"
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && !event.shiftKey) {
                      event.preventDefault();
                      void send();
                    }
                  }}
                />
                <Button type="submit" disabled={sending || !input.trim()}>
                  <Send className="h-4 w-4" />
                  Send
                </Button>
              </div>
            </form>
          </section>
        </div>
      </main>
    </div>
  );
}
