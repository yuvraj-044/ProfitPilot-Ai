"use client";

import { useState } from "react";
import { CheckSquare, Plus } from "lucide-react";

import { EmptyState } from "@/components/feedback/Feedback";
import { Tabs } from "@/components/navigation/Navigation";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, MetricCard } from "@/components/ui/Card";
import { SearchInput, Select } from "@/components/ui/Input";
import {
  OverlineLabel,
  PageHeading,
  SupportingText,
} from "@/components/ui/Typography";

export function ActionCentreView() {
  const [activeTab, setActiveTab] = useState("all");
  const [priorityFilter, setPriorityFilter] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <OverlineLabel>Intelligence &amp; Planning</OverlineLabel>
            <Badge variant="neutral">Workflow Backend Pending (Phase 7)</Badge>
          </div>
          <PageHeading className="mt-1">Business Action Centre</PageHeading>
          <SupportingText className="mt-1">
            Initiative tracking workspace prepared for converting analytical
            findings into assigned, measurable actions.
          </SupportingText>
        </div>

        <Button
          variant="primary"
          size="sm"
          disabled
          leftIcon={<Plus className="h-3.5 w-3.5" />}
          title="Action creation persists in Phase 7"
        >
          New Action (Phase 7)
        </Button>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <MetricCard
          label="Open Initiatives"
          value="0"
          statusLabel="No actions created"
          helperText="Persisted action workflow connects in Phase 7."
          icon={<CheckSquare className="h-4 w-4" />}
        />
        <MetricCard
          label="In Progress"
          value="0"
          statusLabel="Awaiting Phase 7"
          accentTone="lime"
        />
        <MetricCard
          label="Verified KPI Impact"
          value="—"
          statusLabel="Analytics not connected yet"
          accentTone="plum"
        />
      </div>

      <Card className="p-4 sm:p-5">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <SearchInput
            label="Search Initiatives"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onClear={() => setSearchQuery("")}
            placeholder="Filter by title or owner..."
          />
          <Select
            label="Priority Filter"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            options={[
              { value: "all", label: "All Priorities (P0–P3)" },
              { value: "P0", label: "P0 — Critical" },
              { value: "P1", label: "P1 — High" },
              { value: "P2", label: "P2 — Medium" },
              { value: "P3", label: "P3 — Low" },
            ]}
          />
        </div>
      </Card>

      <Tabs
        activeTab={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "all", label: "All Actions", badge: "0" },
          { id: "proposed", label: "Proposed", badge: "0" },
          { id: "in_progress", label: "In Progress", badge: "0" },
          { id: "verified", label: "Verified", badge: "0" },
        ]}
      />

      <EmptyState
        title="No business actions tracked yet"
        description={`No synthetic recommendations are fabricated here. Filter: ${activeTab} / ${priorityFilter}${
          searchQuery ? ` / "${searchQuery}"` : ""
        }. Action CRUD and impact verification connect in Phase 7.`}
      />
    </div>
  );
}
