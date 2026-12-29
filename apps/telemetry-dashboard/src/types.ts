export type PeriodKey = "today" | "7d" | "30d" | "all";
export type DataMode = "live" | "demo";

export interface PeriodStats {
  real_tokens: number;
  estimated_tokens: number;
  total_tokens: number;
  cost_usd: number;
  events_count: number;
  handoffs_count: number;
  session_estimated_tokens: number;
}

export interface ModelCost {
  model: string;
  real_tokens: number;
  estimated_tokens: number;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
  count: number;
  is_estimate: boolean;
}

export interface RoleComparison {
  label: string;
  role_type: "orchestrator" | "subagent";
  agents_count: number;
  runs_count: number;
  real_tokens: number;
  estimated_tokens: number;
  cost_usd: number;
  rework_count: number;
}

export interface AgentRankItem {
  name: string;
  role_type: "orchestrator" | "subagent";
  catalog_tokens_est: number;
  runs_count: number;
  real_tokens: number;
  estimated_tokens: number;
  total_tokens: number;
  cost_usd: number;
  rework_count: number;
  max_iteration: number;
  avg_duration_ms: number;
}

export interface CatalogItem {
  name: string;
  type: "skill" | "agent" | "mcp" | string;
  category: string;
  path: string;
  description: string;
  estimated_tokens: number;
  tokens_is_estimate: boolean;
}

export interface CategoryBreakdown {
  category: string;
  items: number;
  estimated_tokens: number;
}

export interface TelemetryEvent {
  timestamp: string;
  run_id: string;
  agent: string;
  action: string;
  status: string;
  duration_ms: number;
  tokens_estimated: number;
  tokens_is_estimate: boolean;
  model: string;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
}

export interface HandoffRecord {
  timestamp: string;
  run_id: string;
  task_id: string;
  from_agent: string;
  to_agent: string;
  parent_agent: string;
  role: string;
  goal: string;
  status: string;
  iteration: number;
  verdict: string;
  tokens_estimated: number;
  tokens_is_estimate: boolean;
  model: string;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
  next_action: string;
  files_changed: string[];
  checks_run: string[];
  blockers: string[];
  findings: unknown[];
}

export interface LocalSessionItem {
  id: string;
  source: string;
  size_kb: number;
  estimated_tokens: number;
  tokens_is_estimate: boolean;
  last_modified: string;
}

export interface SessionProviderInfo {
  source: string;
  available: boolean;
  privacy: string;
  sessions_count: number;
  estimated_tokens_total: number;
  today_estimated_tokens: number;
  d7_estimated_tokens: number;
  d30_estimated_tokens: number;
  top_sessions: LocalSessionItem[];
  reason: string;
}

export interface AlertItem {
  id: string;
  severity: "critical" | "warning" | "info";
  type: string;
  title: string;
  detail: string;
}

export interface SourceStatus {
  name: string;
  path: string;
  available: boolean;
  privacy: string;
  records: number;
  note: string;
}

export interface DashboardSettings {
  daily_budget_usd: number;
  context_warning_tokens: number;
  session_warning_tokens: number;
  pricing_per_1m: Record<string, { input: number; output: number }>;
}

export interface DashboardPayload {
  generated_at: string;
  mode: DataMode;
  counts: {
    total?: number;
    skills?: number;
    agents?: number;
    mcps?: number;
    estimated_tokens_total?: number;
  };
  periods: Record<PeriodKey, PeriodStats>;
  cost_by_model: ModelCost[];
  orchestrator_vs_subagents: RoleComparison[];
  agents_ranking: AgentRankItem[];
  top_heavy_items: CatalogItem[];
  categories_breakdown: CategoryBreakdown[];
  events: TelemetryEvent[];
  handoffs: HandoffRecord[];
  session_logs: {
    antigravity: SessionProviderInfo;
    claude: SessionProviderInfo;
    combined: {
      sessions_count: number;
      estimated_tokens_total: number;
      today_estimated_tokens: number;
      d7_estimated_tokens: number;
      d30_estimated_tokens: number;
      top_sessions: LocalSessionItem[];
    };
  };
  alerts: AlertItem[];
  sources_status: SourceStatus[];
  settings: DashboardSettings;
  privacy: {
    local_only: boolean;
    reads_prompts_or_code: boolean;
    outbound_requests: boolean;
  };
}
