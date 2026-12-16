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
function exact(o,w) {
    return o.w===w && o.h*8===w*5 && o.pw===2*o.w && o.ph===2*o.h && Math.abs(o.hz-90)<0.1
}
function enumerate(d) {
    if (!$.CGDisplayIsBuiltin(d)) throw new Error('请先将 Yoga 内屏设为主显示器。')
    var name='', raw=$.kCGDisplayShowDuplicateLowResolutionModes
    for (var k=0;k<$.CFStringGetLength(raw);k++) name+=String.fromCharCode($.CFStringGetCharacterAtIndex(raw,k))
    var opts={}
    opts[name]=true
    var list=$.CGDisplayCopyAllDisplayModes(d,$(opts))
    var profiles=[1024,1152,1280,1344,1472,1600,1680,1792,1920]
    var rows=[]
    for(var w of profiles) {
        var found=[]
        for (var j=0;j<list.count;j++) {
            var candidate=list.objectAtIndex(j)
            if (exact(describe(candidate),w) && $.CGDisplayModeIsUsableForDesktopGUI(candidate)) found.push(candidate)
        }
        if (found.length===1) rows.push({w:w,mode:found[0]})
    }
    return rows
}
function apply(d,item) {
    if (d!==$.CGMainDisplayID() || !$.CGDisplayIsBuiltin(d) || !exact(describe(item.mode),item.w)) throw new Error('屏幕状态已改变，请重新打开。')
    var cfg=Ref()
    var rc=$.CGBeginDisplayConfiguration(cfg)
    if (rc!==0) throw new Error('无法开始显示配置 '+rc)
    var pending=true
    try {
        rc=$.CGConfigureDisplayWithDisplayMode(cfg[0],d,item.mode,null)
        if (rc!==0) throw new Error('未能选择此档 '+rc)
        rc=$.CGCompleteDisplayConfiguration(cfg[0],$.kCGConfigurePermanently)
        pending=false
        if (rc!==0) throw new Error('保存失败 '+rc)
    } finally {
        if (pending) $.CGCancelDisplayConfiguration(cfg[0])
    }
    for (var i=0;i<12;i++) {
        $.NSThread.sleepForTimeInterval(0.25)
        var now=describe($.CGDisplayCopyDisplayMode(d))
        if (exact(now,item.w)) return now
    }
    throw new Error('系统没有确认新模式，请检查“显示器”设置。')
}
function label(w) {
    var labels = {1024:'最大文字', 1152:'更大文字', 1280:'大文字', 1344:'稍大文字',
        1472:'原生 2 倍 · 推荐', 1600:'稍多空间', 1680:'更多空间', 1792:'宽敞', 1920:'最多空间'}
    return w + ' × ' + (w*5/8) + '    ' + labels[w]
}
function run(argv) {
    var testing=argv && argv[0]==='--check'
    var app=Application.currentApplication()
    app.includeStandardAdditions=true
    try {
        var d=$.CGMainDisplayID(), rows=enumerate(d)
        var before=describe($.CGDisplayCopyDisplayMode(d))
        if (!rows.length) throw new Error('未识别到可用的 90 Hz 高清模式。')
        if (testing) return JSON.stringify({active:before,options:rows.map(function(r){return r.w})})
        var choices=rows.map(function(r){return label(r.w)})
        var selected=rows.filter(function(r){return exact(before,r.w)})[0]
        var recommended=rows.filter(function(r){return r.w===1472})[0] || rows[0]
        var now=before.w+' × '+before.h+(exact(before,before.w)?'  HiDPI':'')
        app.activate()
        var answer=app.chooseFromList(choices,{
            withTitle:'Yoga 显示缩放',
            withPrompt:'当前为 '+now+'。以下均为 90 Hz、2 倍 HiDPI。\n数字越小，文字和图标越大。推荐 1472 × 920。',
            defaultItems:[label((selected || recommended).w)],
            okButtonName:'应用并保存',cancelButtonName:'取消',multipleSelectionsAllowed:false,emptySelectionAllowed:false
        })
        if (!answer || !answer.length) return
        var index=choices.indexOf(answer[0])
        if(index<0) return
        var fresh=enumerate(d).filter(function(r){return r.w===rows[index].w})
        if (fresh.length!==1) throw new Error('可用模式已改变，请重试。')
        apply(d,fresh[0])
    } catch(e) {
        if (testing) throw e
        if (e.errorNumber===-128) return
        app.displayAlert('无法切换 Yoga 内屏',{message:String(e)})
    }
}
