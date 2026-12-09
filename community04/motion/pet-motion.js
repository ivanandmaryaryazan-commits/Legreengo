/* Pet Community 0.8.5 — GSAP + Lenis; native touch and reduced-motion fallback. */
(() => {
  "use strict";
  const G = window.gsap, ST = window.ScrollTrigger;
  if (!G || !ST || !document.body || window.PET_MOTION_READY) return;
  G.registerPlugin(ST);
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const narrow = window.matchMedia("(max-width: 760px)");
  const fine = window.matchMedia("(pointer: fine)");
  const hero = document.querySelector(".editorial #hero");
  const layers = hero ? [...hero.querySelectorAll(".layer[data-depth]")] : [];
  const toggles = [...document.querySelectorAll("#motion,[data-pet-motion-toggle]")];
  const storageKey = "pet-community-motion";
  let preference = true;
  try { preference = localStorage.getItem(storageKey) !== "off"; } catch (_) {}
  let ctx = null, observers = [], removeHandlers = [], menuTween = null, sloganTween = null;
  let active = false;
  let lenis = null, lenisTick = null;
  const stopLenis = () => {
    if (lenisTick) { G.ticker.remove(lenisTick); lenisTick = null; }
    if (lenis) { lenis.destroy(); lenis = null; }
    document.body.dataset.petScroll = "native";
    G.ticker.lagSmoothing(500,33);
  };
  const startLenis = () => {
    if (typeof window.Lenis !== "function" || document.querySelector('[data-living="pro"]') || document.documentElement.dataset.livingScroll === "native") return;
    try {
      lenis = new window.Lenis({autoRaf:false, smoothWheel:true, syncTouch:false, lerp:0.11, wheelMultiplier:0.9, infinite:false, anchors:false,
        prevent: node => node instanceof Element && node.matches("#site-nav,textarea,input,select,dialog,[role=dialog],[data-lenis-prevent],.modal,.scrollable,iframe")});
      lenis.on("scroll", ST.update);
      lenisTick = time => lenis && lenis.raf(time * 1000);
      G.ticker.add(lenisTick);
      G.ticker.lagSmoothing(0);
      document.body.dataset.petScroll = "lenis";
    } catch (e) {
      stopLenis();
      console.warn("Pet Community: native scrolling fallback",e);
    }
  };
  const state = {x: 0, y: 0, scrollY: 0};
  const paint = () => layers.forEach(l => {
    const d = Number(l.dataset.depth) || 0;
    l.style.setProperty("--x", (state.x*d).toFixed(2)+"px");
    l.style.setProperty("--y", ((state.y+state.scrollY)*d).toFixed(2)+"px");
  });
  const clean = () => {
    active = false;
    stopLenis();
    observers.forEach(o => o.disconnect()); observers = [];
    removeHandlers.forEach(f => f()); removeHandlers = [];
    if (menuTween) { menuTween.revert(); menuTween = null; }
    if (sloganTween) { sloganTween.revert(); sloganTween = null; }
    if (ctx) { ctx.revert(); ctx = null; }
    G.killTweensOf(state);
    state.x = state.y = state.scrollY = 0;
    layers.forEach(l => { l.style.removeProperty("--x"); l.style.removeProperty("--y"); });
  };
  const clamp = (v,lo,hi) => Math.max(lo,Math.min(hi,v));
  const animateOnce = (elements, offset=9) => {
    const list = [...elements];
    if (!list.length) return;
    ST.batch(list, {
      start:"top 94%", once:true, interval:0.06, batchMax:6,
      onEnter: batch => {
        if (!active) return;
        // Register event-time tweens with the context so disabling motion restores content.
        ctx.add(() => G.fromTo(batch,{opacity:0.74,y:offset},{opacity:1,y:0,duration:0.34,stagger:0.035,ease:"power2.out",clearProps:"transform,opacity",overwrite:"auto"}));
      }
    });
  };
  const start = () => {
    active = true;
    const mobile = narrow.matches;
    // Create the context before registering callbacks that may run immediately.
    ctx = G.context(() => {});
    ctx.add(() => {
      if (hero) {
        const copy = hero.querySelector(".hero-copy");
        if (copy) G.fromTo(copy,{opacity:0.82,y:8},{opacity:1,y:0,duration:0.48,ease:"power2.out",clearProps:"transform,opacity"});
        const updateScroll = () => {
          if (!active) return;
          const r = hero.getBoundingClientRect();
          const scale = mobile ? 0.055 : 0.09;
          const v = clamp((-r.top+90)*scale,mobile?-7:-12,mobile?10:21);
          G.to(state,{scrollY:v,duration:0.45,ease:"power2.out",onUpdate:paint,overwrite:"auto"});
        };
        ST.create({trigger:hero,start:"top bottom",end:"bottom top",onUpdate:updateScroll,onRefresh:updateScroll});
        updateScroll();
        if (fine.matches && !mobile) {
          const move = e => {
            if (!active || e.pointerType === "touch") return;
            const r = hero.getBoundingClientRect();
            const x = clamp((e.clientX-r.left-r.width/2)/r.width*25,-13,13);
            const y = clamp((e.clientY-r.top-r.height/2)/r.height*18,-9,9);
            G.to(state,{x,y,duration:0.42,ease:"power3.out",onUpdate:paint,overwrite:"auto"});
          };
          const leave = () => G.to(state,{x:0,y:0,duration:0.5,ease:"power2.out",onUpdate:paint,overwrite:"auto"});
          hero.addEventListener("pointermove",move,{passive:true});
          hero.addEventListener("pointerleave",leave,{passive:true});
          removeHandlers.push(()=>hero.removeEventListener("pointermove",move),()=>hero.removeEventListener("pointerleave",leave));
        }
        const slogan = hero.querySelector("#slogan"), sub = hero.querySelector("#sub");
        if (slogan) {
          const obs = new MutationObserver(() => {
            if (!active) return;
            if (sloganTween) sloganTween.kill();
            sloganTween=G.fromTo([slogan,sub].filter(Boolean),{opacity:0.72,y:5},{opacity:1,y:0,duration:0.28,ease:"power2.out",clearProps:"transform,opacity",overwrite:"auto"});
          });
          obs.observe(slogan,{childList:true,characterData:true,subtree:true}); observers.push(obs);
        }
      }
      animateOnce(document.querySelectorAll(".editorial .tile,.flag-card,.flag-feature,.shortcutrow > a,.servicegrid > a"),mobile?6:10);
      animateOnce(document.querySelectorAll(".demo-role-card,.demo-metrics > a,.quickgrid > a"),6);
      animateOnce(document.querySelectorAll("[data-lo-reveal]"),6);
      animateOnce(document.querySelectorAll(".home-club,.sl-post,.sl-pethero,.sl-focus,.sl-tool,.sl-journalcover,.sl-article,.sl-signalgrid,.sl-orbitdetail,.sl-atlasindex section,.sl-dispatchstream article,.sl-workshopsteps section"),8);
    });
    const nav = document.getElementById("site-nav");
    if (nav && mobile) {
      const o = new MutationObserver(() => {
        if (!active || !nav.classList.contains("show")) return;
        if (menuTween) menuTween.kill();
        menuTween = G.fromTo(nav,{x:-18,opacity:0.88},{x:0,opacity:1,duration:0.23,ease:"power2.out",clearProps:"transform,opacity",overwrite:"auto"});
      });
      o.observe(nav,{attributes:true,attributeFilter:["class"]}); observers.push(o);
    }
    startLenis();
    ST.refresh();
  };
  const update = () => {
    clean();
    const enabled = preference && !reduce.matches;
    document.body.classList.toggle("motionoff",!enabled);
    document.body.dataset.petMotion = enabled ? "gsap" : "off";
    toggles.forEach(b => {
      b.setAttribute("aria-pressed",String(enabled));
      b.disabled = reduce.matches;
      b.textContent = reduce.matches ? "Движение отключено системой" : enabled ? "Эффекты: вкл." : "Эффекты: выкл.";
    });
    if (enabled) start();
  };
  toggles.forEach(b => b.addEventListener("click", () => {
    if (reduce.matches) return;
    preference=!preference;
    try { localStorage.setItem(storageKey, preference?"on":"off"); } catch (_) {}
    update();
  }));
  [reduce,narrow,fine].forEach(m=>m.addEventListener("change",update));
  update();
  window.PET_MOTION_READY = true;
})();
