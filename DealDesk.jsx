import React, { useState, useMemo } from "react";
import {
  Search, Plus, X, Calendar, Phone, Mail, MapPin, AlertTriangle,
  CheckCircle2, Clock, TrendingUp, Users, FileText, ArrowRight,
  ChevronRight, Circle, LayoutGrid, Target, ClipboardList, BarChart3,
  Link2, Sunrise, Sun, Moon, Filter as FilterIcon
} from "lucide-react";

/* ---------------------------------- constants ---------------------------------- */

const STAGES = [
  { id: "new_lead", label: "New Lead" },
  { id: "contacted", label: "Contacted" },
  { id: "discovery", label: "Discovery" },
  { id: "financial_assessment", label: "Financial Assessment" },
  { id: "plan_in_progress", label: "Plan In Progress" },
  { id: "plan_presented", label: "Plan Presented" },
  { id: "decision_pending", label: "Decision Pending" },
  { id: "onboarding", label: "Onboarding" },
  { id: "active", label: "Active Relationship" },
  { id: "lost", label: "Lost / Not Proceeding" },
];
const STAGE_LABEL = Object.fromEntries(STAGES.map((s) => [s.id, s.label]));

const RELATIONSHIP_TYPES = [
  "Individual", "Family", "HUF", "Business", "Private Limited",
  "NRI", "Corporate", "Professional Referral", "Other",
];

const LEAD_SOURCES = [
  "Existing Client Referral", "Friend / Family", "LinkedIn", "Event",
  "Walk-in", "Corporate / Employee Relationship", "CA / Professional Referral",
  "Website", "Direct Enquiry", "Other",
];

const OWNERS = ["Rivika Shah", "Anjali Rao", "Karan Deshpande", "Neha Bhatt", "Founder Desk"];

const DOCUMENT_TEMPLATES = {
  Individual: ["PAN Card", "Aadhaar Card", "Address Proof", "Bank Statement", "Photograph", "Risk Profile Form"],
  Family: ["PAN Cards (all members)", "Aadhaar Cards", "Address Proof", "Family Declaration", "Bank Statements"],
  HUF: ["HUF PAN Card", "HUF Deed", "Karta Identity Proof", "Bank Statement", "Coparcener Details"],
  Business: ["Business PAN", "Registration Certificate", "Proprietorship / Partnership Proof", "Bank Statement", "Authorised Signatory ID"],
  "Private Limited": ["Certificate of Incorporation", "Company PAN", "MOA & AOA", "Board Resolution", "Director KYC", "Bank Statement"],
  NRI: ["Passport Copy", "Visa / Residence Permit", "Overseas Address Proof", "PIS Permission (if applicable)", "NRE/NRO Bank Statement"],
  Corporate: ["Company PAN", "Registration Certificate", "Authorised Signatory List", "Bank Statement"],
  "Professional Referral": [],
  Other: ["PAN Card", "Address Proof"],
};

const COLORS = {
  ink: "#1C1D1F",
  sub: "#717275",
  line: "#E6E7E7",
  paper: "#FFFFFF",
  wash: "#F6F6F5",
  red: "#D70E29",
  redWash: "#FBE7E9",
  amber: "#B8791D",
  amberWash: "#FBF1E1",
  sidebar: "#1C1D1F",
  sidebarSub: "#9A9B9E",
};

/* ---------------------------------- helpers ---------------------------------- */

const iso = (offsetDays) => {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  return d.toISOString().slice(0, 10);
};

const daysBetween = (dateStr) => {
  const then = new Date(dateStr + "T00:00:00");
  const now = new Date();
  now.setHours(0, 0, 0, 0);
  return Math.round((now - then) / 86400000);
};

const stageAgeStatus = (days) => {
  if (days <= 4) return { label: "Fresh", tone: "fresh" };
  if (days <= 10) return { label: "Aging", tone: "aging" };
  return { label: "Stale", tone: "stale" };
};

const toneColor = (tone) =>
  tone === "stale" ? COLORS.red : tone === "aging" ? COLORS.amber : COLORS.sub;

const toneBg = (tone) =>
  tone === "stale" ? COLORS.redWash : tone === "aging" ? COLORS.amberWash : COLORS.wash;

const formatValue = (v) => {
  if (!v) return null;
  if (v >= 10000000) {
    const cr = v / 10000000;
    return `₹${cr % 1 === 0 ? cr.toFixed(0) : cr.toFixed(2)} Cr`;
  }
  if (v >= 100000) {
    const l = v / 100000;
    return `₹${l % 1 === 0 ? l.toFixed(0) : l.toFixed(1)} L`;
  }
  return `₹${v.toLocaleString("en-IN")}`;
};

const buildDocs = (type, pendingCount = 0) => {
  const template = DOCUMENT_TEMPLATES[type] || [];
  return template.map((name, i) => ({
    name,
    status: i >= template.length - pendingCount ? "Pending" : "Received",
  }));
};

const computeHealth = (rel) => {
  if (rel.stage === "lost") return "At Risk";
  const d = daysBetween(rel.lastActivity);
  if (d <= 14) return "Healthy";
  if (d <= 30) return "Attention";
  return "At Risk";
};

const computePriority = (rel) => {
  let score = 0;
  const reasons = [];
  const lastActDays = daysBetween(rel.lastActivity);

  if (rel.opportunityValue) {
    if (rel.opportunityValue >= 10000000) { score += 30; reasons.push("high estimated value"); }
    else if (rel.opportunityValue >= 2500000) { score += 18; reasons.push("meaningful estimated value"); }
    else { score += 8; }
  }
  if (["decision_pending", "plan_presented"].includes(rel.stage)) {
    score += 22; reasons.push("awaiting a decision");
  }
  if (rel.stage === "onboarding") {
    const pending = rel.documents.filter((d) => d.status === "Pending" || d.status === "Required").length;
    if (pending > 0) { score += 22; reasons.push(`${pending} document${pending > 1 ? "s" : ""} pending`); }
  }
  if (lastActDays >= 11) { score += 25; reasons.push(`${lastActDays} days since last activity`); }
  else if (lastActDays >= 5) { score += 12; reasons.push(`${lastActDays} days since last activity`); }

  const overdueTasks = (rel.tasks || []).filter(
    (t) => t.status !== "Done" && new Date(t.dueDate) < new Date()
  );
  if (overdueTasks.length > 0) {
    score += 20;
    reasons.push(`${overdueTasks.length} overdue follow-up${overdueTasks.length > 1 ? "s" : ""}`);
  }
  if (rel.reviewStatus === "Overdue") { score += 18; reasons.push("review overdue"); }
  if (rel.isReferralSource) { score += 4; }
  if (computeHealth(rel) === "At Risk" && rel.stage !== "active" && rel.stage !== "lost") {
    score += 6;
  }
  return { score, reasons: reasons.slice(0, 3) };
};

const priorityTier = (score) => (score >= 55 ? "High Priority" : score >= 30 ? "Attention" : "Normal");

/* ---------------------------------- sample data ---------------------------------- */

function makeSampleData() {
  const raw = [
    { id: "r1", name: "Rajesh Mehta", type: "Individual", owner: "Rivika Shah", leadSource: "Existing Client Referral",
      stage: "plan_presented", stageAgo: 8, lastActivityAgo: 8, opportunityValue: 7500000,
      phone: "+91 98200 11234", email: "rajesh.mehta@example.com", location: "Mumbai",
      proposalStatus: "Awaiting Decision", nextAction: "Follow up on plan decision" },
    { id: "r2", name: "ABC Private Limited", type: "Private Limited", owner: "Anjali Rao", leadSource: "CA / Professional Referral",
      stage: "financial_assessment", stageAgo: 12, lastActivityAgo: 12, opportunityValue: 15000000,
      phone: "+91 98330 22345", email: "finance@abcpl.example.com", location: "Pune",
      pendingDocs: 3, nextAction: "Schedule follow-up discovery call" },
    { id: "r3", name: "Mehta HUF", type: "HUF", owner: "Rivika Shah", leadSource: "Existing Client Referral",
      stage: "onboarding", stageAgo: 6, lastActivityAgo: 6, opportunityValue: 4000000,
      pendingDocs: 3, linkedTo: [{ id: "r1", relation: "HUF of" }], nextAction: "Complete pending documentation" },
    { id: "r4", name: "Priya Malhotra", type: "Family", owner: "Neha Bhatt", leadSource: "Friend / Family",
      stage: "new_lead", stageAgo: 2, lastActivityAgo: 2, opportunityValue: 3000000,
      linkedTo: [{ id: "r5", relation: "Spouse of" }], nextAction: "Initial call" },
    { id: "r5", name: "Rajeev Malhotra", type: "Individual", owner: "Neha Bhatt", leadSource: "Website",
      stage: "active", stageAgo: 410, lastActivityAgo: 45, opportunityValue: null,
      reviewStatus: "Overdue", linkedTo: [{ id: "r4", relation: "Spouse" }, { id: "r6", relation: "HUF" }, { id: "r7", relation: "Business" }],
      nextAction: "Schedule overdue annual review" },
    { id: "r6", name: "Malhotra HUF", type: "HUF", owner: "Neha Bhatt", leadSource: "Existing Client Referral",
      stage: "active", stageAgo: 300, lastActivityAgo: 100, opportunityValue: null,
      reviewStatus: "Overdue", linkedTo: [{ id: "r5", relation: "HUF of" }], nextAction: "Schedule review" },
    { id: "r7", name: "Malhotra Textiles Pvt Ltd", type: "Private Limited", owner: "Neha Bhatt", leadSource: "Existing Client Referral",
      stage: "new_lead", stageAgo: 1, lastActivityAgo: 1, opportunityValue: 20000000,
      isExpansionOpportunity: true, linkedTo: [{ id: "r5", relation: "Owned by" }], nextAction: "Introduce business advisory offering" },
    { id: "r8", name: "Suresh Verma", type: "Individual", owner: "Karan Deshpande", leadSource: "Existing Client Referral",
      stage: "contacted", stageAgo: 3, lastActivityAgo: 3, opportunityValue: 5000000,
      referredBy: "Iyer Family", nextAction: "Initial discovery call" },
    { id: "r9", name: "Iyer Family", type: "Family", owner: "Karan Deshpande", leadSource: "Existing Client Referral",
      stage: "active", stageAgo: 200, lastActivityAgo: 10, opportunityValue: null,
      isReferralSource: true, nextAction: "Thank for the Verma referral" },
    { id: "r10", name: "Sharma Family HUF", type: "HUF", owner: "Rivika Shah", leadSource: "Website",
      stage: "active", stageAgo: 260, lastActivityAgo: 40, opportunityValue: null,
      reviewStatus: "Overdue", nextAction: "Schedule overdue annual review" },
    { id: "r11", name: "Kapoor Pvt Ltd", type: "Private Limited", owner: "Anjali Rao", leadSource: "CA / Professional Referral",
      stage: "onboarding", stageAgo: 9, lastActivityAgo: 9, opportunityValue: 9500000,
      pendingDocs: 3, nextAction: "Nudge company secretary for Board Resolution" },
    { id: "r12", name: "Neeta Bose", type: "NRI", owner: "Karan Deshpande", leadSource: "Website",
      stage: "plan_in_progress", stageAgo: 4, lastActivityAgo: 4, opportunityValue: 12000000,
      nextAction: "Complete financial plan draft" },
    { id: "r13", name: "Arvind Nair", type: "NRI", owner: "Founder Desk", leadSource: "Event",
      stage: "decision_pending", stageAgo: 15, lastActivityAgo: 15, opportunityValue: 30000000,
      proposalStatus: "Awaiting Decision", nextAction: "Priority follow-up — largest open proposal" },
    { id: "r14", name: "Deepak Joshi", type: "Individual", owner: "Anjali Rao", leadSource: "Event",
      stage: "lost", stageAgo: 220, lastActivityAgo: 220, opportunityValue: 4500000,
      isDormant: true, nextAction: "Reconsider — reactivation candidate" },
    { id: "r15", name: "Meera Iyer & Associates (CA)", type: "Professional Referral", owner: "Founder Desk", leadSource: "CA / Professional Referral",
      stage: "active", stageAgo: 500, lastActivityAgo: 20, opportunityValue: null,
      isReferralSource: true, nextAction: "Quarterly relationship check-in" },
    { id: "r16", name: "Sanjay Gupta", type: "Business", owner: "Neha Bhatt", leadSource: "LinkedIn",
      stage: "financial_assessment", stageAgo: 13, lastActivityAgo: 13, opportunityValue: 9000000,
      nextAction: "Resume discovery — has gone quiet" },
    { id: "r17", name: "Kavita Reddy", type: "Individual", owner: "Karan Deshpande", leadSource: "Website",
      stage: "new_lead", stageAgo: 0, lastActivityAgo: 0, opportunityValue: 2000000,
      nextAction: "Initial call" },
    { id: "r18", name: "Rohan Kapoor", type: "Individual", owner: "Rivika Shah", leadSource: "Direct Enquiry",
      stage: "contacted", stageAgo: 6, lastActivityAgo: 6, opportunityValue: 3500000,
      nextAction: "Book discovery meeting" },
    { id: "r19", name: "Ashok Textiles", type: "Business", owner: "Anjali Rao", leadSource: "CA / Professional Referral",
      stage: "new_lead", stageAgo: 5, lastActivityAgo: 5, opportunityValue: 11000000,
      isExpansionOpportunity: true, linkedTo: [{ id: "r20", relation: "Owned by" }], nextAction: "Initial call" },
    { id: "r20", name: "Vikram Deshmukh", type: "Individual", owner: "Anjali Rao", leadSource: "Existing Client Referral",
      stage: "active", stageAgo: 180, lastActivityAgo: 5, opportunityValue: null,
      isReferralSource: true, linkedTo: [{ id: "r19", relation: "Owns" }], nextAction: "Discuss Ashok Textiles opportunity" },
    { id: "r21", name: "Sunita Rao HUF", type: "HUF", owner: "Karan Deshpande", leadSource: "Existing Client Referral",
      stage: "onboarding", stageAgo: 14, lastActivityAgo: 14, opportunityValue: 5500000,
      pendingDocs: 3, nextAction: "Escalate — documentation stalled two weeks" },
  ];

  return raw.map((r) => {
    const documents = buildDocs(r.type, r.pendingDocs || 0);
    const timeline = [
      { date: iso(-r.stageAgo - 2), type: "Created", text: `Relationship created via ${r.leadSource}` },
      { date: iso(-r.lastActivityAgo), type: "Interaction", text: `Last logged interaction — ${STAGE_LABEL[r.stage]}` },
    ];
    const tasks = r.nextAction
      ? [{
          id: r.id + "-t1",
          text: r.nextAction,
          owner: r.owner,
          dueDate: iso(r.lastActivityAgo >= 8 ? -1 : 2),
          priority: r.lastActivityAgo >= 8 ? "High" : "Medium",
          status: "Open",
        }]
      : [];
    return {
      id: r.id,
      name: r.name,
      type: r.type,
      owner: r.owner,
      leadSource: r.leadSource,
      stage: r.stage,
      stageEnteredDate: iso(-r.stageAgo),
      lastActivity: iso(-r.lastActivityAgo),
      createdDate: iso(-r.stageAgo - 2),
      opportunityValue: r.opportunityValue || null,
      opportunityType: r.isExpansionOpportunity ? "Relationship Expansion" : r.referredBy ? "Referral" : "New Business",
      probability: null,
      phone: r.phone || "",
      email: r.email || "",
      location: r.location || "",
      proposalStatus: r.proposalStatus || null,
      reviewStatus: r.reviewStatus || (r.stage === "active" ? "Up to date" : null),
      isReferralSource: !!r.isReferralSource,
      isExpansionOpportunity: !!r.isExpansionOpportunity,
      isDormant: !!r.isDormant,
      referredBy: r.referredBy || null,
      linkedTo: r.linkedTo || [],
      financial: {},
      planning: { planStatus: ["plan_in_progress", "plan_presented", "decision_pending", "onboarding", "active"].includes(r.stage) ? "In Progress" : "Not Started" },
      documents,
      timeline,
      tasks,
      notes: "",
    };
  });
}

/* ---------------------------------- small UI atoms ---------------------------------- */

function Badge({ children, color, bg }) {
  return (
    <span
      className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium"
      style={{ color: color || COLORS.sub, backgroundColor: bg || COLORS.wash }}
    >
      {children}
    </span>
  );
}

function StageAgeBadge({ days }) {
  const s = stageAgeStatus(days);
  return (
    <Badge color={toneColor(s.tone)} bg={toneBg(s.tone)}>
      {s.tone === "stale" ? <AlertTriangle size={11} /> : s.tone === "aging" ? <Clock size={11} /> : <Circle size={7} fill={COLORS.sub} />}
      {s.label} · {days}d
    </Badge>
  );
}

function PriorityBadge({ score }) {
  const tier = priorityTier(score);
  const color = tier === "High Priority" ? COLORS.red : tier === "Attention" ? COLORS.amber : COLORS.sub;
  const bg = tier === "High Priority" ? COLORS.redWash : tier === "Attention" ? COLORS.amberWash : COLORS.wash;
  return <Badge color={color} bg={bg}>{tier} · {score}</Badge>;
}

function HealthDot({ health }) {
  const color = health === "Healthy" ? "#3F7A5C" : health === "Attention" ? COLORS.amber : COLORS.red;
  return (
    <span className="inline-flex items-center gap-1.5 text-xs" style={{ color: COLORS.sub }}>
      <Circle size={8} fill={color} color={color} /> {health}
    </span>
  );
}

function SectionTitle({ children, sub }) {
  return (
    <div className="mb-4">
      <h2 style={{ fontFamily: "Fraunces, serif", color: COLORS.ink }} className="text-2xl font-medium">
        {children}
      </h2>
      {sub && <p className="text-sm mt-1" style={{ color: COLORS.sub }}>{sub}</p>}
    </div>
  );
}

function EmptyState({ text, sub }) {
  return (
    <div className="text-center py-10 px-6 border rounded" style={{ borderColor: COLORS.line, backgroundColor: COLORS.wash }}>
      <CheckCircle2 size={22} style={{ color: COLORS.sub, margin: "0 auto 8px" }} />
      <p className="text-sm font-medium" style={{ color: COLORS.ink }}>{text}</p>
      {sub && <p className="text-xs mt-1" style={{ color: COLORS.sub }}>{sub}</p>}
    </div>
  );
}

/* ---------------------------------- priority card ---------------------------------- */

function PriorityCard({ rel, onOpen }) {
  const { score, reasons } = computePriority(rel);
  const stageDays = daysBetween(rel.stageEnteredDate);
  return (
    <button
      onClick={() => onOpen(rel.id)}
      className="w-full text-left p-4 border rounded transition-colors hover:border-black/20"
      style={{ borderColor: COLORS.line, backgroundColor: COLORS.paper }}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="font-medium" style={{ color: COLORS.ink }}>{rel.name}</div>
          <div className="text-xs mt-0.5" style={{ color: COLORS.sub }}>
            {rel.type} · {STAGE_LABEL[rel.stage]} · Owner: {rel.owner}
          </div>
        </div>
        <PriorityBadge score={score} />
      </div>
      <div className="flex flex-wrap items-center gap-2 mt-3">
        {rel.opportunityValue && (
          <Badge color={COLORS.ink} bg={COLORS.wash}>{formatValue(rel.opportunityValue)} potential</Badge>
        )}
        <StageAgeBadge days={stageDays} />
      </div>
      {reasons.length > 0 && (
        <p className="text-xs mt-3" style={{ color: COLORS.sub }}>
          <span style={{ color: COLORS.ink, fontWeight: 500 }}>Why this is here: </span>
          {reasons.join(", ")}
        </p>
      )}
      <p className="text-xs mt-1.5 flex items-center gap-1" style={{ color: COLORS.ink }}>
        <ArrowRight size={12} /> {rel.tasks[0]?.text || "Review relationship"}
      </p>
    </button>
  );
}

/* ---------------------------------- Today view ---------------------------------- */

function TodayView({ relationships, onOpen }) {
  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  const GreetIcon = hour < 12 ? Sunrise : hour < 17 ? Sun : Moon;

  const enriched = relationships
    .filter((r) => r.stage !== "lost")
    .map((r) => ({ r, p: computePriority(r) }))
    .sort((a, b) => b.p.score - a.p.score);

  const attention = enriched.filter((e) => e.p.score >= 30);
  const totalValue = relationships.reduce((s, r) => s + (r.opportunityValue || 0), 0);
  const overdueTasks = relationships.flatMap((r) =>
    r.tasks.filter((t) => t.status !== "Done" && new Date(t.dueDate) < new Date()).map((t) => ({ ...t, rel: r }))
  );
  const proposalsPending = relationships.filter((r) => r.proposalStatus === "Awaiting Decision");
  const staleCount = relationships.filter((r) => r.stage !== "lost" && daysBetween(r.stageEnteredDate) > 10).length;
  const reviewsDue = relationships.filter((r) => r.reviewStatus === "Overdue");
  const docBlockers = relationships.filter(
    (r) => r.stage === "onboarding" && r.documents.some((d) => d.status === "Pending")
  );

  return (
    <div>
      <div className="flex items-center gap-2 mb-1">
        <GreetIcon size={20} style={{ color: COLORS.sub }} />
        <h1 style={{ fontFamily: "Fraunces, serif", color: COLORS.ink }} className="text-3xl font-medium">
          {greeting}
        </h1>
      </div>
      <p className="text-sm mb-6" style={{ color: COLORS.sub }}>Here's where AJ Financial's business stands today.</p>

      <div className="grid grid-cols-3 md:grid-cols-6 gap-3 mb-8">
        {[
          { label: "Need attention", value: attention.length },
          { label: "Potential opportunity", value: formatValue(totalValue) || "₹0" },
          { label: "Overdue follow-ups", value: overdueTasks.length },
          { label: "Proposals pending", value: proposalsPending.length },
          { label: "Stale opportunities", value: staleCount },
          { label: "Reviews overdue", value: reviewsDue.length },
        ].map((k) => (
          <div key={k.label} className="p-3 border rounded" style={{ borderColor: COLORS.line }}>
            <div className="text-xl font-semibold" style={{ color: COLORS.ink, fontFamily: "Fraunces, serif" }}>{k.value}</div>
            <div className="text-xs mt-1" style={{ color: COLORS.sub }}>{k.label}</div>
          </div>
        ))}
      </div>

      <SectionTitle sub="Ranked by what actually needs a human decision today — not just recency.">
        Where should I focus today?
      </SectionTitle>
      {attention.length === 0 ? (
        <EmptyState text="Nothing urgent right now." sub="Every relationship is on track." />
      ) : (
        <div className="grid md:grid-cols-2 gap-3 mb-10">
          {attention.slice(0, 8).map(({ r }) => <PriorityCard key={r.id} rel={r} onOpen={onOpen} />)}
        </div>
      )}

      <div className="grid md:grid-cols-3 gap-6">
        <div>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Overdue follow-ups</h3>
          {overdueTasks.length === 0 ? (
            <EmptyState text="No overdue follow-ups." />
          ) : (
            <ul className="space-y-2">
              {overdueTasks.map((t) => (
                <li key={t.id} className="text-xs p-2.5 border rounded cursor-pointer" style={{ borderColor: COLORS.line }} onClick={() => onOpen(t.rel.id)}>
                  <div className="font-medium" style={{ color: COLORS.ink }}>{t.text}</div>
                  <div style={{ color: COLORS.sub }} className="mt-0.5">{t.rel.name} · {t.owner}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Reviews due</h3>
          {reviewsDue.length === 0 ? (
            <EmptyState text="No reviews overdue." sub="Your active clients are current." />
          ) : (
            <ul className="space-y-2">
              {reviewsDue.map((r) => (
                <li key={r.id} className="text-xs p-2.5 border rounded cursor-pointer" style={{ borderColor: COLORS.line }} onClick={() => onOpen(r.id)}>
                  <div className="font-medium" style={{ color: COLORS.ink }}>{r.name}</div>
                  <div style={{ color: COLORS.sub }} className="mt-0.5">{r.type} · Owner: {r.owner}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Documentation blockers</h3>
          {docBlockers.length === 0 ? (
            <EmptyState text="No onboarding blocked." sub="Documentation is on track." />
          ) : (
            <ul className="space-y-2">
              {docBlockers.map((r) => {
                const pending = r.documents.filter((d) => d.status === "Pending").length;
                return (
                  <li key={r.id} className="text-xs p-2.5 border rounded cursor-pointer" style={{ borderColor: COLORS.line }} onClick={() => onOpen(r.id)}>
                    <div className="font-medium" style={{ color: COLORS.ink }}>{r.name}</div>
                    <div style={{ color: COLORS.sub }} className="mt-0.5">{pending} document{pending > 1 ? "s" : ""} pending</div>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}

/* ---------------------------------- Growth view ---------------------------------- */

function GrowthView({ relationships, onOpen }) {
  const [metricFilter, setMetricFilter] = useState(null);
  const active = relationships.filter((r) => r.stage !== "lost");
  const totalValue = active.reduce((s, r) => s + (r.opportunityValue || 0), 0);
  const highPriority = active.filter((r) => computePriority(r).score >= 55);
  const stale = active.filter((r) => daysBetween(r.stageEnteredDate) > 10);
  const newThisMonth = relationships.filter((r) => {
    const d = new Date(r.createdDate);
    const now = new Date();
    return d.getMonth() === now.getMonth() && d.getFullYear() === now.getFullYear();
  });
  const won = relationships.filter((r) => r.stage === "active");

  const metrics = [
    { key: "total", label: "Total potential opportunity", value: formatValue(totalValue) || "₹0", set: active },
    { key: "active", label: "Active opportunities", value: active.length, set: active },
    { key: "high", label: "High priority", value: highPriority.length, set: highPriority },
    { key: "stale", label: "Stale", value: stale.length, set: stale },
    { key: "new", label: "New this month", value: newThisMonth.length, set: newThisMonth },
    { key: "won", label: "Won / converted", value: won.length, set: won },
  ];

  const sources = [...new Set(relationships.map((r) => r.leadSource))];
  const sourceStats = sources.map((s) => {
    const set = relationships.filter((r) => r.leadSource === s);
    const qualified = set.filter((r) => !["new_lead"].includes(r.stage));
    const converted = set.filter((r) => r.stage === "active");
    return {
      source: s, total: set.length, qualified: qualified.length, converted: converted.length,
      rate: set.length ? Math.round((converted.length / set.length) * 100) : 0,
    };
  }).sort((a, b) => b.total - a.total);

  const stalled = [...active].filter((r) => daysBetween(r.stageEnteredDate) > 10 && r.stage !== "onboarding")
    .sort((a, b) => daysBetween(b.stageEnteredDate) - daysBetween(a.stageEnteredDate));
  const dormant = relationships.filter((r) => r.isDormant || (r.stage === "lost"));
  const referralSources = relationships.filter((r) => r.isReferralSource);
  const expansion = relationships.filter((r) => r.isExpansionOpportunity);

  const filteredSet = metricFilter ? metrics.find((m) => m.key === metricFilter)?.set || [] : null;

  return (
    <div>
      <SectionTitle sub="How AJ Financial is growing — and where it's getting stuck.">Growth</SectionTitle>

      <div className="grid grid-cols-3 md:grid-cols-6 gap-3 mb-8">
        {metrics.map((m) => (
          <button
            key={m.key}
            onClick={() => setMetricFilter(metricFilter === m.key ? null : m.key)}
            className="p-3 border rounded text-left transition-colors"
            style={{
              borderColor: metricFilter === m.key ? COLORS.ink : COLORS.line,
              backgroundColor: metricFilter === m.key ? COLORS.wash : COLORS.paper,
            }}
          >
            <div className="text-xl font-semibold" style={{ color: COLORS.ink, fontFamily: "Fraunces, serif" }}>{m.value}</div>
            <div className="text-xs mt-1" style={{ color: COLORS.sub }}>{m.label}</div>
          </button>
        ))}
      </div>

      {filteredSet && (
        <div className="mb-10">
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>
            {metrics.find((m) => m.key === metricFilter).label} ({filteredSet.length})
          </h3>
          <div className="grid md:grid-cols-2 gap-3">
            {filteredSet.map((r) => <PriorityCard key={r.id} rel={r} onOpen={onOpen} />)}
          </div>
        </div>
      )}

      <div className="grid md:grid-cols-2 gap-10">
        <div>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Source performance</h3>
          <table className="w-full text-xs">
            <thead>
              <tr style={{ color: COLORS.sub }} className="text-left border-b" >
                <th className="pb-2 font-medium">Source</th>
                <th className="pb-2 font-medium">Leads</th>
                <th className="pb-2 font-medium">Qualified</th>
                <th className="pb-2 font-medium">Converted</th>
                <th className="pb-2 font-medium">Rate</th>
              </tr>
            </thead>
            <tbody>
              {sourceStats.map((s) => (
                <tr key={s.source} style={{ borderColor: COLORS.line }} className="border-b last:border-0">
                  <td className="py-2" style={{ color: COLORS.ink }}>{s.source}</td>
                  <td className="py-2" style={{ color: COLORS.sub }}>{s.total}</td>
                  <td className="py-2" style={{ color: COLORS.sub }}>{s.qualified}</td>
                  <td className="py-2" style={{ color: COLORS.sub }}>{s.converted}</td>
                  <td className="py-2" style={{ color: COLORS.sub }}>{s.rate}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Referral engine</h3>
          {referralSources.length === 0 ? <EmptyState text="No flagged referral sources yet." /> : (
            <ul className="space-y-2 mb-6">
              {referralSources.map((r) => (
                <li key={r.id} className="text-xs p-2.5 border rounded cursor-pointer flex items-center justify-between" style={{ borderColor: COLORS.line }} onClick={() => onOpen(r.id)}>
                  <div>
                    <div className="font-medium" style={{ color: COLORS.ink }}>{r.name}</div>
                    <div style={{ color: COLORS.sub }}>{r.type}</div>
                  </div>
                  <Link2 size={13} style={{ color: COLORS.sub }} />
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-8 mt-10">
        <div>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Stalled opportunities</h3>
          {stalled.length === 0 ? <EmptyState text="Nothing stalled." sub="Your pipeline is moving." /> : (
            <ul className="space-y-2">
              {stalled.map((r) => (
                <li key={r.id} className="text-xs p-2.5 border rounded cursor-pointer" style={{ borderColor: COLORS.line }} onClick={() => onOpen(r.id)}>
                  <div className="flex items-center justify-between">
                    <span className="font-medium" style={{ color: COLORS.ink }}>{r.name}</span>
                    <StageAgeBadge days={daysBetween(r.stageEnteredDate)} />
                  </div>
                  <div style={{ color: COLORS.sub }} className="mt-1">{STAGE_LABEL[r.stage]}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Dormant opportunities</h3>
          {dormant.length === 0 ? <EmptyState text="No dormant prospects." /> : (
            <ul className="space-y-2">
              {dormant.map((r) => (
                <li key={r.id} className="text-xs p-2.5 border rounded cursor-pointer" style={{ borderColor: COLORS.line }} onClick={() => onOpen(r.id)}>
                  <div className="font-medium" style={{ color: COLORS.ink }}>{r.name}</div>
                  <div style={{ color: COLORS.sub }} className="mt-1">Inactive {daysBetween(r.lastActivity)} days — reconsider</div>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Expansion opportunities</h3>
          {expansion.length === 0 ? <EmptyState text="No expansion opportunities flagged." /> : (
            <ul className="space-y-2">
              {expansion.map((r) => (
                <li key={r.id} className="text-xs p-2.5 border rounded cursor-pointer" style={{ borderColor: COLORS.line }} onClick={() => onOpen(r.id)}>
                  <div className="font-medium" style={{ color: COLORS.ink }}>{r.name}</div>
                  <div style={{ color: COLORS.sub }} className="mt-1">{r.type} · {formatValue(r.opportunityValue) || "Value not entered"}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}

/* ---------------------------------- Pipeline view ---------------------------------- */

function PipelineView({ relationships, onOpen, onMoveStage, filters, setFilters, search, setSearch }) {
  const [dragId, setDragId] = useState(null);

  const filtered = relationships.filter((r) => {
    if (search && !r.name.toLowerCase().includes(search.toLowerCase())) return false;
    if (filters.owner !== "All" && r.owner !== filters.owner) return false;
    if (filters.type !== "All" && r.type !== filters.type) return false;
    if (filters.source !== "All" && r.leadSource !== filters.source) return false;
    if (filters.age !== "All") {
      const tone = stageAgeStatus(daysBetween(r.stageEnteredDate)).tone;
      if (filters.age.toLowerCase() !== tone) return false;
    }
    return true;
  });

  return (
    <div>
      <SectionTitle sub="Wealth-management stages — drag a relationship to move it forward.">Pipeline</SectionTitle>

      <FilterBar filters={filters} setFilters={setFilters} search={search} setSearch={setSearch} />

      <div className="flex gap-3 overflow-x-auto pb-4 mt-6">
        {STAGES.map((stage) => {
          const cards = filtered.filter((r) => r.stage === stage.id);
          const value = cards.reduce((s, r) => s + (r.opportunityValue || 0), 0);
          return (
            <div
              key={stage.id}
              className="flex-shrink-0 w-64"
              onDragOver={(e) => e.preventDefault()}
              onDrop={() => { if (dragId) onMoveStage(dragId, stage.id); setDragId(null); }}
            >
              <div className="p-2.5 mb-2 rounded" style={{ backgroundColor: COLORS.wash }}>
                <div className="text-xs font-medium" style={{ color: COLORS.ink }}>{stage.label}</div>
                <div className="text-xs mt-0.5" style={{ color: COLORS.sub }}>
                  {cards.length} · {formatValue(value) || "—"}
                </div>
              </div>
              <div className="space-y-2 min-h-[80px]">
                {cards.map((r) => {
                  const days = daysBetween(r.stageEnteredDate);
                  const { score } = computePriority(r);
                  return (
                    <div
                      key={r.id}
                      draggable
                      onDragStart={() => setDragId(r.id)}
                      onClick={() => onOpen(r.id)}
                      className="p-3 border rounded cursor-pointer bg-white hover:border-black/20"
                      style={{ borderColor: COLORS.line }}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="text-xs font-medium" style={{ color: COLORS.ink }}>{r.name}</div>
                        {score >= 55 && <Circle size={7} fill={COLORS.red} color={COLORS.red} />}
                      </div>
                      <div className="text-xs mt-1" style={{ color: COLORS.sub }}>{r.type}</div>
                      {r.opportunityValue && (
                        <div className="text-xs mt-1 font-medium" style={{ color: COLORS.ink }}>{formatValue(r.opportunityValue)}</div>
                      )}
                      <div className="flex items-center justify-between mt-2">
                        <StageAgeBadge days={days} />
                      </div>
                      <div className="text-xs mt-1.5" style={{ color: COLORS.sub }}>{r.owner}</div>
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function FilterBar({ filters, setFilters, search, setSearch }) {
  const Select = ({ field, options, label }) => (
    <select
      value={filters[field]}
      onChange={(e) => setFilters({ ...filters, [field]: e.target.value })}
      className="text-xs border rounded px-2 py-1.5"
      style={{ borderColor: COLORS.line, color: COLORS.ink, backgroundColor: COLORS.paper }}
    >
      <option value="All">{label}: All</option>
      {options.map((o) => <option key={o} value={o}>{o}</option>)}
    </select>
  );
  return (
    <div className="flex flex-wrap items-center gap-2">
      <div className="flex items-center gap-1.5 border rounded px-2 py-1.5" style={{ borderColor: COLORS.line }}>
        <Search size={13} style={{ color: COLORS.sub }} />
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search relationships"
          className="text-xs outline-none"
          style={{ color: COLORS.ink, width: 160 }}
        />
      </div>
      <Select field="owner" options={OWNERS} label="Owner" />
      <Select field="type" options={RELATIONSHIP_TYPES} label="Type" />
      <Select field="source" options={LEAD_SOURCES} label="Source" />
      <Select field="age" options={["Fresh", "Aging", "Stale"]} label="Age" />
    </div>
  );
}

/* ---------------------------------- Relationships list view ---------------------------------- */

function RelationshipsView({ relationships, onOpen, filters, setFilters, search, setSearch, onAdd }) {
  const filtered = relationships.filter((r) => {
    if (search && !r.name.toLowerCase().includes(search.toLowerCase())) return false;
    if (filters.owner !== "All" && r.owner !== filters.owner) return false;
    if (filters.type !== "All" && r.type !== filters.type) return false;
    if (filters.source !== "All" && r.leadSource !== filters.source) return false;
    if (filters.age !== "All") {
      const tone = stageAgeStatus(daysBetween(r.stageEnteredDate)).tone;
      if (filters.age.toLowerCase() !== tone) return false;
    }
    return true;
  });

  return (
    <div>
      <div className="flex items-start justify-between gap-4 mb-4">
        <SectionTitle sub="Every relationship AJ Financial is tracking, one search away.">Relationships</SectionTitle>
        <button
          onClick={onAdd}
          className="flex items-center gap-1.5 px-3 py-2 rounded text-xs font-medium text-white flex-shrink-0"
          style={{ backgroundColor: COLORS.ink }}
        >
          <Plus size={14} /> Add relationship
        </button>
      </div>
      <FilterBar filters={filters} setFilters={setFilters} search={search} setSearch={setSearch} />

      <div className="mt-6 border rounded overflow-hidden" style={{ borderColor: COLORS.line }}>
        <table className="w-full text-xs">
          <thead>
            <tr style={{ backgroundColor: COLORS.wash, color: COLORS.sub }} className="text-left">
              <th className="p-3 font-medium">Name</th>
              <th className="p-3 font-medium">Type</th>
              <th className="p-3 font-medium">Stage</th>
              <th className="p-3 font-medium">Owner</th>
              <th className="p-3 font-medium">Value</th>
              <th className="p-3 font-medium">Age</th>
              <th className="p-3 font-medium">Health</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((r) => (
              <tr
                key={r.id}
                onClick={() => onOpen(r.id)}
                className="cursor-pointer border-t hover:bg-black/[0.02]"
                style={{ borderColor: COLORS.line }}
              >
                <td className="p-3 font-medium" style={{ color: COLORS.ink }}>{r.name}</td>
                <td className="p-3" style={{ color: COLORS.sub }}>{r.type}</td>
                <td className="p-3" style={{ color: COLORS.sub }}>{STAGE_LABEL[r.stage]}</td>
                <td className="p-3" style={{ color: COLORS.sub }}>{r.owner}</td>
                <td className="p-3" style={{ color: COLORS.sub }}>{formatValue(r.opportunityValue) || "—"}</td>
                <td className="p-3"><StageAgeBadge days={daysBetween(r.stageEnteredDate)} /></td>
                <td className="p-3"><HealthDot health={computeHealth(r)} /></td>
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 0 && <div className="p-6"><EmptyState text="No relationships match these filters." /></div>}
      </div>
    </div>
  );
}

/* ---------------------------------- Tasks view ---------------------------------- */

function TasksView({ relationships, onOpen, onCompleteTask }) {
  const all = relationships.flatMap((r) => r.tasks.map((t) => ({ ...t, rel: r })))
    .sort((a, b) => new Date(a.dueDate) - new Date(b.dueDate));
  const open = all.filter((t) => t.status !== "Done");
  const done = all.filter((t) => t.status === "Done");

  const Row = ({ t }) => {
    const overdue = t.status !== "Done" && new Date(t.dueDate) < new Date();
    return (
      <div className="flex items-center justify-between p-3 border rounded" style={{ borderColor: COLORS.line }}>
        <div className="flex items-center gap-3">
          <button onClick={() => onCompleteTask(t.rel.id, t.id)} className="flex-shrink-0">
            <CheckCircle2 size={18} style={{ color: t.status === "Done" ? "#3F7A5C" : COLORS.line }} />
          </button>
          <div>
            <div className="text-sm cursor-pointer" style={{ color: COLORS.ink, textDecoration: t.status === "Done" ? "line-through" : "none" }} onClick={() => onOpen(t.rel.id)}>
              {t.text}
            </div>
            <div className="text-xs mt-0.5" style={{ color: COLORS.sub }}>{t.rel.name} · {t.owner}</div>
          </div>
        </div>
        <Badge color={overdue ? COLORS.red : COLORS.sub} bg={overdue ? COLORS.redWash : COLORS.wash}>
          {overdue ? "Overdue" : t.dueDate}
        </Badge>
      </div>
    );
  };

  return (
    <div>
      <SectionTitle sub="Every follow-up, across every relationship, in one list.">Tasks</SectionTitle>
      <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Open ({open.length})</h3>
      {open.length === 0 ? <EmptyState text="Nothing open." /> : <div className="space-y-2 mb-8">{open.map((t) => <Row key={t.rel.id + t.id} t={t} />)}</div>}
      {done.length > 0 && (
        <>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Completed ({done.length})</h3>
          <div className="space-y-2 opacity-60">{done.map((t) => <Row key={t.rel.id + t.id} t={t} />)}</div>
        </>
      )}
    </div>
  );
}

/* ---------------------------------- Documents view ---------------------------------- */

function DocumentsView({ relationships, onOpen }) {
  const withDocs = relationships.filter((r) => r.documents.length > 0);
  return (
    <div>
      <SectionTitle sub="Entity-specific checklists, and exactly what's blocking onboarding.">Documents</SectionTitle>
      <div className="space-y-3">
        {withDocs.map((r) => {
          const received = r.documents.filter((d) => d.status === "Received").length;
          const pct = Math.round((received / r.documents.length) * 100);
          const pending = r.documents.filter((d) => d.status === "Pending");
          return (
            <div key={r.id} className="p-4 border rounded cursor-pointer" style={{ borderColor: COLORS.line }} onClick={() => onOpen(r.id)}>
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-sm font-medium" style={{ color: COLORS.ink }}>{r.name}</div>
                  <div className="text-xs mt-0.5" style={{ color: COLORS.sub }}>{r.type} · {STAGE_LABEL[r.stage]}</div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-medium" style={{ color: pct === 100 ? "#3F7A5C" : COLORS.ink }}>{pct}%</div>
                  <div className="text-xs" style={{ color: COLORS.sub }}>{r.documents.length - received} pending</div>
                </div>
              </div>
              <div className="w-full h-1.5 rounded-full mt-3 overflow-hidden" style={{ backgroundColor: COLORS.wash }}>
                <div className="h-full rounded-full" style={{ width: `${pct}%`, backgroundColor: pct === 100 ? "#3F7A5C" : COLORS.ink }} />
              </div>
              {pending.length > 0 && (
                <div className="text-xs mt-2" style={{ color: COLORS.sub }}>
                  Pending: {pending.map((d) => d.name).join(", ")}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

/* ---------------------------------- Reports (founder) view ---------------------------------- */

function ReportsView({ relationships }) {
  const active = relationships.filter((r) => r.stage !== "lost");
  const bySource = {};
  relationships.forEach((r) => { bySource[r.leadSource] = (bySource[r.leadSource] || 0) + 1; });
  const fresh = active.filter((r) => stageAgeStatus(daysBetween(r.stageEnteredDate)).tone === "fresh").length;
  const aging = active.filter((r) => stageAgeStatus(daysBetween(r.stageEnteredDate)).tone === "aging").length;
  const stale = active.filter((r) => stageAgeStatus(daysBetween(r.stageEnteredDate)).tone === "stale").length;

  const byOwner = OWNERS.map((o) => {
    const mine = relationships.filter((r) => r.owner === o);
    const overdue = mine.flatMap((r) => r.tasks.filter((t) => t.status !== "Done" && new Date(t.dueDate) < new Date()));
    return { owner: o, count: mine.length, overdue: overdue.length };
  });

  const blocked = relationships.filter((r) => r.stage === "onboarding" && r.documents.some((d) => d.status === "Pending"));
  const reviewsDue = relationships.filter((r) => r.reviewStatus === "Overdue");
  const highPriority = active.filter((r) => computePriority(r).score >= 55);
  const expansion = relationships.filter((r) => r.isExpansionOpportunity || r.isReferralSource);

  return (
    <div>
      <SectionTitle sub="A founder's view of the whole business, in one screen.">Reports</SectionTitle>

      <div className="grid md:grid-cols-3 gap-8">
        <div>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Lead sources</h3>
          <ul className="space-y-1.5">
            {Object.entries(bySource).sort((a, b) => b[1] - a[1]).map(([s, c]) => (
              <li key={s} className="flex items-center justify-between text-xs">
                <span style={{ color: COLORS.sub }}>{s}</span>
                <span style={{ color: COLORS.ink, fontWeight: 500 }}>{c}</span>
              </li>
            ))}
          </ul>
        </div>

        <div>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Pipeline health</h3>
          <div className="space-y-2">
            {[["Fresh", fresh, COLORS.sub], ["Aging", aging, COLORS.amber], ["Stale", stale, COLORS.red]].map(([l, v, c]) => (
              <div key={l} className="flex items-center justify-between text-xs">
                <span style={{ color: COLORS.sub }}>{l}</span>
                <Badge color={c} bg={COLORS.wash}>{v}</Badge>
              </div>
            ))}
          </div>
        </div>

        <div>
          <h3 className="text-sm font-medium mb-3" style={{ color: COLORS.ink }}>Team workload</h3>
          <ul className="space-y-1.5">
            {byOwner.map((o) => (
              <li key={o.owner} className="flex items-center justify-between text-xs">
                <span style={{ color: COLORS.sub }}>{o.owner}</span>
                <span style={{ color: o.overdue > 0 ? COLORS.red : COLORS.ink }}>{o.count} relationships{o.overdue ? ` · ${o.overdue} overdue` : ""}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-8 mt-10">
        <div>
          <h3 className="text-sm font-medium mb-2" style={{ color: COLORS.ink }}>Operations</h3>
          <p className="text-xs" style={{ color: COLORS.sub }}>{blocked.length} onboarding{blocked.length === 1 ? "" : "s"} blocked on documentation.</p>
        </div>
        <div>
          <h3 className="text-sm font-medium mb-2" style={{ color: COLORS.ink }}>Relationships</h3>
          <p className="text-xs" style={{ color: COLORS.sub }}>{reviewsDue.length} review{reviewsDue.length === 1 ? "" : "s"} overdue · {highPriority.length} high-priority</p>
        </div>
        <div>
          <h3 className="text-sm font-medium mb-2" style={{ color: COLORS.ink }}>Growth opportunities</h3>
          <p className="text-xs" style={{ color: COLORS.sub }}>{expansion.length} referral / expansion opportunit{expansion.length === 1 ? "y" : "ies"} identified</p>
        </div>
      </div>
    </div>
  );
}

/* ---------------------------------- Relationship profile drawer ---------------------------------- */

function ProfileDrawer({ rel, relationships, onClose, onUpdateDoc, onAddTask, onCompleteTask, onOpen }) {
  if (!rel) return null;
  const { score, reasons } = computePriority(rel);
  const health = computeHealth(rel);
  const stageDays = daysBetween(rel.stageEnteredDate);
  const [newTask, setNewTask] = useState("");

  const linked = rel.linkedTo.map((l) => ({ ...l, target: relationships.find((r) => r.id === l.id) })).filter((l) => l.target);

  return (
    <div className="fixed inset-0 z-50 flex justify-end" style={{ backgroundColor: "rgba(28,29,31,0.35)" }} onClick={onClose}>
      <div
        className="w-full max-w-xl h-full overflow-y-auto"
        style={{ backgroundColor: COLORS.paper }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="sticky top-0 p-5 border-b flex items-start justify-between" style={{ backgroundColor: COLORS.paper, borderColor: COLORS.line }}>
          <div>
            <div className="text-xs mb-1" style={{ color: COLORS.sub }}>{rel.type} · Owner: {rel.owner} · Source: {rel.leadSource}</div>
            <h2 style={{ fontFamily: "Fraunces, serif", color: COLORS.ink }} className="text-2xl font-medium">{rel.name}</h2>
            <div className="flex items-center gap-2 mt-2">
              <Badge color={COLORS.ink} bg={COLORS.wash}>{STAGE_LABEL[rel.stage]}</Badge>
              <StageAgeBadge days={stageDays} />
              <PriorityBadge score={score} />
              <HealthDot health={health} />
            </div>
          </div>
          <button onClick={onClose}><X size={18} style={{ color: COLORS.sub }} /></button>
        </div>

        <div className="p-5 space-y-8">
          <div className="p-4 rounded" style={{ backgroundColor: COLORS.wash }}>
            <div className="text-xs font-medium mb-1" style={{ color: COLORS.sub }}>NEXT ACTION</div>
            <div className="text-sm font-medium flex items-center gap-1.5" style={{ color: COLORS.ink }}>
              <Target size={14} /> {rel.tasks.find((t) => t.status !== "Done")?.text || "No open action"}
            </div>
            {reasons.length > 0 && (
              <div className="text-xs mt-2" style={{ color: COLORS.sub }}>Why now: {reasons.join(", ")}</div>
            )}
          </div>

          <div className="grid grid-cols-2 gap-4 text-xs">
            {rel.phone && <div><Phone size={12} className="inline mr-1.5" style={{ color: COLORS.sub }} /><span style={{ color: COLORS.ink }}>{rel.phone}</span></div>}
            {rel.email && <div><Mail size={12} className="inline mr-1.5" style={{ color: COLORS.sub }} /><span style={{ color: COLORS.ink }}>{rel.email}</span></div>}
            {rel.location && <div><MapPin size={12} className="inline mr-1.5" style={{ color: COLORS.sub }} /><span style={{ color: COLORS.ink }}>{rel.location}</span></div>}
          </div>

          <div>
            <h3 className="text-xs font-medium mb-2" style={{ color: COLORS.sub }}>BUSINESS OPPORTUNITY</h3>
            <div className="p-3 border rounded" style={{ borderColor: COLORS.line }}>
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium" style={{ color: COLORS.ink }}>
                  {formatValue(rel.opportunityValue) || "No value entered"}
                </span>
                <Badge color={COLORS.sub} bg={COLORS.wash}>{rel.opportunityType}</Badge>
              </div>
              {rel.proposalStatus && <div className="text-xs mt-2" style={{ color: COLORS.sub }}>Proposal status: {rel.proposalStatus}</div>}
              {rel.referredBy && <div className="text-xs mt-1" style={{ color: COLORS.sub }}>Referred by: {rel.referredBy}</div>}
            </div>
          </div>

          {rel.documents.length > 0 && (
            <div>
              <h3 className="text-xs font-medium mb-2" style={{ color: COLORS.sub }}>DOCUMENTS</h3>
              <div className="space-y-1.5">
                {rel.documents.map((d, i) => (
                  <div key={d.name} className="flex items-center justify-between p-2 border rounded text-xs" style={{ borderColor: COLORS.line }}>
                    <span style={{ color: COLORS.ink }}>{d.name}</span>
                    <select
                      value={d.status}
                      onChange={(e) => onUpdateDoc(rel.id, i, e.target.value)}
                      className="text-xs border rounded px-1.5 py-1"
                      style={{ borderColor: COLORS.line, color: d.status === "Pending" ? COLORS.red : d.status === "Received" ? "#3F7A5C" : COLORS.sub }}
                    >
                      {["Required", "Received", "Pending", "Needs Verification", "Not Applicable", "Expired / Renewal Required"].map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div>
            <h3 className="text-xs font-medium mb-2" style={{ color: COLORS.sub }}>TASKS</h3>
            <div className="space-y-1.5 mb-2">
              {rel.tasks.map((t) => (
                <div key={t.id} className="flex items-center gap-2 p-2 border rounded text-xs" style={{ borderColor: COLORS.line }}>
                  <button onClick={() => onCompleteTask(rel.id, t.id)}>
                    <CheckCircle2 size={15} style={{ color: t.status === "Done" ? "#3F7A5C" : COLORS.line }} />
                  </button>
                  <span style={{ color: COLORS.ink, textDecoration: t.status === "Done" ? "line-through" : "none", flex: 1 }}>{t.text}</span>
                  <span style={{ color: COLORS.sub }}>{t.dueDate}</span>
                </div>
              ))}
              {rel.tasks.length === 0 && <p className="text-xs" style={{ color: COLORS.sub }}>No tasks yet.</p>}
            </div>
            <div className="flex gap-2">
              <input
                value={newTask}
                onChange={(e) => setNewTask(e.target.value)}
                placeholder="Add a follow-up..."
                className="flex-1 text-xs border rounded px-2 py-1.5 outline-none"
                style={{ borderColor: COLORS.line, color: COLORS.ink }}
              />
              <button
                onClick={() => { if (newTask.trim()) { onAddTask(rel.id, newTask.trim()); setNewTask(""); } }}
                className="px-3 py-1.5 rounded text-xs text-white"
                style={{ backgroundColor: COLORS.ink }}
              >
                Add
              </button>
            </div>
          </div>

          {linked.length > 0 && (
            <div>
              <h3 className="text-xs font-medium mb-2" style={{ color: COLORS.sub }}>RELATIONSHIP NETWORK</h3>
              <div className="space-y-1.5">
                {linked.map((l) => (
                  <div
                    key={l.id}
                    onClick={() => onOpen(l.id)}
                    className="flex items-center justify-between p-2 border rounded text-xs cursor-pointer"
                    style={{ borderColor: COLORS.line }}
                  >
                    <span style={{ color: COLORS.ink }}>{l.target.name}</span>
                    <span style={{ color: COLORS.sub }}>{l.relation} · {l.target.type}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div>
            <h3 className="text-xs font-medium mb-2" style={{ color: COLORS.sub }}>TIMELINE</h3>
            <div className="space-y-3 border-l pl-4" style={{ borderColor: COLORS.line }}>
              {[...rel.timeline].reverse().map((t, i) => (
                <div key={i} className="text-xs">
                  <div style={{ color: COLORS.ink }} className="font-medium">{t.type}</div>
                  <div style={{ color: COLORS.sub }}>{t.text} — {t.date}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ---------------------------------- Add relationship modal ---------------------------------- */

function AddModal({ onClose, onAdd }) {
  const [form, setForm] = useState({
    name: "", type: "Individual", leadSource: LEAD_SOURCES[0], owner: OWNERS[0], stage: "new_lead",
    phone: "", email: "", opportunityValue: "", notes: "", nextAction: "", followUpDate: "",
  });
  const set = (k, v) => setForm({ ...form, [k]: v });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" style={{ backgroundColor: "rgba(28,29,31,0.35)" }} onClick={onClose}>
      <div className="w-full max-w-md rounded p-5 max-h-[90vh] overflow-y-auto" style={{ backgroundColor: COLORS.paper }} onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 style={{ fontFamily: "Fraunces, serif", color: COLORS.ink }} className="text-xl font-medium">Add relationship</h2>
          <button onClick={onClose}><X size={18} style={{ color: COLORS.sub }} /></button>
        </div>
        <div className="space-y-3">
          <Field label="Name *"><input value={form.name} onChange={(e) => set("name", e.target.value)} className="input" style={inputStyle} /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Relationship type *">
              <select value={form.type} onChange={(e) => set("type", e.target.value)} style={inputStyle}>
                {RELATIONSHIP_TYPES.map((t) => <option key={t}>{t}</option>)}
              </select>
            </Field>
            <Field label="Lead source *">
              <select value={form.leadSource} onChange={(e) => set("leadSource", e.target.value)} style={inputStyle}>
                {LEAD_SOURCES.map((s) => <option key={s}>{s}</option>)}
              </select>
            </Field>
            <Field label="Owner *">
              <select value={form.owner} onChange={(e) => set("owner", e.target.value)} style={inputStyle}>
                {OWNERS.map((o) => <option key={o}>{o}</option>)}
              </select>
            </Field>
            <Field label="Stage *">
              <select value={form.stage} onChange={(e) => set("stage", e.target.value)} style={inputStyle}>
                {STAGES.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}
              </select>
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Phone"><input value={form.phone} onChange={(e) => set("phone", e.target.value)} style={inputStyle} /></Field>
            <Field label="Email"><input value={form.email} onChange={(e) => set("email", e.target.value)} style={inputStyle} /></Field>
          </div>
          <Field label="Estimated opportunity value (₹)"><input type="number" value={form.opportunityValue} onChange={(e) => set("opportunityValue", e.target.value)} style={inputStyle} /></Field>
          <Field label="Next action"><input value={form.nextAction} onChange={(e) => set("nextAction", e.target.value)} style={inputStyle} /></Field>
          <Field label="Follow-up date"><input type="date" value={form.followUpDate} onChange={(e) => set("followUpDate", e.target.value)} style={inputStyle} /></Field>
          <Field label="Notes"><textarea value={form.notes} onChange={(e) => set("notes", e.target.value)} style={{ ...inputStyle, height: 60 }} /></Field>
        </div>
        <button
          disabled={!form.name}
          onClick={() => onAdd(form)}
          className="w-full mt-5 py-2.5 rounded text-sm font-medium text-white disabled:opacity-40"
          style={{ backgroundColor: COLORS.ink }}
        >
          Add relationship
        </button>
      </div>
    </div>
  );
}

const inputStyle = { width: "100%", border: `1px solid ${COLORS.line}`, borderRadius: 4, padding: "8px 10px", fontSize: 13, color: COLORS.ink, outline: "none" };

function Field({ label, children }) {
  return (
    <div>
      <label className="text-xs block mb-1" style={{ color: COLORS.sub }}>{label}</label>
      {children}
    </div>
  );
}

/* ---------------------------------- App shell ---------------------------------- */

const NAV = [
  { id: "today", label: "Today", icon: Sunrise },
  { id: "growth", label: "Growth", icon: TrendingUp },
  { id: "pipeline", label: "Pipeline", icon: LayoutGrid },
  { id: "relationships", label: "Relationships", icon: Users },
  { id: "tasks", label: "Tasks", icon: ClipboardList },
  { id: "documents", label: "Documents", icon: FileText },
  { id: "reports", label: "Reports", icon: BarChart3 },
];

export default function DealDesk() {
  const [relationships, setRelationships] = useState(() => makeSampleData());
  const [view, setView] = useState("today");
  const [selectedId, setSelectedId] = useState(null);
  const [showAdd, setShowAdd] = useState(false);
  const [search, setSearch] = useState("");
  const [filters, setFilters] = useState({ owner: "All", type: "All", source: "All", age: "All" });

  const selected = relationships.find((r) => r.id === selectedId) || null;

  const moveStage = (id, newStage) => {
    setRelationships((prev) =>
      prev.map((r) =>
        r.id === id
          ? {
              ...r,
              stage: newStage,
              stageEnteredDate: iso(0),
              lastActivity: iso(0),
              timeline: [...r.timeline, { date: iso(0), type: "Stage change", text: `Moved to ${STAGE_LABEL[newStage]}` }],
            }
          : r
      )
    );
  };

  const updateDoc = (id, index, status) => {
    setRelationships((prev) =>
      prev.map((r) =>
        r.id === id
          ? { ...r, documents: r.documents.map((d, i) => (i === index ? { ...d, status } : d)) }
          : r
      )
    );
  };

  const addTask = (id, text) => {
    setRelationships((prev) =>
      prev.map((r) =>
        r.id === id
          ? { ...r, tasks: [...r.tasks, { id: `${id}-t${r.tasks.length + 1}`, text, owner: r.owner, dueDate: iso(3), priority: "Medium", status: "Open" }] }
          : r
      )
    );
  };

  const completeTask = (id, taskId) => {
    setRelationships((prev) =>
      prev.map((r) =>
        r.id === id
          ? { ...r, tasks: r.tasks.map((t) => (t.id === taskId ? { ...t, status: t.status === "Done" ? "Open" : "Done" } : t)) }
          : r
      )
    );
  };

  const addRelationship = (form) => {
    const id = "r" + (relationships.length + 1) + "-" + Date.now();
    const documents = buildDocs(form.type, 0);
    const rel = {
      id, name: form.name, type: form.type, owner: form.owner, leadSource: form.leadSource,
      stage: form.stage, stageEnteredDate: iso(0), lastActivity: iso(0), createdDate: iso(0),
      opportunityValue: form.opportunityValue ? Number(form.opportunityValue) : null,
      opportunityType: "New Business", probability: null,
      phone: form.phone, email: form.email, location: "",
      proposalStatus: null, reviewStatus: null, isReferralSource: false, isExpansionOpportunity: false, isDormant: false,
      referredBy: null, linkedTo: [], financial: {}, planning: { planStatus: "Not Started" },
      documents,
      timeline: [{ date: iso(0), type: "Created", text: `Relationship created via ${form.leadSource}` }],
      tasks: form.nextAction ? [{ id: id + "-t1", text: form.nextAction, owner: form.owner, dueDate: form.followUpDate || iso(3), priority: "Medium", status: "Open" }] : [],
      notes: form.notes,
    };
    setRelationships((prev) => [rel, ...prev]);
    setShowAdd(false);
    setView("relationships");
  };

  return (
    <div style={{ fontFamily: "'IBM Plex Sans', sans-serif", backgroundColor: COLORS.paper, minHeight: "100vh" }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600&family=IBM+Plex+Sans:wght@400;500;600&display=swap');
        * { box-sizing: border-box; }
        select, input, textarea { font-family: 'IBM Plex Sans', sans-serif; background: white; }
        table { border-collapse: collapse; }
      `}</style>

      <div className="flex" style={{ minHeight: "100vh" }}>
        <aside className="w-56 flex-shrink-0 p-5 hidden md:flex flex-col" style={{ backgroundColor: COLORS.sidebar }}>
          <div className="mb-8">
            <div className="text-xs tracking-wide" style={{ color: COLORS.sidebarSub }}>AJ FINANCIAL</div>
            <div style={{ fontFamily: "Fraunces, serif", color: "#fff" }} className="text-xl font-medium mt-0.5">DealDesk</div>
          </div>
          <nav className="space-y-0.5 flex-1">
            {NAV.map((n) => {
              const Icon = n.icon;
              const activeNav = view === n.id;
              return (
                <button
                  key={n.id}
                  onClick={() => setView(n.id)}
                  className="w-full flex items-center gap-2.5 px-3 py-2 rounded text-sm transition-colors"
                  style={{
                    color: activeNav ? "#fff" : COLORS.sidebarSub,
                    backgroundColor: activeNav ? "rgba(255,255,255,0.08)" : "transparent",
                  }}
                >
                  {activeNav && <span style={{ width: 3, height: 14, backgroundColor: COLORS.red, borderRadius: 2, marginRight: -2 }} />}
                  <Icon size={15} /> {n.label}
                </button>
              );
            })}
          </nav>
          <button
            onClick={() => setShowAdd(true)}
            className="flex items-center justify-center gap-1.5 py-2 rounded text-xs font-medium mt-4"
            style={{ backgroundColor: COLORS.red, color: "#fff" }}
          >
            <Plus size={14} /> Add relationship
          </button>
        </aside>

        <main className="flex-1 p-6 md:p-10 max-w-6xl">
          {view === "today" && <TodayView relationships={relationships} onOpen={setSelectedId} />}
          {view === "growth" && <GrowthView relationships={relationships} onOpen={setSelectedId} />}
          {view === "pipeline" && (
            <PipelineView
              relationships={relationships} onOpen={setSelectedId} onMoveStage={moveStage}
              filters={filters} setFilters={setFilters} search={search} setSearch={setSearch}
            />
          )}
          {view === "relationships" && (
            <RelationshipsView
              relationships={relationships} onOpen={setSelectedId}
              filters={filters} setFilters={setFilters} search={search} setSearch={setSearch}
              onAdd={() => setShowAdd(true)}
            />
          )}
          {view === "tasks" && <TasksView relationships={relationships} onOpen={setSelectedId} onCompleteTask={completeTask} />}
          {view === "documents" && <DocumentsView relationships={relationships} onOpen={setSelectedId} />}
          {view === "reports" && <ReportsView relationships={relationships} />}
        </main>
      </div>

      {selected && (
        <ProfileDrawer
          rel={selected} relationships={relationships} onClose={() => setSelectedId(null)}
          onUpdateDoc={updateDoc} onAddTask={addTask} onCompleteTask={completeTask} onOpen={setSelectedId}
        />
      )}
      {showAdd && <AddModal onClose={() => setShowAdd(false)} onAdd={addRelationship} />}
    </div>
  );
}
