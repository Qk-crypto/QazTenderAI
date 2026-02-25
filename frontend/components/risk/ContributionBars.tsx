"use client";

type Props = {
  factorScores?: Record<string, number>;
  contributions?: Record<string, number>;
};

const clamp = (v?: number) => {
  if (typeof v !== "number" || isNaN(v)) return 0;
  return Math.max(0, Math.min(1, v));
};

export default function ContributionBars({
  factorScores = {},
  contributions = {},
}: Props) {
  const rows = [
    { key: "technical_narrowness", label: "Technical Narrowness" },
    { key: "price_anomaly", label: "Price Anomaly" },
    { key: "competition_risk", label: "Competition Risk" },
    { key: "history_risk", label: "History Risk" },
    { key: "model_signal", label: "ML Signal" },
  ];

  return (
    <div className="space-y-3">
      {rows.map((r) => {
        const strength = clamp(factorScores?.[r.key]);
        const impact = Number(contributions?.[r.key] ?? 0);

        return (
          <div key={r.key} className="space-y-1">
            <div className="flex justify-between text-xs">
              <span>{r.label}</span>
              <span>{(strength * 100).toFixed(0)}%</span>
            </div>

            <div className="w-full h-2 bg-neutral-200 dark:bg-neutral-800 rounded-full overflow-hidden">
              <div
                className="h-full bg-red-500 transition-all duration-300"
                style={{ width: `${strength * 100}%` }}
              />
            </div>

            <div className="text-[10px] text-neutral-500">
              Contribution: {impact.toFixed(2)}
            </div>
          </div>
        );
      })}
    </div>
  );
}