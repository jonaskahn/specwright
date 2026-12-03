<script lang="ts">
  import { flip } from 'svelte/animate';
  import { fade, slide } from 'svelte/transition';
  import type { TreeNode } from '../lib/data/selectors';
  import { ms } from '../lib/motion';
  import { wordLook } from '../lib/status';
  import { kindWords } from '../lib/vocabulary';
  import Icon from './Icon.svelte';
  import Mark from './Mark.svelte';
  import OutlineNode from './OutlineNode.svelte';

  let {
    node,
    depth = 0,
    selected = null,
    expand,
    forced,
    marks,
    onmark,
    onpick,
    onview,
  }: {
    node: TreeNode;
    depth?: number;
    selected?: string | null;
    /** 'auto' opens project and group and leaves each feature closed; 'all' and 'none' are the buttons above the tree. */
    expand: 'auto' | 'all' | 'none';
    /** Keys that must be open so the chosen item is visible. */
    forced: Set<string>;
    /** Branches the person opened or closed by hand since the last choice. */
    marks: Map<string, boolean>;
    onmark: (key: string, open: boolean) => void;
    onpick: (key: string) => void;
    onview: (key: string) => void;
  } = $props();

  const look = $derived(wordLook(node.status));
  const open = $derived(marks.get(node.key) ?? (expand === 'all' || forced.has(node.key) || (expand === 'auto' && depth < 2)));
  const pickable = $derived(node.kind !== 'gap' && node.kind !== 'project');
  const SHORT: Record<string, string> = { bo: 'Objective', group: 'Group', feat: 'Feature', ac: 'Criterion', task: 'Task', project: 'Project' };
  const label = $derived(node.kind === 'gap' ? node.title : (SHORT[node.kind] ?? kindWords(node.kind)));
</script>

{#snippet row()}
  <span class="o-kind">{label}</span>
  {#if node.status}<Mark shape={look.shape} />{/if}
  <span class="o-name">{node.kind === 'gap' ? '' : node.title}</span>
  {#if node.foreign}<span class="chip">{node.foreign}</span>{/if}
  {#if node.counts}<span class="o-count" title="Criteria and tasks">{node.counts.ac} {node.counts.ac === 1 ? 'criterion' : 'criteria'} · {node.counts.task} {node.counts.task === 1 ? 'task' : 'tasks'}</span>{/if}
{/snippet}

{#snippet eye()}
  {#if pickable && node.kind !== 'code'}<button class="o-eye" type="button" aria-label={`View ${node.title}`} title="View" onclick={() => onview(node.key)}><Icon name="eye" size="sm" /></button>{/if}
{/snippet}

{#if node.children.length}
  <div class="o-branch">
    <div class="o-summary" class:picked={selected === node.key} data-key={node.key}>
      <button class="o-chev" type="button" aria-expanded={open} aria-label={`${open ? 'Close' : 'Open'} ${node.title}`} onclick={() => onmark(node.key, !open)}></button>
      {#if pickable}<button class="o-row" type="button" aria-current={selected === node.key ? 'true' : undefined} onclick={() => onpick(node.key)}>{@render row()}</button>{:else}<button class="o-row" type="button" onclick={() => onmark(node.key, !open)}>{@render row()}</button>{/if}
      {@render eye()}
    </div>
    <!-- A closed branch draws nothing below it, so a thousand criteria cost nothing until a feature is opened. -->
    {#if open}
      <ul transition:slide={{ duration: ms(200) }}>
        {#each node.children as child (child.key)}
          <li animate:flip={{ duration: ms(200) }} in:fade={{ duration: ms(160) }}><OutlineNode node={child} depth={depth + 1} {selected} {expand} {forced} {marks} {onmark} {onpick} {onview} /></li>
        {/each}
      </ul>
    {/if}
  </div>
{:else if pickable}
  <div class="o-line" class:picked={selected === node.key} data-key={node.key}>
    <button class="o-row leaf" type="button" aria-current={selected === node.key ? 'true' : undefined} onclick={() => onpick(node.key)}>{@render row()}</button>
    {@render eye()}
  </div>
{:else}
  <div class="o-row leaf">{@render row()}</div>
{/if}
