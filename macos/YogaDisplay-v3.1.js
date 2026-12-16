ObjC.import('AppKit')
ObjC.import('CoreGraphics')
ObjC.bindFunction('CGDisplayCopyAllDisplayModes',['id',['uint32_t','id']])
ObjC.bindFunction('CGDisplayCopyDisplayMode',['id',['uint32_t']])
ObjC.bindFunction('CGDisplayModeGetRefreshRate',['double',['id']])
ObjC.bindFunction('CGDisplayModeIsUsableForDesktopGUI',['bool',['id']])
ObjC.bindFunction('CGConfigureDisplayWithDisplayMode',['int',['void *','uint32_t','id','void *']])
for (var key of ['Width','Height','PixelWidth','PixelHeight']) {
    ObjC.bindFunction('CGDisplayModeGet'+key,['size_t',['id']])
}
function describe(m) {
    return {
        w:$.CGDisplayModeGetWidth(m), h:$.CGDisplayModeGetHeight(m),
        pw:$.CGDisplayModeGetPixelWidth(m), ph:$.CGDisplayModeGetPixelHeight(m),
        hz:$.CGDisplayModeGetRefreshRate(m)
    }
}
ObjC.bindFunction('CGDisplayModeGetIOFlags',['uint32_t',['id']])
ObjC.bindFunction('CGDisplayModeGetIODisplayModeID',['int32_t',['id']])
ObjC.bindFunction('CGDisplayCreateUUIDFromDisplayID',['id',['uint32_t']])
var choices=[100,110,125,133,150,160,175,200,225,250,275,300]
function dims(w,h){return w+' × '+h}
function hz(r){return r>0?(Math.round(r*100)/100)+' Hz':'自适应刷新率'}
function same(a,b){return a.w===b.w && a.h===b.h && a.pw===b.pw && a.ph===b.ph && Math.abs(a.hz-b.hz)<0.1}
function get(d){return describe($.CGDisplayCopyDisplayMode(d))}
function pct(p){return (Math.round(10*p)/10)+'%'}
function uid(d){return $.CGDisplayCreateUUIDFromDisplayID(d).description.js.slice(-36)}
function name(x){return dims(x.w,x.h)+' 点    ·    '+(x.pw===x.w*2?'HiDPI':'标准')}
function estimate(ref,x){return 100*ref.pw/x.w}
function pick(s,ref,requested){
    var best=null, cost=Infinity
    for(var a of s.modes){
        var x=a.x, p=estimate(ref,x),v=100*ref.ph/x.h
        var delta=Math.max(Math.abs(requested-p),Math.abs(requested-v))
        if(delta>Math.max(3,requested*.03))continue
        var score=delta+(x.pw===x.w?0.18:0)
        if(score<cost){best=a;cost=score}
    }
    return best
}
function classify(s){
    var seen={},res=[],nat=null
    s.modes.sort(function(a,b){return b.x.w-a.x.w||b.x.h-a.x.h||b.x.pw-a.x.pw})
    for(var a of s.modes){
        var x=a.x, k=dims(x.pw,x.ph)
        if(a.native&&(!nat||x.pw>nat.pw))nat=x
        if(!seen[k]){res.push(x);seen[k]=true}
    }
    if(!nat&&s.internal)nat=res.find(function(r){return r.pw===2944&&r.ph===1840})
    s.native=nat
    s.base=nat||res.find(function(r){return r.pw===s.before.pw&&r.ph===s.before.ph})||res[0]
    s.refs=res.sort(function(a,b){return b.pw-a.pw||b.ph-a.ph})
    s.home=s.refs.findIndex(r=>r.pw===s.base.pw&&r.ph===s.base.ph)
    return s
}
// Yoga built-in only. WindowServer on 27.3 provided these nine pairs of
// safe-aperture modes. The panel scales their content and offsets the cursor.
// Use physical rendering sizes: CoreGraphics can renumber mode IDs.
function avoidInsets(s) {
    var n=s.modes.some(function(q){return q.native&&q.x.pw===2944&&q.x.ph===1840})
    s.yogaPanel=!!(s.internal&&n)
    s.omitted=0
    if(!s.yogaPanel)return s
    var skip=['1958x1224','2204x1376','2448x1530','2572x1606','2816x1760',
              '3062x1912','3214x2008','3428x2142','3674x2296']
    var good=s.modes.filter(function(item){return skip.indexOf(item.x.pw+'x'+item.x.ph)<0})
    s.omitted=s.modes.length-good.length
    s.modes=good
    s.recover=!good.some(m=>same(m.x,s.before))
    return s
}
function checkPanel(s,item){
    if(!s.yogaPanel)return
    var d=s.d, panel=null
    $.NSRunLoop.currentRunLoop.runUntilDate($.NSDate.dateWithTimeIntervalSinceNow(0.35))
    var list=$.NSScreen.screens
    for(var i=0;i<list.count;i++){
        var a=list.objectAtIndex(i)
        if(Number(a.deviceDescription.objectForKey('NSScreenNumber').js)===d)panel=a
    }
    if(!panel||!same(get(d),item.x))throw Error('屏幕状态发生变化，已取消保存。')
    // Additional check on OS versions that expose the aperture indicator.
    var inset=false
    try{inset=!!Number(panel.valueForKey('_isSafeAperture').js)}catch(_){}
    if(inset)throw Error('此模式会预留开孔区域，可能造成指针偏移，已取消保存。')
}
function collect(d,title){
    if(!$.CGDisplayIsOnline(d)||!$.CGDisplayIsActive(d)||$.CGDisplayIsInMirrorSet(d))return null
    var cur=get(d), raw=$.kCGDisplayShowDuplicateLowResolutionModes,key='',opts={}
    for(var k=0;k<$.CFStringGetLength(raw);k++)key+=String.fromCharCode($.CFStringGetCharacterAtIndex(raw,k))
    opts[key]=true
    var all=$.CGDisplayCopyAllDisplayModes(d,$(opts)), modes=[], seen={}
    for(var i=0;i<all.count;i++) {
        var m=all.objectAtIndex(i)
        if(!$.CGDisplayModeIsUsableForDesktopGUI(m)) continue
        var a=describe(m),scale=a.pw/a.w
        if(!a.w||!a.h||!a.pw||!a.ph||a.w<800||a.h<540||Math.abs(a.hz-cur.hz)>=.1||
           (scale!==1&&scale!==2)||a.ph!==a.h*scale||Math.abs((a.w/a.h)/(cur.w/cur.h)-1)>.012)continue
        var mk=[a.pw,a.ph,a.w,a.h].join('/'),native=!!($.CGDisplayModeGetIOFlags(m)&0x02000000)
        if(!seen[mk]){
            var item={mode:m,x:a,native:native,id:$.CGDisplayModeGetIODisplayModeID(m)}
            modes.push(item)
            seen[mk]=item
        }else if(native)seen[mk].native=true
    }
    if(!modes.length || !modes.some(a=>same(a.x,cur)))return null
    return classify(avoidInsets({d:d,identity:uid(d),title:title,internal:!!$.CGDisplayIsBuiltin(d),before:cur,modes:modes,keeper:all}))
}
function screens(){
    var all=$.NSScreen.screens, found=[], n=0
    for(var i=0;i<all.count;i++){
        var display=all.objectAtIndex(i), d=Number(display.deviceDescription.objectForKey('NSScreenNumber').js)
        var title=$.CGDisplayIsBuiltin(d)?'Yoga 内置 OLED':'外接屏 '+(++n)+'    ·    '+display.localizedName.js
        var s=collect(d,title)
        if(s)found.push(s)
    }
    if(!found.length)throw Error('没有可独立调节的显示器。请先关闭镜像，使用扩展桌面。')
    return found
}
function verify(s){
    var d=s.d
    if(!$.CGDisplayIsOnline(d)||!$.CGDisplayIsActive(d)||$.CGDisplayIsInMirrorSet(d)||s.identity!==uid(d))
        throw Error('显示器连接或镜像状态已变，请重新打开。')
}
function setMode(s,item,scope){
    verify(s)
    var d=s.d,c=collect(d,s.title)
    var fresh=c && c.modes.find(function(m){return same(m.x,item.x)&&m.id===item.id})
    if(!fresh)throw Error('系统已更改可用档位，请重新打开。')
    var cfg=Ref(), rc=$.CGBeginDisplayConfiguration(cfg)
    if(rc!==0) throw new Error('无法开始显示配置（'+rc+'）')
    var pending=true
    try {
        rc=$.CGConfigureDisplayWithDisplayMode(cfg[0],d,fresh.mode,null)
        if(rc!==0) throw new Error('无法选择此模式（'+rc+'）')
        rc=$.CGCompleteDisplayConfiguration(cfg[0],scope)
        pending=false
        if(rc!==0) throw new Error('不能应用当前设置（'+rc+'）')
    } finally { if(pending) $.CGCancelDisplayConfiguration(cfg[0]) }
    for(var i=0;i<16;i++) {
        $.NSThread.sleepForTimeInterval(0.15)
        if(same(get(d),fresh.x))return
    }
    throw new Error('系统未确认所选显示模式。')
}
function label(text,x,y,w,h,size,bold) {
    var l=$.NSTextField.labelWithString(text)
    l.frame=$.NSMakeRect(x,y,w,h)
    l.font=bold ? $.NSFont.boldSystemFontOfSize(size) : $.NSFont.systemFontOfSize(size)
    l.textColor=bold?$.NSColor.labelColor:$.NSColor.secondaryLabelColor
    return l
}
function createUI(screens){
    var a=$.NSAlert.alloc.init
    a.messageText='Yoga 显示缩放'
    a.informativeText='先选显示器，再按屏幕分辨率调整文字和图标。'
    var view=$.NSView.alloc.initWithFrame($.NSMakeRect(0,0,456,302))
    function txt(s,x,y,w,h,sz,b){var f=label(s,x,y,w,h,sz,b);view.addSubview(f);return f}
    function popup(y){var p=$.NSPopUpButton.alloc.initWithFramePullsDown($.NSMakeRect(109,y,344,28),false);view.addSubview(p);return p}
    var screen=popup(267),resolution=popup(224),scaling=popup(181),actual=popup(86)
    txt('显示器',3,270,100,22,13,true)
    txt('分辨率基准',3,227,100,22,13,true)
    txt('缩放比例',3,184,100,22,13,true)
    txt('桌面大小',3,144,100,22,13,false)
    var logic=txt('',111,140,341,30,16,true)
    var summary=txt('',3,117,452,21,12,false)
    txt('可用档位',3,89,101,22,13,true)
    var active=txt('',3,54,450,22,12,false)
    var note=txt('',3,30,450,21,12,false)
    txt('只调整选中的屏幕。试用 15 秒未确认将自动恢复。',3,6,450,21,12,false)
    var s,ref,opts=[],selected
    for(var d of screens)screen.addItemWithTitle(d.title+'    ·    '+hz(d.before.hz))
    function fill(){
        var x=selected.x,p=estimate(ref,x)
        note.stringValue=!s.yogaPanel?'按所选分辨率换算，实际比例以系统提供的档位为准。':
            (s.recover?'当前使用了避让模式，建议点“恢复推荐”再试用。':
            ((x.pw===2944&&x.ph===1840)?'原生像素输出。已过滤可能造成指针偏移的避让模式。':
            '该档位会缩放画面，可能增加 CPU 占用。恢复推荐可回到原生大小。'))
        logic.stringValue=dims(x.w,x.h)+' 点    ·    '+pct(p)
        summary.stringValue='渲染 '+dims(x.pw,x.ph)+'    ·    '+(x.pw===2*x.w?'HiDPI（2 倍）':'标准（1 倍）')+'    ·    '+hz(x.hz)
        actual.selectItemAtIndex(s.modes.indexOf(selected))
        var pos=opts.findIndex(q=>q.item===selected)
        scaling.selectItemAtIndex(pos<0?0:pos)
    }
    function rebuild(desired){
        ref=s.refs[Number(resolution.indexOfSelectedItem)]
        opts=[{item:null,rate:0}]
        scaling.removeAllItems
        scaling.addItemWithTitle('按实际档位选择…')
        actual.removeAllItems
        for(var item of s.modes)actual.addItemWithTitle(name(item.x)+'    ·    '+pct(estimate(ref,item.x)))
        for(var p of choices){
            var a=pick(s,ref,p)
            if(!a||opts.some(q=>q.item===a))continue
            var delta=estimate(ref,a.x)
            var title=p+'%'+(Math.abs(delta-p)>=.05?'    ·    实际 '+pct(delta):'')
            if(a.x.pw===a.x.w*2)title+='    HiDPI'
            if(p===200&&s.internal&&ref===s.refs[s.home])title+='    推荐'
            scaling.addItemWithTitle(title)
            opts.push({item:a,rate:p})
        }
        if(desired){
            var exact=opts.find(q=>q.rate===desired)
            if(exact)selected=exact.item
            else if(opts.length>1)selected=opts.slice(1).sort((a,b)=>Math.abs(a.rate-desired)-Math.abs(b.rate-desired))[0].item
        }
        fill()
    }
    function changeScreen(){
        s=screens[Number(screen.indexOfSelectedItem)]
        resolution.removeAllItems
        for(var x of s.refs){
            var k=dims(x.pw,x.ph)
            var label=x===s.refs[s.home]?(s.native?'    原生':'    当前基准'):s.native&&x.pw>s.native.pw?'    超采样':''
            resolution.addItemWithTitle(k+label)
        }
        resolution.selectItemAtIndex(s.home)
        selected=s.modes.find(x=>same(x.x,s.before))||s.modes.find(m=>m.native&&m.x.w===1472&&m.x.h===920)
        if(!selected)throw Error("没有可安全恢复的档位。")
        active.stringValue='当前桌面 '+name(s.before)+'    ·    '+(s.native?'原生 ':'基准 ')+dims(s.base.pw,s.base.ph)
        rebuild(0)
    }
    function choose(mode){selected=mode||selected;fill()}
    function home(){
        resolution.selectItemAtIndex(s.home)
        rebuild(s.internal||s.base.pw>=3600?200:100)
    }
    function resolve(){var q=opts[Number(scaling.indexOfSelectedItem)];rebuild(q.rate||Math.round(estimate(ref,selected.x)))}
    ObjC.registerSubclass({name:'YogaDisplayControllerV31',methods:{
       'onScreen:':{types:['void',['id']],implementation:function(_){changeScreen()}},
       'onRef:':{types:['void',['id']],implementation:function(_){resolve()}},
       'onScale:':{types:['void',['id']],implementation:function(_){choose(opts[Number(scaling.indexOfSelectedItem)].item)}},
       'onMode:':{types:['void',['id']],implementation:function(_){choose(s.modes[Number(actual.indexOfSelectedItem)])}}
    }})
    var ctrl=$.YogaDisplayControllerV31.alloc.init
    for(var pair of [[screen,'onScreen:'],[resolution,'onRef:'],[scaling,'onScale:'],[actual,'onMode:']]){
        pair[0].target=ctrl;pair[0].action=pair[1]
    }
    screen.selectItemAtIndex(0);changeScreen()
    a.accessoryView=view
    a.addButtonWithTitle('试用')
    a.addButtonWithTitle('取消')
    a.addButtonWithTitle('恢复推荐')
    return {alert:a,delegate:ctrl,native:home,read:function(){return {s:s,item:selected,ref:ref}},
        test:function(){
            var results=[]
            for(var i=0;i<screens.length;i++){
                screen.selectItemAtIndex(i);changeScreen()
                var modes=0,combos=0,steps={}
                if(s.recover?(!selected.native||selected.x.w!==1472):!same(selected.x,s.before))throw Error('initial')
                for(var j=0;j<s.refs.length;j++){
                    resolution.selectItemAtIndex(j);resolve()
                    for(var k=1;k<opts.length;k++){
                        scaling.selectItemAtIndex(k)
                        choose(opts[k].item)
                        if(selected!==s.modes[Number(actual.indexOfSelectedItem)]||Number(scaling.indexOfSelectedItem)!==k)throw Error('scale lookup')
                        if(j===s.home)steps[opts[k].rate]=[selected.x.w,selected.x.h,pct(estimate(ref,selected.x))]
                        combos++
                    }
                }
                for(var m of s.modes){choose(m);if(selected!==m)throw Error('mode');modes++}
                home()
                if(s.internal && s.base.pw===2944 && selected.x.w!==1472)throw Error('default mode')
                results.push({builtin:s.internal,omitted:s.omitted,refs:s.refs.length,modes:modes,combos:combos,steps:steps})
            }
            return results
        }}
}
function run(argv){
    var test=argv&&argv[0]==='--check',app=Application.currentApplication()
    app.includeStandardAdditions=true
    try{
        var list=screens(),panel=createUI(list)
        if(test)return JSON.stringify(panel.test())
        app.activate()
        var answer=Number(panel.alert.runModal)
        if(answer===1002)panel.native()
        else if(answer!==1000)return
        var o=panel.read(),s=o.s,item=o.item,x=item.x
        verify(s)
        if(!same(get(s.d),s.before))throw Error('当前显示模式已变化，请重新打开。')
        if(!same(s.before,x)){
            setMode(s,item,$.kCGConfigureForAppOnly)
            checkPanel(s,item)
            var r=app.displayDialog(s.title+'\n保留 '+name(x)+'（'+pct(estimate(o.ref,x))+'）吗？\n15 秒内未确认会自动恢复。',{
                withTitle:'Yoga 显示缩放',buttons:['恢复原设置','保留并保存'],defaultButton:'保留并保存',cancelButton:'恢复原设置',givingUpAfter:15
            })
            if(!r || r.gaveUp || r.buttonReturned!=='保留并保存')return
            verify(s)
            if(!same(get(s.d),x))throw Error('试用期间模式已改变，没有保存。')
        }
        checkPanel(s,item)
        setMode(s,item,$.kCGConfigurePermanently)
    }catch(e){
        if(test)throw e
        if(e.errorNumber!==-128)app.displayAlert('显示模式没有保存',{message:String(e)})
    }
}
