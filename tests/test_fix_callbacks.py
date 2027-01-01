import tempfile
import unittest
import subprocess
import sys
from pathlib import Path

class FixCallbackTest(unittest.TestCase):
 def test_callback_wiring(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t); d=root/"GBA.emu"/"src"/"main"; d.mkdir(parents=True)
   (d/"GbaMemorySearch.hh").write_text('#pragma once\n#include "GBASys.hh"\n')
   (d/"EmuMenuViews.cc").write_text('''struct GbaResultCtx { uint8_t region,width; uint32_t offset; };
std::make_unique<GbaResultCtx>(GbaResultCtx{c.region,gbaMemoryValueWidth,c.offset})
     auto& appRef=p;
     pushAndShowNewCollectValueInputView<const char*>(appRef?IG::ViewAttachParams{}:IG::ViewAttachParams{},e,
      "Nilai baru (0x untuk HEX)","0",[p](CollectTextInputView&,auto input){
       auto* bytes=p->region?gGba.mem.internalRAM:gGba.mem.workRAM;
       (void)bytes; GbaMemorySearch::write(p->region,p->offset,p->width,v);
       GbaMemorySearch::setFrozen(p->region,p->offset,p->width,v); return true;
      });
[p](const Input::Event&){auto lock=gSystem().suspendEmulationThread();auto v=GbaMemorySearch::read(p->region,p->offset,p->width);GbaMemorySearch::toggle(p->region,p->offset,p->width,v);}
pushAndShowNewCollectValueInputView<const char*>(attachParams(),e,"Nilai pencarian",std::to_string(gbaSearchValue),
   [this](CollectTextInputView&,auto s){''')
   script=Path(__file__).resolve().parents[1]/"scripts"/"fix_callbacks.py"
   subprocess.run([sys.executable,str(script)],cwd=root,check=True)
   out=(d/"EmuMenuViews.cc").read_text()
   self.assertIn("GbaMemoryResults* view",out)
   self.assertIn("pushAndShowNewCollectTextInputView",out)
   self.assertNotIn("gSystem()",out)
   self.assertNotIn("appRef",out)
if __name__=="__main__": unittest.main()
