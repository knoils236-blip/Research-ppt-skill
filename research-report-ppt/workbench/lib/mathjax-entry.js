// MathJax 3.2.2, Apache-2.0. Rebuild from this directory with mathjax-full@3.2.2 and esbuild@0.25.12:
// esbuild mathjax-entry.js --bundle --minify --platform=browser --format=iife --outfile=mathjax-tex-svg.js
import {mathjax} from 'mathjax-full/js/mathjax.js';
import {TeX} from 'mathjax-full/js/input/tex.js';
import {SVG} from 'mathjax-full/js/output/svg.js';
import {liteAdaptor} from 'mathjax-full/js/adaptors/liteAdaptor.js';
import {RegisterHTMLHandler} from 'mathjax-full/js/handlers/html.js';
import 'mathjax-full/js/input/tex/ams/AmsConfiguration.js';
import 'mathjax-full/js/input/tex/boldsymbol/BoldsymbolConfiguration.js';

const adapter = liteAdaptor();
RegisterHTMLHandler(adapter);
const input = new TeX({
  packages: ['base','ams','boldsymbol'],
  formatError(_jax,error) { throw new Error(error.message); }
});
const doc = mathjax.document('', {
  InputJax:input, OutputJax:new SVG({fontCache:'none'})
});
globalThis.renderEquation = source => {
  let tex = source.trim();
  for (const [left,right] of [['$$','$$'],['\\[','\\]'],['\\(','\\)'],['$','$']]) {
    if(tex.startsWith(left) && tex.endsWith(right)) {
      tex=tex.slice(left.length,-right.length).trim();
      break;
    }
  }
  if (!tex) throw new Error('公式为空');
  input.reset();
  const root=adapter.firstChild(doc.convert(tex,{display:true}));
  const view=adapter.getAttribute(root,'viewBox');
  if (!view) throw new Error('无法解析公式');
  // MathJax SVG uses 1000 units per em. Include margin for italic overhang.
  const [x,y,w,h]=view.split(/\s+/).map(Number);
  if (!(w>0 && h>0)) throw new Error('公式没有可见内容');
  adapter.setAttribute(root,'viewBox',[x-100,y-80,w+200,h+160].join(' '));
  adapter.setAttribute(root,'width',String((w+200)/10));
  adapter.setAttribute(root,'height',String((h+160)/10));
  adapter.setAttribute(root,'color','#101b30');
  const svg=adapter.outerHTML(root);
  if (/data-mml-node="merror"/.test(svg)) throw new Error('公式包含无法排版的命令');
  return {tex,svg,width:(w+200)/1000,height:(h+160)/1000};
};
