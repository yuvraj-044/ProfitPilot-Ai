"use client";

import { useState } from "react";
import { Bot, Cpu, Send, ShieldCheck } from "lucide-react";

import { EmptyState } from "@/components/feedback/Feedback";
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
import { useSystemStatus } from "@/hooks/useSystemStatus";

const SUGGESTED_PROMPTS = [
  "Which product categories show the highest discount leakage?",
  "Summarize stock-on-hand versus reorder levels across all 12 products.",
  "Compare Online, Marketplace, and In-Store profitability.",
];

const SPECIALIST_AGENTS = [
  { name: "Revenue Intelligence Agent", scope: "KPIs, leakage, pricing variance" },
  { name: "Customer Intelligence Agent", scope: "RFM segments, LTV, churn risk" },
  { name: "Inventory Intelligence Agent", scope: "Turnover, DOH, reorder alerts" },
  { name: "Forecasting Agent", scope: "Time-series projections & backtests" },
  { name: "Workforce Intelligence Agent", scope: "Productivity & target attainment" },
  { name: "Business Strategy Agent", scope: "Growth levers & prioritization" },
];

export function AssistantView() {
  const { health, backendReachable } = useSystemStatus();
  const [draftPrompt, setDraftPrompt] = useState("");

  const groqStatus = health?.groq;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <OverlineLabel>Intelligence &amp; Planning</OverlineLabel>
            <Badge variant="informational">Groq Orchestration Pending (Phase 6)</Badge>
          </div>
          <PageHeading className="mt-1">AI Business Assistant</PageHeading>
          <SupportingText className="mt-1">
            Workspace prepared for backend Groq-powered business intelligence
            agents grounded in Python calculations. No direct browser-to-Groq
            calls are permitted.
          </SupportingText>
        </div>
      </div>

      {/* Live Backend Groq Status */}
      <Card className="p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-md border border-border-default bg-surface-secondary text-ink">
              <Cpu className="h-4 w-4 text-accent" />
            </span>
            <div>
              <CardHeading>Backend Groq Configuration Status</CardHeading>
              <SupportingText>
                {backendReachable && groqStatus
                  ? groqStatus.message
                  : "Start FastAPI backend to inspect Groq configuration."}
              </SupportingText>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Badge
              variant={groqStatus?.configured ? "success" : "informational"}
              dot
            >
              {groqStatus ? groqStatus.status.toUpperCase() : "OFFLINE"}
            </Badge>
            {groqStatus?.model && (
              <Badge variant="neutral">{groqStatus.model}</Badge>
            )}
          </div>
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Chat Workspace Shell */}
        <Card className="flex flex-col justify-between p-5 lg:col-span-8 space-y-5">
          <div className="border-b border-border-subtle pb-3">
            <OverlineLabel>Conversation Workspace</OverlineLabel>
            <CardHeading className="mt-0.5">
              Grounded Multi-Agent Copilot Shell
            </CardHeading>
          </div>

          <EmptyState
            title="AI agent orchestration not connected yet"
            description="In Phase 6, questions submitted here will route through the backend Groq orchestrator and Python analytical tools with inline citations. No synthetic or fake AI responses are generated here."
            icon={<Bot className="h-5 w-5" />}
          />

          {/* Suggested Prompt Chips (populate draft safely without fake replies) */}
          <div className="space-y-2">
            <p className="font-mono text-[11px] uppercase tracking-wider text-text-secondary">
              Example Prompt Templates (Click to Prefill Draft)
            </p>
            <div className="flex flex-wrap gap-2">
              {SUGGESTED_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => setDraftPrompt(prompt)}
                  className="rounded-md border border-border-default bg-canvas px-3 py-1.5 text-left text-xs text-ink transition-colors hover:border-ink hover:bg-surface-secondary"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>

          {/* Chat Composer */}
          <div className="space-y-3 border-t border-border-subtle pt-4">
            <Textarea
              label="Business Question Draft"
              rows={3}
              value={draftPrompt}
              onChange={(e) => setDraftPrompt(e.target.value)}
              placeholder="Ask about margin drivers, customer churn, or stock reorder priorities..."
              helperText="Execution is disabled until Phase 6 backend agent endpoints are implemented."
            />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-text-muted">
                <ShieldCheck className="h-3.5 w-3.5" />
                API key stays backend-only
              </span>
              <Button
                variant="primary"
                size="sm"
                disabled
                leftIcon={<Send className="h-3.5 w-3.5" />}
                title="AI agent execution connects in Phase 6"
              >
                Send to Agents (Phase 6)
              </Button>
            </div>
          </div>
        </Card>

        {/* Specialist Agents Directory */}
        <div className="space-y-4 lg:col-span-4">
          <InfoCard
            eyebrow="Architecture"
            title="Python Computes, Groq Explains"
            description="Every numerical figure cited by the assistant originates from deterministic Python modules, never from LLM estimation."
          />

          <Card className="p-4 space-y-3">
            <OverlineLabel>Planned Specialist Agents (6)</OverlineLabel>
            <ul className="divide-y divide-border-subtle">
              {SPECIALIST_AGENTS.map((agent) => (
                <li key={agent.name} className="py-2.5 first:pt-0 last:pb-0">
                  <p className="font-heading text-xs font-semibold text-ink">
                    {agent.name}
                  </p>
                  <p className="mt-0.5 text-[11px] text-text-secondary">
                    {agent.scope}
                  </p>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}
