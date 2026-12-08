"use client";

import { useState } from "react";
import { RotateCcw, SlidersHorizontal } from "lucide-react";

import { EditorialComparisonChart } from "@/components/charts/EditorialCharts";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, MetricCard } from "@/components/ui/Card";
import { Select, TextInput } from "@/components/ui/Input";
import {
  CardHeading,
  OverlineLabel,
  PageHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { colors } from "@/lib/design-tokens";

export function SimulatorView() {
  const [scenarioName, setScenarioName] = useState("FY2025 Margin Focus Draft");
  const [scenarioType, setScenarioType] = useState("margin_improvement");
  const [pricePct, setPricePct] = useState(0);
  const [volumePct, setVolumePct] = useState(0);
  const [discountReductionPp, setDiscountReductionPp] = useState(0);
  const [opexReductionPct, setOpexReductionPct] = useState(0);

  const resetLevers = () => {
    setPricePct(0);
    setVolumePct(0);
    setDiscountReductionPp(0);
    setOpexReductionPct(0);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <OverlineLabel>Intelligence &amp; Planning</OverlineLabel>
            <Badge variant="neutral">Simulator Engine Pending (Phase 8)</Badge>
          </div>
          <PageHeading className="mt-1">Growth Simulator</PageHeading>
          <SupportingText className="mt-1">
            Scenario lever interface prepared for deterministic Python what-if
            modeling. No simulated financial projections are fabricated client-side.
          </SupportingText>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Button
            variant="outline"
            size="sm"
            leftIcon={<RotateCcw className="h-3.5 w-3.5" />}
            onClick={resetLevers}
          >
            Reset Levers
          </Button>
          <Button
            variant="primary"
            size="sm"
            disabled
            title="Scenario calculation engine connects in Phase 8"
          >
            Run Simulation (Phase 8)
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Parameter Controls */}
        <Card className="p-5 lg:col-span-5 space-y-4">
          <div className="flex items-center justify-between border-b border-border-subtle pb-3">
            <div className="flex items-center gap-2">
              <SlidersHorizontal className="h-4 w-4 text-ink" />
              <CardHeading>Scenario Levers</CardHeading>
            </div>
            <Badge variant="neutral">Draft Inputs</Badge>
          </div>

          <TextInput
            label="Scenario Name"
            value={scenarioName}
            onChange={(e) => setScenarioName(e.target.value)}
          />

          <Select
            label="Scenario Template"
            value={scenarioType}
            onChange={(e) => setScenarioType(e.target.value)}
            options={[
              { value: "revenue_growth", label: "Revenue Growth" },
              { value: "margin_improvement", label: "Margin Improvement" },
              { value: "cost_reduction", label: "Cost Reduction" },
              { value: "custom", label: "Custom" },
            ]}
          />

          <div className="space-y-4 pt-2">
            <div>
              <div className="flex justify-between text-xs font-medium">
                <label htmlFor="lever-price">Unit Price Change (%)</label>
                <span className="font-mono tabular-nums">{pricePct}%</span>
              </div>
              <input
                id="lever-price"
                type="range"
                min={-15}
                max={20}
                step={1}
                value={pricePct}
                onChange={(e) => setPricePct(Number(e.target.value))}
                className="mt-1.5 w-full accent-ink"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs font-medium">
                <label htmlFor="lever-volume">Order Volume Change (%)</label>
                <span className="font-mono tabular-nums">{volumePct}%</span>
              </div>
              <input
                id="lever-volume"
                type="range"
                min={-20}
                max={25}
                step={1}
                value={volumePct}
                onChange={(e) => setVolumePct(Number(e.target.value))}
                className="mt-1.5 w-full accent-ink"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs font-medium">
                <label htmlFor="lever-discount">Discount Reduction (pp)</label>
                <span className="font-mono tabular-nums">
                  -{discountReductionPp}pp
                </span>
              </div>
              <input
                id="lever-discount"
                type="range"
                min={0}
                max={15}
                step={1}
                value={discountReductionPp}
                onChange={(e) => setDiscountReductionPp(Number(e.target.value))}
                className="mt-1.5 w-full accent-ink"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs font-medium">
                <label htmlFor="lever-opex">Operating Expense Reduction (%)</label>
                <span className="font-mono tabular-nums">
                  -{opexReductionPct}%
                </span>
              </div>
              <input
                id="lever-opex"
                type="range"
                min={0}
                max={20}
                step={1}
                value={opexReductionPct}
                onChange={(e) => setOpexReductionPct(Number(e.target.value))}
                className="mt-1.5 w-full accent-ink"
              />
            </div>
          </div>
        </Card>

        {/* Scenario Output Slots */}
        <div className="space-y-5 lg:col-span-7">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <MetricCard
              label="Projected Revenue (INR)"
              value="—"
              statusLabel="Simulator not connected yet"
              helperText={`Draft scenario: ${scenarioName}`}
            />
            <MetricCard
              label="Projected Net Profit (INR)"
              value="—"
              statusLabel="Simulator not connected yet"
              helperText={`Selected levers: Price ${pricePct}%, Vol ${volumePct}%`}
              accentTone="lime"
            />
          </div>

          <EditorialComparisonChart
            title="Baseline vs. Projected Comparison"
            subtitle="Python scenario calculation connects in Phase 8"
            data={[]}
            xKey="metric"
            barSeries={{
              dataKey: "baseline",
              label: "Baseline",
              color: colors.chart.primary,
            }}
            lineSeries={{
              dataKey: "projected",
              label: "Projected",
              color: colors.chart.secondary,
            }}
            emptyTitle="Scenario engine not connected yet"
            emptyDescription="Baseline and projected deltas will calculate server-side in Phase 8 without client-side guesswork."
          />
        </div>
      </div>
    </div>
  );
}
