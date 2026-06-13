interface Props {
  groundedness: number;
  coverage: number;
  memoryLeverage: number;
  hasSources?: boolean;
}

function Metric({
  label,
  value,
  color,
  emptyLabel,
}: {
  label: string;
  value: number;
  color: string;
  emptyLabel?: string;
}) {
  const showEmpty = emptyLabel && value === 0;
  return (
    <div className="flex flex-col gap-1">
      <div className="flex justify-between text-xs text-gray-500">
        <span>{label}</span>
        <span className="font-medium text-gray-800">
          {showEmpty ? emptyLabel : `${(value * 100).toFixed(0)}%`}
        </span>
      </div>
      {!showEmpty && (
        <div className="h-1.5 rounded-full bg-gray-100 overflow-hidden">
          <div
            className={`h-full rounded-full ${color}`}
            style={{ width: `${Math.min(value * 100, 100)}%` }}
          />
        </div>
      )}
    </div>
  );
}

export default function MetricsBar({
  groundedness,
  coverage,
  memoryLeverage,
  hasSources = true,
}: Props) {
  return (
    <div className="p-4 rounded-xl border border-gray-200 bg-white space-y-3">
      <h3 className="text-sm font-semibold text-gray-700">Quality Metrics</h3>
      <Metric label="Groundedness" value={groundedness} color="bg-indigo-500" />
      <Metric
        label="Coverage"
        value={coverage}
        color="bg-teal-500"
        emptyLabel={hasSources ? undefined : "No sources verified"}
      />
      <Metric
        label="Memory Leverage"
        value={memoryLeverage}
        color="bg-purple-500"
        emptyLabel="No prior memory reused"
      />
    </div>
  );
}
