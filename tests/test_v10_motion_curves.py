import subprocess
import unittest
from pathlib import Path


class MotionCurves(unittest.TestCase):
    def check_js(self, code):
        script = """
        global.window = global;
        require('./web/stage/core.js');
        const assert = require('node:assert/strict');
        const C = CineCore, f = C.applyEase, v = C.sampleCurveVelocity;
        const near = (x,y,tol=1e-6) => assert(Math.abs(x-y)<tol, x+' vs '+y);
        """
        subprocess.run(['node', '-e', script + code], check=True, cwd=Path(__file__).resolve().parents[1])

    def test_velocity_and_extrema(self):
        self.check_js("""
        near(v('50/50',.5,1e-5),2);
        near(v('80/80',.5,1e-5),5);
        const snap = C.aeEase(100,100);
        assert(snap(.25)<.05 && snap(.75)>.95);
        near(snap(.5),.5);
        assert(v('100/100',.5)>4*v('ease_in_out',.5));
        near(v('0/100',.12,1e-5),2.055,.01);
        for(const s of ['100/100','0/100','100/0']){
          for(const x of [0,.5,1]) assert(Number.isFinite(v(s,x)) && v(s,x)>0);
        }
        for(let i=0;i<100;i++){
          const t=i/100;
          assert(v('0/100',t)>v('0/100',t+.01));
          near(f(t,'100/0'),1-f(1-t,'0/100'));
          near(f(t,'0/100'),3*Math.cbrt(t)**2-2*t);
        }
        """)

    def test_names_css_and_legacy(self):
        self.check_js("""
        for(const t of [-1,0,.01,.33,.5,.72,.99,1,2]){
          for(const [name,fn] of Object.entries({linear:C.easeLinear,ease_in:C.easeIn,
            ease_out:C.easeOut,ease_in_out:C.easeInOut,ease_out_back:C.easeOutBack})){
            assert.equal(f(t,name),fn(t));
          }
          for(const [name,spec] of Object.entries({ae_snap:'100/100',ae_charge:'100/33',
            ae_glide:'33/100',ae_cue_out:'0/100',ae_drop_in:'100/0'})) near(f(t,name),f(t,spec));
          near(f(t,'85/100'),f(t,'cubic-bezier(.85, 0, 0, 1)'));
          near(f(t,'cubic-bezier(bad)'),C.easeInOut(t));
        }
        """)

    def test_momentum_at_peak(self):
        self.check_js("""
        require('./web/stage/runtime.js');
        const at = CineStageRuntime.momentumAt;
        near(at(-.22).progress,0);
        near(at(0).progress,.5);
        near(at(.22).progress,1);
        near(at(-.22).zoom,1);
        near(at(-1e-12).zoom,1.38);
        near(at(0).zoom,.78);
        near(at(.22).zoom,1);
        for(const fps of [24,30,60]) {
          const step = 1/fps;
          const left = .5-at(-step).progress, right = at(step).progress-.5;
          near(left,right);
          assert(left > at(-step).progress-at(-2*step).progress);
          assert(right > at(2*step).progress-at(step).progress);
          assert(at(-step).zoom > at(-2*step).zoom);
          assert(at(step).zoom > at(0).zoom);
        }
        """)
