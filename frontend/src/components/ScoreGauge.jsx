import React from 'react';

export default function ScoreGauge({ score, grade, label = 'Risk Score' }) {
  const getColor = (s) => {
    if (s >= 75) return 'text-green-500';
    if (s >= 50) return 'text-yellow-500';
    if (s >= 25) return 'text-orange-500';
    return 'text-red-500';
  };

  const getBg = (s) => {
    if (s >= 75) return 'bg-green-100';
    if (s >= 50) return 'bg-yellow-100';
    if (s >= 25) return 'bg-orange-100';
    return 'bg-red-100';
  };

  const circumference = 2 * Math.PI * 60;
  const offset = circumference - (score / 100) * circumference;

  return (
    <div className="flex flex-col items-center">
      <div className="relative w-36 h-36">
        <svg className="w-full h-full -rotate-90" viewBox="0 0 140 140">
          <circle cx="70" cy="70" r="60" fill="none" stroke="#e5e7eb" strokeWidth="12" />
          <circle
            cx="70"
            cy="70"
            r="60"
            fill="none"
            stroke="currentColor"
            strokeWidth="12"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            className={getColor(score)}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={`text-3xl font-bold ${getColor(score)}`}>{score}</span>
          {grade && (
            <span className={`text-sm font-semibold px-2 py-0.5 rounded ${getBg(score)} ${getColor(score)}`}>
              {grade}
            </span>
          )}
        </div>
      </div>
      <span className="mt-2 text-sm font-medium text-gray-600">{label}</span>
    </div>
  );
}
