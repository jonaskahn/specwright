<script lang="ts">
  import { MOOD_WORD, type Mood } from '../lib/model';
  import Mk from './Mk.svelte';

  let { mood }: { mood: Mood } = $props();
  const tone: Record<Mood, string> = { done: 'ok', prog: 'accent', block: 'bad', wait: 'warn', todo: '' };
</script>

<span class="pill {tone[mood]}"><Mk kind={mood} />{MOOD_WORD[mood]}</span>
