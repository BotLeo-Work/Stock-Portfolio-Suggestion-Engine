import { assemblyProgress } from './home-motion.mjs';
/* Optional visual enhancement. The HTML/SVG and builder work without this file. */
const hero = document.querySelector('.home-hero');
const stage = hero?.querySelector('.sculpture-stage');
const motionToggle = hero?.querySelector('.sculpture-motion');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const finePointer = matchMedia('(hover: hover) and (pointer: fine)');
let destroy = () => {};
let generation = 0;

async function startScene() {
  const run = ++generation;
  destroy();
  if (!stage || reduced.matches) return;
  try {
    const THREE = await import('./vendor/three-r180/three.module.min.js');
    if (run !== generation || reduced.matches) return;
    const css = getComputedStyle(document.documentElement);
    const color = name => css.getPropertyValue(`--color-${name}`).trim();
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 50);
    camera.position.set(0, 0, 9);
    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'low-power' });
    renderer.setPixelRatio(Math.min(devicePixelRatio, finePointer.matches ? 1.5 : 1));
    stage.append(renderer.domElement);
    const group = new THREE.Group();
    scene.add(group);
    // Local studio reflections give glass a visible edge without remote textures.
    const studio = new THREE.Scene();
    studio.background = new THREE.Color(color('home-field'));
    const softboxes = [];
    for (const [x, y, z, width, height] of [[-4, 3, 4, .8, 6], [4, 2, 2, .6, 5], [0, 6, -3, 4, .8]]) {
      const box = new THREE.Mesh(new THREE.PlaneGeometry(width, height), new THREE.MeshBasicMaterial({color:color('ink'), side:THREE.DoubleSide}));
      box.position.set(x, y, z); box.lookAt(0, 0, 0); studio.add(box); softboxes.push(box);
    }
    const pmrem = new THREE.PMREMGenerator(renderer);
    const environment = pmrem.fromScene(studio, .02);
    scene.environment = environment.texture;
    softboxes.forEach(box => {box.geometry.dispose(); box.material.dispose();});
    pmrem.dispose();
    scene.add(new THREE.HemisphereLight(0xffffff, 0x273448, 1.2));
    const light = new THREE.DirectionalLight(0xffffff, 1.8);
    light.position.set(3, 5, 7); scene.add(light);
    const pieces = [];
    for (let i = 0; i < 4; i++) {
      const a = i * Math.PI / 2 + 0.035;
      const b = (i + 1) * Math.PI / 2 - 0.035;
      const shape = new THREE.Shape();
      shape.absarc(0, 0, 1.8, a, b, false);
      shape.absarc(0, 0, .82, b, a, true); shape.closePath();
      const geometry = new THREE.ExtrudeGeometry(shape, { depth: .30, bevelEnabled: true, bevelThickness: .035, bevelSize: .035, bevelSegments: 2, steps: 1, curveSegments: 32 });
      const tint = new THREE.Color(color(`chart${i + 1}`)).lerp(new THREE.Color(color('hover')), .45);
      const material = new THREE.MeshPhysicalMaterial({color:tint, metalness:.02, roughness:.08, transmission:.9, thickness:.8, ior:1.45, transparent:true, opacity:.78, clearcoat:1, clearcoatRoughness:.08, envMapIntensity:1.3});
      const mesh = new THREE.Mesh(geometry, material);
      group.add(mesh); pieces.push(mesh);
    }
    const orbit = new THREE.Mesh(new THREE.TorusGeometry(2.15, .009, 6, 96), new THREE.MeshStandardMaterial({color:color('gold'),metalness:.6,roughness:.4}));
    orbit.position.z = -.16; group.add(orbit);
    let frame = 0, visible = true, disposed = false;
    let floating = true, motionTime = 0, lastTime = 0;
    let pointerX = 0, pointerY = 0, tiltX = 0, tiltY = 0;
    const labels = [...stage.querySelectorAll('.sculpture-label')];
    const labelPoint = new THREE.Vector3();
    const draw = (now = 0) => {
      frame = 0;
      if (disposed || !visible || document.hidden) return;
      const rect = stage.getBoundingClientRect();
      const progress = assemblyProgress(window.scrollY, rect.top + window.scrollY, rect.height, window.innerHeight);
      if (floating) motionTime += Math.min(.05, Math.max(0, now - lastTime) * .001);
      lastTime = now;
      const time = motionTime;
      tiltX += (pointerX - tiltX) * .12; tiltY += (pointerY - tiltY) * .12;
      group.rotation.set(-.52 + tiltY * .085 + progress * .16, .18 + tiltX * .085, -.32 + progress * .12);
      group.position.y = Math.sin(time * .65) * .07;
      pieces.forEach((piece, i) => {
        const a = (i + .5) * Math.PI / 2;
        const gap = .04 + .62 * (1 - progress);
        piece.position.set(Math.cos(a) * gap, Math.sin(a) * gap + Math.sin(time * .85 + i * Math.PI / 2) * .045, (1 - progress) * (i % 2 ? .3 : -.3));
      });
      group.updateMatrixWorld(true);
      labels.forEach((label, i) => {
        const a = (i + .5) * Math.PI / 2;
        labelPoint.set(Math.cos(a) * 2.3, Math.sin(a) * 2.3, .2).add(pieces[i].position);
        group.localToWorld(labelPoint); labelPoint.project(camera);
        label.style.left = `${Math.max(14, Math.min(86, (labelPoint.x * .5 + .5) * 100))}%`;
        label.style.top = `${Math.max(10, Math.min(90, (-labelPoint.y * .5 + .5) * 100))}%`;
      });
      try { renderer.render(scene, camera); stage.classList.add('is-ready'); if (motionToggle) motionToggle.hidden = false; }
      catch { destroy(); return; }
      if (floating || Math.abs(pointerX-tiltX) + Math.abs(pointerY-tiltY) > .002) schedule();
    };
    const schedule = () => { if (!frame && !disposed && visible && !document.hidden) frame = requestAnimationFrame(draw); };
    const resize = () => {
      const {width, height} = stage.getBoundingClientRect();
      if (!width || !height) return;
      renderer.setSize(width, height, false); camera.aspect = width / height; camera.updateProjectionMatrix(); schedule();
    };
    const pointer = e => {
      if (!finePointer.matches) return;
      const r = stage.getBoundingClientRect(); pointerX = ((e.clientX-r.left)/r.width-.5)*2; pointerY = ((e.clientY-r.top)/r.height-.5)*2; schedule();
    };
    const leave = () => { pointerX = pointerY = 0; schedule(); };
    const visibility = () => { if (document.hidden) cancelAnimationFrame(frame), frame = 0; else schedule(); };
    const observer = new IntersectionObserver(entries => { visible = entries[0].isIntersecting; if (visible) schedule(); else {cancelAnimationFrame(frame);frame = 0;} });
    observer.observe(hero);
    const sizes = new ResizeObserver(resize); sizes.observe(stage);
    const lost = e => { e.preventDefault(); destroy(); };
    const toggleFloating = () => {
      floating = !floating;
      motionToggle.textContent = floating ? 'Pause floating motion' : 'Resume floating motion';
      motionToggle.setAttribute('aria-pressed', String(!floating));
      schedule();
    };
    if (motionToggle) {
      motionToggle.textContent = 'Pause floating motion'; motionToggle.setAttribute('aria-pressed', 'false');
      motionToggle.addEventListener('click', toggleFloating);
    }
    stage.addEventListener('pointermove', pointer); stage.addEventListener('pointerleave', leave);
    window.addEventListener('scroll', schedule, {passive:true}); document.addEventListener('visibilitychange',visibility);
    renderer.domElement.addEventListener('webglcontextlost',lost);
    destroy = () => {
      if (disposed) return; disposed = true; cancelAnimationFrame(frame);
      observer.disconnect(); sizes.disconnect();
      window.removeEventListener('scroll',schedule); document.removeEventListener('visibilitychange',visibility);
      stage.removeEventListener('pointermove',pointer); stage.removeEventListener('pointerleave',leave);
      renderer.domElement.removeEventListener('webglcontextlost',lost);
      if (motionToggle) {motionToggle.removeEventListener('click',toggleFloating); motionToggle.hidden = true;}
      group.traverse(object => {object.geometry?.dispose(); object.material?.dispose();});
      environment.dispose();
      renderer.dispose(); renderer.domElement.remove(); stage.classList.remove('is-ready');
      labels.forEach(label => {label.style.removeProperty('left'); label.style.removeProperty('top');});
    };
    resize(); schedule();
  } catch { stage?.classList.remove('is-ready'); stage?.querySelector('canvas')?.remove(); }
}
if (hero) {
  startScene(); reduced.addEventListener('change',startScene);
  window.addEventListener('pagehide',() => {generation++;destroy();});
  window.addEventListener('pageshow',event => {if(event.persisted) startScene();});
}
