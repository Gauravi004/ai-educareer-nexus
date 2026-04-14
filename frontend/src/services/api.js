import axios from "axios";
import toast from "react-hot-toast";

const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000",
  timeout: 30000,
});

// Request interceptor: attach token
api.interceptors.request.use(config => {
  const token = localStorage.getItem("nexus_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Response interceptor: handle 401 globally
api.interceptors.response.use(
  res => res,
  err => {
    if (err.response?.status === 401) {
      localStorage.removeItem("nexus_token");
      window.location.href = "/login";
    } else if (err.response?.status >= 500) {
      toast.error("Server error. Please try again.");
    }
    return Promise.reject(err);
  }
);

export default api;

// ── API helper functions ────────────────────────────────────────────

export const attendanceApi = {
  markFace: (formData) => api.post("/api/v1/attendance/mark-face", formData),
  registerFace: (studentId, formData) => api.post(`/api/v1/attendance/register-face/${studentId}`, formData),
  getStats: (courseId) => api.get(`/api/v1/attendance/stats/${courseId}`),
};

export const engagementApi = {
  analyzeFrame: (data) => api.post("/api/v1/engagement/analyze-frame", data),
  submitQuiz: (data) => api.post("/api/v1/engagement/submit-quiz", data),
  endSession: (data) => api.post("/api/v1/engagement/session-end", data),
  getHeatmap: (courseId) => api.get(`/api/v1/engagement/heatmap/${courseId}`),
};

export const skillsApi = {
  getProfile: (studentId) => api.get(`/api/v1/skills/${studentId}`),
  generateProfile: (studentId) => api.post(`/api/v1/skills/generate/${studentId}`),
  getLeaderboard: (courseId) => api.get(`/api/v1/skills/leaderboard/${courseId}`),
};

export const jobsApi = {
  listJobs: (params) => api.get("/api/v1/jobs/", { params }),
  getRecommendations: (studentId) => api.get(`/api/v1/jobs/recommend/${studentId}`),
  getCareerPlan: (studentId) => api.get(`/api/v1/jobs/career-plan/${studentId}`),
  apply: (jobId) => api.post(`/api/v1/jobs/apply/${jobId}`),
};

export const studentApi = {
  getDashboard: (studentId) => api.get(`/api/v1/students/${studentId}/dashboard`),
};

export const adminApi = {
  getOverview: () => api.get("/api/v1/admin/overview"),
  triggerRetrain: () => api.post("/api/v1/admin/retrain-models"),
  seedJobs: () => api.post("/api/v1/jobs/admin/seed"),
};
