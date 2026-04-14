import React, { useState } from "react";
import { Outlet, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../../contexts/AuthContext";
import {
  LayoutDashboard, Users, BookOpen, Brain, Briefcase, MapPin,
  Camera, BarChart2, Settings, LogOut, Menu, X, Bell, ChevronRight,
} from "lucide-react";

const NAV_BY_ROLE = {
  student: [
    { to: "/student/dashboard", icon: LayoutDashboard, label: "Dashboard" },
    { to: "/student/attendance", icon: Camera, label: "Attendance" },
    { to: "/student/engagement", icon: BarChart2, label: "Engagement" },
    { to: "/student/skills", icon: Brain, label: "My Skills" },
    { to: "/student/jobs", icon: Briefcase, label: "Job Board" },
    { to: "/student/career-plan", icon: MapPin, label: "Career Plan" },
  ],
  teacher: [
    { to: "/teacher/dashboard", icon: LayoutDashboard, label: "Dashboard" },
    { to: "/teacher/attendance", icon: Camera, label: "Attendance" },
    { to: "/teacher/engagement", icon: BarChart2, label: "Live Engagement" },
  ],
  admin: [
    { to: "/admin/dashboard", icon: LayoutDashboard, label: "Overview" },
    { to: "/admin/users", icon: Users, label: "Users" },
    { to: "/admin/courses", icon: BookOpen, label: "Courses" },
    { to: "/admin/reports", icon: BarChart2, label: "Reports" },
  ],
};

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navItems = NAV_BY_ROLE[user?.role] || [];

  const handleLogout = () => { logout(); navigate("/login"); };

  const Sidebar = ({ mobile = false }) => (
    <aside className={`
      flex flex-col bg-gray-950 text-gray-100 h-full
      ${mobile ? "w-72 p-4" : "w-64 p-4 hidden lg:flex"}
    `}>
      {/* Logo */}
      <div className="flex items-center gap-3 px-2 py-4 mb-6">
        <div className="w-9 h-9 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl flex items-center justify-center">
          <Brain size={18} className="text-white" />
        </div>
        <div>
          <p className="font-display font-bold text-sm leading-tight">AI EduCareer</p>
          <p className="text-xs text-gray-500">Nexus Platform</p>
        </div>
      </div>

      {/* Role badge */}
      <div className="mx-2 mb-6 px-3 py-2 bg-gray-800 rounded-lg">
        <p className="text-xs text-gray-400">Logged in as</p>
        <p className="text-sm font-medium text-indigo-400 capitalize">{user?.role}</p>
        <p className="text-xs text-gray-500 truncate">{user?.name}</p>
      </div>

      {/* Nav links */}
      <nav className="flex-1 space-y-1">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            onClick={() => mobile && setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all ${
                isActive
                  ? "bg-indigo-600 text-white font-medium"
                  : "text-gray-400 hover:bg-gray-800 hover:text-gray-100"
              }`
            }
          >
            <Icon size={17} />
            {label}
            <ChevronRight size={14} className="ml-auto opacity-40" />
          </NavLink>
        ))}
      </nav>

      {/* Logout */}
      <button
        onClick={handleLogout}
        className="flex items-center gap-3 px-3 py-2.5 mt-4 rounded-lg text-sm text-red-400 hover:bg-red-950 hover:text-red-300 transition-all"
      >
        <LogOut size={17} />
        Sign out
      </button>
    </aside>
  );

  return (
    <div className="flex h-screen bg-gray-50 overflow-hidden">
      {/* Desktop sidebar */}
      <Sidebar />

      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="flex-1 bg-black/50" onClick={() => setSidebarOpen(false)} />
          <Sidebar mobile />
        </div>
      )}

      {/* Main content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top bar */}
        <header className="h-14 bg-white border-b border-gray-200 flex items-center justify-between px-4 lg:px-6">
          <button
            className="lg:hidden p-2 rounded-lg hover:bg-gray-100"
            onClick={() => setSidebarOpen(true)}
          >
            <Menu size={20} />
          </button>

          <div className="hidden lg:block">
            <p className="text-sm font-medium text-gray-900">{user?.name}</p>
          </div>

          <div className="flex items-center gap-3 ml-auto">
            <button className="relative p-2 rounded-lg hover:bg-gray-100">
              <Bell size={18} className="text-gray-600" />
              <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-red-500 rounded-full" />
            </button>
            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-indigo-400 to-purple-500 flex items-center justify-center text-white text-xs font-bold">
              {user?.name?.[0] || "U"}
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto p-4 lg:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
