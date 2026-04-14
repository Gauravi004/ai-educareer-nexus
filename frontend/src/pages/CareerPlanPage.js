import React from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../contexts/AuthContext";
import { jobsApi } from "../services/api";
import { SectionHeader, Badge } from "../components/shared/UIComponents";
import { MapPin, BookOpen, ArrowRight, ExternalLink, AlertCircle, CheckCircle, Clock, Flag, Loader } from "lucide-react";

const MOCK_PLAN = {
  recommended_roles: ["Data Scientist", "ML Engineer", "Data Analyst"],
  missing_skills: [
    { skill: "TensorFlow",    importance: "High",   platform: "TensorFlow",  course: "TensorFlow Developer Certificate", url: "https://tensorflow.org/certificate" },
    { skill: "Docker",        importance: "High",   platform: "Docker",      course: "Docker Getting Started",           url: "https://docker.com/get-started" },
    { skill: "Deep Learning", importance: "Medium", platform: "fast.ai",     course: "Practical Deep Learning",          url: "https://course.fast.ai" },
    { skill: "Tableau",       importance: "Medium", platform: "DataCamp",    course: "Data Visualization with Tableau",  url: "https://datacamp.com" },
    { skill: "Spark",         importance: "Low",    platform: "Databricks",  course: "Apache Spark Fundamentals",        url: "https://databricks.com/learn" },
  ],
  learning_resources: [
    { title: "ML Specialization (Stanford)",     platform: "Coursera",  skill: "Machine Learning",  url: "https://coursera.org" },
    { title: "Practical Deep Learning",          platform: "fast.ai",   skill: "Deep Learning",     url: "https://course.fast.ai" },
    { title: "Data Analyst Career Track",        platform: "DataCamp",  skill: "Data Analysis",     url: "https://datacamp.com" },
    { title: "TensorFlow Developer Certificate", platform: "TensorFlow",skill: "TensorFlow",        url: "https://tensorflow.org/certificate" },
    { title: "Docker Getting Started",           platform: "Docker",    skill: "Docker",            url: "https://docker.com" },
  ],
  career_roadmap: [
    { step: 1, phase: "Skill Gap Closure",   action: "Complete TensorFlow & Docker courses",        timeline: "0–3 months",  milestone: "Certification obtained" },
    { step: 2, phase: "Portfolio Building",  action: "Build 2–3 ML projects on GitHub",             timeline: "3–6 months",  milestone: "Public GitHub profile" },
    { step: 3, phase: "Industry Exposure",   action: "Apply for Data Scientist internship positions",timeline: "6–9 months",  milestone: "First interview or offer" },
    { step: 4, phase: "Career Launch",       action: "Join a company as Data Scientist",            timeline: "9–12 months", milestone: "Full-time Data Scientist role" },
  ],
  top_job_matches: [
    { title: "Data Scientist",      company: "TechCorp", match_score: 0.87 },
    { title: "ML Engineer",         company: "AI Labs",  match_score: 0.81 },
    { title: "Data Analyst Intern", company: "FinTech",  match_score: 0.76 },
  ],
};

const IMPORTANCE_STYLES = {
  High:   { color: "bg-red-100 text-red-700",    label: "High Priority" },
  Medium: { color: "bg-amber-100 text-amber-700", label: "Medium" },
  Low:    { color: "bg-gray-100 text-gray-600",   label: "Nice to have" },
};

const PLATFORM_COLORS = {
  Coursera: "from-blue-500 to-blue-600",
  "fast.ai": "from-purple-500 to-purple-600",
  DataCamp: "from-green-500 to-green-600",
  TensorFlow: "from-orange-500 to-orange-600",
  Docker: "from-sky-500 to-sky-600",
  YouTube: "from-red-500 to-red-600",
  LinkedIn: "from-blue-600 to-blue-700",
};

export default function CareerPlanPage() {
  const { user } = useAuth();
  const studentId = user?.profile_id;

  const { data: plan = MOCK_PLAN, isLoading } = useQuery({
    queryKey: ["career-plan", studentId],
    queryFn: () => jobsApi.getCareerPlan(studentId).then(r => r.data),
    enabled: !!studentId,
    placeholderData: MOCK_PLAN,
  });

  if (isLoading) {
    return <div className="flex justify-center py-16"><Loader size={28} className="animate-spin text-indigo-600" /></div>;
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8 animate-fade-in">
      <SectionHeader
        title="Career Development Plan"
        subtitle="AI-generated roadmap from your current skills to your target role"
      />

      {/* Recommended roles */}
      <div className="bg-gradient-to-br from-indigo-600 to-purple-700 rounded-2xl p-6 text-white">
        <p className="text-indigo-200 text-sm font-medium mb-2">🎯 Best-fit career paths for you</p>
        <h2 className="text-2xl font-bold font-display mb-4">Recommended Roles</h2>
        <div className="flex flex-wrap gap-3">
          {(plan.recommended_roles || []).map((role, i) => (
            <div key={role} className={`flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium ${
              i === 0 ? "bg-white text-indigo-700" : "bg-white/20 text-white"
            }`}>
              {i === 0 && <Flag size={14} className="text-indigo-600" />}
              {role}
              {i === 0 && <Badge color="indigo" className="ml-1">Top Match</Badge>}
            </div>
          ))}
        </div>
      </div>

      {/* Career Roadmap */}
      <div>
        <h2 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
          <MapPin size={18} className="text-indigo-600" />
          12-Month Career Roadmap
        </h2>
        <div className="relative">
          {/* Timeline line */}
          <div className="absolute left-6 top-8 bottom-8 w-0.5 bg-gradient-to-b from-indigo-500 to-purple-500 rounded-full" />

          <div className="space-y-4">
            {(plan.career_roadmap || []).map((step, i) => (
              <div key={step.step} className="flex gap-5 relative">
                {/* Step circle */}
                <div className={`w-12 h-12 rounded-full flex-shrink-0 flex items-center justify-center font-bold text-sm z-10 shadow-md ${
                  i === 0 ? "bg-indigo-600 text-white" :
                  i === 1 ? "bg-purple-600 text-white" :
                  i === 2 ? "bg-pink-500 text-white" : "bg-amber-500 text-white"
                }`}>
                  {step.step}
                </div>

                {/* Content card */}
                <div className="flex-1 bg-white rounded-xl border border-gray-200 p-4 hover:shadow-md transition-shadow">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <h3 className="font-semibold text-gray-900">{step.phase}</h3>
                        <span className="text-xs text-gray-400 flex items-center gap-1">
                          <Clock size={11} />{step.timeline}
                        </span>
                      </div>
                      <p className="text-sm text-gray-600">{step.action}</p>
                    </div>
                  </div>
                  <div className="mt-2 flex items-center gap-1.5 text-xs text-green-700 bg-green-50 rounded-lg px-2.5 py-1.5 w-fit">
                    <CheckCircle size={11} />
                    Milestone: {step.milestone}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Missing skills */}
      <div>
        <h2 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
          <AlertCircle size={18} className="text-red-500" />
          Skills Gap Analysis
        </h2>
        <div className="space-y-3">
          {(plan.missing_skills || []).map((item) => {
            const imp = IMPORTANCE_STYLES[item.importance] || IMPORTANCE_STYLES.Low;
            return (
              <div key={item.skill} className="bg-white rounded-xl border border-gray-200 p-4 flex items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  <div className="w-2 h-2 rounded-full bg-red-400 flex-shrink-0" />
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="font-medium text-gray-800">{item.skill}</p>
                      <span className={`text-xs px-2 py-0.5 rounded-full ${imp.color}`}>{imp.label}</span>
                    </div>
                    <p className="text-xs text-gray-400 mt-0.5">{item.platform} · {item.course}</p>
                  </div>
                </div>
                {item.url && (
                  <a
                    href={item.url} target="_blank" rel="noopener noreferrer"
                    className="flex items-center gap-1 text-xs text-indigo-600 hover:underline flex-shrink-0"
                  >
                    Learn <ExternalLink size={11} />
                  </a>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Learning resources */}
      <div>
        <h2 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
          <BookOpen size={18} className="text-indigo-600" />
          Curated Learning Resources
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {(plan.learning_resources || []).map((res, i) => (
            <a
              key={i}
              href={res.url} target="_blank" rel="noopener noreferrer"
              className="group bg-white rounded-xl border border-gray-200 p-4 hover:shadow-md hover:border-indigo-200 transition-all"
            >
              <div className="flex items-start gap-3">
                <div className={`w-10 h-10 rounded-lg bg-gradient-to-br ${PLATFORM_COLORS[res.platform] || "from-gray-400 to-gray-500"} flex items-center justify-center text-white text-xs font-bold flex-shrink-0`}>
                  {res.platform[0]}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-gray-800 text-sm truncate">{res.title}</p>
                  <p className="text-xs text-gray-400">{res.platform} · {res.skill}</p>
                </div>
                <ExternalLink size={13} className="text-gray-300 group-hover:text-indigo-500 transition-colors flex-shrink-0 mt-0.5" />
              </div>
            </a>
          ))}
        </div>
      </div>

      {/* Top job matches quick view */}
      <div className="bg-gray-50 rounded-xl border border-gray-200 p-5">
        <h2 className="font-semibold text-gray-900 mb-3">Your Top Job Matches</h2>
        <div className="space-y-2">
          {(plan.top_job_matches || []).map((job, i) => (
            <div key={i} className="flex items-center justify-between p-3 bg-white rounded-lg border border-gray-200">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-400 to-purple-500 text-white text-xs font-bold flex items-center justify-center">
                  {job.company?.[0]}
                </div>
                <div>
                  <p className="text-sm font-medium text-gray-800">{job.title}</p>
                  <p className="text-xs text-gray-400">{job.company}</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-bold text-green-600">{Math.round((job.match_score || 0) * 100)}%</span>
                <ArrowRight size={14} className="text-gray-400" />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
