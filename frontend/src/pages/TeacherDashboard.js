import React, { useState, useEffect, useRef } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
  LineChart, Line, Legend,
} from "recharts";
import { SectionHeader, StatCard, AlertBanner, Badge } from "../components/shared/UIComponents";
import {
  Users, Activity, AlertTriangle, BarChart2, Bell, Wifi, RefreshCw,
  TrendingUp, BookOpen, CheckCircle,
} from "lucide-react";

// Generate simulated student data
const generateStudents = (count = 30) =>
  Array.from({ length: count }, (_, i) => ({
    id: `stu_${i + 1}`,
    name: `Student ${i + 1}`,
    score: Math.max(5, Math.round(Math.random() * 90 + 10)),
    attention: Math.max(5, Math.round(Math.random() * 85 + 10)),
    emotion: ["😊", "😐", "😴", "🤔", "😊", "😐"][Math.floor(Math.random() * 6)],
    isAlert: false,
  })).map(s => ({ ...s, isAlert: s.score < 40 }));

const TREND_DATA = [
  { time: "9:00", avg: 71 }, { time: "9:10", avg: 68 }, { time: "9:20", avg: 65 },
  { time: "9:30", avg: 72 }, { time: "9:40", avg: 69 }, { time: "9:50", avg: 74 },
  { time: "10:00", avg: 70 },
];

const COURSE_OPTIONS = [
  { id: "ml-101", name: "Machine Learning (ML-101)" },
  { id: "ds-201", name: "Data Structures (DS-201)" },
  { id: "db-301", name: "Database Systems (DB-301)" },
];

export default function TeacherDashboard() {
  const [students, setStudents] = useState(() => generateStudents(30));
  const [ws, setWs] = useState(null);
  const [connected, setConnected] = useState(false);
  const [alerts, setAlerts] = useState([]);
  const [selectedCourse, setSelectedCourse] = useState(COURSE_OPTIONS[0].id);
  const [liveMode, setLiveMode] = useState(false);
  const intervalRef = useRef(null);

  // Simulate live updates
  useEffect(() => {
    if (!liveMode) { clearInterval(intervalRef.current); return; }
    intervalRef.current = setInterval(() => {
      setStudents(prev => prev.map(s => ({
        ...s,
        score: Math.max(5, Math.min(100, s.score + (Math.random() - 0.48) * 10)),
        attention: Math.max(5, Math.min(100, s.attention + (Math.random() - 0.5) * 8)),
        isAlert: s.score < 40,
      })));
    }, 3000);
    return () => clearInterval(intervalRef.current);
  }, [liveMode]);

  // Track alerts
  useEffect(() => {
    const lowEng = students.filter(s => s.score < 35);
    if (lowEng.length > 0) {
      setAlerts([`${lowEng.length} student(s) have very low engagement`]);
    } else {
      setAlerts([]);
    }
  }, [students]);

  const avgScore = Math.round(students.reduce((a, s) => a + s.score, 0) / students.length);
  const alertCount = students.filter(s => s.isAlert).length;
  const highCount = students.filter(s => s.score >= 70).length;

  const getHeatColor = (score) => {
    if (score >= 75) return "bg-green-500";
    if (score >= 60) return "bg-emerald-400";
    if (score >= 45) return "bg-amber-400";
    if (score >= 30) return "bg-orange-400";
    return "bg-red-500";
  };

  return (
    <div className="max-w-7xl mx-auto space-y-6 animate-fade-in">
      <div className="flex items-start justify-between">
        <SectionHeader
          title="Teacher Dashboard"
          subtitle="Live class engagement monitoring & analytics"
        />
        <div className="flex items-center gap-3">
          <select
            value={selectedCourse}
            onChange={e => setSelectedCourse(e.target.value)}
            className="text-sm border border-gray-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            {COURSE_OPTIONS.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <button
            onClick={() => setLiveMode(!liveMode)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
              liveMode ? "bg-green-600 text-white" : "bg-gray-100 text-gray-700 hover:bg-gray-200"
            }`}
          >
            <Wifi size={14} className={liveMode ? "animate-pulse" : ""} />
            {liveMode ? "Live" : "Start Live"}
          </button>
        </div>
      </div>

      {/* Alerts */}
      {alerts.map((a, i) => (
        <AlertBanner key={i} message={a} type="danger" onClose={() => setAlerts(prev => prev.filter((_, j) => j !== i))} />
      ))}

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Avg Engagement"     value={avgScore}        unit="/100"    icon={Activity}       color="indigo" />
        <StatCard label="Students Present"   value={students.length} unit=""        icon={Users}          color="green"  />
        <StatCard label="Low Engagement"     value={alertCount}      unit="alerts"  icon={AlertTriangle}  color="red"    />
        <StatCard label="High Performers"    value={highCount}       unit=""        icon={TrendingUp}     color="purple" />
      </div>

      {/* Heatmap */}
      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-gray-900 flex items-center gap-2">
            <BarChart2 size={17} className="text-indigo-600" />
            Live Engagement Heatmap
          </h2>
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 text-xs text-gray-500">
              <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-green-500 inline-block" /> High</span>
              <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-amber-400 inline-block" /> Mid</span>
              <span className="flex items-center gap-1"><span className="w-3 h-3 rounded bg-red-500 inline-block" /> Low</span>
            </div>
            <button onClick={() => setStudents(generateStudents(30))} className="p-1.5 rounded-lg hover:bg-gray-100 text-gray-400">
              <RefreshCw size={14} />
            </button>
          </div>
        </div>

        {/* Grid heatmap */}
        <div className="grid grid-cols-6 sm:grid-cols-8 lg:grid-cols-10 gap-2">
          {students.map(s => (
            <div key={s.id} className="group relative">
              <div className={`
                aspect-square rounded-lg flex flex-col items-center justify-center cursor-pointer
                transition-all duration-500 ${getHeatColor(s.score)}
                ${s.isAlert ? "ring-2 ring-red-600 ring-offset-1" : ""}
              `}>
                <span className="text-white text-[10px] font-bold">{Math.round(s.score)}</span>
                <span className="text-white text-[8px] opacity-80">{s.emotion}</span>
              </div>
              {/* Tooltip */}
              <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 hidden group-hover:flex flex-col items-center z-10">
                <div className="bg-gray-900 text-white text-xs rounded-lg px-2.5 py-1.5 whitespace-nowrap shadow-lg">
                  <p className="font-medium">{s.name}</p>
                  <p className="text-gray-300">Engagement: {Math.round(s.score)}/100</p>
                  <p className="text-gray-300">Attention: {Math.round(s.attention)}/100</p>
                  {s.isAlert && <p className="text-red-400 font-medium">⚠ Low engagement alert</p>}
                </div>
                <div className="w-2 h-2 bg-gray-900 rotate-45 -mt-1" />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Trend */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-900 mb-4">Session Trend</h2>
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={TREND_DATA}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="time" tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ borderRadius: 8, border: "1px solid #e5e7eb", fontSize: 12 }} />
              <Line type="monotone" dataKey="avg" stroke="#6366f1" strokeWidth={2.5} dot={{ r: 3 }} name="Avg Engagement" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Distribution bar chart */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-900 mb-4">Score Distribution</h2>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={[
              { range: "0–20",  count: students.filter(s => s.score < 20).length },
              { range: "20–40", count: students.filter(s => s.score >= 20 && s.score < 40).length },
              { range: "40–60", count: students.filter(s => s.score >= 40 && s.score < 60).length },
              { range: "60–80", count: students.filter(s => s.score >= 60 && s.score < 80).length },
              { range: "80+",   count: students.filter(s => s.score >= 80).length },
            ]}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="range" tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} name="Students" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Alert list */}
      {students.filter(s => s.isAlert).length > 0 && (
        <div className="bg-white rounded-xl border border-red-200 p-5">
          <h2 className="font-semibold text-red-700 mb-3 flex items-center gap-2">
            <Bell size={17} />
            Low Engagement Alerts ({students.filter(s => s.isAlert).length})
          </h2>
          <div className="space-y-2">
            {students.filter(s => s.isAlert).slice(0, 8).map(s => (
              <div key={s.id} className="flex items-center justify-between p-3 bg-red-50 rounded-lg border border-red-100">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-full bg-red-100 text-red-600 text-xs font-bold flex items-center justify-center">
                    {s.name.split(" ").pop()}
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-800">{s.name}</p>
                    <p className="text-xs text-red-500">Engagement: {Math.round(s.score)}/100</p>
                  </div>
                </div>
                <button className="text-xs bg-red-100 text-red-700 px-3 py-1 rounded-full hover:bg-red-200 transition-colors">
                  Send Alert
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
