/* Revexa motion: quiet scroll reveals only. No tilt, no ambient effects. */
(() => {
  "use strict";
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function init() {
    const targets = document.querySelectorAll(".rv-reveal");
    if (!targets.length) return;
    if (reduce || !("IntersectionObserver" in window)) return;
    const io = new IntersectionObserver((es) => es.forEach((e) => {
      if (e.isIntersecting) { e.target.style.opacity = "1"; e.target.style.transform = "none"; io.unobserve(e.target); }
    }), { threshold: 0.1 });
    targets.forEach((el) => { el.style.opacity = "0"; el.style.transform = "translateY(8px)"; el.style.transition = "opacity .45s ease, transform .45s ease"; io.observe(el); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
