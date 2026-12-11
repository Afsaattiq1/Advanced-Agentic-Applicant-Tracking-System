import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowRight,
  Bot,
  ChevronLeft,
  ChevronRight,
  FileText,
  GitBranch,
  Layers,
  Pause,
  Play,
  Quote,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { useAppStore } from "../store/useAppStore";
import { Button } from "../components/ui/Button";
import { Badge, Card } from "../components/ui/Card";
import { ThemeToggle } from "../components/ui/ThemeToggle";

interface CarouselSlide {
  id: string;
  step: string;
  title: string;
  subtitle: string;
  highlights: string[];
  image: string;
  icon: React.ReactNode;
}

const SLIDES: CarouselSlide[] = [
  {
    id: "ingestion",
    step: "Stage 01 · Document Intelligence",
    title: "PDF, DOCX & Scanned OCR with Exact Provenance",
    subtitle:
      "Every uploaded resume is validated by magic bytes, parsed into structured sections, normalized against an ESCO/custom skill taxonomy, and anchored to exact page & character offsets.",
    highlights: ["PyMuPDF + python-docx + Tesseract OCR", "Confidence & conflict warnings", "ESCO skill normalization"],
    image: "/images/slide-ingestion.jpg",
    icon: <FileText className="w-4 h-4" />,
  },
  {
    id: "retrieval",
    step: "Stage 02 · Broad Hybrid Retrieval",
    title: "BM25 + Dense Embeddings + Reciprocal Rank Fusion",
    subtitle:
      "Combines exact keyword matching (BM25) with semantic vector search (BGE-M3) via Reciprocal Rank Fusion (RRF), then reranks the bounded top-50 shortlist with a cross-encoder.",
    highlights: ["Okapi BM25 sparse baseline", "BGE-M3 1024-d dense vectors", "Cross-encoder reranking"],
    image: "/images/slide-retrieval.jpg",
    icon: <Layers className="w-4 h-4" />,
  },
  {
    id: "explain",
    step: "Stage 03 · Evidence-First Explainability",
    title: "Decomposed Scores Linked to Resume Spans",
    subtitle:
      "Every candidate score is broken down by weighted criteria (Skill, Experience, Education, Semantic, Must-Have). Every claim resolves to a stored resume quote—no hallucinations.",
    highlights: ["Inspectable subscores & weights", "Explicit must-have gaps", "Click-to-view source page"],
    image: "/images/slide-explain.jpg",
    icon: <Quote className="w-4 h-4" />,
  },
  {
    id: "agents",
    step: "Stage 04 · Agentic Control & Human Gate",
    title: "6-Agent State Machine + Authenticated Human Approval",
    subtitle:
      "Six specialised agents coordinate through an explicit state machine with checkpoints, retry caps, and sanitized traces. Consequential hiring decisions always remain human-approved.",
    highlights: ["Checkpoints & bounded retries", "Model Registry & Cards", "Zero automatic rejections"],
    image: "/images/slide-agents.jpg",
    icon: <ShieldCheck className="w-4 h-4" />,
  },
];

export const WelcomePage: React.FC = () => {
  const navigate = useNavigate();
  const { accessToken, user } = useAppStore();
  const isLoggedIn = Boolean(accessToken && user);

  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (paused) return;
    const timer = setInterval(() => {
      setIndex((i) => (i + 1) % SLIDES.length);
    }, 3800);
    return () => clearInterval(timer);
  }, [paused, index]);

  const current = SLIDES[index];

  const prev = () => setIndex((i) => (i - 1 + SLIDES.length) % SLIDES.length);
  const next = () => setIndex((i) => (i + 1) % SLIDES.length);

  return (
    <div className="min-h-screen flex flex-col bg-bg text-text">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-border bg-surface/80 backdrop-blur-md">
        <div className="max-w-[1440px] mx-auto px-4 lg:px-8 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl primary-gradient flex items-center justify-center text-white shadow-sm">
              <Sparkles className="w-4 h-4" />
            </div>
            <div className="leading-tight">
              <span className="font-display font-bold text-base tracking-tight block">
                Indigo ATS
              </span>
              <span className="text-[11px] text-text-muted">
                Advanced Agentic Recruiting
              </span>
            </div>
          </Link>

          <div className="flex items-center gap-3">
            <ThemeToggle />
            {isLoggedIn ? (
              <Button
                size="sm"
                onClick={() => navigate("/dashboard")}
                icon={<ArrowRight className="w-4 h-4" />}
              >
                Open Dashboard
              </Button>
            ) : (
              <>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => navigate("/login")}
                >
                  Sign In
                </Button>
                <Button
                  size="sm"
                  onClick={() => navigate("/login")}
                  icon={<ArrowRight className="w-4 h-4" />}
                >
                  Start Workspace
                </Button>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-[1440px] w-full mx-auto px-4 lg:px-8 py-10 space-y-12">
        {/* Hero Intro */}
        <section className="text-center max-w-3xl mx-auto space-y-5">
          <Badge variant="primary" icon={<GitBranch className="w-3.5 h-3.5" />}>
            Hybrid IR + 6-Agent State Machine + Human-in-the-Loop
          </Badge>
          <h1 className="font-display text-4xl sm:text-5xl font-extrabold tracking-tight leading-[1.12]">
            Retrieve broadly. Rank carefully.{" "}
            <span className="bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">
              Explain with evidence.
            </span>
          </h1>
          <p className="text-base sm:text-lg text-text-muted leading-relaxed">
            Indigo ATS is an explainable, offline-capable Agentic Applicant Tracking System. A candidate ranking is a recommendation, never a verdict—every claim links back to a resume page, every model is visible, and consequential decisions remain human-approved.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
            <Button
              size="lg"
              onClick={() => navigate(isLoggedIn ? "/dashboard" : "/login")}
              icon={<ArrowRight className="w-4 h-4" />}
            >
              {isLoggedIn ? "Go to Recruiter Dashboard" : "Enter Workspace"}
            </Button>
            {!isLoggedIn && (
              <Button
                size="lg"
                variant="secondary"
                onClick={() => navigate("/register")}
              >
                Create Recruiter Account
              </Button>
            )}
          </div>
        </section>

        {/* Interactive Main Working Carousel */}
        <section
          aria-label="How Indigo ATS works"
          className="card-surface p-4 sm:p-6 lg:p-8 overflow-hidden"
        >
          <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
            <div>
              <h2 className="font-display text-lg font-bold">
                How Our Agentic Pipeline Works
              </h2>
              <p className="text-xs text-text-muted">
                Explore the 4 core stages from resume ingestion to human-approved decisions.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setPaused((p) => !p)}
                aria-label={paused ? "Play carousel" : "Pause carousel"}
                className="inline-flex h-8 w-8 items-center justify-center rounded-[8px] border border-border bg-surface-2 text-text-muted hover:text-text"
              >
                {paused ? <Play className="w-3.5 h-3.5" /> : <Pause className="w-3.5 h-3.5" />}
              </button>
              <button
                type="button"
                onClick={prev}
                aria-label="Previous slide"
                className="inline-flex h-8 w-8 items-center justify-center rounded-[8px] border border-border bg-surface-2 text-text-muted hover:text-text"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={next}
                aria-label="Next slide"
                className="inline-flex h-8 w-8 items-center justify-center rounded-[8px] border border-border bg-surface-2 text-text-muted hover:text-text"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="grid lg:grid-cols-12 gap-6 items-center">
            {/* Image Showcase */}
            <div className="lg:col-span-7 relative aspect-video rounded-xl overflow-hidden border border-border bg-[#0A0E1A]">
              <AnimatePresence mode="wait">
                <motion.img
                  key={current.id}
                  src={current.image}
                  alt={current.title}
                  initial={{ opacity: 0, scale: 0.98 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 1.02 }}
                  transition={{ duration: 0.3 }}
                  className="w-full h-full object-cover"
                />
              </AnimatePresence>
              <div className="absolute bottom-3 left-3">
                <Badge variant="accent" icon={current.icon} className="backdrop-blur-md bg-surface/85">
                  {current.step}
                </Badge>
              </div>
              {!paused && (
                <div className="absolute bottom-0 left-0 right-0 h-1 bg-white/15">
                  <motion.div
                    key={current.id}
                    initial={{ width: "0%" }}
                    animate={{ width: "100%" }}
                    transition={{ duration: 3.2, ease: "linear" }}
                    className="h-full primary-gradient"
                  />
                </div>
              )}
            </div>

            {/* Slide Details */}
            <div className="lg:col-span-5 space-y-5">
              <AnimatePresence mode="wait">
                <motion.div
                  key={current.id}
                  initial={{ opacity: 0, x: 10 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: -10 }}
                  transition={{ duration: 0.25 }}
                  className="space-y-4"
                >
                  <span className="font-mono text-xs font-semibold text-primary">
                    {current.step}
                  </span>
                  <h3 className="font-display text-2xl font-bold leading-snug">
                    {current.title}
                  </h3>
                  <p className="text-sm text-text-muted leading-relaxed">
                    {current.subtitle}
                  </p>
                  <ul className="space-y-2 pt-1">
                    {current.highlights.map((h) => (
                      <li key={h} className="flex items-center gap-2 text-xs font-medium">
                        <span className="h-2 w-2 rounded-full bg-accent" />
                        <span>{h}</span>
                      </li>
                    ))}
                  </ul>
                </motion.div>
              </AnimatePresence>

              {/* Step Dots / Tabs */}
              <div className="grid grid-cols-4 gap-2 pt-3 border-t border-border">
                {SLIDES.map((s, idx) => (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => setIndex(idx)}
                    className={`text-left p-2 rounded-[8px] border transition-colors ${
                      idx === index
                        ? "border-primary bg-primary/10 text-primary"
                        : "border-border bg-surface-2/60 text-text-muted hover:text-text"
                    }`}
                  >
                    <span className="font-mono text-[10px] block">0{idx + 1}</span>
                    <span className="text-[11px] font-semibold truncate block">
                      {s.id === "ingestion"
                        ? "Ingest"
                        : s.id === "retrieval"
                        ? "Retrieve"
                        : s.id === "explain"
                        ? "Explain"
                        : "Approve"}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* Key Guarantees Grid */}
        <section className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="space-y-2">
            <FileText className="w-5 h-5 text-primary" />
            <h3 className="font-display font-semibold text-sm">Evidence-Backed Claims</h3>
            <p className="text-xs text-text-muted">
              Every extracted skill or experience quote links back to the exact resume page and character offsets.
            </p>
          </Card>
          <Card className="space-y-2">
            <Layers className="w-5 h-5 text-accent" />
            <h3 className="font-display font-semibold text-sm">Measurable Hybrid IR</h3>
            <p className="text-xs text-text-muted">
              Compare BM25, Dense BGE-M3, RRF Fusion, and Cross-Encoder Reranking stage-by-stage.
            </p>
          </Card>
          <Card className="space-y-2">
            <Bot className="w-5 h-5 text-primary" />
            <h3 className="font-display font-semibold text-sm">Controlled 6-Agent Graph</h3>
            <p className="text-xs text-text-muted">
              Explicit state machine with checkpoints, bounded retry caps, allowlisted tools, and sanitized traces.
            </p>
          </Card>
          <Card className="space-y-2">
            <ShieldCheck className="w-5 h-5 text-success" />
            <h3 className="font-display font-semibold text-sm">Human-Only Decisions</h3>
            <p className="text-xs text-text-muted">
              No automatic rejections or offers. Authenticated approvers review evidence before recording decisions.
            </p>
          </Card>
        </section>
      </main>

      <footer className="border-t border-border bg-surface/60 px-4 lg:px-8 py-4 text-center text-xs text-text-muted">
        Indigo ATS · Offline-capable Semester Project · Every ranking is a recommendation, not a hiring decision.
      </footer>
    </div>
  );
};
