export interface Summary { total: number; pain_points: number; feature_requests: number; praise: number; themes_detected: number; date_from: string; date_to: string }
export interface PainPoint { theme: string; mentions: number; share_of_pain_points: number; sources: string[]; example_quotes: string[]; evidence_ids: number[]; severity: "high" | "medium" | "low" }
export interface FeatureCluster { cluster_id: number; title: string; requests: number; unique_sources: number; example_texts: string[]; evidence_ids: number[]; first_seen: string; last_seen: string }
export interface Mover { theme: string; recent: number; prior: number; change_pct: number | null; slope_per_week: number; status: "rising" | "falling" | "stable" | "new" }
export interface FeedbackRow { id: number; date: string; source: string; text: string; type: string; sentiment: string; theme: string; feature_cluster: number | null }
export interface ErrorSample { text: string; expected: string; got: string }
export interface Validation {
  labelled_rows: number;
  pain_point_detection: { precision: number; recall: number; f1: number };
  type_accuracy: number; type_errors: ErrorSample[];
  theme_accuracy?: number; theme_errors?: ErrorSample[];
  feature_grouping?: { pairwise_precision: number; pairwise_recall: number; adjusted_rand_index: number; homogeneity: number; completeness: number; true_groups: number; found_groups: number };
}
export interface Insights {
  summary: Summary;
  sentiment: Record<string, number>;
  themes: { theme: string; mentions: number }[];
  pain_points: PainPoint[];
  feature_clusters: FeatureCluster[];
  trends: { weekly: { weeks: string[]; series: Record<string, number[]>; unit?: "week" | "month" }; movers: Mover[]; window?: number };
  feedback: FeedbackRow[];
  validation: Validation | null;
}
