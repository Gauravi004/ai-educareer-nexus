import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis,
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from "recharts";
import { useAuth } from "../contexts/AuthContext";
import { studentApi, skillsApi, jobsApi } from "../services/api";
import { StatCard, ScoreRing, SkillBar, SectionHeader, Badge, Skeleton } from "../components/shared/UIComponents";
import {
  Camera, Brain, Briefcase, MapPin, TrendingUp,
  CheckCircle, Clock, AlertCircle, ChevronRight, Star,
} from "lucide-react";

// ── Mock data when API not connected ──────────────────────────────
const MOCK_DASHBOARD = {
  attendance_rate: 87.5,
  total_classes: 48,
  avg_engagement_score: 72.3,
  skill_cluster: "Consistent Learner",
  technical_score: 68.4,
  communication_level: "Intermediate",
};

const MOCK_SKILLS = {
  skills: [
    { name: "Python",          category: "technical", level: "Advanced",     score: 82 },
    { name: "Data Analysis",   category: "technical", level: "Intermediate", score: 65 },
    { name: "Machine Learning",category: "technical", level: "Intermediate", score: 58 },
    { name: "Communication",   category: "soft",      level: "Intermediate", score: 61 },
    { name: "Problem Solving", category: "soft",      level: "Advanced",     score: 78 },
    { name: "Focus",           category: "soft",      level: "Intermediate", score: 55 },
  ],
  cluster_label: "Consistent Learner",
  learning_style: "Analytical",
};

const MOCK_ENGAGEMENT_TREND = [
  { week: "Wk 1", score: 58 },
  { week: "Wk 2", score: 63 },
  { week: "Wk 3", score: 55 },
  { week: "Wk 4", score: 71 },
  { week: "Wk 5", score: 68 },
  { week: "Wk 6", score: 74 },
  { week: "Wk 7", score: 72 },
  { week: "Wk 8", score: 79 },
];

const MOCK_RADAR = [
  { subject: "Attention",      A: 72 },
  { subject: "Quiz Score",     A: 65 },
  { subject: "Participation",  A: 60 },
  { subject: "NLP Clarity",    A: 58 },
  { subject: "Emotion",        A: 75 },
];

const MOCK_JOBS = {
  matches: [
    { title: "Data Scientist",        company: "TechCorp",    match_score: 0.87, job_type: "full_time" },
    { title: "ML Engineer",           company: "AI Labs",     match_score: 0.81, job_type: "full_time" },
    { title: "Data Analyst Intern",   company: "FinTech Inc", match_score: 0.76, job_type: "internship" },
  ],
};

// ─────────────────────────────────────────────────────────────────
export default function StudentDashboard() {
  const { user } = useAuth();
  const studentId = user?.profile_id;

  const { data: dashboard = MOCK_DASHBOARD } = useQuery({
    queryKey: ["student-dashboard", studentId],
    queryFn: () => studentId ? studentApi.getDashboard(studentId).then(r => r.data) : MOCK_DASHBOARD,
    enabled: !!studentId,
    placeholderData: MOCK_DASHBOARD,
  });

  const { data: skills = MOCK_SKILLS } = useQuery({
    queryKey: ["skills", studentId],
    queryFn: () => studentId ? skillsApi.getProfile(studentId).then(r => r.data) : MOCK_SKILLS,
    enabled: !!studentId,
    placeholderData: MOCK_SKILLS,
  });

  const { data: jobs = MOCK_JOBS } = useQuery({
    queryKey: ["job-recs", studentId],
    queryFn: () => studentId ? jobsApi.getRecommendations(studentId).then(r => r.data) : MOCK_JOBS,
    enabled: !!studentId,
    placeholderData: MOCK_JOBS,
  });

  const clusterColor = {
    "High Performer": "green",
    "Consistent Learner": "indigo",
    "At-Risk Learner": "red",
  }[skills?.cluster_label] || "gray";

  return (
    <div className="max-w-7xl mx-auto space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold font-display text-gray-900">
            Good {getTimeGreeting()}, {user?.name?.split(" ")[0]} 👋
          </h1>
          <p className="text-gray-500 text-sm mt-0.5">Here's your academic & career snapshot</p>
        </div>
        <Badge color={clusterColor}>{skills?.cluster_label || "Not profiled"}</Badge>
      </div>

      {/* Top stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Attendance Rate"
          value={dashboard.attendance_rate}
          unit="%"
          icon={Camera}
          color="green"
          trend={2.1}
          subtitle={`${dashboard.total_classes} classes tracked`}
        />
        <StatCard
          label="Avg Engagement"
          value={dashboard.avg_engagement_score}
          unit="/100"
          icon={TrendingUp}
          color="indigo"
          trend={4.5}
          subtitle="Last 8 weeks"
        />
        <StatCard
          label="Technical Score"
          value={Math.round(dashboard.technical_score)}
          unit="/100"
          icon={Brain}
          color="purple"
          subtitle={skills?.cluster_label}
        />
        <StatCard
          label="Job Matches"
          value={jobs?.matches?.length || 0}
          unit="roles"
          icon={Briefcase}
          color="amber"
          subtitle="Based on your skills"
        />
      </div>

      {/* Main grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Engagement trend */}
        <div className="lg:col-span-2 bg-white rounded-xl border border-gray-200 p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-900">Engagement Trend</h2>
            <span className="text-xs text-gray-400">Last 8 weeks</span>
          </div>
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={MOCK_ENGAGEMENT_TREND}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="week" tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ borderRadius: 8, border: "1px solid #e5e7eb", fontSize: 12 }}
              />
              <Line
                type="monotone" dataKey="score" stroke="#6366f1" strokeWidth={2.5}
                dot={{ fill: "#6366f1", r: 3 }} activeDot={{ r: 5 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Radar chart */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-900 mb-4">Engagement Breakdown</h2>
          <ResponsiveContainer width="100%" height={180}>
            <RadarChart data={MOCK_RADAR}>
              <PolarGrid stroke="#f1f5f9" />
              <PolarAngleAxis dataKey="subject" tick={{ fontSize: 10 }} />
              <Radar dataKey="A" stroke="#6366f1" fill="#6366f1" fillOpacity={0.25} strokeWidth={2} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Bottom grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Skills */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-900">Skill Profile</h2>
            <Link to="/student/skills" className="text-xs text-indigo-600 hover:underline flex items-center gap-0.5">
              View all <ChevronRight size={12} />
            </Link>
          </div>
          <div className="space-y-4">
            {(skills?.skills || MOCK_SKILLS.skills).slice(0, 5).map(skill => (
              <SkillBar key={skill.name} {...skill} />
            ))}
          </div>

          {/* Learning style */}
          <div className="mt-4 p-3 bg-indigo-50 rounded-lg">
            <p className="text-xs text-indigo-600 font-medium">Learning Style</p>
            <p className="text-sm text-indigo-900 font-semibold">{skills?.learning_style || "Analytical"}</p>
          </div>
        </div>

        {/* Job recommendations */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-900">Top Job Matches</h2>
            <Link to="/student/jobs" className="text-xs text-indigo-600 hover:underline flex items-center gap-0.5">
              See all <ChevronRight size={12} />
            </Link>
          </div>
          <div className="space-y-3">
            {(jobs?.matches || MOCK_JOBS.matches).map((job, i) => (
              <div key={i} className="flex items-center justify-between p-3 border border-gray-100 rounded-lg hover:border-indigo-200 hover:bg-indigo-50/40 transition-all">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-indigo-400 to-purple-500 flex items-center justify-center text-white text-sm font-bold">
                    {job.company?.[0] || "J"}
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-800">{job.title}</p>
                    <p className="text-xs text-gray-400">{job.company} · <span className="capitalize">{job.job_type?.replace("_", " ")}</span></p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-sm font-bold text-green-600">{Math.round((job.match_score || 0) * 100)}%</p>
                  <p className="text-xs text-gray-400">match</p>
                </div>
              </div>
            ))}
          </div>

          <Link
            to="/student/career-plan"
            className="mt-4 flex items-center justify-center gap-2 py-2.5 w-full bg-gradient-to-r from-indigo-600 to-purple-600 text-white text-sm font-medium rounded-lg hover:opacity-90 transition-opacity"
          >
            <MapPin size={14} />
            View Full Career Plan
          </Link>
        </div>
      </div>

      {/* Quick actions */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {[
          { to: "/student/attendance", icon: Camera,   label: "Mark Attendance",   color: "from-green-500 to-emerald-600" },
          { to: "/student/engagement", icon: TrendingUp,label: "Start Session",    color: "from-indigo-500 to-blue-600" },
          { to: "/student/skills",     icon: Brain,    label: "View Skills",        color: "from-purple-500 to-violet-600" },
          { to: "/student/career-plan",icon: MapPin,   label: "Career Roadmap",    color: "from-amber-500 to-orange-600" },
        ].map(({ to, icon: Icon, label, color }) => (
          <Link
            key={to} to={to}
            className={`flex items-center gap-3 p-3.5 bg-gradient-to-br ${color} rounded-xl text-white text-sm font-medium hover:opacity-90 transition-opacity shadow-sm`}
          >
            <Icon size={18} />
            {label}
          </Link>
        ))}
      </div>
    </div>
  );
}

function getTimeGreeting() {
  const h = new Date().getHours();
  if (h < 12) return "morning";
  if (h < 17) return "afternoon";
  return "evening";
}
