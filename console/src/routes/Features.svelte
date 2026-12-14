<script lang="ts">
  import { natural, naturalById } from '../lib/order';
  import Ctx from '../components/Ctx.svelte';
  import Icon from '../components/Icon.svelte';
  import FeatureCard from '../components/FeatureCard.svelte';
  import ListKit from '../components/ListKit.svelte';
  import { app } from '../lib/data/store.svelte';
  import { groupFilter, projectFilter } from '../lib/filters';
  import type { ListConfig } from '../lib/listkit';
  import { MOOD_WORD, STAGE_INDEX, STAGES, type Feature } from '../lib/model';

  const m = $derived(app.model);
  const rows = $derived(m.features.filter((f) => app.inView(f.scope) && (!app.group || f.group === app.group)));
  const order = (f: Feature) => m.groups.find((g) => g.key === f.groupKey)?.order ?? 99;
  const config = $derived<ListConfig<Feature>>({
    noun: 'features',
    search: (f) => `${f.id} ${f.title} ${f.group}`,
    filters: [
      ...(app.scope === '*' && m.projects.length > 1 ? [projectFilter<Feature>()] : []),
      ...(app.group ? [] : [groupFilter<Feature>((f) => f.group)]),
      { key: 'stage', label: 'Station', options: () => STAGES.map(([k, l]) => [k, l]), get: (f) => f.stage },
      { key: 'mood', label: 'Status', options: () => Object.entries(MOOD_WORD), get: (f) => f.mood },
    ],
    toggles: [
      { key: 'xwait', label: 'Waits on another project', test: (f) => f.waits.some((w) => w.cross && !w.met) },
      { key: 'gaps', label: 'Missing links', test: (f) => f.gaps.criteria + f.gaps.plan > 0 },
    ],
    sorts: [
      { key: 'work', label: 'Work order', compare: (a, b) => a.scope.localeCompare(b.scope) || order(a) - order(b) || a.wave - b.wave || natural(a.id, b.id) },
      { key: 'group', label: 'Group across projects', compare: (a, b) => natural(a.group, b.group) || a.scope.localeCompare(b.scope) },
      { key: 'stage', label: 'Furthest station', compare: (a, b) => STAGE_INDEX[b.stage] - STAGE_INDEX[a.stage] },
      { key: 'id', label: 'ID', compare: naturalById },
    ],
  });
</script>

<Ctx page="Features" />
<div class="page-h"><h1><Icon name="features" />Features</h1></div>
<ListKit id="features" {rows} {config} keyOf={(f) => f.id}>
  {#snippet card(f: Feature)}<FeatureCard feature={f} />{/snippet}
</ListKit>
