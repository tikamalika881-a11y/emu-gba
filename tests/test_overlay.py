import importlib.util, tempfile, unittest
from pathlib import Path
P=Path(__file__).resolve().parents[1]/"scripts"/"apply_overlay.py"
spec=importlib.util.spec_from_file_location("overlay",P); mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class OverlayTest(unittest.TestCase):
 def test_patch_and_idempotence(self):
  with tempfile.TemporaryDirectory() as t:
   d=Path(t)/"GBA.emu"/"src"/"main";d.mkdir(parents=True)
   (d/"EmuMenuViews.cc").write_text('#include "GBASys.hh"\nclass ConsoleOptionView : public TableView, public MainAppHelper\nclass CustomSystemActionsView : public SystemActionsView\n{\n\tTextMenuItem options\n\t\titem.emplace_back(&options);\n\t\tloadStandardItems();\n')
   (d/"Main.cc").write_text('#include <sys/mman.h>\n\tCPULoop(gGba, taskCtx, video, audio);\n')
   mod.apply(Path(t))
   a=(d/"EmuMenuViews.cc").read_text();b=(d/"Main.cc").read_text()
   self.assertIn("Pencarian Memori",a);self.assertIn("GbaMemorySearch::apply();",b)
   old=(a,b);mod.apply(Path(t));self.assertEqual(old,((d/"EmuMenuViews.cc").read_text(),(d/"Main.cc").read_text()))
if __name__=="__main__":unittest.main()
