"use client";

import { useCallback, useEffect, useState, type KeyboardEvent } from "react";
import {
  AlertCircle,
  Bot,
  CheckCircle2,
  Cpu,
  MessageSquarePlus,
  Send,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";

import { AnalyticsNoDatasetState } from "@/components/bi/AnalyticsStates";
import {
  EmptyState,
  ErrorState,
  LoadingSkeleton,
} from "@/components/feedback/Feedback";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, InfoCard } from "@/components/ui/Card";
import { Textarea } from "@/components/ui/Input";
import {
  CardHeading,
  OverlineLabel,
  PageHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { useAnalyticsFilters } from "@/hooks/useAnalyticsFilters";
import { useSystemStatus } from "@/hooks/useSystemStatus";
import { apiClient } from "@/lib/api";
import type {
  AIStatusResponse,
  ConversationMessageItem,
  ConversationSummaryResponse,
} from "@/types/api";

const STARTER_QUESTIONS = [
  "What is my current business performance?",
  "Which products generate the most revenue?",
  "What is affecting my profitability?",
  "Which regions perform best?",
  "Which customers may be becoming inactive?",
  "Which products need reorder attention?",
  "What are the major business risks?",
  "How can I improve my profit margins?",
];

function formatEvidenceValue(
  val: string | number | boolean | null,
  unit: string | null
): string {
  if (val === null || val === undefined) return "—";
  if (typeof val === "number") {
    if (unit === "INR") {
      return `₹${val.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    }
    if (unit === "%") {
      return `${val.toFixed(2)}%`;
    }
    return `${val.toLocaleString("en-IN")}${unit ? ` ${unit}` : ""}`;
  }
  return `${String(val)}${unit ? ` ${unit}` : ""}`;
}

export function AssistantView() {
  const { activeDataset } = useSystemStatus();
  const { filters, activeFilterCount, resetFilters } = useAnalyticsFilters();

  const [aiStatus, setAiStatus] = useState<AIStatusResponse | null>(null);
  const [conversations, setConversations] = useState<ConversationSummaryResponse[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ConversationMessageItem[]>([]);

  const [draftPrompt, setDraftPrompt] = useState("");
  const [lastFailedPrompt, setLastFailedPrompt] = useState<string | null>(null);

  const [initialLoading, setInitialLoading] = useState(true);
  const [convLoading, setConvLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadWorkspace = useCallback(async () => {
    setInitialLoading(true);
    setError(null);
    try {
      const [statusRes, convsRes] = await Promise.all([
        apiClient.getAiStatus(),
        apiClient.listConversations(50),
      ]);
      setAiStatus(statusRes);
      setConversations(convsRes.items);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load AI Business Assistant workspace."
      );
    } finally {
      setInitialLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadWorkspace();
  }, [activeDataset?.id, loadWorkspace]);

  const selectConversation = async (convId: string) => {
    setConvLoading(true);
    setError(null);
    try {
      const detail = await apiClient.getConversation(convId);
      setActiveConvId(detail.conversation.conversation_id);
      setMessages(detail.messages);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load conversation history."
      );
    } finally {
      setConvLoading(false);
    }
  };

  const handleNewConversation = () => {
    setActiveConvId(null);
    setMessages([]);
    setError(null);
    setLastFailedPrompt(null);
  };

  const handleDeleteConversation = async (convId: string) => {
    try {
      await apiClient.deleteConversation(convId);
      setConversations((prev) =>
        prev.filter((c) => c.conversation_id !== convId)
      );
      if (activeConvId === convId) {
        handleNewConversation();
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to delete conversation."
      );
    }
  };

  const sendMessageText = async (textToSend: string) => {
    const trimmed = textToSend.trim();
    if (!trimmed || sending) return;

    setSending(true);
    setError(null);
    setLastFailedPrompt(null);

    try {
      const response = await apiClient.sendAiChat({
        message: trimmed,
        conversation_id: activeConvId,
        filters: activeFilterCount > 0 ? filters : null,
      });

      setDraftPrompt("");
      setActiveConvId(response.conversation_id);

      const [detail, convsRes] = await Promise.all([
        apiClient.getConversation(response.conversation_id),
        apiClient.listConversations(50),
      ]);
      setMessages(detail.messages);
      setConversations(convsRes.items);
    } catch (err) {
      setLastFailedPrompt(trimmed);
      setError(
        err instanceof Error
          ? err.message
          : "Failed to get grounded response from Groq agents."
      );
    } finally {
      setSending(false);
    }
  };

  const handleComposerKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (aiStatus?.ready && draftPrompt.trim() && !sending) {
        void sendMessageText(draftPrompt);
      }
    }
  };

  const groqConfigured = Boolean(aiStatus?.groq.configured);
  const datasetAvailable = Boolean(aiStatus?.active_dataset_available);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <OverlineLabel>Intelligence &amp; Planning</OverlineLabel>
            <Badge variant={aiStatus?.ready ? "success" : "warning"}>
              {aiStatus?.ready
                ? "Groq Multi-Agent Active"
                : groqConfigured
                  ? "Dataset Required"
                  : "Groq Not Configured"}
            </Badge>
            {activeFilterCount > 0 && (
              <>
                <Badge variant="informational">
                  {activeFilterCount} Analytics Filter{activeFilterCount > 1 ? "s" : ""} Applied
                </Badge>
                <Button variant="ghost" size="sm" onClick={resetFilters}>
                  Clear Filters
                </Button>
              </>
            )}
          </div>
          <PageHeading className="mt-1">AI Business Assistant</PageHeading>
          <SupportingText className="mt-1 max-w-2xl">
            Multi-agent decision intelligence powered exclusively by Groq on the
            backend and grounded strictly in Phase 5 Python analytics and Phase 6
            ML models.
          </SupportingText>
        </div>

        <Button
          variant="secondary"
          size="sm"
          onClick={handleNewConversation}
          leftIcon={<MessageSquarePlus className="h-3.5 w-3.5" />}
        >
          New Conversation
        </Button>
      </div>

      {/* Live Backend Groq & Dataset Status */}
      <Card className="p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-md border border-border-default bg-surface-secondary text-ink">
              <Cpu className="h-4 w-4 text-accent" />
            </span>
            <div>
              <CardHeading>Backend Groq &amp; Dataset Readiness</CardHeading>
              <SupportingText>
                {aiStatus
                  ? `${aiStatus.groq.message} ${
                      aiStatus.dataset_name
                        ? `Active dataset: ${aiStatus.dataset_name}.`
                        : aiStatus.dataset_detail
                    }`
                  : "Checking backend AI orchestrator status..."}
              </SupportingText>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Badge variant={groqConfigured ? "success" : "warning"} dot>
              {aiStatus ? aiStatus.groq.status.toUpperCase() : "LOADING"}
            </Badge>
            {aiStatus?.groq.model && (
              <Badge variant="neutral">{aiStatus.groq.model}</Badge>
            )}
          </div>
        </div>

        {!initialLoading && aiStatus && !groqConfigured && (
          <div className="mt-4 rounded-md border border-[#D49B27] bg-[var(--status-warning-bg)] p-3 text-xs text-ink">
            <strong>Groq API setup required:</strong> Set{" "}
            <code className="font-mono">GROQ_API_KEY</code> and{" "}
            <code className="font-mono">GROQ_MODEL</code> inside{" "}
            <code className="font-mono">backend/.env</code> and restart FastAPI.
            Keys are strictly backend-only and never exposed to the browser.
          </div>
        )}
      </Card>

      {initialLoading ? (
        <Card className="p-6">
          <LoadingSkeleton lines={5} />
        </Card>
      ) : !datasetAvailable ? (
        <AnalyticsNoDatasetState description="Activate a validated CSV dataset in Data Management so AI agents can retrieve grounded metrics and ML results." />
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Left: Conversation History Sidebar */}
          <div className="space-y-4 lg:col-span-3">
            <Card className="p-4 space-y-3">
              <div className="flex items-center justify-between">
                <OverlineLabel>Conversations ({conversations.length})</OverlineLabel>
              </div>
              {conversations.length === 0 ? (
                <SupportingText>
                  No saved conversations yet. Ask a starter question to start.
                </SupportingText>
              ) : (
                <ul className="space-y-1.5 max-h-[360px] overflow-y-auto pr-1">
                  {conversations.map((conv) => {
                    const isSelected = conv.conversation_id === activeConvId;
                    return (
                      <li
                        key={conv.conversation_id}
                        className={`group flex items-start justify-between gap-2 rounded-md border p-2 text-xs transition-colors ${
                          isSelected
                            ? "border-ink bg-surface-secondary font-medium text-ink"
                            : "border-border-subtle bg-canvas text-text-secondary hover:border-border-default hover:text-ink"
                        }`}
                      >
                        <button
                          type="button"
                          onClick={() => void selectConversation(conv.conversation_id)}
                          className="min-w-0 flex-1 text-left"
                        >
                          <p className="truncate text-ink">{conv.title}</p>
                          <p className="mt-0.5 font-mono text-[10px] text-text-muted">
                            {conv.message_count} msgs
                          </p>
                        </button>
                        <button
                          type="button"
                          aria-label={`Delete conversation ${conv.title}`}
                          onClick={() => void handleDeleteConversation(conv.conversation_id)}
                          className="rounded p-1 text-text-muted opacity-70 hover:bg-surface-elevated hover:text-alert hover:opacity-100"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </Card>

            <InfoCard
              eyebrow="Grounded Guardrails"
              title="Python Computes, Groq Explains"
              description="Agents can only invoke read-only allowlisted analytics & ML tools. Consequential actions always require explicit human approval."
            />

            {aiStatus && (
              <Card className="p-4 space-y-2.5">
                <OverlineLabel>
                  Specialist Agents ({aiStatus.agents.length})
                </OverlineLabel>
                <ul className="divide-y divide-border-subtle">
                  {aiStatus.agents.map((agent) => (
                    <li key={agent.name} className="py-2 first:pt-0 last:pb-0">
                      <p className="font-heading text-xs font-semibold text-ink">
                        {agent.display_name}
                      </p>
                      <p className="mt-0.5 text-[11px] text-text-secondary">
                        {agent.description}
                      </p>
                    </li>
                  ))}
                </ul>
              </Card>
            )}
          </div>

          {/* Right: Active Conversation & Composer */}
          <Card className="flex flex-col justify-between p-5 lg:col-span-9 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-3">
              <div>
                <OverlineLabel>Multi-Agent Orchestrator</OverlineLabel>
                <CardHeading className="mt-0.5">
                  {activeConvId
                    ? conversations.find((c) => c.conversation_id === activeConvId)?.title ??
                      "Active Conversation"
                    : "New Grounded Session"}
                </CardHeading>
              </div>
              <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-text-muted">
                <ShieldCheck className="h-3.5 w-3.5" />
                Zero client-side LLM keys
              </span>
            </div>

            {error && (
              <ErrorState
                title="AI Request Failed"
                message={error}
                onRetry={
                  lastFailedPrompt
                    ? () => void sendMessageText(lastFailedPrompt)
                    : undefined
                }
              />
            )}

            {/* Message Thread */}
            <div className="space-y-4 min-h-[260px]">
              {convLoading ? (
                <LoadingSkeleton lines={5} />
              ) : messages.length === 0 ? (
                <EmptyState
                  title={
                    groqConfigured
                      ? "Ask a business question below"
                      : "Configure Groq on the backend to enable chat"
                  }
                  description="Your question is routed to only the relevant specialist agents, grounded in deterministic Python KPIs and ML predictions, and returned with verifiable evidence."
                  icon={<Bot className="h-5 w-5" />}
                />
              ) : (
                messages.map((msg) =>
                  msg.role === "user" ? (
                    <div
                      key={msg.message_id}
                      className="ml-auto max-w-2xl rounded-md border border-ink bg-ink px-4 py-3 text-sm text-canvas"
                    >
                      <p className="whitespace-pre-wrap">{msg.content}</p>
                    </div>
                  ) : (
                    <div
                      key={msg.message_id}
                      className="rounded-md border border-border-default bg-canvas p-4 sm:p-5 space-y-4"
                    >
                      {/* Agent Attribution Header */}
                      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-2.5">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Sparkles className="h-3.5 w-3.5 text-accent" />
                          {msg.agents_used.map((agentName) => (
                            <Badge key={agentName} variant="informational">
                              {agentName}
                            </Badge>
                          ))}
                          {msg.intent && (
                            <Badge variant="neutral">{msg.intent.replace(/_/g, " ")}</Badge>
                          )}
                        </div>
                        {msg.requires_human_approval && (
                          <Badge variant="warning">Human Approval Required</Badge>
                        )}
                      </div>

                      {/* Grounded AI Explanation */}
                      <div className="space-y-1.5">
                        <OverlineLabel>AI Synthesis</OverlineLabel>
                        <p className="whitespace-pre-wrap text-sm leading-relaxed text-ink">
                          {msg.content}
                        </p>
                      </div>

                      {/* Key Findings */}
                      {msg.key_findings.length > 0 && (
                        <div className="space-y-1.5">
                          <OverlineLabel>Key Findings</OverlineLabel>
                          <ul className="list-disc pl-5 space-y-1 text-xs text-ink">
                            {msg.key_findings.map((finding, i) => (
                              <li key={i}>{finding}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {/* Verified Python Evidence & Sources (Strictly Separated) */}
                      {msg.evidence.length > 0 && (
                        <div className="rounded-md border border-border-subtle bg-surface-elevated p-3 space-y-2">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <OverlineLabel>Verified Python Evidence</OverlineLabel>
                            <span className="inline-flex items-center gap-1 font-mono text-[10px] text-text-signal">
                              <CheckCircle2 className="h-3 w-3" /> Authoritative Analytics / ML
                            </span>
                          </div>
                          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
                            {msg.evidence.map((ev, idx) => (
                              <div
                                key={`${ev.metric}-${idx}`}
                                className="rounded border border-border-subtle bg-canvas px-2.5 py-2"
                              >
                                <p className="text-[11px] text-text-secondary">
                                  {ev.metric}
                                </p>
                                <p className="mt-0.5 font-heading text-sm font-semibold tabular-nums text-ink">
                                  {formatEvidenceValue(ev.value, ev.unit)}
                                </p>
                                <p className="mt-0.5 font-mono text-[10px] text-text-muted truncate">
                                  {ev.dataset_id ? `DS #${ev.dataset_id}` : ""}
                                  {ev.date_range ? ` • ${ev.date_range}` : ""}
                                </p>
                              </div>
                            ))}
                          </div>
                          {msg.sources.length > 0 && (
                            <p className="font-mono text-[10px] text-text-muted pt-1">
                              Sources: {msg.sources.join(" | ")}
                            </p>
                          )}
                        </div>
                      )}

                      {/* Recommendations Requiring Human Approval */}
                      {msg.recommendations.length > 0 && (
                        <div className="space-y-2">
                          <OverlineLabel>
                            Proposed Recommendations (Advisory — Approval Required)
                          </OverlineLabel>
                          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                            {msg.recommendations.map((rec, i) => (
                              <div
                                key={i}
                                className="rounded-md border border-border-default bg-surface-elevated p-3 space-y-1.5 text-xs"
                              >
                                <p className="font-heading font-semibold text-ink">
                                  {rec.title}
                                </p>
                                <p className="text-text-secondary">{rec.explanation}</p>
                                {rec.expected_direction_of_impact && (
                                  <p className="text-[11px] text-ink">
                                    <strong>Expected impact:</strong>{" "}
                                    {rec.expected_direction_of_impact}
                                  </p>
                                )}
                                {rec.risks && (
                                  <p className="text-[11px] text-text-muted">
                                    <strong>Risks/Assumptions:</strong> {rec.risks}
                                  </p>
                                )}
                                {rec.suggested_next_step && (
                                  <p className="border-t border-border-subtle pt-1.5 text-[11px] font-medium text-ink">
                                    Next step (approval): {rec.suggested_next_step}
                                  </p>
                                )}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Limitations & Warnings */}
                      {msg.limitations.length > 0 && (
                        <div className="rounded-md border border-border-subtle bg-surface-secondary/50 p-3 space-y-1 text-xs text-text-secondary">
                          <div className="flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase text-ink">
                            <AlertCircle className="h-3.5 w-3.5 text-[#B87D14]" />
                            Data Limitations &amp; Caveats
                          </div>
                          <ul className="list-disc pl-5 space-y-0.5">
                            {msg.limitations.map((lim, i) => (
                              <li key={i}>{lim}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  )
                )
              )}

              {sending && (
                <Card className="p-4 border-ink/40">
                  <SupportingText className="mb-2 font-mono text-xs">
                    Routing to specialist agents, fetching Python evidence, and synthesizing via Groq...
                  </SupportingText>
                  <LoadingSkeleton lines={3} />
                </Card>
              )}
            </div>

            {/* Starter Questions */}
            <div className="space-y-2 border-t border-border-subtle pt-4">
              <p className="font-mono text-[11px] uppercase tracking-wider text-text-secondary">
                Starter Business Questions (Click to Prefill or Ask)
              </p>
              <div className="flex flex-wrap gap-2">
                {STARTER_QUESTIONS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    disabled={sending}
                    onClick={() => setDraftPrompt(prompt)}
                    className="rounded-md border border-border-default bg-canvas px-3 py-1.5 text-left text-xs text-ink transition-colors hover:border-ink hover:bg-surface-secondary disabled:opacity-50"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>

            {/* Chat Composer */}
            <div className="space-y-3 border-t border-border-subtle pt-4">
              <Textarea
                label="Ask ProfitPilot AI"
                rows={3}
                value={draftPrompt}
                onChange={(e) => setDraftPrompt(e.target.value)}
                onKeyDown={handleComposerKeyDown}
                disabled={sending}
                placeholder={
                  groqConfigured
                    ? "Ask about revenue, net profit, top products, customer inactivity, reorder risks, or margin growth..."
                    : "Configure GROQ_API_KEY and GROQ_MODEL in backend/.env to enable chat..."
                }
                helperText="Press Enter to send (Shift+Enter for new line). Max 2,000 characters."
              />
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-[11px] text-text-muted">
                  {draftPrompt.length} / 2000 chars
                </span>
                <Button
                  variant="primary"
                  size="sm"
                  loading={sending}
                  disabled={!groqConfigured || !draftPrompt.trim() || sending}
                  onClick={() => void sendMessageText(draftPrompt)}
                  leftIcon={<Send className="h-3.5 w-3.5" />}
                >
                  {sending ? "Analyzing..." : "Ask Agents"}
                </Button>
              </div>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
