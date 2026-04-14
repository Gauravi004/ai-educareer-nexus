import React from "react";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";

// ── Stat Card ─────────────────────────────────────────────────────
export function StatCard({ label, value, unit = "", icon: Icon, color = "indigo", trend, subtitle }) {
  const colors = {
    indigo: "bg-indigo-50 text-indigo-600 border-indigo-100",
    green:  "bg-green-50  text-green-600  border-green-100",
    amber:  "bg-amber-50  text-amber-600  border-amber-100",
    red:    "bg-red-50    text-red-600    border-red-100",
    purple: "bg-purple-50 text-purple-600 border-purple-100",
  };

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-3">
        <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">{label}</p>
        {Icon && (
          <div className={`w-8 h-8 rounded-lg border flex items-center justify-center ${colors[color]}`}>
            <Icon size={15} />
          </div>
        )}
      </div>
      <div className="flex items-end gap-2">
        <p className="text-2xl font-bold font-display text-gray-900">{value}<span className="text-sm text-gray-500 font-normal ml-1">{unit}</span></p>
        {trend !== undefined && (
          <span className={`flex items-center text-xs font-medium mb-0.5 ${trend > 0 ? "text-green-600" : trend < 0 ? "text-red-500" : "text-gray-400"}`}>
            {trend > 0 ? <TrendingUp size={12} /> : trend < 0 ? <TrendingDown size={12} /> : <Minus size={12} />}
            {Math.abs(trend)}%
          </span>
        )}
      </div>
      {subtitle && <p className="text-xs text-gray-400 mt-1">{subtitle}</p>}
    </div>
  );
}

// ── Score Ring ─────────────────────────────────────────────────────
export function ScoreRing({ score, size = 80, strokeWidth = 8, label }) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;

  const color = score >= 70 ? "#22c55e" : score >= 40 ? "#f59e0b" : "#ef4444";

  return (
    <div className="flex flex-col items-center gap-1">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle cx={size/2} cy={size/2} r={radius} fill="none" stroke="#f1f5f9" strokeWidth={strokeWidth} />
          <circle
            cx={size/2} cy={size/2} r={radius}
            fill="none" stroke={color} strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            style={{ transition: "stroke-dashoffset 0.6s ease" }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-sm font-bold text-gray-800">{Math.round(score)}</span>
        </div>
      </div>
      {label && <p className="text-xs text-gray-500">{label}</p>}
    </div>
  );
}

// ── Skill Bar ─────────────────────────────────────────────────────
export function SkillBar({ name, score, level, category }) {
  const levelColors = {
    Advanced:     "bg-indigo-500",
    Intermediate: "bg-amber-400",
    Beginner:     "bg-gray-300",
  };
  const catColors = {
    technical: "text-indigo-600 bg-indigo-50",
    soft:      "text-purple-600 bg-purple-50",
    domain:    "text-teal-600  bg-teal-50",
  };

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium text-gray-700">{name}</span>
          <span className={`text-[10px] px-1.5 py-0.5 rounded-full font-medium ${catColors[category] || "text-gray-500 bg-gray-100"}`}>
            {category}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-400">{score.toFixed(0)}</span>
          <span className="text-xs font-medium text-gray-600">{level}</span>
        </div>
      </div>
      <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-700 ${levelColors[level] || "bg-gray-400"}`}
          style={{ width: `${score}%` }}
        />
      </div>
    </div>
  );
}

// ── Alert Banner ──────────────────────────────────────────────────
export function AlertBanner({ message, type = "warning", onClose }) {
  const styles = {
    warning: "bg-amber-50 border-amber-200 text-amber-800",
    danger:  "bg-red-50 border-red-200 text-red-800",
    info:    "bg-blue-50 border-blue-200 text-blue-800",
    success: "bg-green-50 border-green-200 text-green-800",
  };
  return (
    <div className={`flex items-center justify-between p-3 rounded-lg border text-sm ${styles[type]}`}>
      <span>{message}</span>
      {onClose && <button onClick={onClose} className="ml-3 text-current opacity-60 hover:opacity-100">✕</button>}
    </div>
  );
}

// ── Loading Skeleton ──────────────────────────────────────────────
export function Skeleton({ className = "" }) {
  return <div className={`animate-pulse bg-gray-200 rounded-lg ${className}`} />;
}

// ── Section Header ────────────────────────────────────────────────
export function SectionHeader({ title, subtitle, action }) {
  return (
    <div className="flex items-start justify-between mb-6">
      <div>
        <h1 className="text-xl font-bold font-display text-gray-900">{title}</h1>
        {subtitle && <p className="text-sm text-gray-500 mt-0.5">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

// ── Badge ─────────────────────────────────────────────────────────
export function Badge({ children, color = "gray" }) {
  const colors = {
    gray:   "bg-gray-100 text-gray-700",
    green:  "bg-green-100 text-green-700",
    red:    "bg-red-100 text-red-700",
    amber:  "bg-amber-100 text-amber-700",
    indigo: "bg-indigo-100 text-indigo-700",
    purple: "bg-purple-100 text-purple-700",
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${colors[color]}`}>
      {children}
    </span>
  );
}
