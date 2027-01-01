#!/usr/bin/env python3
"""Fix up result callbacks after the base GBA memory overlay is applied."""
from pathlib import Path

p = Path("GBA.emu/src/main/EmuMenuViews.cc")
s = p.read_text()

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
    "std::make_unique<GbaResultCtx>(GbaResultCtx{c.region,gbaWidth,c.offset})",
    "std::make_unique<GbaResultCtx>(GbaResultCtx{this,c.region,gbaWidth,c.offset})",
    "result context initialization",
)
once(
    '''     auto& appRef=p;
     pushAndShowNewCollectValueInputView<const char*>(appRef?IG::ViewAttachParams{}:IG::ViewAttachParams{},e,
      "Nilai baru (0x untuk HEX)","0",[p](CollectTextInputView&,auto input){''',
    '''     pushAndShowNewCollectValueInputView<const char*>(p->view->attachParams(),e,
      "Nilai baru (0x untuk HEX)",std::to_string(GbaMemorySearch::read(p->region,p->offset,p->width)),[p](CollectTextInputView&,auto input){''',
    "edit-value dialog",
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

p.write_text(s)
