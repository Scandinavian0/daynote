<script lang="ts">
  import type { Snippet } from "svelte";
  import Icon from "./Icon.svelte";

  let { value, onsave, controls }: {
    value: string;
    onsave: (text: string) => void;
    controls: Snippet<[Snippet]>;
  } = $props();
  const id = $props.id();
  let note: HTMLTextAreaElement;
  let toggle: HTMLButtonElement;
  let expanded = $state(false);
  const action = $derived(expanded ? "恢复备注高度" : "展开备注");
  let pointerDown = false;
  let manualHeight = $state<number>();
  let drag: { id: number; startY: number; height: number } | undefined;

  function reveal() {
    note.scrollIntoView({ block: "nearest" });
  }

  // Keep the handle in reach on short panels, without moving it mid-drag.
  $effect(() => {
    if (!expanded) return;
    const observer = new ResizeObserver(() => {
      if (drag) return;
      if (document.activeElement === toggle) toggle.scrollIntoView({ block: "nearest" });
      // If the list cannot fit both rows of controls, keep the text in view first.
      reveal();
    });
    observer.observe(note);
    return () => observer.disconnect();
  });

  function reset() {
    expanded = false;
    manualHeight = undefined;
    drag = undefined;
  }

  // Keep the next row or button under the pointer until it receives the release.
  function release(e: PointerEvent) {
    pointerDown = false;
    if (drag) {
      drag = undefined;
      reveal();
    } else if (document.activeElement !== note && !e.composedPath().includes(toggle)) {
      // A text selection may end outside the field while the field still has focus.
      reset();
    }
  }

  function leave(e: FocusEvent) {
    if (!pointerDown && e.relatedTarget !== note && e.relatedTarget !== toggle) reset();
    if (e.currentTarget === note && note.value !== value) onsave(note.value);
  }

  function resize(pixels: number) {
    // Keep a manual choice proportional to the window, within the list's CSS limits.
    expanded = true;
    manualHeight = (100 * Math.max(34, pixels)) / window.innerHeight;
  }

  function startDrag(e: PointerEvent & { currentTarget: HTMLElement }) {
    if (e.button !== 0 || !e.isPrimary) return;
    e.preventDefault();
    const height = note.getBoundingClientRect().height;
    drag = { id: e.pointerId, startY: e.clientY, height };
    e.currentTarget.setPointerCapture(e.pointerId);
    resize(height);
    note.focus({ preventScroll: true });
  }

  function move(e: PointerEvent) {
    if (drag?.id === e.pointerId) resize(drag.height + e.clientY - drag.startY);
  }

  function adjust(e: KeyboardEvent) {
    if (!e.altKey || e.isComposing || !["ArrowUp", "ArrowDown"].includes(e.key)) return;
    e.preventDefault();
    resize(note.getBoundingClientRect().height + (e.key === "ArrowUp" ? -24 : 24));
  }
</script>

<svelte:window
  onpointerdowncapture={() => (pointerDown = true)}
  onpointerupcapture={release}
  onpointercancel={release}
  onblur={() => { pointerDown = false; note.blur(); reset(); }}
/>

<div class="note">
  <textarea
    {id}
    bind:this={note}
    class:expanded
    class:manual={manualHeight !== undefined}
    style:height={manualHeight === undefined ? null : `${manualHeight}vh`}
    rows="2"
    placeholder="备注…"
    {value}
    aria-label="备注"
    aria-keyshortcuts="Alt+ArrowUp Alt+ArrowDown"
    onblur={leave}
    onkeydown={adjust}
  ></textarea>
  <div
    class="resize"
    aria-hidden="true"
    title="上下拖动调整备注高度"
    onpointerdown={startDrag}
    onpointermove={move}
  ></div>
</div>

{#snippet toggleButton()}
  <button
    bind:this={toggle}
    type="button"
    class="chip"
    class:on={expanded}
    title={action}
    aria-label={action}
    aria-controls={id}
    aria-expanded={expanded}
    onblur={leave}
    onclick={() => expanded ? reset() : (expanded = true)}
  >
    <Icon name={expanded ? "restore" : "expand"} size={15} />
  </button>
{/snippet}

{@render controls(toggleButton)}

<style>
  .note {
    position: relative;
  }
  button {
    padding-inline: 8px;
    scroll-margin-block-end: 10px;
  }
  textarea {
    display: block;
    width: 100%;
    padding: 7px 9px;
    font-size: 12.5px;
    line-height: 1.5;
    color: var(--text-2);
    border-radius: var(--r-sm);
    background: rgba(0, 0, 0, 0.18);
    border: 1px solid transparent;
    field-sizing: content;
    scroll-margin-block: 8px;
    min-height: 34px;
    /* Leave room for at least one more line even with the daily note open. */
    max-height: min(120px, 60cqh - 24px);
  }
  textarea:focus {
    border-color: var(--line-strong);
    color: var(--text);
  }
  textarea.expanded {
    color: var(--text);
    min-height: min(180px, 60cqh);
    max-height: 60cqh;
  }
  textarea.manual {
    min-height: 34px;
    max-height: 85cqh;
  }
  .resize {
    position: absolute;
    inset: auto 8px -6px;
    height: 12px;
    display: grid;
    place-items: center;
    cursor: ns-resize;
    touch-action: none;
  }
  .resize::after {
    content: "";
    width: 32px;
    height: 3px;
    border-radius: 3px;
    background: var(--text-3);
  }
  .resize:hover::after,
  .resize:active::after {
    background: var(--accent);
  }
</style>
