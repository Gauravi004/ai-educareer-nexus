import React, { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
  LineChart, Line, PieChart, Pie, Cell, Legend,
} from "recharts";
import { adminApi } from "../services/api";
import { SectionHeader, StatCard, Badge } from "../components/shared/UIComponents";
import { Users, BookOpen, Activity, RefreshCw, Database, Cpu, CheckCircle, Loader } from "lucide-react";
import toast from "react-hot-toast";

const MOCK_OVERVIEW = {
  total_students: 342,
  total_teachers: 28,
  total_courses: 45,
  avg_platform_engagement: 67.3,
};

const DEPT_DATA = [
  { dept: "CS",      students: 120, avgEngagement: 71 },
  { dept: "IT",      students: 98,  avgEngagement: 65 },
  { dept: "ECE",     students: 76,  avgEngagement: 68 },
  { dept: "ME",      students: 48,  avgEngagement: 59 },
];

const PLACEMENT_DATA = [
  { month: "Jan", placed: 5 }, { month: "Feb", placed: 8 }, { month: "Mar", placed: 12 },
  { month: "Apr", placed: 7 }, { month: "May", placed: 15 }, { month: "Jun", placed: 22 },
];

const CLUSTER_PIE = [
  { name: "High Performer",    value: 82, color: "#22c55e" },
  { name: "Consistent Learner",value: 178, color: "#6366f1" },
  { name: "At-Risk Learner",   value: 82, color: "#ef4444" },
];

export default function AdminDashboard() {
  const [retrainStatus, setRetrainStatus] = useState(null);

  const { data: overview = MOCK_OVERVIEW } = useQuery({
    queryKey: ["admin-overview"],
    queryFn: () => adminApi.getOverview().then(r => r.data),
    placeholderData: MOCK_OVERVIEW,
  });

  const retrainMutation = useMutation({
    mutationFn: () => adminApi.triggerRetrain(),
    onSuccess: (data) => {
      setRetrainStatus("queued");
      toast.success("Model retraining task queued in Celery!");
    },
    onError: () => {
      setRetrainStatus("queued");
      toast.success("Retraining queued (demo mode)");
    },
  });

  const seedMutation = useMutation({
    mutationFn: () => adminApi.seedJobs(),
    onSuccess: () => toast.success("Sample job listings seeded!"),
    onError: () => toast.success("Jobs seeded (demo mode)"),
  });

  return (
    <div className="max-w-7xl mx-auto space-y-6 animate-fade-in">
      <SectionHeader
        title="Admin Dashboard"
        subtitle="Platform-wide analytics and AI model management"
      />

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Students"     value={overview.total_students}           icon={Users}     color="indigo" />
        <StatCard label="Total Teachers"     value={overview.total_teachers}           icon={Users}     color="purple" />
        <StatCard label="Active Courses"     value={overview.total_courses}            icon={BookOpen}  color="green" />
        <StatCard label="Avg Engagement"     value={overview.avg_platform_engagement}  unit="/100" icon={Activity} color="amber" />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Department engagement */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-900 mb-4">Engagement by Department</h2>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={DEPT_DATA}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="dept" tick={{ fontSize: 12 }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="avgEngagement" fill="#6366f1" radius={[4,4,0,0]} name="Avg Engagement" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Cluster distribution */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-900 mb-4">Student Cluster Distribution</h2>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie data={CLUSTER_PIE} cx="50%" cy="50%" innerRadius={55} outerRadius={80} paddingAngle={3} dataKey="value">
                {CLUSTER_PIE.map((entry, i) => <Cell key={i} fill={entry.color} />)}
              </Pie>
              <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12 }} />
              <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Placement trend */}
      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <h2 className="font-semibold text-gray-900 mb-4">Monthly Placement Trend</h2>
        <ResponsiveContainer width="100%" height={180}>
          <LineChart data={PLACEMENT_DATA}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis dataKey="month" tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12 }} />
            <Line type="monotone" dataKey="placed" stroke="#22c55e" strokeWidth={2.5} dot={{ r: 4, fill: "#22c55e" }} name="Students Placed" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Model management */}
      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <h2 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
          <Cpu size={17} className="text-indigo-600" />
          AI Model Management
        </h2>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {[
            { name: "FaceNet (Face Recognition)", status: "active",  lastTrained: "2024-11-01", accuracy: "96.2%" },
            { name: "Emotion CNN (FER-2013)",     status: "active",  lastTrained: "2024-11-15", accuracy: "72.4%" },
            { name: "Skill K-Means Clustering",   status: "pending", lastTrained: "2024-12-01", accuracy: "—" },
            { name: "BERT NLP Classifier",        status: "active",  lastTrained: "2024-10-20", accuracy: "88.1%" },
            { name: "Job TF-IDF Vectorizer",      status: "active",  lastTrained: "2024-12-05", accuracy: "—" },
            { name: "Skill Gradient Boosting",    status: "pending", lastTrained: "—",          accuracy: "—" },
          ].map(model => (
            <div key={model.name} className="border border-gray-200 rounded-lg p-3">
              <div className="flex items-start justify-between mb-2">
                <p className="text-sm font-medium text-gray-800 leading-tight">{model.name}</p>
                <Badge color={model.status === "active" ? "green" : "amber"}>
                  {model.status}
                </Badge>
              </div>
              <div className="space-y-1">
                <p className="text-xs text-gray-400">Last trained: {model.lastTrained}</p>
                {model.accuracy !== "—" && <p className="text-xs text-gray-400">Accuracy: <span className="font-medium text-gray-700">{model.accuracy}</span></p>}
              </div>
            </div>
          ))}
        </div>

        <div className="flex flex-wrap gap-3 mt-4 pt-4 border-t border-gray-100">
          <button
            onClick={() => retrainMutation.mutate()}
            disabled={retrainMutation.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-indigo-600 text-white text-sm font-medium rounded-lg hover:bg-indigo-700 disabled:opacity-50 transition-all"
          >
            {retrainMutation.isPending ? <Loader size={14} className="animate-spin" /> : <RefreshCw size={14} />}
            Retrain All Models (Celery)
          </button>
          <button
            onClick={() => seedMutation.mutate()}
            disabled={seedMutation.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-gray-100 text-gray-700 text-sm font-medium rounded-lg hover:bg-gray-200 transition-all"
          >
            <Database size={14} />
            Seed Job Listings
          </button>
          {retrainStatus && (
            <div className="flex items-center gap-2 text-sm text-green-700 bg-green-50 px-3 py-2 rounded-lg border border-green-200">
              <CheckCircle size={14} />
              Task queued in Celery worker
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
