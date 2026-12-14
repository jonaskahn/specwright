<script lang="ts">
  import { natural, naturalById } from '../lib/order';
  import Ctx from '../components/Ctx.svelte';
  import Icon from '../components/Icon.svelte';
  import ListKit from '../components/ListKit.svelte';
  import RecordCard from '../components/RecordCard.svelte';
  import { app } from '../lib/data/store.svelte';
  import { groupFilter, projectFilter } from '../lib/filters';
  import type { ListConfig } from '../lib/listkit';
  import type { Feature, Rec } from '../lib/model';
  import { label } from '../lib/status';
  import { kindWords } from '../lib/vocabulary';

  const m = $derived(app.model);
  const groupOf = (r: Rec) => (m.byId.get(r.affects[0] ?? '') as Feature | undefined)?.group ?? '';
  const rows = $derived(m.records.filter((r) => app.inView(r.scope) && (!app.group || r.affects.some((a) => (m.byId.get(a) as Feature | undefined)?.group === app.group))));
  const kinds = $derived([...new Set(m.records.map((r) => r.kind))].sort());
  const statuses = $derived([...new Set(m.records.map((r) => r.status ?? ''))].filter(Boolean).sort());
  const config = $derived<ListConfig<Rec>>({
    noun: 'records',
    search: (r) => `${r.id} ${r.title}`,
    filters: [
      ...(app.scope === '*' && m.projects.length > 1 ? [projectFilter<Rec>()] : []),
      { key: 'kind', label: 'Type', options: () => kinds.map((k) => [k, kindWords(k, true)]), get: (r) => r.kind },
      { key: 'status', label: 'Status', options: () => statuses.map((s) => [s, label(s)]), get: (r) => r.status ?? '' },
      ...(app.group ? [] : [groupFilter<Rec>(groupOf)]),
    ],
    toggles: [
      { key: 'open', label: 'Open only', test: (r) => r.open },
      { key: 'blocking', label: 'Blocking only', test: (r) => r.blocking && r.open },
    ],
    sorts: [
      { key: 'open', label: 'Open first', compare: (a, b) => Number(b.open) - Number(a.open) || Number(b.blocking) - Number(a.blocking) || natural(a.id, b.id) },
      { key: 'id', label: 'ID', compare: naturalById },
      { key: 'aff', label: 'Most features', compare: (a, b) => b.affects.length - a.affects.length },
    ],
  });
</script>

<Ctx page="Records" />
<div class="page-h"><h1><Icon name="records" />Records</h1></div>
<ListKit id="records" {rows} {config} keyOf={(r) => r.id}>
  {#snippet card(r: Rec)}<RecordCard {r} />{/snippet}
</ListKit>
