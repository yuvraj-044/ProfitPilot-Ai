"use client";

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  ChartShell,
  EDITORIAL_AXIS_PROPS,
  EDITORIAL_GRID_PROPS,
  EditorialChartTooltip,
  type ChartSeriesConfig,
} from "@/components/charts/ChartBase";
import { colors } from "@/lib/design-tokens";

export type ChartDatum = Record<string, string | number>;

interface CommonChartProps {
  title: string;
  subtitle?: string;
  data: ChartDatum[];
  xKey: string;
  series: ChartSeriesConfig[];
  loading?: boolean;
  designPreviewOnly?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
  unitLabel?: string;
  height?: number;
  className?: string;
  footer?: React.ReactNode;
}

export function EditorialLineChart({
  title,
  subtitle,
  data,
  xKey,
  series,
  loading = false,
  designPreviewOnly = false,
  emptyTitle,
  emptyDescription,
  unitLabel,
  height = 240,
  className,
  footer,
}: CommonChartProps) {
  return (
    <ChartShell
      title={title}
      subtitle={subtitle}
      loading={loading}
      isEmpty={data.length === 0}
      emptyTitle={emptyTitle}
      emptyDescription={emptyDescription}
      designPreviewOnly={designPreviewOnly}
      legendItems={series.map((s) => ({ label: s.label, color: s.color }))}
      height={height}
      footer={footer}
      className={className}
    >
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <LineChart data={data} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
          <CartesianGrid {...EDITORIAL_GRID_PROPS} />
          <XAxis dataKey={xKey} {...EDITORIAL_AXIS_PROPS} />
          <YAxis {...EDITORIAL_AXIS_PROPS} />
          <Tooltip
            content={
              <EditorialChartTooltip
                unitLabel={unitLabel}
                designPreviewOnly={designPreviewOnly}
              />
            }
          />
          {series.map((s) => (
            <Line
              key={s.dataKey}
              type="monotone"
              dataKey={s.dataKey}
              name={s.label}
              stroke={s.color}
              strokeWidth={2}
              strokeDasharray={s.dashed ? "5 4" : undefined}
              dot={false}
              activeDot={{
                r: 5,
                strokeWidth: 1.5,
                stroke: colors.chart.strokeContrast,
              }}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </ChartShell>
  );
}

export function EditorialAreaChart({
  title,
  subtitle,
  data,
  xKey,
  series,
  loading = false,
  designPreviewOnly = false,
  emptyTitle,
  emptyDescription,
  unitLabel,
  height = 240,
  className,
  footer,
}: CommonChartProps) {
  return (
    <ChartShell
      title={title}
      subtitle={subtitle}
      loading={loading}
      isEmpty={data.length === 0}
      emptyTitle={emptyTitle}
      emptyDescription={emptyDescription}
      designPreviewOnly={designPreviewOnly}
      legendItems={series.map((s) => ({ label: s.label, color: s.color }))}
      height={height}
      footer={footer}
      className={className}
    >
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <AreaChart data={data} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
          <CartesianGrid {...EDITORIAL_GRID_PROPS} />
          <XAxis dataKey={xKey} {...EDITORIAL_AXIS_PROPS} />
          <YAxis {...EDITORIAL_AXIS_PROPS} />
          <Tooltip
            content={
              <EditorialChartTooltip
                unitLabel={unitLabel}
                designPreviewOnly={designPreviewOnly}
              />
            }
          />
          {series.map((s) => (
            <Area
              key={s.dataKey}
              type="monotone"
              dataKey={s.dataKey}
              name={s.label}
              stroke={s.color}
              fill={s.color}
              fillOpacity={0.14}
              strokeWidth={2}
              strokeDasharray={s.dashed ? "5 4" : undefined}
            />
          ))}
        </AreaChart>
      </ResponsiveContainer>
    </ChartShell>
  );
}

export function EditorialBarChart({
  title,
  subtitle,
  data,
  xKey,
  series,
  loading = false,
  designPreviewOnly = false,
  emptyTitle,
  emptyDescription,
  unitLabel,
  height = 240,
  className,
  footer,
}: CommonChartProps) {
  return (
    <ChartShell
      title={title}
      subtitle={subtitle}
      loading={loading}
      isEmpty={data.length === 0}
      emptyTitle={emptyTitle}
      emptyDescription={emptyDescription}
      designPreviewOnly={designPreviewOnly}
      legendItems={series.map((s) => ({ label: s.label, color: s.color }))}
      height={height}
      footer={footer}
      className={className}
    >
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <BarChart data={data} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
          <CartesianGrid {...EDITORIAL_GRID_PROPS} />
          <XAxis dataKey={xKey} {...EDITORIAL_AXIS_PROPS} />
          <YAxis {...EDITORIAL_AXIS_PROPS} />
          <Tooltip
            content={
              <EditorialChartTooltip
                unitLabel={unitLabel}
                designPreviewOnly={designPreviewOnly}
              />
            }
          />
          {series.map((s) => (
            <Bar
              key={s.dataKey}
              dataKey={s.dataKey}
              name={s.label}
              fill={s.color}
              radius={[4, 4, 0, 0]}
              maxBarSize={36}
            />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </ChartShell>
  );
}

export function EditorialComparisonChart({
  title,
  subtitle,
  data,
  xKey,
  barSeries,
  lineSeries,
  loading = false,
  designPreviewOnly = false,
  emptyTitle,
  emptyDescription,
  unitLabel,
  height = 240,
  className,
  footer,
}: {
  title: string;
  subtitle?: string;
  data: ChartDatum[];
  xKey: string;
  barSeries: ChartSeriesConfig;
  lineSeries: ChartSeriesConfig;
  loading?: boolean;
  designPreviewOnly?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
  unitLabel?: string;
  height?: number;
  className?: string;
  footer?: React.ReactNode;
}) {
  return (
    <ChartShell
      title={title}
      subtitle={subtitle}
      loading={loading}
      isEmpty={data.length === 0}
      emptyTitle={emptyTitle}
      emptyDescription={emptyDescription}
      designPreviewOnly={designPreviewOnly}
      legendItems={[
        { label: barSeries.label, color: barSeries.color },
        { label: lineSeries.label, color: lineSeries.color },
      ]}
      height={height}
      footer={footer}
      className={className}
    >
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <ComposedChart data={data} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
          <CartesianGrid {...EDITORIAL_GRID_PROPS} />
          <XAxis dataKey={xKey} {...EDITORIAL_AXIS_PROPS} />
          <YAxis {...EDITORIAL_AXIS_PROPS} />
          <Tooltip
            content={
              <EditorialChartTooltip
                unitLabel={unitLabel}
                designPreviewOnly={designPreviewOnly}
              />
            }
          />
          <Bar
            dataKey={barSeries.dataKey}
            name={barSeries.label}
            fill={barSeries.color}
            radius={[4, 4, 0, 0]}
            maxBarSize={34}
          />
          <Line
            type="monotone"
            dataKey={lineSeries.dataKey}
            name={lineSeries.label}
            stroke={lineSeries.color}
            strokeWidth={2}
            strokeDasharray={lineSeries.dashed ? "5 4" : undefined}
            dot={{ r: 3 }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </ChartShell>
  );
}

interface RadialChartProps {
  title: string;
  subtitle?: string;
  data: Array<{ name: string; value: number; color?: string }>;
  loading?: boolean;
  designPreviewOnly?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
  unitLabel?: string;
  height?: number;
  innerRadius?: number;
  className?: string;
  footer?: React.ReactNode;
}

function BaseRadialChart({
  title,
  subtitle,
  data,
  loading = false,
  designPreviewOnly = false,
  emptyTitle,
  emptyDescription,
  unitLabel,
  height = 240,
  innerRadius = 0,
  className,
  footer,
}: RadialChartProps) {
  const palette = colors.chart.palette;
  const legendItems = data.map((item, idx) => ({
    label: item.name,
    color: item.color || palette[idx % palette.length],
  }));

  return (
    <ChartShell
      title={title}
      subtitle={subtitle}
      loading={loading}
      isEmpty={data.length === 0}
      emptyTitle={emptyTitle}
      emptyDescription={emptyDescription}
      designPreviewOnly={designPreviewOnly}
      legendItems={legendItems}
      height={height}
      footer={footer}
      className={className}
    >
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <PieChart>
          <Tooltip
            content={
              <EditorialChartTooltip
                unitLabel={unitLabel}
                designPreviewOnly={designPreviewOnly}
              />
            }
          />
          <Pie
            data={data}
            dataKey="value"
            nameKey="name"
            cx="50%"
            cy="50%"
            innerRadius={innerRadius}
            outerRadius={78}
            paddingAngle={innerRadius > 0 ? 2 : 0}
            stroke={colors.chart.strokeContrast}
            strokeWidth={2}
          >
            {data.map((entry, idx) => (
              <Cell
                key={entry.name}
                fill={entry.color || palette[idx % palette.length]}
              />
            ))}
          </Pie>
        </PieChart>
      </ResponsiveContainer>
    </ChartShell>
  );
}

export function EditorialPieChart(props: Omit<RadialChartProps, "innerRadius">) {
  return <BaseRadialChart {...props} innerRadius={0} />;
}

export function EditorialDonutChart(props: Omit<RadialChartProps, "innerRadius">) {
  return <BaseRadialChart {...props} innerRadius={50} />;
}
