import React, { useState, useRef, useEffect, useCallback } from "react";
import Webcam from "react-webcam";
import {
  LineChart, Line, XAxis, YAxis, ResponsiveContainer, CartesianGrid, Tooltip,
} from "recharts";
import { SectionHeader, ScoreRing, AlertBanner } from "../components/shared/UIComponents";
import { Camera, Activity, Smile, Eye, MessageSquare, PlayCircle, StopCircle, Loader } from "lucide-react";
import { engagementApi } from "../services/api";
import toast from "react-hot-toast";

export default function EngagementPage() {
  const webcamRef = useRef(null);
  const [sessionActive, setSessionActive] = useState(false);
  const [scores, setScores] = useState({ emotion: 0, attention: 0, overall: 0, quiz: 50, participation: 50 });
  const [timeline, setTimeline] = useState([]);
  const [emotions, setEmotions] = useState({});
  const [alert, setAlert] = useState(null);
  const [quizText, setQuizText] = useState("");
  const [nlpResult, setNlpResult] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const intervalRef = useRef(null);
  const frameCount = useRef(0);

  // Frame analysis loop
  const analyzeFrame = useCallback(async () => {
    if (!webcamRef.current) return;
    const screenshot = webcamRef.current.getScreenshot();
    if (!screenshot) return;

    frameCount.current += 1;
    setAnalyzing(true);

    try {
      const res = await engagementApi.analyzeFrame({
        image_base64: screenshot,
        current_quiz_score: scores.quiz,
        current_participation_score: scores.participation,
      });
      const data = res.data;

      setScores(prev => ({
        ...prev,
        emotion: data.emotion_score,
        attention: data.attention_score,
        overall: data.overall_score,
      }));
      setEmotions(data.dominant_emotions || {});

      if (data.is_low_engagement && data.alert_reason) {
        setAlert(data.alert_reason);
      } else if (scores.overall > 50) {
        setAlert(null);
      }

      setTimeline(prev => [...prev.slice(-19), {
        t: frameCount.current * 5,
        overall: Math.round(data.overall_score),
        attention: Math.round(data.attention_score),
      }]);

    } catch (err) {
      // Simulate in demo mode
      const simEmotion = Math.max(0, Math.min(100, scores.emotion + (Math.random() - 0.4) * 15));
      const simAttention = Math.max(0, Math.min(100, scores.attention + (Math.random() - 0.5) * 12));
      const simOverall = (simEmotion * 0.2 + simAttention * 0.25 + scores.quiz * 0.3 + scores.participation * 0.25);

      setScores(prev => ({ ...prev, emotion: Math.round(simEmotion), attention: Math.round(simAttention), overall: Math.round(simOverall) }));
      setTimeline(prev => [...prev.slice(-19), {
        t: frameCount.current * 5,
        overall: Math.round(simOverall),
        attention: Math.round(simAttention),
      }]);
      if (simOverall < 35) setAlert("⚠️ Your engagement is dropping — stay focused!");
      else setAlert(null);
    } finally {
      setAnalyzing(false);
    }
  }, [scores]);

  // Start/stop session
  const toggleSession = () => {
    if (sessionActive) {
      clearInterval(intervalRef.current);
      setSessionActive(false);
      toast.success(`Session ended. Overall score: ${scores.overall}/100`);
    } else {
      setTimeline([]);
      frameCount.current = 0;
      setSessionActive(true);
      intervalRef.current = setInterval(analyzeFrame, 5000);
      toast.success("Engagement tracking started!");
    }
  };

  useEffect(() => () => clearInterval(intervalRef.current), []);

  // Submit quiz answer for NLP analysis
  const handleQuizSubmit = async () => {
    if (!quizText.trim()) return;
    try {
      const res = await engagementApi.submitQuiz({
        question_text: "Explain the concept from today's class",
        response_text: quizText,
      });
      setNlpResult(res.data);
      setScores(prev => ({ ...prev, quiz: res.data.clarity_score || 50 }));
      toast.success("Answer analyzed!");
    } catch {
      // Demo NLP result
      const demoResult = {
        clarity_score: Math.round(30 + quizText.split(" ").length * 2.5 + Math.random() * 20),
        sentiment: quizText.length > 50 ? "positive" : "neutral",
        feedback: quizText.length > 30 ? "Good explanation! Clear conceptual understanding." : "Try to elaborate more in your response.",
      };
      setNlpResult(demoResult);
      setScores(prev => ({ ...prev, quiz: demoResult.clarity_score }));
      toast.success("Answer analyzed (demo)!");
    }
    setQuizText("");
  };

  const getScoreColor = (s) => s >= 70 ? "text-green-600" : s >= 40 ? "text-amber-600" : "text-red-500";

  // Dominant emotion
  const topEmotion = Object.entries(emotions).sort((a, b) => b[1] - a[1])[0];
  const EMOTION_EMOJI = { happy: "😊", neutral: "😐", sad: "😔", angry: "😠", fear: "😨", surprise: "😲", disgust: "🤢" };

  return (
    <div className="max-w-5xl mx-auto space-y-6 animate-fade-in">
      <SectionHeader
        title="Engagement Tracker"
        subtitle="Real-time emotion, attention, and NLP analysis"
        action={
          <button
            onClick={toggleSession}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
              sessionActive ? "bg-red-600 text-white hover:bg-red-700" : "bg-green-600 text-white hover:bg-green-700"
            }`}
          >
            {sessionActive ? <StopCircle size={16} /> : <PlayCircle size={16} />}
            {sessionActive ? "End Session" : "Start Session"}
          </button>
        }
      />

      {alert && <AlertBanner message={alert} type="danger" onClose={() => setAlert(null)} />}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Webcam */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-900 mb-3 flex items-center gap-2">
            <Camera size={17} className="text-indigo-600" />
            Live Feed
          </h2>
          <div className="relative bg-gray-950 rounded-xl overflow-hidden aspect-video mb-4">
            <Webcam
              ref={webcamRef}
              audio={false}
              screenshotFormat="image/jpeg"
              videoConstraints={{ width: 640, height: 360, facingMode: "user" }}
              className="w-full h-full object-cover"
            />
            {sessionActive && (
              <div className="absolute top-3 right-3 flex items-center gap-1.5 bg-black/60 rounded-full px-2.5 py-1">
                {analyzing
                  ? <Loader size={10} className="text-white animate-spin" />
                  : <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse" />}
                <span className="text-white text-xs">{analyzing ? "Analyzing" : "Tracking"}</span>
              </div>
            )}
            {!sessionActive && (
              <div className="absolute inset-0 flex items-center justify-center bg-black/40">
                <p className="text-white text-sm opacity-70">Press "Start Session" to begin</p>
              </div>
            )}
          </div>

          {/* Emotion display */}
          {topEmotion && (
            <div className="p-3 bg-gray-50 rounded-lg flex items-center justify-between">
              <div>
                <p className="text-xs text-gray-400">Dominant Emotion</p>
                <p className="text-sm font-semibold text-gray-800 capitalize flex items-center gap-1.5">
                  {EMOTION_EMOJI[topEmotion[0]] || "😐"} {topEmotion[0]}
                </p>
              </div>
              <p className="text-xl font-bold text-gray-300">{Math.round(topEmotion[1] * 100)}%</p>
            </div>
          )}
        </div>

        {/* Score rings */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Activity size={17} className="text-indigo-600" />
            Live Scores
          </h2>

          <div className="flex justify-around mb-6">
            <ScoreRing score={scores.overall}   label="Overall"   size={90} />
            <ScoreRing score={scores.emotion}   label="Emotion"   size={72} strokeWidth={7} />
            <ScoreRing score={scores.attention} label="Attention" size={72} strokeWidth={7} />
            <ScoreRing score={scores.quiz}      label="Quiz"      size={72} strokeWidth={7} />
          </div>

          {/* Breakdown bars */}
          <div className="space-y-3">
            {[
              { label: "Emotion",      score: scores.emotion,      icon: Smile,          weight: "20%" },
              { label: "Attention",    score: scores.attention,    icon: Eye,            weight: "25%" },
              { label: "Quiz Score",   score: scores.quiz,         icon: MessageSquare,  weight: "30%" },
              { label: "Participation",score: scores.participation,icon: Activity,       weight: "15%" },
            ].map(({ label, score, icon: Icon, weight }) => (
              <div key={label}>
                <div className="flex items-center justify-between mb-1">
                  <span className="flex items-center gap-1.5 text-xs text-gray-600"><Icon size={12} />{label}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-gray-400">{weight}</span>
                    <span className={`text-xs font-bold ${getScoreColor(score)}`}>{Math.round(score)}</span>
                  </div>
                </div>
                <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-700 ${
                      score >= 70 ? "bg-green-500" : score >= 40 ? "bg-amber-400" : "bg-red-400"
                    }`}
                    style={{ width: `${score}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Timeline chart */}
      {timeline.length > 0 && (
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-900 mb-4">Session Timeline</h2>
          <ResponsiveContainer width="100%" height={160}>
            <LineChart data={timeline}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="t" tick={{ fontSize: 10 }} tickFormatter={v => `${v}s`} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="overall" stroke="#6366f1" strokeWidth={2.5} dot={false} name="Overall" />
              <Line type="monotone" dataKey="attention" stroke="#22c55e" strokeWidth={1.5} dot={false} name="Attention" strokeDasharray="4 2" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Quiz NLP panel */}
      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <h2 className="font-semibold text-gray-900 mb-3 flex items-center gap-2">
          <MessageSquare size={17} className="text-indigo-600" />
          BERT Quiz Analysis
        </h2>
        <p className="text-xs text-gray-400 mb-3">Type your answer to a quiz question. BERT will analyze conceptual clarity and sentiment.</p>

        <div className="flex gap-2">
          <textarea
            value={quizText}
            onChange={e => setQuizText(e.target.value)}
            placeholder="Type your answer here..."
            rows={3}
            className="flex-1 text-sm border border-gray-200 rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-none"
          />
          <button
            onClick={handleQuizSubmit}
            disabled={!quizText.trim()}
            className="px-4 py-2 bg-indigo-600 text-white text-sm font-medium rounded-lg hover:bg-indigo-700 disabled:opacity-40 self-end transition-colors"
          >
            Analyze
          </button>
        </div>

        {nlpResult && (
          <div className={`mt-4 p-4 rounded-xl border ${
            nlpResult.clarity_score >= 70 ? "bg-green-50 border-green-200" :
            nlpResult.clarity_score >= 40 ? "bg-amber-50 border-amber-200" : "bg-red-50 border-red-200"
          }`}>
            <div className="flex items-start justify-between mb-2">
              <div>
                <p className="text-sm font-semibold text-gray-800">Clarity Score: {Math.round(nlpResult.clarity_score)}/100</p>
                <p className="text-xs text-gray-500 mt-0.5">Sentiment: <span className="capitalize font-medium">{nlpResult.sentiment}</span></p>
              </div>
              <ScoreRing score={nlpResult.clarity_score} size={52} strokeWidth={6} />
            </div>
            <p className="text-sm text-gray-600 italic">"{nlpResult.feedback}"</p>
          </div>
        )}
      </div>
    </div>
  );
}
