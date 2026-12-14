<script lang="ts">
  import { naturalById } from '../lib/order';
  import Ctx from '../components/Ctx.svelte';
  import Icon from '../components/Icon.svelte';
  import DecisionCard from '../components/DecisionCard.svelte';
  import ListKit from '../components/ListKit.svelte';
  import { app } from '../lib/data/store.svelte';
  import type { ListConfig } from '../lib/listkit';
  import { DECISION_WORD, type Decision } from '../lib/model';
  import { projectFilter, groupFilter } from '../lib/filters';

  const rows = $derived(app.model.decisions.filter((d) => app.inView(d.scope) && (!app.group || d.group === app.group)));
  const config = $derived<ListConfig<Decision>>({
    noun: 'decisions',
    search: (d) => `${d.id} ${d.title}`,
    filters: [
      ...(app.scope === '*' && app.model.projects.length > 1 ? [projectFilter<Decision>()] : []),
      { key: 'kind', label: 'Type', options: () => Object.entries(DECISION_WORD), get: (d) => d.kind },
      ...(app.group ? [] : [groupFilter<Decision>((d) => d.group ?? '')]),
    ],
    toggles: [
      { key: 'now', label: 'Can do now', test: (d) => !d.first },
      { key: 'blocking', label: 'Blocking only', test: (d) => d.blocking },
    ],
    sorts: [
      { key: 'impact', label: 'Most impact', compare: () => 0 },
      { key: 'old', label: 'Oldest first', compare: (a, b) => (a.since ?? '9').localeCompare(b.since ?? '9') },
      { key: 'id', label: 'ID', compare: naturalById },
    ],
  });
</script>

<Ctx page="Decisions" />
<div class="page-h"><h1><Icon name="inbox" />Decisions</h1></div>
<p class="sub lede">What waits on a person, blocking first and then what frees the most: purposes to agree, splits to accept, questions to answer, features to accept, tasks to confirm, plans to mark ready, decisions to take in.</p>
<ListKit id="decisions" {rows} {config} keyOf={(d) => d.kind + d.id}>
  {#snippet card(d: Decision)}<DecisionCard {d} />{/snippet}
</ListKit>
