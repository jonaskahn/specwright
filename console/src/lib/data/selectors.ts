import type { FeaturesRow, GraphEdge, GraphNode, RecordsRow, ScopesRow, TasksRow } from '../../../contract/types';
import { GraphIndex } from '../query/engine';
import type { Loaded } from './loader';

export const rows = {
  scopes: (d: Loaded): ScopesRow[] => d.data.scopes?.rows ?? [],
  features: (d: Loaded): FeaturesRow[] => d.data.features?.rows ?? [],
  tasks: (d: Loaded): TasksRow[] => d.data.tasks?.rows ?? [],
  records: (d: Loaded): RecordsRow[] => d.data.records?.rows ?? [],
  sources: (d: Loaded) => d.data.sources?.rows ?? [],
  registry: (d: Loaded) => d.data.registry?.rows ?? [],
  rtm: (d: Loaded) => d.data.rtm?.rows ?? [],
  results: (d: Loaded) => d.data.quality?.results ?? [],
  findings: (d: Loaded) => d.data.quality?.findings ?? [],
  nodes: (d: Loaded): GraphNode[] => d.data.graph?.nodes ?? [],
};

/** The graph's items and links for one project, or all of them. Links must start inside the scope. */
export function scopedGraph(d: Loaded, scope: string): { nodes: GraphNode[]; edges: GraphEdge[] } {
  const nodes = (d.data.graph?.nodes ?? []).filter((n) => scope === '*' || n.scope === scope || n.scope === null);
  const known = new Set(nodes.map((n) => n.key));
  return { nodes, edges: (d.data.graph?.edges ?? []).filter((e) => known.has(e.from)) };
}

export function graphIndex(d: Loaded): GraphIndex {
  return new GraphIndex(d.data.graph?.nodes ?? [], d.data.graph?.edges ?? []);
}

/** The scopes to show: every scope, or the one picked in the sidebar. */
export function inScope<T extends { scope?: string | null }>(items: T[], scope: string): T[] {
  return scope === '*' ? items : items.filter((i) => i.scope === scope);
}
