/** Scroll-only assembly: begin when the sculpture is in view, including phones. */
export function assemblyProgress(scrollY, stageDocumentTop, stageHeight, viewportHeight) {
  const start = Math.max(0, stageDocumentTop - viewportHeight * .55);
  const distance = Math.max(1, Math.min(stageHeight, viewportHeight) * .65);
  return Math.max(0, Math.min(1, (scrollY - start) / distance));
}
