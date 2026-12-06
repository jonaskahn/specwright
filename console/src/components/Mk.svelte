<script lang="ts">
  // A status shape. Always beside a word or inside a labelled control: shape, never colour alone.
  let { kind }: { kind: string } = $props();
</script>

<i class="st {kind}" aria-hidden="true"></i>
