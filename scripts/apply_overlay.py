#!/usr/bin/env python3
"""Install a RAM search overlay into a pinned GBA.emu checkout."""
import argparse
from pathlib import Path

HEADER = r'''#pragma once
#include "GBASys.hh"
#include <cstdint>
#include <vector>
namespace GbaMemorySearch {
struct Frozen { uint8_t region, width; uint32_t offset, value; };
inline std::vector<Frozen> frozen;
inline uint8_t* data(uint8_t r) { return r == 0 ? gGba.mem.workRAM : gGba.mem.internalRAM; }
inline size_t size(uint8_t r) { return r == 0 ? sizeof(gGba.mem.workRAM) : sizeof(gGba.mem.internalRAM); }
inline uint32_t read(uint8_t r, uint32_t o, uint8_t w) {
 uint32_t v{}; for(uint8_t i=0;i<w;i++) v |= uint32_t(data(r)[o+i]) << (8*i); return v;
}
inline void write(uint8_t r,uint32_t o,uint8_t w,uint32_t v) {
 for(uint8_t i=0;i<w;i++) data(r)[o+i]=uint8_t(v>>(8*i));
}
inline void toggle(uint8_t r,uint32_t o,uint8_t w,uint32_t v) {
 for(auto i=frozen.begin();i!=frozen.end();++i) if(i->region==r&&i->offset==o&&i->width==w){frozen.erase(i);return;}
 frozen.push_back({r,w,o,v});
}
inline void setFrozen(uint8_t r,uint32_t o,uint8_t w,uint32_t v) {
 for(auto& f:frozen) if(f.region==r&&f.offset==o&&f.width==w) f.value=v;
}
inline void clear() { frozen.clear(); }
inline void apply() { for(const auto& f:frozen) if(f.offset+f.width<=size(f.region)) write(f.region,f.offset,f.width,f.value); }
}
'''

CPP = r'''
namespace {
struct GbaCandidate { uint8_t region{}; uint32_t offset{}, previous{}; };
enum class GbaFilter { Changed, Same, Up, Down };
std::vector<GbaCandidate> gbaCandidates;
uint8_t gbaMemoryValueWidth=1;
uint32_t gbaSearchValue{};
bool gbaScanReady{};
uint32_t gbaMask(){ return gbaMemoryValueWidth==4?0xffffffffu:((1u<<(gbaMemoryValueWidth*8))-1u); }
bool gbaParse(const char* s,uint32_t& v){
 if(!s||!*s)return false; char* e{}; int b=(s[0]=='0'&&(s[1]=='x'||s[1]=='X'))?16:10;
 auto n=std::strtoull(s,&e,b); if(e==s||*e||n>0xffffffffull)return false; v=uint32_t(n); return true;
}
void gbaResetScan(){gbaCandidates.clear();gbaScanReady=false;}
size_t gbaExact(){
 if(!gbaScanReady){
  gbaCandidates.clear();
  for(uint8_t r=0;r<2;r++) for(uint32_t o=0;o<=GbaMemorySearch::size(r)-gbaMemoryValueWidth;o++){
   auto v=GbaMemorySearch::read(r,o,gbaMemoryValueWidth); if(v==gbaSearchValue)gbaCandidates.push_back({r,o,v});
  }
  gbaScanReady=true;
 } else std::erase_if(gbaCandidates,[](GbaCandidate& c){
  auto v=GbaMemorySearch::read(c.region,c.offset,gbaMemoryValueWidth); if(v!=gbaSearchValue)return true; c.previous=v; return false;
 });
 return gbaCandidates.size();
}
size_t gbaUnknown(){
 gbaCandidates.clear();
 for(uint8_t r=0;r<2;r++) for(uint32_t o=0;o<=GbaMemorySearch::size(r)-gbaMemoryValueWidth;o++)
  gbaCandidates.push_back({r,o,GbaMemorySearch::read(r,o,gbaMemoryValueWidth)});
 gbaScanReady=true; return gbaCandidates.size();
}
size_t gbaRefine(GbaFilter f){
 std::erase_if(gbaCandidates,[f](GbaCandidate& c){
  auto v=GbaMemorySearch::read(c.region,c.offset,gbaMemoryValueWidth);
  bool ok=f==GbaFilter::Changed?v!=c.previous:f==GbaFilter::Same?v==c.previous:f==GbaFilter::Up?v>c.previous:v<c.previous;
  if(ok)c.previous=v; return !ok;
 });
 return gbaCandidates.size();
}
uint32_t gbaAddress(const GbaCandidate& c){return (c.region?0x03000000u:0x02000000u)+c.offset;}
struct GbaResultCtx { uint8_t region,width; uint32_t offset; };
class GbaMemoryResults : public TableView, public MainAppHelper {
 std::vector<std::unique_ptr<TextMenuItem>> rows;
 std::vector<std::unique_ptr<GbaResultCtx>> ctxs;
public:
 GbaMemoryResults(ViewAttachParams a):
  TableView{"Hasil Pencarian RAM",a,[this](ItemMessage m)->ItemReply{
   return m.visit(overloaded{
    [&](const ItemsMessage&)->ItemReply{return rows.size();},
    [&](const GetItemMessage& x)->ItemReply{return rows.at(x.idx).get();}
   });
  }} {
  auto lock=app().suspendEmulationThread();
  auto count=std::min<size_t>(gbaCandidates.size(),256); rows.reserve(count*2);ctxs.reserve(count);
  for(size_t i=0;i<count;i++){
   auto c=gbaCandidates[i]; auto ctx=std::make_unique<GbaResultCtx>(GbaResultCtx{c.region,gbaMemoryValueWidth,c.offset}); auto* p=ctx.get();ctxs.emplace_back(std::move(ctx));
   auto addr=gbaAddress(c); auto val=GbaMemorySearch::read(c.region,c.offset,gbaMemoryValueWidth);
   rows.emplace_back(std::make_unique<TextMenuItem>(std::format("{:08X} = {} (ubah)",addr,val),attachParams(),
    [p](const Input::Event& e){
     auto& appRef=p;
     pushAndShowNewCollectValueInputView<const char*>(appRef?IG::ViewAttachParams{}:IG::ViewAttachParams{},e,
      "Nilai baru (0x untuk HEX)","0",[p](CollectTextInputView&,auto input){
       uint32_t v{}; uint32_t max=p->width==4?0xffffffffu:((1u<<(p->width*8))-1u);
       if(!gbaParse(input,v)||v>max)return false;
       auto* bytes=p->region?gGba.mem.internalRAM:gGba.mem.workRAM;
       (void)bytes; GbaMemorySearch::write(p->region,p->offset,p->width,v);
       GbaMemorySearch::setFrozen(p->region,p->offset,p->width,v); return true;
      });
    }));
   rows.emplace_back(std::make_unique<TextMenuItem>(std::format("Freeze {:08X}",addr),attachParams(),
    [p](const Input::Event&){auto lock=gSystem().suspendEmulationThread();auto v=GbaMemorySearch::read(p->region,p->offset,p->width);GbaMemorySearch::toggle(p->region,p->offset,p->width,v);}));
  }
 }
};
class GbaMemorySearchView : public TableView, public MainAppHelper {
 TextHeadingMenuItem status{"Pilih nilai dan mulai scan",attachParams()};
 TextMenuItem valueItem{"Nilai (desimal / 0xHEX)",attachParams(),[this](const Input::Event& e){
  pushAndShowNewCollectValueInputView<const char*>(attachParams(),e,"Nilai pencarian",std::to_string(gbaSearchValue),
   [this](CollectTextInputView&,auto s){uint32_t v{};if(!gbaParse(s,v)||v>gbaMask())return false;gbaSearchValue=v;return true;});
 }};
 TextMenuItem widthItem{"Ukuran: 8-bit",attachParams(),[this](const Input::Event&){
  gbaMemoryValueWidth=gbaMemoryValueWidth==1?2:gbaMemoryValueWidth==2?4:1;gbaSearchValue&=gbaMask();gbaResetScan();
  widthItem.compile(std::format("Ukuran: {}-bit",gbaMemoryValueWidth*8));status.compile("Scan direset");
 }};
 TextMenuItem exact{"Scan nilai tepat",attachParams(),[this](const Input::Event&){
  size_t n;{auto lock=app().suspendEmulationThread();n=gbaExact();}
  status.compile(std::format("{} hasil",n));app().postMessage(false,std::format("{} alamat",n));
 }};
 TextMenuItem unknown{"Scan nilai awal belum diketahui",attachParams(),[this](const Input::Event&){
  size_t n;{auto lock=app().suspendEmulationThread();n=gbaUnknown();}
  status.compile(std::format("{} hasil awal",n));app().postMessage(false,std::format("{} alamat",n));
 }};
 TextMenuItem changed{"Filter: berubah",attachParams(),[this](const Input::Event&){refine(GbaFilter::Changed);}};
 TextMenuItem same{"Filter: tetap",attachParams(),[this](const Input::Event&){refine(GbaFilter::Same);}};
 TextMenuItem up{"Filter: meningkat",attachParams(),[this](const Input::Event&){refine(GbaFilter::Up);}};
 TextMenuItem down{"Filter: menurun",attachParams(),[this](const Input::Event&){refine(GbaFilter::Down);}};
 TextMenuItem results{"Lihat hasil (maks. 256)",attachParams(),[this](const Input::Event& e){
  if(gbaScanReady)pushAndShow(makeView<GbaMemoryResults>(),e);else app().postErrorMessage("Mulai scan dahulu");
 }};
 TextMenuItem clear{"Lepas semua freeze",attachParams(),[this](const Input::Event&){
  auto lock=app().suspendEmulationThread();GbaMemorySearch::clear();app().postMessage(false,"Freeze dilepas");
 }};
 StaticArrayList<MenuItem*,11> items;
 void refine(GbaFilter f){
  if(!gbaScanReady){app().postErrorMessage("Mulai scan dahulu");return;}
  size_t n;{auto lock=app().suspendEmulationThread();n=gbaRefine(f);}
  status.compile(std::format("{} alamat tersisa",n));app().postMessage(false,std::format("{} alamat",n));
 }
public:
 GbaMemorySearchView(ViewAttachParams a):TableView{"Pencarian Memori GBA",a,items}{
  items.emplace_back(&valueItem);items.emplace_back(&widthItem);items.emplace_back(&status);
  items.emplace_back(&exact);items.emplace_back(&unknown);items.emplace_back(&changed);items.emplace_back(&same);
  items.emplace_back(&up);items.emplace_back(&down);items.emplace_back(&results);items.emplace_back(&clear);
 }
};
}
'''

def replace_once(data, old, new, label):
    if new in data: return data
    if data.count(old)!=1: raise RuntimeError(f"{label}: anchor not unique")
    return data.replace(old,new,1)

def apply(root):
    d=root/"GBA.emu"/"src"/"main"
    menu=d/"EmuMenuViews.cc"; main=d/"Main.cc"
    if not menu.is_file() or not main.is_file(): raise FileNotFoundError("Not a GBA.emu source checkout")
    h=d/"GbaMemorySearch.hh"
    if h.exists() and h.read_text()!=HEADER: raise RuntimeError("Refusing to overwrite existing GbaMemorySearch.hh")
    h.write_text(HEADER)
    m=menu.read_text()
    m=replace_once(m,'#include "GBASys.hh"','#include "GBASys.hh"\n#include "GbaMemorySearch.hh"\n#include <cstdlib>',"menu includes")
    m=replace_once(m,"class ConsoleOptionView : public TableView, public MainAppHelper",CPP+"\nclass ConsoleOptionView : public TableView, public MainAppHelper","search view")
    marker="class CustomSystemActionsView : public SystemActionsView\n{\n\tTextMenuItem options"
    action='''class CustomSystemActionsView : public SystemActionsView
{
    TextMenuItem memorySearch{"Pencarian Memori", attachParams(), [this](const Input::Event& e)
    {
        if(system().hasContent()) pushAndShow(makeView<GbaMemorySearchView>(),e);
        else app().postErrorMessage("Muat game GBA dahulu");
    }};
\tTextMenuItem options'''
    m=replace_once(m,marker,action,"menu action")
    m=replace_once(m,"\t\titem.emplace_back(&options);\n\t\tloadStandardItems();","\t\titem.emplace_back(&memorySearch);\n\t\titem.emplace_back(&options);\n\t\tloadStandardItems();","menu registration")
    menu.write_text(m)
    s=main.read_text()
    s=replace_once(s,"#include <sys/mman.h>","#include <sys/mman.h>\n#include \"GbaMemorySearch.hh\"","Main include")
    s=replace_once(s,"\tCPULoop(gGba, taskCtx, video, audio);","\tCPULoop(gGba, taskCtx, video, audio);\n\tGbaMemorySearch::apply();","freeze hook")
    main.write_text(s)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("upstream",type=Path);apply(p.parse_args().upstream)
