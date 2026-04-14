import React, { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Cell,
} from "recharts";
import { useAuth } from "../contexts/AuthContext";
import { skillsApi } from "../services/api";
import { SectionHeader, SkillBar, Badge, StatCard } from "../components/shared/UIComponents";
import { Brain, Zap, RefreshCw, Loader, Star, TrendingUp, Users, BookOpen } from "lucide-react";
import toast from "react-hot-toast";

const MOCK_PROFILE = {
  cluster_label: "Consistent Learner",
  learning_style: "Analytical",
  communication_level: "Intermediate",
  focus_level: "Intermediate",
  technical_knowledge_score: 68.4,
  problem_solving_score: 72.1,
  conceptual_clarity_score: 61.8,
  skills: [
    { name: "Python",            category: "technical", level: "Advanced",     score: 82 },
    { name: "Machine Learning",  category: "technical", level: "Intermediate", score: 61 },
    { name: "Data Analysis",     category: "technical", level: "Intermediate", score: 65 },
    { name: "SQL",               category: "technical", level: "Intermediate", score: 58 },
    { name: "Deep Learning",     category: "technical", level: "Beginner",     score: 34 },
    { name: "Communication",     category: "soft",      level: "Intermediate", score: 60 },
    { name: "Problem Solving",   category: "soft",      level: "Advanced",     score: 78 },
    { name: "Focus",             category: "soft",      level: "Intermediate", score: 55 },
    { name: "Collaboration",     category: "soft",      level: "Intermediate", score: 62 },
    { name: "Critical Thinking", category: "soft",      level: "Intermediate", score: 67 },
  ],
};

const RADAR_DATA = [
  { subject: "Technical",    score: 68 },
  { subject: "Problem Solving", score: 72 },
  { subject: "Communication",   score: 60 },
  { subject: "Focus",        score: 55 },
  { subject: "Consistency",  score: 74 },
  { subject: "Clarity",      score: 62 },
];

const CLUSTER_INFO = {
  "High Performer":    { color: "green",  desc: "Consistently high engagement, quiz scores, and attention. Top 20% of class.", emoji: "🏆" },
  "Consistent Learner":{ color: "indigo", desc: "Regular participation with balanced scores across all dimensions.", emoji: "📘" },
  "At-Risk Learner":   { color: "red",    desc: "Below-average engagement. Needs targeted support and intervention.", emoji: "📕" },
};

export default function SkillsPage() {
  const { user } = useAuth();
  const studentId = user?.profile_id;
  const [activeTab, setActiveTab] = useState("all");

  const { data: profile = MOCK_PROFILE, isLoading, refetch } = useQuery({
    queryKey: ["skills-full", studentId],
    queryFn: () => skillsApi.getProfile(studentId).then(r => r.data),
    enabled: !!studentId,
    placeholderData: MOCK_PROFILE,
  });

  const generateMutation = useMutation({
    mutationFn: () => skillsApi.generateProfile(studentId),
    onSuccess: () => { toast.success("Skill profile updated!"); refetch(); },
    onError: () => toast.error("Could not generate profile. Ensure you have session data."),
  });

  const clusterInfo = CLUSTER_INFO[profile.cluster_label] || CLUSTER_INFO["Consistent Learner"];
  const filteredSkills = activeTab === "all" ? profile.skills : profile.skills.filter(s => s.category === activeTab);

  return (
    <div className="max-w-5xl mx-auto space-y-6 animate-fade-in">
      <SectionHeader
        title="Skill Profile"
        subtitle="ML-powered skill extraction from your classroom performance"
        action={
          <button
            onClick={() => generateMutation.mutate()}
            disabled={generateMutation.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-indigo-600 text-white text-sm font-medium rounded-lg hover:bg-indigo-700 disabled:opacity-50 transition-all"
          >
            {generateMutation.isPending ? <Loader size={14} className="animate-spin" /> : <RefreshCw size={14} />}
            Regenerate Profile
          </button>
        }
      />

      {/* Cluster card */}
      <div className={`bg-gradient-to-r from-${clusterInfo.color}-50 to-${clusterInfo.color}-100/50 border border-${clusterInfo.color}-200 rounded-xl p-5 flex items-center gap-5`}>
        <div className="text-4xl">{clusterInfo.emoji}</div>
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            <h2 className="font-bold text-gray-900 text-lg">{profile.cluster_label}</h2>
            <Badge color={clusterInfo.color}>K-Means Cluster</Badge>
          </div>
          <p className="text-sm text-gray-600">{clusterInfo.desc}</p>
          <div className="flex items-center gap-4 mt-2">
            <span className="text-xs text-gray-500">Learning Style: <strong>{profile.learning_style}</strong></span>
            <span className="text-xs text-gray-500">Communication: <strong>{profile.communication_level}</strong></span>
            <span className="text-xs text-gray-500">Focus Level: <strong>{profile.focus_level}</strong></span>
          </div>
        </div>
      </div>

      {/* Core score cards */}
      <div className="grid grid-cols-3 gap-4">
        <StatCard label="Technical Knowledge" value={Math.round(profile.technical_knowledge_score)} unit="/100" icon={Brain}   color="indigo" />
        <StatCard label="Problem Solving"      value={Math.round(profile.problem_solving_score)}    unit="/100" icon={Zap}     color="purple" />
        <StatCard label="Conceptual Clarity"   value={Math.round(profile.conceptual_clarity_score)} unit="/100" icon={BookOpen} color="green" />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Radar */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-900 mb-4">Skill Radar</h2>
          <ResponsiveContainer width="100%" height={220}>
            <RadarChart data={RADAR_DATA}>
              <PolarGrid stroke="#e5e7eb" />
              <PolarAngleAxis dataKey="subject" tick={{ fontSize: 11 }} />
              <Radar dataKey="score" stroke="#6366f1" fill="#6366f1" fillOpacity={0.25} strokeWidth={2.5} />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        {/* Bar chart by skill */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-900 mb-4">Technical Skills Breakdown</h2>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={profile.skills.filter(s => s.category === "technical")} layout="vertical" margin={{ left: 80 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
              <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 10 }} axisLine={false} />
              <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} axisLine={false} tickLine={false} width={80} />
              <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="score" radius={[0, 4, 4, 0]}>
                {profile.skills.filter(s => s.category === "technical").map((entry, i) => (
                  <Cell key={i} fill={entry.score >= 70 ? "#22c55e" : entry.score >= 40 ? "#f59e0b" : "#ef4444"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* All skills list */}
      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-gray-900">All Skills</h2>
          <div className="flex bg-gray-100 rounded-lg p-1 gap-1">
            {["all", "technical", "soft"].map(tab => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-3 py-1 rounded-md text-xs font-medium capitalize transition-all ${
                  activeTab === tab ? "bg-white shadow text-gray-900" : "text-gray-500 hover:text-gray-700"
                }`}
              >
                {tab}
              </button>
            ))}
          </div>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-x-8 gap-y-4">
          {filteredSkills.map(skill => (
            <SkillBar key={skill.name} {...skill} />
          ))}
        </div>
      </div>

      {/* How skills are derived */}
      <div className="bg-gray-50 rounded-xl border border-gray-200 p-5">
        <h3 className="font-semibold text-gray-900 mb-3">How Your Skills Are Calculated</h3>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 text-sm">
          {[
            { icon: "📊", source: "Quiz Scores",    skill: "Technical Knowledge", weight: "30%" },
            { icon: "👁️", source: "Attention Tracking", skill: "Focus Level", weight: "25%" },
            { icon: "💬", source: "Participation",  skill: "Communication",      weight: "15%" },
            { icon: "🤖", source: "NLP Analysis",   skill: "Conceptual Clarity", weight: "10%" },
          ].map(({ icon, source, skill, weight }) => (
            <div key={source} className="bg-white rounded-lg p-3 border border-gray-200">
              <div className="text-xl mb-1">{icon}</div>
              <p className="font-medium text-gray-800">{source}</p>
              <p className="text-xs text-gray-500 mt-0.5">→ {skill}</p>
              <p className="text-xs text-indigo-600 font-medium mt-1">{weight} weight</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
