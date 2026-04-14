import React, { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { useAuth } from "../contexts/AuthContext";
import { jobsApi } from "../services/api";
import { SectionHeader, Badge, StatCard } from "../components/shared/UIComponents";
import {
  Briefcase, MapPin, DollarSign, Search, Filter, ExternalLink,
  CheckCircle, XCircle, ChevronDown, ChevronUp, Star, Loader,
} from "lucide-react";
import toast from "react-hot-toast";

const MOCK_JOBS = [
  { id: "1", title: "Data Scientist",        company: "TechCorp Analytics",  location: "San Francisco, CA",  job_type: "full_time",  match_score: 0.87, salary_min: 95000, salary_max: 145000, required_skills: ["Python","ML","SQL","TensorFlow"], matched_skills: ["Python","ML","SQL"], missing_skills: ["TensorFlow","Spark"],  description: "Build and deploy ML models at scale." },
  { id: "2", title: "ML Engineer",           company: "AI Startup Labs",     location: "Remote",             job_type: "full_time",  match_score: 0.81, salary_min: 110000,salary_max: 160000, required_skills: ["Python","PyTorch","Docker"],      matched_skills: ["Python","PyTorch"],   missing_skills: ["Docker","Kubernetes"],description: "End-to-end ML pipeline engineering." },
  { id: "3", title: "Data Analyst Intern",   company: "FinTech Solutions",   location: "Chicago, IL",        job_type: "internship", match_score: 0.76, salary_min: 18,    salary_max: 25,    required_skills: ["SQL","Excel","Python"],           matched_skills: ["SQL","Python"],       missing_skills: ["Tableau","Power BI"], description: "Analyze financial data and build dashboards." },
  { id: "4", title: "Backend Developer",     company: "CloudSystems Inc",    location: "Austin, TX",         job_type: "full_time",  match_score: 0.69, salary_min: 85000, salary_max: 130000, required_skills: ["Python","FastAPI","PostgreSQL"],  matched_skills: ["Python"],             missing_skills: ["FastAPI","Docker"],   description: "Design scalable REST APIs." },
  { id: "5", title: "Software Eng Intern",   company: "FAANG Corp",          location: "Menlo Park, CA",     job_type: "internship", match_score: 0.65, salary_min: 45,    salary_max: 60,    required_skills: ["Python","Algorithms","Git"],     matched_skills: ["Python","Git"],       missing_skills: ["System Design"],     description: "Ship production features." },
  { id: "6", title: "AI Research Engineer",  company: "DeepMind Labs",       location: "Boston, MA",         job_type: "full_time",  match_score: 0.58, salary_min: 120000,salary_max: 180000, required_skills: ["Deep Learning","PyTorch","Math"],matched_skills: ["PyTorch"],            missing_skills: ["Deep Learning","Math","Research"],description: "Cutting-edge AI research." },
];

const JOB_TYPE_LABELS = { full_time: "Full-time", internship: "Internship", part_time: "Part-time" };
const JOB_TYPE_COLORS = { full_time: "indigo", internship: "green", part_time: "amber" };

function JobCard({ job, onApply }) {
  const [expanded, setExpanded] = useState(false);
  const matchPct = Math.round((job.match_score || 0) * 100);
  const matchColor = matchPct >= 80 ? "text-green-600" : matchPct >= 60 ? "text-amber-600" : "text-red-500";

  return (
    <div className={`bg-white rounded-xl border transition-all duration-200 ${
      matchPct >= 80 ? "border-green-200 shadow-sm" : "border-gray-200"
    }`}>
      <div className="p-5">
        {/* Header */}
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-indigo-400 to-purple-500 flex items-center justify-center text-white font-bold text-sm flex-shrink-0">
              {job.company[0]}
            </div>
            <div>
              <h3 className="font-semibold text-gray-900">{job.title}</h3>
              <p className="text-sm text-gray-500">{job.company}</p>
              <div className="flex flex-wrap items-center gap-2 mt-1.5">
                <span className="flex items-center gap-1 text-xs text-gray-400"><MapPin size={11} />{job.location}</span>
                <Badge color={JOB_TYPE_COLORS[job.job_type] || "gray"}>{JOB_TYPE_LABELS[job.job_type] || job.job_type}</Badge>
                {job.salary_min && (
                  <span className="flex items-center gap-1 text-xs text-gray-400">
                    <DollarSign size={11} />
                    {job.salary_min > 100 ? `$${(job.salary_min/1000).toFixed(0)}k–$${(job.salary_max/1000).toFixed(0)}k` : `$${job.salary_min}–$${job.salary_max}/hr`}
                  </span>
                )}
              </div>
            </div>
          </div>

          {/* Match score */}
          <div className="text-center flex-shrink-0">
            <p className={`text-2xl font-bold font-display ${matchColor}`}>{matchPct}%</p>
            <p className="text-xs text-gray-400">match</p>
            {matchPct >= 80 && <Star size={12} className="text-yellow-400 mx-auto mt-0.5 fill-current" />}
          </div>
        </div>

        {/* Skill pills */}
        <div className="mt-3 flex flex-wrap gap-1.5">
          {(job.matched_skills || []).map(s => (
            <span key={s} className="inline-flex items-center gap-0.5 text-xs px-2 py-0.5 bg-green-50 text-green-700 rounded-full border border-green-200">
              <CheckCircle size={9} />{s}
            </span>
          ))}
          {(job.missing_skills || []).slice(0, 3).map(s => (
            <span key={s} className="inline-flex items-center gap-0.5 text-xs px-2 py-0.5 bg-red-50 text-red-600 rounded-full border border-red-200">
              <XCircle size={9} />{s}
            </span>
          ))}
        </div>

        {/* Expanded view */}
        {expanded && (
          <div className="mt-4 pt-4 border-t border-gray-100 space-y-3">
            <p className="text-sm text-gray-600">{job.description}</p>
            <div>
              <p className="text-xs font-medium text-gray-500 mb-1">All required skills:</p>
              <div className="flex flex-wrap gap-1">
                {(job.required_skills || []).map(s => (
                  <span key={s} className="text-xs px-2 py-0.5 bg-gray-100 text-gray-600 rounded-full">{s}</span>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Actions */}
        <div className="flex items-center gap-2 mt-4">
          <button
            onClick={() => onApply(job)}
            className="flex-1 py-2 bg-indigo-600 text-white text-sm font-medium rounded-lg hover:bg-indigo-700 transition-colors"
          >
            Apply Now
          </button>
          {job.apply_url && (
            <a href={job.apply_url} target="_blank" rel="noopener noreferrer"
              className="p-2 border border-gray-200 rounded-lg hover:bg-gray-50 text-gray-500 hover:text-gray-700 transition-colors">
              <ExternalLink size={15} />
            </a>
          )}
          <button onClick={() => setExpanded(!expanded)} className="p-2 border border-gray-200 rounded-lg hover:bg-gray-50 text-gray-500">
            {expanded ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function JobsPage() {
  const { user } = useAuth();
  const studentId = user?.profile_id;
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");

  const { data: recs = { matches: MOCK_JOBS }, isLoading } = useQuery({
    queryKey: ["job-recs", studentId],
    queryFn: () => jobsApi.getRecommendations(studentId).then(r => r.data),
    enabled: !!studentId,
    placeholderData: { matches: MOCK_JOBS },
  });

  const applyMutation = useMutation({
    mutationFn: (job) => jobsApi.apply(job.id),
    onSuccess: (_, job) => toast.success(`Applied to ${job.title} at ${job.company}!`),
    onError: () => toast("Application saved (demo mode)", { icon: "📝" }),
  });

  const jobs = (recs.matches || MOCK_JOBS)
    .filter(j => !search || j.title.toLowerCase().includes(search.toLowerCase()) || j.company.toLowerCase().includes(search.toLowerCase()))
    .filter(j => typeFilter === "all" || j.job_type === typeFilter);

  return (
    <div className="max-w-4xl mx-auto space-y-6 animate-fade-in">
      <SectionHeader
        title="Job Recommendations"
        subtitle="AI-matched roles based on your skill profile using content-based filtering"
      />

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4">
        <StatCard label="Total Matches"   value={(recs.matches || MOCK_JOBS).length} color="indigo" />
        <StatCard label="Strong Matches"  value={(recs.matches || MOCK_JOBS).filter(j => (j.match_score || 0) >= 0.8).length} unit="≥80%" color="green" />
        <StatCard label="Internships"     value={(recs.matches || MOCK_JOBS).filter(j => j.job_type === "internship").length}              color="amber" />
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3">
        <div className="flex-1 relative min-w-48">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
          <input
            type="text"
            placeholder="Search jobs or companies..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="w-full pl-9 pr-4 py-2 text-sm border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>
        <div className="flex bg-gray-100 rounded-lg p-1 gap-1">
          {[["all","All"],["full_time","Full-time"],["internship","Internship"]].map(([val, label]) => (
            <button
              key={val}
              onClick={() => setTypeFilter(val)}
              className={`px-3 py-1 rounded-md text-xs font-medium transition-all ${
                typeFilter === val ? "bg-white shadow text-gray-900" : "text-gray-500 hover:text-gray-700"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Jobs grid */}
      {isLoading ? (
        <div className="flex justify-center py-12"><Loader size={24} className="animate-spin text-indigo-600" /></div>
      ) : jobs.length === 0 ? (
        <div className="text-center py-12 text-gray-400">
          <Briefcase size={40} className="mx-auto mb-3 opacity-30" />
          <p>No matching jobs found</p>
        </div>
      ) : (
        <div className="space-y-4">
          {jobs.map(job => (
            <JobCard key={job.id || job.job_id} job={job} onApply={(j) => applyMutation.mutate(j)} />
          ))}
        </div>
      )}
    </div>
  );
}
