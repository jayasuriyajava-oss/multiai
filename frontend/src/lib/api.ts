const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

export interface DatasetStatus {
  status: string;
  filename?: string;
  format?: string;
  size_bytes?: number;
  rows?: number;
  columns?: number;
  missing_values?: number;
  duplicate_rows?: number;
  column_names?: string[];
  loaded_at?: string;
  error?: string;
  dataset_version?: string;
}

export interface DatasetSchema {
  dataset_name: string;
  total_rows: number;
  total_columns: number;
  columns: Array<{
    name: string;
    dtype: string;
    inferred_type: string;
    nullable: boolean;
    null_count: number;
    null_percentage: number;
    unique_values_count: number;
  }>;
  column_categories: Record<string, string[]>;
}

export interface DatasetSummary {
  dataset_name: string;
  total_rows: number;
  total_columns: number;
  column_summaries: Array<{
    name: string;
    inferred_type: string;
    count: number;
    missing: number;
    unique: number;
    sample_values: any[];
    stats?: Record<string, any>;
  }>;
}

export interface DatasetProfile {
  dataset_name: string;
  shape: { rows: number; columns: number };
  memory_usage_bytes: number;
  column_types_breakdown: Record<string, number>;
  missing_cells_total: number;
  missing_cells_percentage: number;
  duplicate_rows: number;
  field_classifications: Record<string, string[]>;
  numeric_stats: Record<string, Record<string, any>>;
  categorical_distribution: Record<string, Record<string, number>>;
  data_quality_score: number;
}

export interface QueryRequest {
  dimension?: string | string[];
  metric?: string | string[];
  aggregation?: string;
  filters?: Array<{
    field: string;
    operator: string;
    value: any;
  }>;
  sort?: string | Array<{ field: string; direction: string }>;
  limit?: number;
  offset?: number;
}

export interface QueryResult {
  result: Record<string, any>[];
  fields_used: string[];
  filters_used: Record<string, any>[];
  aggregation?: string;
  record_count: number;
  data_source: string;
  dataset_version: string;
}

async function fetchWithTimeout(url: string, options: RequestInit = {}, timeoutMs: number = 30000) {
  const controller = new AbortController();
  const id = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(url, { ...options, signal: controller.signal });
    clearTimeout(id);
    return response;
  } catch (err: any) {
    clearTimeout(id);
    if (err.name === 'AbortError') {
      throw new Error('Request timed out. The server took too long to respond.');
    }
    throw err;
  }
}

export async function fetchHealth() {
  const res = await fetchWithTimeout(`${API_BASE_URL}/health`, {}, 5000);
  return res.json();
}

export async function fetchSchema(): Promise<DatasetSchema> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/dataset/schema`, {}, 60000);
  return res.json();
}

export async function fetchSummary(): Promise<DatasetSummary> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/dataset/summary`, {}, 60000);
  return res.json();
}

export async function fetchProfile(): Promise<DatasetProfile> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/dataset/profile`, {}, 300000);
  return res.json();
}

export async function fetchDatasetStatus(): Promise<DatasetStatus> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/dataset/status`, {}, 60000);
  return res.json();
}


export async function executeQuery(query: QueryRequest): Promise<QueryResult> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/query/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(query),
  }, 300000);
  if (!res.ok) {
    const error = await res.json();
    throw new Error(error.detail || 'Query execution failed');
  }
  return res.json();
}

export interface ChatChartData {
  chart_type: string;
  data: Record<string, any>[];
  x_key: string;
  y_key: string;
  title: string;
}

export interface ChatEvidenceData {
  fields_used: string[];
  row_count: number;
  data_source: string;
  dataset_version: string;
  validation_passed: boolean;
}

export interface ComparativeRow {
  metric: string;
  label: string;
  target_group_value: number;
  overall_baseline_value: number;
  difference: number;
  formatted_diff: string;
  unit: string;
  interpretation: string;
}

export interface CalculationDetail {
  question: string;
  primary_metric: string;
  target_group: string;
  rows_analyzed: number;
  group_average: number;
  baseline_average: number;
  formula: string;
  percentage_difference: number;
  fields_used: string[];
}

export interface ChatResponse {
  response_type: 'conversation' | 'analytics' | 'error' | 'unsupported';
  message: string;
  intent: string;
  confidence?: number | null;
  chart?: ChatChartData | null;
  evidence?: ChatEvidenceData | null;
  data?: Record<string, any>[] | null;
  statistical_analysis?: Record<string, any> | null;
  comparative_table?: ComparativeRow[] | null;
  calculation_details?: CalculationDetail | null;
  suggested_questions?: string[] | null;
}


export async function sendChatMessage(
  message: string,
  sessionContext?: Array<{ role: string; content: string }>
): Promise<ChatResponse> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/chat/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_context: sessionContext ?? [] }),
  }, 300000);
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || 'Chat request failed');
  }
  return res.json();
}
