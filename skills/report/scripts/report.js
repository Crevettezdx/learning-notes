/* Shared by the command line and the offline browser. No packages or network. */
'use strict';
const Report = (() => {
  const modes = {verify:'验证报告', diagnose:'问题定位报告', combined:'问题定位与复验报告'};
  const list = x => Array.isArray(x) ? x : [];
  const obj = v => v && typeof v === 'object' && !Array.isArray(v);
  const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k);
  const text = x => typeof x === 'string' && x.trim().length > 0;
  const esc = x => String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
    .replace(/"/g,'&quot;').replace(/'/g,'&#39;');
  const md = x => esc(x).replace(/[\\*_\x60{}[\]|]/g, c=>'&#'+c.charCodeAt(0)+';').replace(/\r\n?|\n/g,'<br>');
  const need = (cond,where,why) => { if (!cond) throw Error(where+' · '+why); };
  const strings = (v,where,limit=Infinity) => {
    need(text(v),where,'请填写非空文字');
    need([...v].length<=limit,where,'最多 '+limit+' 字');
    return v;
  };
  function items(v,path,optional=false) {
    if (optional && v===undefined) return [];
    need(Array.isArray(v) && (optional || v.length),path,'请提供'+(optional?'':'非空')+'数组');
    return v;
  }
  function fields(o,keys,path,max=Infinity) {
    need(obj(o),path,'应为对象');
    for (const k of keys.split(' ')) strings(o[k],path+'.'+k,max);
  }
  function entries(v,path,names='id title') {
    const seen=new Set();
    items(v,path).forEach((x,i)=>{
      fields(x,names,path+'['+i+']');
      if (names.includes('id')) {
        need(x.id.trim()===x.id && !/[,，、\s]/.test(x.id) && !seen.has(x.id),path,'编号重复或含空白、分隔符');
        seen.add(x.id);
      }
    });
    return seen;
  }
  function lines(v,path,required=false,max=Infinity) {
    items(v,path,!required).forEach((x,i)=>strings(x,path+'['+i+']',max));
  }
  const unsafeName = /[\\/:*?"<>|\x00-\x1f\x7f]/;
  const privateField = /^(password|passwd|pwd|secret|token|access_token|authorization|api[-_]?key|密码|口令|密钥)$/i;
  function audit(x,p) {
    if (obj(x)||Array.isArray(x)) {
      for(const [k,v] of Object.entries(x)){
        need(!privateField.test(k),p,'请删除凭据字段');
        if (!Array.isArray(x)) audit(k,p+'.字段名');
        audit(v,p+'.'+(k.length<32 && /^[a-zA-Z_0-9]+$/.test(k)? k:'项'));
      }
      return;
    }
    if(typeof x!=='string')return;
    const ips=x.match(/\b(?:\d{1,3}\.){3}\d{1,3}\b/g)||[];
    need(!ips.some(ip=>!['0.0.0.0','127.0.0.1'].includes(ip) && ip.split('.').every(n=>+n<256)) &&
      !/(?:^|[^\w:])(?:[a-f0-9]{1,4}:){2,}[a-f0-9:]*:[a-f0-9]{0,4}(?!\w)|\b[a-f0-9]{1,4}::[a-f0-9]+/i.test(x),p,'需隐藏服务器地址');
    need(!/(?:密码|口令|密钥|password|passwd|api[-_]?key|secret|token|authorization|cookie)["']?\s*[:：=]|\bBearer\s+\S+|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|(?:sk-|ghp_|AKIA)[\w-]{14,}|[\w-]{14,}\.[\w-]{12,}\.[\w-]{12,}/i.test(x),p,'请移除疑似凭据');
    for (const m of x.match(/[A-Za-z0-9_+!#$%^&=-]{20,}/g)||[]) {
      if (/[a-z]/.test(m) && /[A-Z]/.test(m) && /\d/.test(m) && new Set(m).size>=14 && !/^[A-Z][a-z]+(?:[A-Z][a-z]+)+\d*$/.test(m))
        throw Error(p+' · 疑似凭据串，请脱敏');
    }
    need(!/自验证|由\s*(?:AI|智能助手|ChatGPT|Claude|GPT)\s*(?:自动)?(?:生成|整理|编写|分析|定位|验证)|(?:作者|验证人|整理人)\s*[:：]?\s*(?:AI|ChatGPT|Claude|GPT)\b/i.test(x),p,'去除自动生成署名');
  }
  function pngName(name) {
    need(text(name) && !unsafeName.test(name) && /^[^.].*\.png$/i.test(name),'file','只写 shots 下的 PNG 文件名');
    audit(name,'图片名称');
    return name;
  }
  function pngSize(bytes) {
    const a = new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
    need(a.byteLength>44 && a.getUint32(0)===0x89504e47 && a.getUint32(4)===0x0d0a1a0a &&
      a.getUint32(8)===13 && a.getUint32(12)===0x49484452 && a.getUint32(16) && a.getUint32(20) &&
      a.getUint32(a.byteLength-8)===0x49454e44,'PNG','不是完整的 PNG 文件');
    return [a.getUint32(16),a.getUint32(20)];
  }
  function shares(cols,sizes) {
    const ratios=cols.map(c=>c.images.reduce((a,i)=>{
      const [w,h]=sizes.get(i.file);
      return a+h/w;
    },0));
    const fixed=cols.map(c=>(c.title?30:0)+10*(c.images.length-1)+c.images.filter(i=>i.caption).length*26);
    const usable=1040-16*(cols.length-1);
    const height=(usable+fixed.reduce((s,f,i)=>s+f/ratios[i],0))/ratios.reduce((n,r)=>n+1/r,0);
    const weights=ratios.map((r,i)=>100*(height-fixed[i])/r/usable);
    const marked=weights.reduce((s,w,i)=>s+(cols[i].main?w:0),0);
    if(marked>0 && marked<60) return weights.map((w,i)=>cols[i].main?w*60/marked:w*40/(100-marked));
    return weights;
  }
  function links(refs,ids,where) {
    const values=strings(refs,where).trim().split(/[,，、\s]+/);
    need(values.every(k=>ids.has(k)),where,'引用了不存在的编号');
    return values;
  }
  function verifyData(r,media,legacy) {
    lines(r.background,'background',true,80);
    const ids=entries(r.steps,'steps');
    const covered=new Set();
    items(r.scope,'scope').forEach((s,i)=>{
      fields(s,'point how steps','scope['+i+']');
      links(s.steps,ids,'scope['+i+'].steps').forEach(id=>covered.add(id));
    });
    r.steps.forEach((s,i)=>{
      const w='steps['+i+']';
      need(covered.has(s.id),w,'请在 scope 中引用此步骤');
      fields(s,'title action verified',w,120);
      if (legacy && s.result===undefined && !s.record && (s.images?.length||s.rows?.length)) s.result='通过';
      need(['通过','失败','阻塞','未执行'].includes(s.result),w+'.result','请明确通过、失败、阻塞或未执行');
      if(['阻塞','未执行'].includes(s.result)) {
        fields(s,'reason',w,140);
        need(!['outcome','actual','record','images','rows','evidence'].some(k=>own(s,k)),w,'未完成项只写原因和影响，勿填实测结果');
        if(own(s,'expect')) strings(s.expect,w+'.expect',120);
      } else {
        if(own(s,'outcome')){
          need(s.result==='通过' && !own(s,'expect') && !own(s,'actual'),w,'outcome 只用于预期一致的通过项，不能与 expect/actual 并用');
          fields(s,'outcome',w,120);
        } else fields(s,'expect actual',w,120);
        need(!own(s,'evidence'),w,'用 record 或标注截图提供证据');
        media(s,w);
      }
    });
    if (own(r,'conclusion')) {
      strings(r.conclusion,'conclusion');
      need(!r.steps.some(s=>s.result!=='通过') || !/^(?:本次)?(?:全部通过|全部符合|全数通过|全部验证成功)|所有(?:验证|检查|测试|功能|用例|场景|步骤|项目)(?:项)?(?:均|已|均已|全部)?通过/.test(r.conclusion),'conclusion','与步骤结果不一致');
    }
    need(!r.issues,'issues','把失败和阻塞分别列入步骤');
  }
  function diagnoseData(r,media,image,legacy) {
    lines(r.overview,'overview',true,100);
    need(r.overview.length>=3 && r.overview.length<=5,'overview','写 3–5 条，涵盖现象、影响和当前状态');
    items(r.summary,'summary',true).forEach(s=>fields(s,'title cause recommendation','summary'));
    const repro=entries(r.reproductions,'reproductions');
    r.reproductions.forEach((s,i)=>{
      const w='reproductions['+i+']';
      fields(s,'action phenomenon',w,140);
      if (!legacy || own(s,'tag')) strings(s.tag,w+'.tag');
      if (/可控|模拟|注入/.test(s.tag)||own(s,'trigger')) strings(s.trigger,w+'.trigger',140);
      if (own(s,'evidence')) strings(s.evidence,w+'.evidence');
      media(s,w);
    });
    const ids=entries(r.root_causes,'root_causes');
    r.root_causes.forEach((s,i)=>{
      const w='root_causes['+i+']';
      fields(s,'summary',w,140);
      if(!legacy || own(s,'confidence')) {
        need(['已证实','待确认','未定位'].includes(s.confidence),w+'.confidence','用已证实、待确认或未定位');
        fields(s,'basis refs',w);
        links(s.refs,repro,w+'.refs');
        if(s.confidence!=='已证实') fields(s,'next',w);
        if(s.confidence==='已证实' && !s.code_refs?.length &&
            links(s.refs,repro,w).every(id=>/可控|模拟|注入/.test(r.reproductions.find(t=>t.id===id).tag)))
          throw Error(w+' · 仅有可控复现时补充独立依据，或将原始故障原因标为待确认');
      }
      const diagrams=items(s.diagrams,w+'.diagrams',true);
      diagrams.forEach(d=>image(d,w,true));
      if(s.steps?.length)entries(s.steps,w+'.steps','no stage detail');
      const nums=new Set();
      for(const t of items(s.steps,w+'.steps',true)){
        need(!nums.has(t.no),w,'机制步骤编号重复'); nums.add(t.no);
      }
      if(!diagrams.length && s.confidence!=='未定位')need(nums.size>=2,w,'请写至少两个机制步骤，或提供机制图');
      items(s.code_refs,w+'.code_refs',true).forEach(t=>fields(t,'path note',w+'.code_refs'));
      lines(s.details,w+'.details');
    });
    const solutions=entries(r.solutions,'solutions');
    need(solutions.size===ids.size && [...ids].every(id=>solutions.has(id)),'solutions','方案和原因的 id 应逐一对应');
    for (const s of r.solutions) {
      fields(s,'recommended','solutions');
      lines(s.actions,'actions');
      const opts=items(s.options,'options',true);
      need(opts.length||s.actions?.length,'solutions','请写方案对比或实施步骤');
      for(const x of opts) {
        fields(x,'name scope pros cons priority','options');
        need(['推荐','备选','长期'].includes(x.priority),'priority','请选择推荐、备选或长期');
      }
    }
  }
  function validate(src,marks,load) {
    need(obj(src),'report.json','顶层须是对象');
    const r=JSON.parse(JSON.stringify(src));
    audit(r,'report');audit(marks,'marks');
    const legacy=!own(r,'mode');
    const v=['background','scope','steps'].some(k=>own(r,k));
    const d=['overview','reproductions','root_causes','solutions','summary'].some(k=>own(r,k));
    const inferred=v&&d?'combined':v?'verify':d?'diagnose':'';
    if(legacy){
      need(inferred!=='combined' && ![...list(r.steps),...list(r.reproductions)].some(x=>x?.record),'mode','新报告请明确指定 verify、diagnose 或 combined');
      r.mode=inferred;
    }
    need(text(r.mode) && own(modes,r.mode) && r.mode===inferred,'mode','请选择与内容一致的 verify、diagnose 或 combined');
    fields(r,'title short_title','报告');
    need(!unsafeName.test(r.short_title)&& !/[\s]/.test(r.short_title) && !/^\.+$/.test(r.short_title) &&
      [...r.short_title].length<=10,'short_title','最多 10 字，不含空格或路径字符');
    lines(r.meta,'meta');
    items(r.environment,'environment',true).forEach(t=>{
      need(obj(t),'environment','应为表格对象');
      if(own(t,'title'))strings(t.title,'environment.title');
      lines(t.header,'environment.header',true);
      for (const row of items(t.rows,'environment.rows'))need(Array.isArray(row)&&row.length===t.header.length &&
        row.every(x=>['string','boolean'].includes(typeof x)||Number.isFinite(x)),'environment.rows','单元格应为文字、布尔值或数字，列数应与表头一致');
    });
    need(obj(marks),'marks.json','应为文件名到标注数组的映射');
    for (const [key,labels] of Object.entries(marks)) {
      pngName(key); lines(labels,'marks.json',true,20);
    }
    const sizes=new Map(), files=new Map(), roles=new Map();
    function image(m,w,diagram=false) {
      fields(m,'file',w);
      const name=pngName(m.file);
      if(own(m,'caption'))strings(m.caption,w+'.caption');
      need(diagram ? m.kind==='diagram' : !own(m,'kind')||m.kind==='screenshot',w,'复现和验证用标注截图，机制图仅放 diagrams');
      need(!roles.has(name)||roles.get(name)===diagram,w,'截图不能兼作机制图');
      roles.set(name,diagram);
      if(!diagram)need(own(marks,name)&&marks[name].length,w,'缺少真实标注，请检查 shots/marks.json 和 '+name);
      if(!files.has(name)) {
        const bytes=load(name);
        need(bytes && bytes.length,w,'找不到 shots/'+name);
        sizes.set(name,pngSize(bytes)); files.set(name,bytes);
      }
    }
    function media(s,w) {
      const direct=items(s.images,w+'.images',true);
      const pairs=direct.map(m=>[m,false]);
      const rows=items(s.rows,w+'.rows',true);
      for(const row of rows){
        need(obj(row),w,'rows 应包含行对象');
        if(own(row,'title'))strings(row.title,w+'.rows.title');
        for(const col of items(row.cols,w+'.cols')){
          need(obj(col) && (!own(col,'main')||typeof col.main==='boolean'),w,'列应为对象，main 应为布尔值');
          if(own(col,'title'))strings(col.title,w+'.cols.title');
          for(const m of items(col.images,w+'.cols.images'))pairs.push([m,!!col.title&&col.images.length===1]);
        }
      }
      for(const [m,hasTitle] of pairs) {
        image(m,w);
        need(pairs.length===1?!m.caption&&!hasTitle&&!rows[0]?.title:hasTitle!==!!m.caption,w,'单图不写标题，多图每图只给一个标题');
      }
      for(const row of rows)need(shares(row.cols,sizes).every(n=>n>=24.99999),w,'并排单列不足 25%，请改上下排列');
      if(own(s,'record')){
        fields(s.record,'source output highlight label',w+'.record');
        const a=s.record;
        strings(a.label,w+'.record.label',20);
        need(a.output.split(a.highlight).length===2,w+'.record.highlight','关键片段需在原始输出中精确出现一次');
      }
      need(pairs.length||s.record,w,'需要标注截图或可追溯的实际命令、接口或日志记录');
    }
    if(v) verifyData(r,media,legacy);
    if(d) diagnoseData(r,media,image,legacy);
    if(r.mode==='combined'){
      fields(r,'change','复验');
      const ids=new Set(r.root_causes.map(c=>c.id)), covered=new Set();
      r.steps.forEach(s=>links(s.causes,ids,'步骤 '+s.id+'.causes').forEach(id=>covered.add(id)));
      need(covered.size===ids.size,'steps','每个问题都需要对应的复验状态');
    }
    return {r,files,sizes};
  }

  function base64(bytes) {
    if(typeof Buffer!=='undefined'&&Buffer.isBuffer(bytes))return bytes.toString('base64');
    let s='';
    for(let i=0;i<bytes.length;i+=16384)s+=String.fromCharCode(...bytes.subarray(i,i+16384));
    return btoa(s);
  }
  function safeURL(s) {
    strings(s,'图片地址');
    need(!/[\x00-\x1f<>\\"]/.test(s) && !s.startsWith('//') &&
      (/^https?:\/\/[^/@\s]+(?:\/|$)/i.test(s)||(!s.includes(':')&&!s.startsWith('/'))) && !s.includes('../'),
      '图片地址','用相对路径或不含凭据的网页地址');
    audit(s,'图片地址');
    return s;
  }
  function generate(src,marks={},load=()=>null,options={}) {
    const {r,files,sizes}=validate(src,marks,load);
    const base=safeURL(options.base||'shots').replace(/\/+$/,'');
    const map=options.map||{};
    need(obj(map),'图片映射','应为 JSON 对象');
    for (const [name,url] of Object.entries(map)) {pngName(name);safeURL(url);}
    const v=r.mode!=='diagnose', d=r.mode!=='verify', kind=modes[r.mode];
    const stem='【'+kind+'】'+r.short_title;
    const toc=[],h=[],m=['# '+md(r.title),''];
    let seq=0, block=0, article=false;
    function close(){if(article){h.push('</article>');article=false;}}
    function section(title){
      close();
      const n=String(++seq).padStart(2,'0'), id='section-'+seq;
      toc.push('<a href="#'+id+'"><small>'+n+'</small>'+title+'</a>');
      h.push('<h2 id="'+id+'"><small>'+n+'</small>'+title+'</h2>');
      m.push('## '+title,'');
    }
    function pill(value) {
      const style=({'通过':'ok','推荐':'ok','已证实':'ok','失败':'bad','阻塞':'warn','待确认':'warn','未定位':'warn'})[value];
      return '<span class="tag '+(typeof style==='string'?style:'')+'">'+esc(value)+'</span>';
    }
    function card(s,badge) {
      close();article=true;
      const id='case-'+(++block), title=s.id+' · '+s.title;
      toc.push('<a class="sub" href="#'+id+'">'+esc(title)+'</a>');
      h.push('<article id="'+id+'"><h3><b>'+esc(s.id)+'</b>'+esc(s.title)+(badge?pill(badge):'')+'</h3>');
      m.push('### '+md(title)+(badge?'　【'+md(badge)+'】':''),'');
    }
    function field(key,value,highlight=false){
      if(value===undefined)return;
      h.push('<div class="line'+(highlight?' accent':'')+'"><b>'+esc(key)+'</b><div>'+esc(value)+'</div></div>');
      m.push('**'+md(key)+'**　'+md(value),'');
    }
    function bullets(lines) {
      if(!lines?.length)return;
      h.push('<ul>'+lines.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>');
      m.push(...lines.map(x=>'- '+md(x)),'');
    }
    function subtitle(s){ if(s) {h.push('<h4>'+esc(s)+'</h4>');m.push('**'+md(s)+'**','');}}
    function table(head,rows,badges=false) {
      h.push('<div class="scroll"><table><thead><tr>'+head.map(c=>'<th>'+esc(c)+'</th>').join('')+'</tr></thead><tbody>');
      m.push('| '+head.map(md).join(' | ')+' |','|'+'---|'.repeat(head.length));
      for(const row of rows){
        h.push('<tr>'+row.map((c,i)=>'<td>'+(badges&&i===row.length-1?pill(c):esc(c))+'</td>').join('')+'</tr>');
        m.push('| '+row.map(md).join(' | ')+' |');
      }
      m.push('');h.push('</tbody></table></div>');
    }
    function pic(i,alt,forMD=false) {
      const a=esc(i.caption||alt);
      const uri=forMD?(own(map,i.file)?map[i.file]:base+'/'+encodeURIComponent(i.file)):
        'data:image/png;base64,'+base64(files.get(i.file));
      const label=i.caption?'<b>'+esc(i.caption)+'</b><br>':'';
      const img='<img alt="'+a+'" src="'+esc(uri)+'"'+(forMD?' width="100%"':' style="max-width:'+sizes.get(i.file)[0]+'px"')+'>';
      return forMD?label+img:'<figure>'+label+img+'</figure>';
    }
    function media(s) {
      for(const i of [...list(s.images),...list(s.diagrams)]){
        h.push(pic(i,s.title));m.push(pic(i,s.title,true),'');
      }
      for(const row of list(s.rows)){
        subtitle(row.title);
        const widths=shares(row.cols,sizes),cells=[];
        h.push('<div class="row">');
        row.cols.forEach((col,k)=>{
          const title=col.title?'<b>'+esc(col.title)+'</b>':'';
          h.push('<div style="flex:'+widths[k].toFixed(3)+'">'+title+
            col.images.map(i=>pic(i,col.title||s.title)).join('')+'</div>');
          cells.push('<td width="'+widths[k].toFixed(1)+'%" valign="top">'+(title?title+'<br>':'')+
            col.images.map(i=>pic(i,col.title||s.title,true)).join('<br>')+'</td>');
        });
        h.push('</div>');m.push('<table><tr>'+cells.join('')+'</tr></table>','');
      }
      if(s.evidence){h.push('<pre>'+esc(s.evidence)+'</pre>');m.push('<pre>'+esc(s.evidence)+'</pre>','');}
      if(s.record) {
        const a=s.record, [before,after]=a.output.split(a.highlight);
        const content=esc(before)+'<strong>'+esc(a.highlight)+'</strong>'+esc(after);
        h.push('<div class="record"><div><b>原始记录</b>'+esc(a.source)+'</div><pre>'+content+'</pre><footer>'+esc(a.label)+'</footer></div>');
        m.push('**原始记录**　'+md(a.source),'','<pre>'+content+'</pre>','',md(a.label),'');
      }
    }
    const counts=v?['通过','失败','阻塞','未执行'].map(t=>[t,r.steps.filter(x=>x.result===t).length]).filter(a=>a[1]):[];
    const status=counts.map(([k,n])=>k+' '+n+' 项').join(' · ');
    const meta=list(r.meta).join('　·　');
    h.push('<header><div class="kind">'+kind+'</div><h1>'+esc(r.title)+'</h1>'+(meta?'<p>'+esc(meta)+'</p>':'')+'</header>');
    if(meta)m.push(md(meta),'');
    if(v){
      const key=r.mode==='combined'?'复验结果':'验证结果';
      field(key,status,true);
      field('结论',r.conclusion);
    }
    if(d) {
      section('问题概述');bullets(r.overview);
      for(const s of list(r.summary)){subtitle(s.title);field('原因',s.cause);field('建议',s.recommendation);}
    } else {section('需求背景');bullets(r.background);}
    if(d||r.environment?.length){
      section(d?'环境和复现条件':'验证环境');
      if(!r.environment?.length)field('环境','未提供环境信息，结论限于下列材料。');
      for(const t of list(r.environment)){subtitle(t.title);table(t.header,t.rows);}
    }
    if(d) {
      section('现象与复现记录');
      for(const s of r.reproductions){
        card(s,s.tag);field('触发条件',s.trigger);field('操作',s.action);field('实际现象',s.phenomenon,true);media(s);
      }
      section('原因分析');
      for(const s of r.root_causes) {
        card(s,s.confidence);field('判断',s.summary,true);field('复现编号',s.refs);field('依据',s.basis);field('待查事项',s.next);
        media(s);
        if(s.steps?.length){
          if(!s.diagrams?.length){
            h.push('<ol class="flow">'+s.steps.map(x=>'<li><small>'+esc(x.no)+'</small>'+esc(x.stage)+'</li>').join('')+'</ol>');
            m.push(s.steps.map(x=>md(x.no)+' '+md(x.stage)).join(' → '),'');
          }
          table(['编号','组件或阶段','发生了什么'],s.steps.map(x=>[x.no,x.stage,x.detail]));
        }
        if(s.code_refs?.length)table(['代码出处','关键逻辑'],s.code_refs.map(x=>[x.path,x.note]));
        bullets(s.details);
      }
      section('处理建议');
      for(const s of r.solutions){
        card(s);field('建议',s.recommended,true);
        if(s.options?.length)table(['方案','改动范围','优点','代价','优先级'],s.options.map(o=>[o.name,o.scope,o.pros,o.cons,o.priority]),true);
        if(s.actions?.length){subtitle('实施步骤');bullets(s.actions);}
      }
    }
    if(v) {
      section(d?'修复与复验范围':'验证范围');
      if(d){field('实际改动',r.change,true);bullets(r.background);}
      table(['验证点','验证方法','步骤'],r.scope.map(x=>[x.point,x.how,x.steps]));
      section('结果汇总');
      table(['步骤','内容','结果'],r.steps.map(s=>[s.id,s.title,s.result]),true);
      section(d?'复验记录':'验证步骤');
      for(const s of r.steps){
        card(s,s.result);
        if(d)field('原因编号',s.causes);
        field(['阻塞','未执行'].includes(s.result)?'计划操作':'操作',s.action);
        field('预期',s.expect);field('实际',s.actual);field('结果',s.outcome);field('原因',s.reason);
        field(s.result==='通过'?'验证了':'影响',s.verified,true);media(s);
      }
    }
    close();
    const html=['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">',
      '<meta name="viewport" content="width=device-width,initial-scale=1">',
      '<meta http-equiv="Content-Security-Policy" content="default-src \'none\';img-src data:;style-src \'unsafe-inline\'">',
      '<title>'+esc(r.title)+'</title><style>'+css+'</style></head><body>',
      '<nav aria-label="目录"><strong>报告目录</strong>',...toc,'</nav><main>',...h,'</main></body></html>',''].join('\n');
    return {stem,html,markdown:m.join('\n'),status,mode:r.mode};
  }
  const css=[
    '*{box-sizing:border-box}body{margin:0;color:#1c2a3f;background:#f5f7fb;font:15px/1.75 system-ui,"PingFang SC","Microsoft YaHei",sans-serif;overflow-wrap:anywhere}',
    'nav{position:fixed;inset:0 auto 0 0;width:238px;background:#fff;padding:32px 18px;overflow:auto;border-right:1px solid #dce4ed}',
    'nav strong{display:block;margin:0 10px 18px;font-size:16px}nav a{display:block;color:#243952;text-decoration:none;font-weight:600;padding:6px 9px;border-radius:6px;font-size:14px}nav .sub{color:#586a7f;font-weight:400;font-size:13px;margin-left:24px}nav a:hover,nav a:focus{background:#edf4ff;color:#164caa}',
    'main{max-width:1160px;margin-left:238px;padding:36px 4vw 96px}header{border-bottom:1px solid #d6e0ef;margin-bottom:20px;padding-bottom:18px}h1{margin:7px 0;font-size:clamp(23px,3vw,32px);line-height:1.4;letter-spacing:-.02em}.kind,small{font-size:13px;color:#2457b0;font-weight:700}small{font-variant-numeric:tabular-nums;margin-right:10px}header p{color:#5f7188;margin:6px 0 0;font-size:13px}',
    'h2{margin:34px 0 14px;font-size:21px;scroll-margin-top:18px}h2 small,h3 b{display:inline-block;border-radius:6px;text-align:center;min-width:30px;background:#275bbb;color:white;padding:2px 7px;font-size:14px;vertical-align:2px}article{background:#fff;border:1px solid #dce3ee;padding:20px 24px;margin:14px 0;border-radius:12px;scroll-margin-top:16px}article:target{border-color:#6e9adc}h3{display:flex;align-items:center;gap:10px;flex-wrap:wrap;font-size:17px;margin:0 0 12px}h4{margin:14px 0 6px}ul{padding-left:22px;margin:8px 0}li+li{margin-top:4px}',
    '.line{display:grid;grid-template-columns:5em minmax(0,1fr);gap:12px;padding:4px 0;white-space:pre-wrap}.line b{color:#536781;font-size:14px}.accent{border-left:3px solid #3466c5;background:#edf4ff;padding:9px 12px;margin:10px 0}.accent b{color:#2453a2}.tag{display:inline-block;padding:2px 9px;border-radius:5px;font-size:13px;font-weight:600;background:#ebeff6;color:#3b506a;white-space:nowrap}.ok{background:#e1f5ea;color:#11633c}.bad{background:#fee8e6;color:#ab3128}.warn{background:#fff0d8;color:#884508}',
    '.scroll{margin:12px 0;overflow:auto;border:1px solid #dce3ed;border-radius:8px}table{border-collapse:collapse;width:100%;background:white;font-size:14px}th,td{text-align:left;padding:9px 13px;vertical-align:top;white-space:pre-wrap}th{background:#eef2f8;color:#425775;white-space:nowrap}td{border-top:1px solid #e1e6ef}td:first-child{min-width:4em}',
    '.record,pre{background:#172338;color:#eef4ff;border-radius:9px;margin:14px 0;overflow:hidden}pre{padding:16px;font:14px/1.9 ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere}.record div{padding:9px 16px;background:#263753;font:14px/1.7 ui-monospace,monospace}.record b{color:#a7c8ff;margin-right:16px}.record pre{margin:0;border-radius:0}.record strong{outline:2px solid #ff787e;border-radius:2px;outline-offset:2px;box-decoration-break:clone;-webkit-box-decoration-break:clone}.record footer{color:#ffc2bc;padding:0 16px 12px;font-size:13px}',
    '.flow{display:flex;flex-wrap:wrap;list-style:none;gap:12px 28px;padding:0}.flow li{background:#eef4ff;color:#18468f;font-weight:600;border:1px solid #ccdaf1;border-radius:8px;padding:8px 12px;position:relative;margin:0}.flow li:not(:last-child):after{position:absolute;right:-22px;content:"→";color:#44639a}figure{margin:14px 0}img{display:block;width:100%;height:auto;border:1px solid #d9e1ea;border-radius:6px;margin-top:5px}.row{display:flex;gap:16px;margin-top:12px}.row>div{display:flex;flex-direction:column;gap:10px;justify-content:space-between;min-width:0}.row figure{margin:0}.row figure:only-child{margin-top:auto}',
    '@media(max-width:860px){nav{position:static;width:auto;padding:16px 12px;border-bottom:1px solid #dce4ed}nav strong,nav a{display:inline-block;margin:0}nav .sub{display:none}main{margin:0;padding:18px}article{padding:14px}.row{flex-direction:column}.row>div{flex:auto!important}.line{grid-template-columns:4em 1fr;gap:6px}th,td{padding:7px 9px}h2{font-size:19px}}',
    '@media print{nav{display:none}main{margin:0;padding:0;max-width:none}body{background:white}article,.scroll,figure,pre,.record{break-inside:avoid}h2,h3{break-after:avoid}.scroll{overflow:visible}.record,.record div,pre,.record footer,.record b{background:white;color:#111}.record{border:1px solid #aaa}*{print-color-adjust:exact}}'
  ].join('\n');
  return {generate,validate,pngName};
})();
if (typeof module!=='undefined'&&module.exports) module.exports=Report;

if(typeof module!=='undefined' && require.main===module) {
  const fs=require('fs'), path=require('path');
  const parse=file=>JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''));
  const help='node report.js <报告目录> [--check] [--image-map 映射.json] [--image-base 图片前缀]';
  function run(args) {
    if (args[0]==='--help'){console.log(help);return;}
    if (!args[0]||args[0].startsWith('-')) throw Error(help);
    const dir=fs.realpathSync(args.shift()), shots=path.join(dir,'shots'), opts={};
    let check=false;
    while(args.length) {
      const flag=args.shift();
      if (flag==='--check') check=true;
      else if(flag==='--image-map'&&args.length) opts.map=parse(args.shift());
      else if(flag==='--image-base'&&args.length) opts.base=args.shift();
      else throw Error(help);
    }
    function local(file){
      if(fs.realpathSync(file)!==file || !fs.statSync(file).isFile()) throw Error('仅接收报告目录内的普通文件');
      return file;
    }
    const src=parse(local(path.join(dir,'report.json')));
    const markFile=path.join(shots,'marks.json');
    const marks=fs.existsSync(markFile)?parse(local(markFile)):{};
    const result=Report.generate(src,marks,name=>fs.readFileSync(local(path.join(shots,name))),opts);
    console.log('结构检查通过',result.mode,result.status);
    if(check)return;
    const targets=[['.html',result.html],['.md',result.markdown]].map(([ext,body])=>[path.join(dir,result.stem+ext),body]);
    const tmp=fs.mkdtempSync(path.join(dir,'.report-'));
    try {
      for(const [name,body] of targets){
        if(fs.existsSync(name))local(name);
        fs.writeFileSync(path.join(tmp,path.basename(name)),body,{flag:'wx',mode:0o600});
      }
      for(const [name] of targets) {
        fs.renameSync(path.join(tmp,path.basename(name)),name); console.log(name);
      }
    } finally {fs.rmSync(tmp,{recursive:true,force:true});}
  }
  try {run(process.argv.slice(2));}
  catch(e) {console.error('未生成报告',e instanceof SyntaxError?'JSON 格式错误，请检查逗号、引号与换行':e.message);process.exitCode=1;}
}
