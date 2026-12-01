const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const source = fs.readFileSync('portfolio_web/static/workspace.js','utf8');
function setup({supported=true,reduced=false}={}) {
  const classes = new Set(); const events={}; let callback;
  const region={classList:{add(c){classes.add(c);},toggle(c,on){on?classes.add(c):classes.delete(c);}},
    getBoundingClientRect(){return {top:900,bottom:1100};},
    contains(el){return el===region;},addEventListener(name,fn){events[name]=fn;}};
  const media={matches:reduced,addEventListener(name,fn){this.change=fn;}};
  const document={querySelectorAll(){return [region];},activeElement:null};
  const window=supported?{IntersectionObserver:true}:{};
  vm.runInNewContext(source,{window,document,innerHeight:800,matchMedia(){return media;},
    IntersectionObserver:class {constructor(fn){callback=fn;}observe(){}}});
  return {classes,events,region,media,document,intersect(on){callback([{target:region,isIntersecting:on}]);}};
}
test('offscreen hidden, entering revealed, leaving hidden, reentering revealed',()=>{
  const state=setup();assert.ok(state.classes.has('scroll-region'));
  assert.ok(!state.classes.has('is-revealed'));
  for(const visible of [true,false,true,false]){
    state.intersect(visible);assert.equal(state.classes.has('is-revealed'),visible);
  }
});
test('reduced motion keeps offscreen components revealed and can change live',()=>{
  const state=setup({reduced:true});state.intersect(false);assert.ok(state.classes.has('is-revealed'));
  state.media.matches=false;state.media.change();assert.ok(!state.classes.has('is-revealed'));
});
test('keyboard focus prevents an offscreen form disappearing',()=>{
  const state=setup();state.document.activeElement=state.region;
  state.events.focusin();state.intersect(false);assert.ok(state.classes.has('is-revealed'));
  state.document.activeElement=null;state.events.focusout({relatedTarget:null});assert.ok(!state.classes.has('is-revealed'));
});
test('unsupported observers do not opt content into hidden styles',()=>{
  const state=setup({supported:false});assert.ok(!state.classes.has('scroll-region'));
});
