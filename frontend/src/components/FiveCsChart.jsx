import React from 'react';
import {
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';

export default function FiveCsChart({ scores }) {
  const data = [
    { factor: 'Character', score: scores?.character ?? 0, fullMark: 100 },
    { factor: 'Capacity', score: scores?.capacity ?? 0, fullMark: 100 },
    { factor: 'Capital', score: scores?.capital ?? 0, fullMark: 100 },
    { factor: 'Collateral', score: scores?.collateral ?? 0, fullMark: 100 },
    { factor: 'Conditions', score: scores?.conditions ?? 0, fullMark: 100 },
  ];

  return (
    <div className="bg-white rounded-xl shadow p-6">
      <h3 className="text-lg font-semibold text-gray-800 mb-4">Five Cs of Credit</h3>
      <ResponsiveContainer width="100%" height={300}>
        <RadarChart data={data}>
          <PolarGrid stroke="#e2e8f0" />
          <PolarAngleAxis dataKey="factor" tick={{ fontSize: 12, fill: '#4a5568' }} />
          <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 10 }} />
          <Radar
            name="Score"
            dataKey="score"
            stroke="#4C51BF"
            fill="#667EEA"
            fillOpacity={0.3}
            strokeWidth={2}
          />
          <Tooltip />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
