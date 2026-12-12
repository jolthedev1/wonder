/* Wonder theme: small interactions only. Native Shopify cart and checkout do the commerce. */
(() => {
  const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const toast = msg => { const t = $("[data-toast]"); if (!t) return; t.textContent = msg; t.classList.add("on"); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("on"), 2800); };

  // header: border on scroll, menu on phones
  const hdr = $("[data-header]"), menu = $("[data-menu]"), nav = $("#nav");
  addEventListener("scroll", () => hdr && hdr.classList.toggle("scrolled", scrollY > 8), {passive: true});
  menu && menu.addEventListener("click", () => { const open = menu.getAttribute("aria-expanded") !== "true"; menu.setAttribute("aria-expanded", open); nav.classList.toggle("open", open); });

  // gentle reveal as things scroll into view
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), {rootMargin: "0px 0px -8% 0px"});
    $$(".reveal").forEach((el, i) => { el.style.transitionDelay = `${(i % 3) * 70}ms`; io.observe(el); });
  } else $$(".reveal").forEach(el => el.classList.add("in"));

  // look closer: any [data-full] inside a gallery opens full screen
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-gallery] [data-full]"); if (!b) return;
    const box = document.createElement("div"); box.className = "lightbox"; box.innerHTML = `<img src="${b.dataset.full}" alt=""><button type="button" aria-label="Close">×</button>`;
    const close = () => { box.classList.remove("on"); setTimeout(() => box.remove(), 250); document.removeEventListener("keydown", esc); };
    const esc = ev => ev.key === "Escape" && close();
    box.addEventListener("click", close); document.addEventListener("keydown", esc); document.body.append(box); requestAnimationFrame(() => box.classList.add("on")); $("button", box).focus();
  });

  // product gallery dots on phones
  const track = $("[data-track]"), dots = $$("[data-dots] i");
  track && dots.length && track.addEventListener("scroll", () => { const i = Math.round(track.scrollLeft / track.clientWidth); dots.forEach((d, k) => d.classList.toggle("on", k === i)); }, {passive: true});

  // sticky buy bar once the main button has scrolled away
  const add = $("[data-add]"), sticky = $("[data-sticky]");
  if (add && sticky && "IntersectionObserver" in window) {
    new IntersectionObserver(([e]) => sticky.classList.toggle("on", !e.isIntersecting && e.boundingClientRect.top < 0)).observe(add);
    $("[data-sticky-add]", sticky)?.addEventListener("click", () => add.click());
  }

  // choosing options selects the matching variant (id, availability)
  $$("[data-product-form]").forEach(form => {
    const data = $("[data-variants]", form), idIn = $("[data-variant-id]", form), btn = $("[data-add]", form); if (!data || !idIn) return;
    const variants = JSON.parse(data.textContent || "[]");
    form.addEventListener("change", () => {
      const chosen = $$("fieldset.opt", form).map(f => $("input:checked", f)?.value);
      const v = variants.find(v => chosen.every((c, i) => c == null || v[`option${i + 1}`] === c));
      if (v) { idIn.value = v.id; btn.disabled = !v.available; }
    });
  });

  // add to bag with Shopify's Ajax cart; falls back to the normal form post
  $$("[data-product-form]").forEach(form => form.addEventListener("submit", async e => {
    if (window.WONDER_PREVIEW) { e.preventDefault(); return toast("Preview: the bag and checkout are Shopify's own and work on the live store."); }
    e.preventDefault(); const btn = $("[data-add]", form); btn.disabled = true;
    try {
      const r = await fetch((window.Shopify?.routes?.root || "/") + "cart/add.js", {method: "POST", body: new FormData(form), headers: {Accept: "application/json"}});
      if (!r.ok) throw new Error((await r.json()).description || "Could not add");
      const c = await (await fetch((window.Shopify?.routes?.root || "/") + "cart.js")).json();
      $$("[data-cart-count]").forEach(n => n.textContent = c.item_count); toast("Added to your bag");
    } catch (err) { toast(err.message); } finally { btn.disabled = false; }
  }));
})();
