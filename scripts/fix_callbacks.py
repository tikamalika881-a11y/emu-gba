#!/usr/bin/env python3
"""Complete the GBA memory-search UI callback wiring."""
from pathlib import Path

menu_path = Path("GBA.emu/src/main/EmuMenuViews.cc")
header_path = Path("GBA.emu/src/main/GbaMemorySearch.hh")
s = menu_path.read_text()
h = header_path.read_text()
if "#include <cstddef>" not in h:
    h = h.replace('#include "GBASys.hh"\n', '#include "GBASys.hh"\n#include <cstddef>\n', 1)
    header_path.write_text(h)

def once(old, new, label):
    global s
    if new in s:
        return
    if s.count(old) != 1:
        raise RuntimeError(f"{label}: expected one match, got {s.count(old)}")
    s = s.replace(old, new, 1)

once(
    "struct GbaResultCtx { uint8_t region,width; uint32_t offset; };",
    "class GbaMemoryResults;\nstruct GbaResultCtx { GbaMemoryResults* view{}; uint8_t region,width; uint32_t offset; };",
    "result context",
)
once(
    "std::make_unique<GbaResultCtx>(GbaResultCtx{c.region,gbaMemoryValueWidth,c.offset})",
    "std::make_unique<GbaResultCtx>(GbaResultCtx{this,c.region,gbaMemoryValueWidth,c.offset})",
    "result context initialization",
)
once(
    '''     auto& appRef=p;
     pushAndShowNewCollectValueInputView<const char*>(appRef?IG::ViewAttachParams{}:IG::ViewAttachParams{},e,
      "Nilai baru (0x untuk HEX)","0",[p](CollectTextInputView&,auto input){''',
    '''     pushAndShowNewCollectTextInputView(p->view->attachParams(),e,
      "Nilai baru (0x untuk HEX)",std::to_string(GbaMemorySearch::read(p->region,p->offset,p->width)).c_str(),[p](CollectTextInputView&,const char* input){''',
    "edit-value text dialog",
)
once(
    '''       auto* bytes=p->region?gGba.mem.internalRAM:gGba.mem.workRAM;
       (void)bytes; GbaMemorySearch::write(p->region,p->offset,p->width,v);
       GbaMemorySearch::setFrozen(p->region,p->offset,p->width,v); return true;''',
    '''       auto lock=p->view->app().suspendEmulationThread();
       GbaMemorySearch::write(p->region,p->offset,p->width,v);
       GbaMemorySearch::setFrozen(p->region,p->offset,p->width,v);
       p->view->app().postMessage(false,"Nilai RAM diperbarui"); return true;''',
    "edit-value write",
)
once(
    '''[p](const Input::Event&){auto lock=gSystem().suspendEmulationThread();auto v=GbaMemorySearch::read(p->region,p->offset,p->width);GbaMemorySearch::toggle(p->region,p->offset,p->width,v);}''',
    '''[p](const Input::Event&){auto lock=p->view->app().suspendEmulationThread();auto v=GbaMemorySearch::read(p->region,p->offset,p->width);GbaMemorySearch::toggle(p->region,p->offset,p->width,v);p->view->app().postMessage(false,"Freeze RAM diubah");}''',
    "freeze callback",
)
once(
    '''pushAndShowNewCollectValueInputView<const char*>(attachParams(),e,"Nilai pencarian",std::to_string(gbaSearchValue),
   [this](CollectTextInputView&,auto s){''',
    '''pushAndShowNewCollectTextInputView(attachParams(),e,"Nilai pencarian",std::to_string(gbaSearchValue).c_str(),
   [this](CollectTextInputView&,const char* s){''',
    "search-value text dialog",
)
menu_path.write_text(s)
