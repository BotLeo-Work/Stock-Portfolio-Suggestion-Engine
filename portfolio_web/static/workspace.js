/* Content is visible until the observer is installed. Motion is reversible. */
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
const regions = [...document.querySelectorAll('.intro, .inputs, .allocation-panel > *, .output > section:not(.allocation-panel), .result-pair > section, .reading-guide')];
if ('IntersectionObserver' in window) {
  const visible = new WeakMap();
  const reveal = region => {
    const show = reduceMotion.matches || visible.get(region) || region.contains(document.activeElement);
    region.classList.toggle('is-revealed', Boolean(show));
  };
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      visible.set(entry.target, entry.isIntersecting);
      reveal(entry.target);
    }
  }, {threshold:0, rootMargin:'0px 0px -40px 0px'});
  for (const region of regions) {
    const rect = region.getBoundingClientRect();
    visible.set(region, rect.bottom > 0 && rect.top < innerHeight - 40);
    reveal(region);
    region.addEventListener('focusin',()=>region.classList.add('is-revealed'));
    region.addEventListener('focusout',event=>{
      if (!region.contains(event.relatedTarget)) {
        region.classList.toggle('is-revealed', reduceMotion.matches || Boolean(visible.get(region)));
      }
    });
    observer.observe(region);
    region.classList.add('scroll-region');
  }
  reduceMotion.addEventListener('change',()=>regions.forEach(reveal));
}
