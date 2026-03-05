import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';

export default function FinancialChart({ data }) {
  if (!data || data.length === 0) return null;

  return (
    <div className="bg-white rounded-xl shadow p-6">
      <h3 className="text-lg font-semibold text-gray-800 mb-4">Financial Overview</h3>
      <ResponsiveContainer width="100%" height={350}>
        <BarChart data={data} barGap={4}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="fiscal_year" tick={{ fontSize: 12 }} />
          <YAxis
            tick={{ fontSize: 11 }}
            tickFormatter={(v) =>
              v >= 1e7 ? `₹${(v / 1e7).toFixed(1)}Cr` : `₹${(v / 1e5).toFixed(1)}L`
            }
          />
          <Tooltip
            formatter={(value) => `₹${Number(value).toLocaleString('en-IN')}`}
          />
          <Legend />
          <Bar dataKey="revenue" name="Revenue" fill="#4C51BF" radius={[4, 4, 0, 0]} />
          <Bar dataKey="ebitda" name="EBITDA" fill="#667EEA" radius={[4, 4, 0, 0]} />
          <Bar dataKey="net_profit" name="Net Profit" fill="#A3BFFA" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
